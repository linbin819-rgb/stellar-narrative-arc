"""Narrative engine API - tick execution, events, chapters."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import PlainTextResponse
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_orchestrator
from app.i18n import get_translator
from app.engine.orchestrator import Orchestrator
from app.llm.client import LLMClient
from app.llm.prompts import PromptManager
from app.models.chapter import Chapter
from app.models.character import Character
from app.models.event import Event
from app.models.world import World
from app.schemas.event import EventResponse, UpdateEvent
from app.schemas.narrative import ChapterResponse, GenerateChapterRequest, TickRequest, TickResponse

router = APIRouter(prefix="/worlds/{world_id}", tags=["narrative"])





@router.post("/tick", response_model=TickResponse)
async def execute_tick(
    world_id: uuid.UUID,
    request: Request,
    db: AsyncSession = Depends(get_db),
    orch: Orchestrator = Depends(get_orchestrator),
):
    """Execute a single narrative tick for the given world."""
    # Pause check
    paused = request.app.state.__dict__.get("_paused_worlds", {}).get(str(world_id), False)
    if paused:
        return TickResponse(world_id=world_id, ticks_executed=0, current_tick=0)
    result = await orch.run_tick(world_id)
    return result


@router.post("/tick/batch", response_model=TickResponse)
async def execute_batch_ticks(
    world_id: uuid.UUID,
    payload: TickRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    orch: Orchestrator = Depends(get_orchestrator),
):
    """Execute multiple ticks in sequence, auto-generate chapter every 10 ticks."""
    events = []
    current_tick = 0

    # Pause check
    paused = request.app.state.__dict__.get("_paused_worlds", {}).get(str(world_id), False)
    if paused:
        return TickResponse(world_id=world_id, ticks_executed=0, current_tick=0)

    for _ in range(payload.batch_size):
        result = await orch.run_tick(world_id)
        events.extend(result.get("events", []))
        current_tick = result.get("current_tick", 0)

    return TickResponse(
        world_id=world_id,
        ticks_executed=payload.batch_size,
        current_tick=current_tick,
        events=events,
    )


@router.post("/generate-chapter", response_model=ChapterResponse)
async def generate_chapter(
    world_id: uuid.UUID,
    payload: GenerateChapterRequest | None = None,
    request: Request = None,
    db: AsyncSession = Depends(get_db),
    orch: Orchestrator = Depends(get_orchestrator),
):
    """Run N ticks, then generate a full chapter from the accumulated events."""
    # Pause check
    if request:
        paused = request.app.state.__dict__.get("_paused_worlds", {}).get(str(world_id), False)
        if paused:
            return ChapterResponse(id=uuid.uuid4(), world_id=world_id, title="", content="", summary="", index=0, start_tick=0, end_tick=0, word_count=0, created_at=datetime.now(timezone.utc))

    batch_size = payload.batch_size if payload else 10

    # If batch_size=0, create chapter from events after the last chapter's end_tick
    all_events = []
    current_tick = 0
    if batch_size == 0:
        # Find the last chapter's end_tick to avoid reusing events
        last_ch_result = await db.execute(
            select(Chapter).where(Chapter.world_id == world_id).order_by(Chapter.index.desc()).limit(1)
        )
        last_ch = last_ch_result.scalar_one_or_none()
        last_end_tick = last_ch.end_tick if last_ch else -1

        ev_r = await db.execute(
            select(Event)
            .where(Event.world_id == world_id, Event.tick > last_end_tick)
            .order_by(Event.tick.asc(), Event.created_at.asc())
            .limit(30)
        )
        existing = ev_r.scalars().all()
        if existing:
            for e in existing:
                all_events.append({"tick": e.tick, "summary": e.summary, "content": e.content or e.summary})
                current_tick = max(current_tick, e.tick)
            print(f"[CHAPTER] Using {len(existing)} existing events (after tick {last_end_tick})")
        else:
            # No new events since last chapter — auto-fallback to run ticks
            print(f"[CHAPTER] No new events after tick {last_end_tick}, auto-running 10 ticks")
            for _ in range(10):
                result = await orch.run_tick(world_id)
                all_events.extend(result.get("events", []))
                current_tick = result.get("current_tick", 0)
    else:
        for _ in range(batch_size):
            result = await orch.run_tick(world_id)
            all_events.extend(result.get("events", []))
            current_tick = result.get("current_tick", 0)

    # If no events generated, return empty
    if not all_events:
        return ChapterResponse(id=uuid.uuid4(), world_id=world_id, title="", content="", summary="", index=0, start_tick=0, end_tick=0, word_count=0, created_at=datetime.now(timezone.utc))

    # Get world info
    world_result = await db.execute(select(World).where(World.id == world_id))
    world = world_result.scalar_one_or_none()
    world_name = world.name if world else "未知世界"

    # Get character names
    char_result = await db.execute(select(Character).where(Character.world_id == world_id))
    characters = char_result.scalars().all()
    char_names = ", ".join(c.name for c in characters)

    events_text = []
    for e in all_events:
        events_text.append({"tick": e.get("tick", 0), "summary": e.get("summary", "")})

    # Get next chapter index
    idx_result = await db.execute(
        select(func.coalesce(func.max(Chapter.index), 0)).where(Chapter.world_id == world_id)
    )
    next_index = idx_result.scalar() + 1

    # Ensure events are sorted by tick ASC before processing
    all_events.sort(key=lambda e: e.get("tick", 0))

    # Fallback: event summary stitching (no LLM)
    summaries = "\n".join(e.get("summary", "") for e in all_events[:10])
    data = {
        "title": "第" + str(next_index) + "章",
        "content": summaries,
        "summary": f"共{len(all_events)}个事件,从T{all_events[0].get('tick',0)}到T{current_tick}",
    }

    # ── Try LLM for chapter title + summary ──────
    try:
        import json as _json
        prompt = PromptManager.chapter_generation(
            world_name=world_name,
            characters=char_names,
            start_tick=all_events[0]["tick"] if all_events else current_tick - batch_size,
            end_tick=current_tick,
            events=events_text,
        )
        client = LLMClient()
        response = await client.chat(
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7,
            max_tokens=4096,
        )
        response = response.strip()
        if response.startswith("```"):
            response = response.split("\n", 1)[1].rsplit("\n```", 1)[0]
        chapter_data = _json.loads(response)
        if chapter_data.get("title"):
            data["title"] = chapter_data["title"]
        if chapter_data.get("content"):
            data["content"] = chapter_data["content"]
        if chapter_data.get("summary"):
            data["summary"] = chapter_data["summary"]
        print(f"[CHAPTER] LLM generated title: {data['title']}")
    except Exception as e:
        print(f"[CHAPTER] LLM chapter generation failed, using fallback: {e}")

    # ── Anti-AI-detection rewrite: single-pass, grammar-preserving ──────
    original_content = data.get("content", "")
    if original_content:
        try:
            rewrite_prompt = PromptManager.anti_detection_rewrite(
                original_text=original_content
            )
            rewrite_response = await client.chat(
                messages=[{"role": "user", "content": rewrite_prompt}],
                temperature=0.7,
                max_tokens=6000,
            )
            rewrite_response = rewrite_response.strip()
            if rewrite_response.startswith("```"):
                rewrite_response = rewrite_response.split("\n", 1)[1].rsplit("\n```", 1)[0]
            if len(rewrite_response) > 100:
                data["content"] = rewrite_response
                print(f"[CHAPTER] Anti-detection pass: {len(original_content)} → {len(rewrite_response)} chars")
        except Exception as e:
            print(f"[CHAPTER] Anti-detection rewrite failed, using original: {e}")

    # Validate tick range: ensure no overlap with last chapter
    chapter_start_tick = all_events[0]["tick"] if all_events else 0
    last_ch_result = await db.execute(
        select(Chapter).where(Chapter.world_id == world_id).order_by(Chapter.index.desc()).limit(1)
    )
    last_ch = last_ch_result.scalar_one_or_none()
    if last_ch and chapter_start_tick <= last_ch.end_tick:
        print(
            f"[CHAPTER] WARNING: new Ch{next_index} tick range ({chapter_start_tick}-{current_tick}) "
            f"overlaps with existing Ch{last_ch.index} ({last_ch.start_tick}-{last_ch.end_tick}). "
            "This usually means the orchestrator tick counter reset on restart."
        )

    # Store chapter
    chapter = Chapter(
        id=uuid.uuid4(),
        world_id=world_id,
        index=next_index,
        title=data.get("title", f"第{next_index}章"),
        content=data.get("content", ""),
        summary=data.get("summary", ""),
        start_tick=all_events[0]["tick"] if all_events else 0,
        end_tick=current_tick,
        word_count=len(data.get("content", "")),
    )
    db.add(chapter)
    await db.flush()

    return chapter


@router.patch("/events/{event_id}", response_model=EventResponse)
async def update_event(
    world_id: uuid.UUID,
    event_id: uuid.UUID,
    payload: UpdateEvent,
    request: Request,
    db: AsyncSession = Depends(get_db),
    orch: Orchestrator = Depends(get_orchestrator),
):
    """Update an event and re-index in character memory."""
    result = await db.execute(
        select(Event).where(Event.id == event_id, Event.world_id == world_id)
    )
    event = result.scalar_one_or_none()
    if not event:
        t = get_translator()
        raise HTTPException(status_code=404, detail=t.t("event.not_found", getattr(request.state, "lang", "zh-CN")))
    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(event, field, value)
    await db.flush()
    await db.refresh(event)
    # Re-index in ChromaDB memory for involved characters
    if event.characters:
        memory_sys = orch._get_memory(str(world_id))
        for char_id in event.characters:
            char_result = await db.execute(select(Character).where(Character.id == char_id))
            char = char_result.scalar_one_or_none()
            if char:
                memory_sys.index_event(
                    character_id=char_id,
                    character_name=char.name,
                    tick=event.tick,
                    summary=event.summary or "",
                    content=event.content or "",
                    event_type=event.event_type or "action",
                    importance=event.importance or 1,
                    location=event.location or "",
                )
    return event


@router.get("/events", response_model=List[EventResponse])
async def get_events(
    world_id: uuid.UUID,
    limit: int = 500,
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
):
    """Get the event stream for a world (most recent first)."""
    result = await db.execute(
        select(Event)
        .where(Event.world_id == world_id)
        .order_by(Event.tick.desc(), Event.created_at.desc())
        .offset(offset)
        .limit(limit)
    )
    return result.scalars().all()


@router.get("/chapters", response_model=List[ChapterResponse])
async def list_chapters(world_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    """Get all chapters for a world, ordered by index."""
    result = await db.execute(
        select(Chapter)
        .where(Chapter.world_id == world_id)
        .order_by(Chapter.index.asc())
    )
    return result.scalars().all()


@router.get("/chapters/{chapter_id}", response_model=ChapterResponse)
async def get_chapter(world_id: uuid.UUID, chapter_id: uuid.UUID, request: Request, db: AsyncSession = Depends(get_db)):
    """Get a single chapter by ID."""
    result = await db.execute(
        select(Chapter).where(Chapter.id == chapter_id, Chapter.world_id == world_id)
    )
    chapter = result.scalar_one_or_none()
    if not chapter:
        t = get_translator()
        raise HTTPException(status_code=404, detail=t.t("chapter.not_found", getattr(request.state, "lang", "zh-CN")))
    return chapter


@router.post("/reset")
async def reset_world(world_id: uuid.UUID, request: Request, db: AsyncSession = Depends(get_db)):
    """Reset a world: clear events, chapters, and reset character states."""
    # Delete chapters
    await db.execute(Chapter.__table__.delete().where(Chapter.world_id == world_id))
    # Delete events
    await db.execute(Event.__table__.delete().where(Event.world_id == world_id))
    # Reset characters to alive with empty state
    await db.execute(
        Character.__table__.update()  # type: ignore[attr-defined]
        .where(Character.world_id == world_id)
        .values(status="alive", location="")
    )
    t = get_translator()
    lang = getattr(request.state, "lang", "zh-CN")
    return {"status": "ok", "message": t.t("world.reset_success", lang)}


@router.get("/chapters/{chapter_id}/download", response_class=PlainTextResponse)
async def download_chapter(world_id: uuid.UUID, chapter_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    """Download a chapter as plaintext for ReNovel-AI import."""
    result = await db.execute(
        select(Chapter).where(Chapter.id == chapter_id, Chapter.world_id == world_id)
    )
    chapter = result.scalar_one_or_none()
    if not chapter:
        raise HTTPException(status_code=404, detail="Chapter not found")
    return f"{chapter.title}\n\n{chapter.content or ''}"


