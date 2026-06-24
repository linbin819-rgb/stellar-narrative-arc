"""Plot API endpoints — arc state, advancement, foreshadow management."""

from __future__ import annotations

import uuid
from typing import Any, List

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.engine.plot import PlotManager, PlotPhase


router = APIRouter(prefix="/narrative/{world_id}/plot", tags=["plot"])


# ── Response models ──────────────────────────────────────────────


class PlotArcResponse(BaseModel):
    """Serialized story arc."""

    id: str
    name: str
    phase: str  # setup / rising / climax / resolution
    description: str
    chapters: list[int]
    start_tick: int
    completed: bool
    conflict_counter: int
    foreshadow_hits: int


class ForeshadowResponse(BaseModel):
    """A foreshadowed clue."""

    id: str
    description: str
    type: str
    expected_tick_range: list[int] | None = None
    related_characters: list[str]
    resolved: bool
    resolved_tick: int | None = None
    resolution: str | None = None
    created_at: float


class ForeshadowCreateRequest(BaseModel):
    """Request to add a new foreshadowed clue."""

    description: str = Field(..., min_length=1, description="Foreshadow description")
    clue_type: str = Field("foreshadow", description="Clue type (foreshadow/mystery/prophecy/hint)")
    expected_min_tick: int | None = Field(None, description="Earliest expected resolution tick")
    expected_max_tick: int | None = Field(None, description="Latest expected resolution tick")
    related_characters: list[str] | None = None


class PlotStateResponse(BaseModel):
    """Full plot state for a world."""

    current_arc: PlotArcResponse | None
    arcs: list[PlotArcResponse]
    pending_foreshadows: list[ForeshadowResponse]
    resolved_foreshadows: list[ForeshadowResponse]


class AdvancePlotResponse(BaseModel):
    """Response after advancing plot phase."""

    arc_id: str
    name: str
    old_phase: str
    new_phase: str
    completed: bool


class AnalyseResponse(BaseModel):
    """Plot analysis result."""

    current_phase: str
    total_events: int
    conflict_count: int
    critical_events: int
    deaths: int
    advancement_recommended: bool
    next_phase: str | None = None
    reason: str | None = None
    warnings: list[str]
    arc: PlotArcResponse | None = None
    pending_foreshadows: int = 0
    push_injected: bool = False
    push_event: dict[str, Any] | None = None


# ── Manager instance ─────────────────────────────────────────────
# NOTE: Phase 3 will migrate to DB persistence.
# Structure: {world_id: PlotManager}
_plot_managers: dict[str, PlotManager] = {}


def _get_plot_manager(world_id: str) -> PlotManager:
    """Get or create a PlotManager for a world."""
    if world_id not in _plot_managers:
        _plot_managers[world_id] = PlotManager()
    return _plot_managers[world_id]


# ── Endpoints ───────────────────────────────────────────────────


@router.get("", response_model=PlotStateResponse)
async def get_plot_state(
    world_id: uuid.UUID,
):
    """Get the current main plot status.

    Returns the active arc, all arcs, and pending/resolved foreshadowed clues.
    """
    pm = _get_plot_manager(str(world_id))
    state = pm.get_state()

    current_arc = state.get("current_arc")
    pending = state.get("pending_foreshadows", [])
    resolved = state.get("resolved_foreshadows", [])

    return PlotStateResponse(
        current_arc=PlotArcResponse(**current_arc) if current_arc else None,
        arcs=[PlotArcResponse(**a) for a in state.get("arcs", [])],
        pending_foreshadows=[ForeshadowResponse(**f) for f in pending],
        resolved_foreshadows=[ForeshadowResponse(**f) for f in resolved],
    )


@router.post("/advance", response_model=AdvancePlotResponse)
async def advance_plot(
    world_id: uuid.UUID,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """Advance the main plot arc to its next phase.

    Triggers analysis of current events before advancing.
    """
    pm = _get_plot_manager(str(world_id))
    arc = pm.get_current_arc()

    if not arc:
        # Create a default arc if none exists
        # Get world name for context
        from app.models.world import World
        world_result = await db.execute(select(World).where(World.id == world_id))
        world = world_result.scalar_one_or_none()
        world_name = world.name if world else "Unknown World"
        pm.start_arc(f"{world_name}的主线", f"世界「{world_name}」的叙事弧")
        arc = pm.get_current_arc()

    result = pm.advance_arc(arc.id)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])

    return AdvancePlotResponse(
        arc_id=result["arc_id"],
        name=result["name"],
        old_phase=result["old_phase"],
        new_phase=result["new_phase"],
        completed=result["completed"],
    )


@router.post("/foreshadow", response_model=ForeshadowResponse)
async def add_foreshadow(
    world_id: uuid.UUID,
    body: ForeshadowCreateRequest,
):
    """Mark a foreshadowed clue for later resolution.

    The system will track these and alert when they remain unresolved.
    """
    pm = _get_plot_manager(str(world_id))

    expected_range: tuple[int, int] | None = None
    if body.expected_min_tick is not None or body.expected_max_tick is not None:
        expected_range = (
            body.expected_min_tick or 0,
            body.expected_max_tick or 999_999,
        )

    clue_id = pm.add_foreshadow(
        description=body.description,
        clue_type=body.clue_type,
        expected_tick_range=expected_range,
        related_characters=body.related_characters,
    )

    # Retrieve the stored clue
    all_clues = pm._foreshadow.get_all() if hasattr(pm, "_foreshadow") else []
    clue = next((c for c in all_clues if c["id"] == clue_id), None)

    return ForeshadowResponse(
        id=clue_id,
        description=body.description,
        type=body.clue_type,
        expected_tick_range=list(expected_range) if expected_range else None,
        related_characters=body.related_characters or [],
        resolved=False,
        resolved_tick=None,
        resolution=None,
        created_at=clue["created_at"] if clue else 0.0,
    )


@router.post("/foreshadow/{clue_id}/resolve")
async def resolve_foreshadow(
    world_id: uuid.UUID,
    clue_id: str,
    request: Request,
):
    """Mark a foreshadowed clue as resolved.

    Optionally include a resolution description in the request body.
    """
    pm = _get_plot_manager(str(world_id))

    body = await request.json()
    resolution = body.get("resolution", "") if isinstance(body, dict) else ""

    success = pm.resolve_foreshadow(clue_id, tick=0, resolution=resolution)
    if not success:
        raise HTTPException(status_code=404, detail="Clue not found or already resolved.")

    return {"status": "resolved", "clue_id": clue_id, "resolution": resolution}


@router.get("/analyse", response_model=AnalyseResponse)
async def analyse_plot(
    world_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """Analyse current plot state based on recent events.

    Returns:
    - Current story phase and recommendations
    - Potential plot drift warnings
    - Whether push injection is needed
    """
    pm = _get_plot_manager(str(world_id))

    # Load recent events
    from app.models.event import Event
    from app.models.character import Character

    ev_result = await db.execute(
        select(Event)
        .where(Event.world_id == world_id)
        .order_by(Event.tick.desc())
        .limit(50)
    )
    events_raw = ev_result.scalars().all()

    # Count total events
    count_result = await db.execute(
        select(Event).where(Event.world_id == world_id)
    )
    total_events = len(count_result.scalars().all())

    # Load characters
    char_result = await db.execute(
        select(Character).where(Character.world_id == world_id)
    )
    chars_raw = char_result.scalars().all()

    # Convert to dicts
    events = []
    for ev in events_raw:
        events.append({
            "id": str(ev.id),
            "tick": ev.tick,
            "type": ev.event_type,
            "summary": ev.summary,
            "importance": ev.importance,
            "location": ev.location,
            "characters": ev.characters or [],
        })

    characters = []
    for c in chars_raw:
        characters.append({
            "id": str(c.id),
            "name": c.name,
            "status": c.status,
            "personality": {
                "openness": c.openness,
                "conscientiousness": c.conscientiousness,
                "extraversion": c.extraversion,
                "agreeableness": c.agreeableness,
                "neuroticism": c.neuroticism,
            },
        })

    # Count deaths
    deaths = sum(1 for c in characters if c.get("status") == "dead")

    # Run analysis
    current_tick = max((e.get("tick", 0) for e in events), default=0)
    analysis = await pm.analyse_and_push(
        world_id=str(world_id),
        events=events,
        total_events=total_events,
        characters=characters,
        current_tick=current_tick,
    )

    arc_data = analysis.get("arc")

    return AnalyseResponse(
        current_phase=analysis.get("current_phase", "setup"),
        total_events=analysis.get("total_events", 0),
        conflict_count=analysis.get("conflict_count", 0),
        critical_events=analysis.get("critical_events", 0),
        deaths=deaths,
        advancement_recommended=analysis.get("advancement_recommended", False),
        next_phase=analysis.get("next_phase"),
        reason=analysis.get("reason"),
        warnings=analysis.get("warnings", []),
        arc=PlotArcResponse(**arc_data) if arc_data else None,
        pending_foreshadows=analysis.get("pending_foreshadows", 0),
        push_injected=analysis.get("push_injected", False),
        push_event=analysis.get("push_event"),
    )


@router.get("/foreshadow", response_model=List[ForeshadowResponse])
async def list_foreshadows(
    world_id: uuid.UUID,
    resolved: bool | None = None,
):
    """List all foreshadowed clues, optionally filtered by resolution status.

    Args:
        resolved: If True, only resolved clues. If False, only pending. If None, all.
    """
    pm = _get_plot_manager(str(world_id))
    all_clues = pm.get_all_foreshadows()

    if resolved is True:
        clues = [c for c in all_clues if c["resolved"]]
    elif resolved is False:
        clues = [c for c in all_clues if not c["resolved"]]
    else:
        clues = all_clues

    return [ForeshadowResponse(**c) for c in clues]
