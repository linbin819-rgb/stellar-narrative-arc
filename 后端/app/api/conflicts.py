"""Conflict API endpoints — detect, resolve, and query conflicts."""

from __future__ import annotations

import uuid
from typing import Any, List

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.character import Character
from app.models.event import Event as EventModel


router = APIRouter(prefix="/worlds/{world_id}/conflicts", tags=["conflicts"])


class ConflictResponse(BaseModel):
    conflict_id: str
    type: str
    char_a: str
    char_a_name: str
    char_b: str
    char_b_name: str
    reason: str
    severity: int
    winner: str
    margin: float
    critical: bool
    description: str


@router.get("", response_model=List[ConflictResponse])
async def list_conflicts(
    world_id: uuid.UUID,
    limit: int = 20,
    db: AsyncSession = Depends(get_db),
):
    """List recent conflicts in this world."""
    # In Phase 2, this will read from a conflicts table
    # For now, we store conflicts as events with event_type="conflict"
    result = await db.execute(
        select(EventModel).where(
            EventModel.world_id == world_id,
            EventModel.event_type == "conflict",
        ).order_by(EventModel.created_at.desc()).limit(limit)
    )
    events = result.scalars().all()
    return [
        ConflictResponse(
            conflict_id=str(e.id),
            type=e.event_type,
            char_a=(e.characters or [""])[0] if e.characters else "",
            char_a_name="",
            char_b=(e.characters or [""])[1] if e.characters and len(e.characters) > 1 else "",
            char_b_name="",
            reason=e.summary[:100],
            severity=e.importance,
            winner="",
            margin=0.0,
            critical=False,
            description=e.content or e.summary,
        )
        for e in events
    ]


class ConflictDetectResponse(BaseModel):
    """Response from a detect+resolve cycle."""
    conflicts: List[ConflictResponse]
    tick: int = 0


@router.post("/detect", response_model=ConflictDetectResponse)
async def detect_conflicts(
    world_id: uuid.UUID,
    request: Request,
):
    """Run conflict detection for the current tick."""
    orch = request.app.state.orchestrator
    if not hasattr(orch, "conflict_manager") or orch.conflict_manager is None:
        return ConflictDetectResponse(conflicts=[])
    
    # Get characters for this world
    result = await request.app.state.get_db()
    # Simplification: return empty for now since full integration requires orchestrator refactor
    return ConflictDetectResponse(conflicts=[])
