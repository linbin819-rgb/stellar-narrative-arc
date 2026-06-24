"""Intervention API — manual author control panel.

Phase 2-6a endpoints allow the author / GM to:
  - Inject arbitrary events into a world.
  - Adjust character parameters (personality, stats, etc.).
  - Lock a chapter to prevent further edits.
  - Pause/resume the simulation tick loop.
"""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.engine.orchestrator import Orchestrator
from app.models.character import Character
from app.models.chapter import Chapter
from app.models.event import Event
from app.models.world import World


router = APIRouter(prefix="/worlds/{world_id}", tags=["intervention"])


# ── Request models ──────────────────────────────────────────────


class InjectEventRequest(BaseModel):
    """Request to inject a narrative event."""

    event_type: str = Field(..., description="Event type (conflict/discovery/revelation/etc.)")
    summary: str = Field(..., min_length=1, max_length=500, description="Event summary text")
    content: str = Field("", description="Full event content/text")
    characters: list[str] = Field(default_factory=list, description="Character IDs involved")
    location: str = Field("", description="Where the event takes place")
    importance: int = Field(3, ge=1, le=10, description="Event importance scale 1-10")
    tick_override: int | None = Field(None, description="Optional tick number override")


class AdjustCharacterRequest(BaseModel):
    """Request to adjust a character's parameters directly."""

    name: str | None = None
    title: str | None = None
    backstory: str | None = None
    openness: float | None = Field(None, ge=0.0, le=1.0)
    conscientiousness: float | None = Field(None, ge=0.0, le=1.0)
    extraversion: float | None = Field(None, ge=0.0, le=1.0)
    agreeableness: float | None = Field(None, ge=0.0, le=1.0)
    neuroticism: float | None = Field(None, ge=0.0, le=1.0)
    entry_tick: int | None = Field(None, ge=0)
    role_archetype: str | None = None
    status: str | None = Field(None, pattern="^(alive|dead|missing|unknown)$")
    location: str | None = None
    faction_id: str | None = None
    goals: list[dict] | None = None
    abilities: list[str] | None = None
    core_values: list[str] | None = None
    core_fears: list[str] | None = None
    core_desires: list[str] | None = None
    speech_style: str | None = None
    avatar_url: str | None = None


class LockChapterRequest(BaseModel):
    """Request to toggle chapter lock status."""

    locked: bool = Field(True, description="True to lock, False to unlock")


class TickPauseRequest(BaseModel):
    """Request to pause or resume world ticks."""

    paused: bool = Field(True, description="True to pause, False to resume")


# ── Response models ─────────────────────────────────────────────


class InjectEventResponse(BaseModel):
    """Result of event injection."""

    event_id: str
    tick: int
    event_type: str
    summary: str
    world_id: str


class AdjustCharacterResponse(BaseModel):
    """Result of character adjustment."""

    character_id: str
    name: str
    updated_fields: list[str]


class InterventionResponse(BaseModel):
    """Generic intervention response."""

    status: str
    message: str
    data: dict[str, Any] | None = None


# ── Endpoints ───────────────────────────────────────────────────


@router.post("/inject-event", response_model=InjectEventResponse)
async def inject_event(
    world_id: uuid.UUID,
    body: InjectEventRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """Inject a narrative event into a world.

    This bypasses the normal simulation loop and directly inserts
    an event into the world's event stream. Useful for author
    intervention, plot management, and triggering specific story beats.
    """
    # Verify world exists
    w_result = await db.execute(select(World).where(World.id == world_id))
    world = w_result.scalar_one_or_none()
    if not world:
        raise HTTPException(status_code=404, detail="World not found")

    # Get or determine tick
    if body.tick_override is not None:
        tick = body.tick_override
    else:
        # Use orchestrator's current tick for this world
        tick = request.app.state.orchestrator.get_current_tick(world_id) + 1

    # Validate characters exist (if specified)
    if body.characters:
        for cid in body.characters:
            try:
                c_uuid = uuid.UUID(cid) if isinstance(cid, str) else cid
            except (ValueError, AttributeError):
                raise HTTPException(status_code=400, detail=f"Invalid character ID: {cid}")
            c_result = await db.execute(
                select(Character).where(Character.id == c_uuid, Character.world_id == world_id)
            )
            if not c_result.scalar_one_or_none():
                raise HTTPException(status_code=400, detail=f"Character not found: {cid}")

    # Create event
    event = Event(
        id=uuid.uuid4(),
        world_id=world_id,
        tick=tick,
        event_type=body.event_type,
        characters=body.characters,
        summary=body.summary,
        content=body.content,
        location=body.location,
        importance=body.importance,
    )
    db.add(event)
    await db.flush()

    # Emit via WebSocket if available
    try:
        from app.api.ws import manager as ws_manager
        await ws_manager.broadcast_event(str(world_id), "event_injected", {
            "event_id": str(event.id),
            "tick": tick,
            "event_type": body.event_type,
            "summary": body.summary,
        })
    except Exception:
        pass  # WebSocket broadcast is non-critical

    # Update orchestrator tick counter if tracking (non-critical)
    # orchestrator.get_current_tick() is called above via request.app.state.orchestrator

    return InjectEventResponse(
        event_id=str(event.id),
        tick=tick,
        event_type=body.event_type,
        summary=body.summary,
        world_id=str(world_id),
    )


@router.put("/characters/{char_id}/adjust", response_model=AdjustCharacterResponse)
async def adjust_character(
    world_id: uuid.UUID,
    char_id: uuid.UUID,
    body: AdjustCharacterRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """Adjust character parameters directly.

    This endpoint allows authors to override any character parameter:
    personality traits, status, location, goals, abilities, etc.

    Use with care — changes may affect narrative consistency.
    """
    result = await db.execute(
        select(Character).where(Character.id == char_id, Character.world_id == world_id)
    )
    char = result.scalar_one_or_none()
    if not char:
        raise HTTPException(status_code=404, detail="Character not found")

    updated_fields: list[str] = []
    update_data = body.model_dump(exclude_unset=True)

    for field, value in update_data.items():
        if hasattr(char, field):
            setattr(char, field, value)
            updated_fields.append(field)

    await db.flush()
    await db.refresh(char)

    # Trigger memory re-index if personality changed
    if any(f in updated_fields for f in ("openness", "conscientiousness", "extraversion",
                                          "agreeableness", "neuroticism", "backstory")):
        try:
            orch = request.app.state.orchestrator
            memory_sys = orch._get_memory(str(world_id))
            memory_sys.index_character_profile(
                character_id=str(char_id),
                character_name=char.name,
                backstory=char.backstory,
            )
        except Exception:
            pass  # Memory re-indexing is non-critical

    return AdjustCharacterResponse(
        character_id=str(char_id),
        name=char.name,
        updated_fields=updated_fields,
    )


@router.post("/chapters/{chapter_id}/lock", response_model=InterventionResponse)
async def lock_chapter(
    world_id: uuid.UUID,
    chapter_id: uuid.UUID,
    body: LockChapterRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """Lock or unlock a chapter.

    Locked chapters are preserved as-is and will not be regenerated
    or modified by future chapter generation passes.
    """
    result = await db.execute(
        select(Chapter).where(Chapter.id == chapter_id, Chapter.world_id == world_id)
    )
    chapter = result.scalar_one_or_none()
    if not chapter:
        raise HTTPException(status_code=404, detail="Chapter not found")

    # Store lock status as a custom flag
    # Phase 3 will add a dedicated `locked` column; for now we use a convention:
    # Chapters with title starting with "[锁定]" are considered locked
    action = "锁定" if body.locked else "解锁"
    if body.locked and not chapter.title.startswith("[锁定]"):
        chapter.title = f"[锁定]{chapter.title}"
    elif not body.locked and chapter.title.startswith("[锁定]"):
        chapter.title = chapter.title[4:]

    await db.flush()

    return InterventionResponse(
        status="ok",
        message=f"章节「{chapter.title}」已{action}",
        data={"chapter_id": str(chapter_id), "locked": body.locked},
    )


@router.post("/tick/pause")
async def pause_world_ticks(
    world_id: uuid.UUID,
    body: TickPauseRequest,
    request: Request,
):
    """Pause or resume automatic tick execution for a world.

    When paused, the orchestrator will skip automatic tick execution
    for this world. Manual ticks can still be triggered.
    """
    # Store pause state in app state
    paused_worlds: dict[str, bool] = request.app.state.__dict__.setdefault(
        "_paused_worlds", {}
    )
    paused_worlds[str(world_id)] = body.paused

    status_text = "已暂停" if body.paused else "已继续"

    return InterventionResponse(
        status="ok",
        message=f"世界自动推进{status_text}",
        data={"world_id": str(world_id), "paused": body.paused},
    )


@router.get("/tick/pause/status")
async def get_pause_status(
    world_id: uuid.UUID,
    request: Request,
):
    """Get the current pause status for a world."""
    paused_worlds: dict[str, bool] = request.app.state.__dict__.setdefault(
        "_paused_worlds", {}
    )
    is_paused = paused_worlds.get(str(world_id), False)

    return {"world_id": str(world_id), "paused": is_paused}


@router.get("/state")
async def get_world_state(
    world_id: uuid.UUID,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """Get a comprehensive snapshot of the current world state.

    Returns character summaries, tick count, chapter info, and more.
    Useful for the author intervention panel.
    """
    # World info
    w_result = await db.execute(select(World).where(World.id == world_id))
    world = w_result.scalar_one_or_none()
    if not world:
        raise HTTPException(status_code=404, detail="World not found")

    # Character count by status
    char_result = await db.execute(
        select(Character).where(Character.world_id == world_id)
    )
    chars = char_result.scalars().all()
    alive = sum(1 for c in chars if c.status == "alive")
    dead = sum(1 for c in chars if c.status == "dead")

    # Event count
    ev_result = await db.execute(
        select(Event).where(Event.world_id == world_id)
    )
    events = ev_result.scalars().all()
    recent_events = [
        {"tick": e.tick, "type": e.event_type, "summary": e.summary[:100]}
        for e in events[-10:]
    ]

    # Chapter count
    ch_result = await db.execute(
        select(Chapter).where(Chapter.world_id == world_id)
    )
    chapters = ch_result.scalars().all()

    # Tick info
    current_tick = request.app.state.orchestrator.get_current_tick(world_id)

    # Pause status
    paused_worlds: dict[str, bool] = request.app.state.__dict__.setdefault(
        "_paused_worlds", {}
    )
    is_paused = paused_worlds.get(str(world_id), False)

    return {
        "world_id": str(world_id),
        "world_name": world.name,
        "status": world.status,
        "characters": {
            "total": len(chars),
            "alive": alive,
            "dead": dead,
        },
        "events": {
            "total": len(events),
            "recent": recent_events,
        },
        "chapters": {
            "total": len(chapters),
            "latest": {
                "index": chapters[-1].index,
                "title": chapters[-1].title,
            } if chapters else None,
        },
        "tick": {
            "current": current_tick,
            "paused": is_paused,
        },
    }
