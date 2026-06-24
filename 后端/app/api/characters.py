"""CRUD API endpoints for Character management + relationships."""

from __future__ import annotations

import uuid
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.i18n import get_translator
from app.models.character import Character
from app.models.relationship import Relationship
from app.schemas.character import CharacterResponse, CreateCharacter, UpdateCharacter
from app.schemas.event import RelationshipResponse

router = APIRouter(prefix="/worlds/{world_id}/characters", tags=["characters"])


@router.get("/", response_model=List[CharacterResponse])
async def list_characters(world_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    """List all characters in a world."""
    result = await db.execute(
        select(Character).where(Character.world_id == world_id).order_by(Character.name)
    )
    return result.scalars().all()


@router.post("/", response_model=CharacterResponse, status_code=status.HTTP_201_CREATED)
async def create_character(world_id: uuid.UUID, payload: CreateCharacter, db: AsyncSession = Depends(get_db)):
    """Create a new character in a world."""
    char = Character(world_id=world_id, **payload.model_dump())
    db.add(char)
    await db.flush()
    return char


@router.get("/{char_id}", response_model=CharacterResponse)
async def get_character(world_id: uuid.UUID, char_id: uuid.UUID, request: Request, db: AsyncSession = Depends(get_db)):
    """Get a single character."""
    result = await db.execute(
        select(Character).where(Character.id == char_id, Character.world_id == world_id)
    )
    char = result.scalar_one_or_none()
    if not char:
        t = get_translator()
        raise HTTPException(status_code=404, detail=t.t("character.not_found", getattr(request.state, "lang", "zh-CN")))
    return char


@router.patch("/{char_id}", response_model=CharacterResponse)
async def update_character(
    world_id: uuid.UUID, char_id: uuid.UUID, payload: UpdateCharacter, request: Request, db: AsyncSession = Depends(get_db)
):
    """Update a character."""
    result = await db.execute(
        select(Character).where(Character.id == char_id, Character.world_id == world_id)
    )
    char = result.scalar_one_or_none()
    if not char:
        t = get_translator()
        raise HTTPException(status_code=404, detail=t.t("character.not_found", getattr(request.state, "lang", "zh-CN")))
    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(char, field, value)
    await db.flush()
    return char


@router.delete("/{char_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_character(world_id: uuid.UUID, char_id: uuid.UUID, request: Request, db: AsyncSession = Depends(get_db)):
    """Delete a character."""
    result = await db.execute(
        select(Character).where(Character.id == char_id, Character.world_id == world_id)
    )
    char = result.scalar_one_or_none()
    if not char:
        t = get_translator()
        raise HTTPException(status_code=404, detail=t.t("character.not_found", getattr(request.state, "lang", "zh-CN")))
    await db.delete(char)
    await db.flush()


# ── Emotion sub-endpoints ────────────────────────────────────────────


class EmotionResponse(BaseModel):
    valence: float
    arousal: float
    dominance: float
    label: str
    intensity: float
    recent_history: list = []


@router.get("/{char_id}/emotion", response_model=EmotionResponse)
async def get_emotion(
    world_id: uuid.UUID, char_id: uuid.UUID, request: Request
):
    """Get current emotional state for a character."""
    emotion = request.app.state.orchestrator._get_emotion(str(char_id))
    return emotion.as_full_dict()


class EmotionTriggerRequest(BaseModel):
    event_type: str
    importance: int = 1
    trigger: str = ""
    target: str = ""


@router.post("/{char_id}/emotion/trigger")
async def trigger_emotion(
    world_id: uuid.UUID, char_id: uuid.UUID, body: EmotionTriggerRequest, request: Request
):
    """Manually trigger an emotional event for a character (author intervention)."""
    emotion = request.app.state.orchestrator._get_emotion(str(char_id))
    delta = emotion.apply_event(
        event_type=body.event_type,
        importance=body.importance,
        trigger=body.trigger,
        target_character=body.target,
    )
    return {"delta": delta, "current": emotion.as_full_dict()}


# ── Relationship sub-endpoints ───────────────────────────────────────


@router.get("/{char_id}/relationships", response_model=List[RelationshipResponse])
async def list_relationships(
    world_id: uuid.UUID, char_id: uuid.UUID, db: AsyncSession = Depends(get_db)
):
    """List all relationships involving a character."""
    result = await db.execute(
        select(Relationship).where(
            Relationship.world_id == world_id,
            (Relationship.character_a == char_id) | (Relationship.character_b == char_id),
        )
    )
    return result.scalars().all()
