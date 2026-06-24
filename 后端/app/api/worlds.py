"""CRUD API endpoints for World management."""

from __future__ import annotations

import uuid
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from fastapi import Request

from app.database import get_db
from app.i18n import get_translator
from app.models.chapter import Chapter
from app.models.character import Character
from app.models.event import Event
from app.models.relationship import Relationship
from app.models.world import World
from app.schemas.world import CreateWorld, UpdateWorld, WorldResponse

router = APIRouter(prefix="/worlds", tags=["worlds"])


@router.get("/", response_model=List[WorldResponse])
async def list_worlds(db: AsyncSession = Depends(get_db)):
    """Return all worlds."""
    result = await db.execute(select(World).order_by(World.created_at.desc()))
    return result.scalars().all()


@router.post("/", response_model=WorldResponse, status_code=status.HTTP_201_CREATED)
async def create_world(payload: CreateWorld, db: AsyncSession = Depends(get_db)):
    """Create a new narrative world."""
    world = World(
        id=uuid.uuid4(),
        name=payload.name,
        description=payload.description,
        genre=payload.genre,
        central_conflict=payload.central_conflict,
        initial_scene=payload.initial_scene,
        rules=payload.rules,
        factions=payload.factions,
        settings=payload.settings,
    )
    db.add(world)
    await db.flush()
    return world


@router.get("/{world_id}", response_model=WorldResponse)
async def get_world(world_id: uuid.UUID, request: Request, db: AsyncSession = Depends(get_db)):
    """Get a world by ID."""
    result = await db.execute(select(World).where(World.id == world_id))
    world = result.scalar_one_or_none()
    if not world:
        t = get_translator()
        raise HTTPException(status_code=404, detail=t.t("world.not_found", getattr(request.state, "lang", "zh-CN")))
    return world


@router.patch("/{world_id}", response_model=WorldResponse)
async def update_world(world_id: uuid.UUID, payload: UpdateWorld, request: Request, db: AsyncSession = Depends(get_db)):
    """Update an existing world."""
    result = await db.execute(select(World).where(World.id == world_id))
    world = result.scalar_one_or_none()
    if not world:
        t = get_translator()
        raise HTTPException(status_code=404, detail=t.t("world.not_found", getattr(request.state, "lang", "zh-CN")))
    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(world, field, value)
    await db.flush()
    return world


@router.delete("/{world_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_world(world_id: uuid.UUID, request: Request, db: AsyncSession = Depends(get_db)):
    """Delete a world and all its related data."""
    result = await db.execute(select(World).where(World.id == world_id))
    world = result.scalar_one_or_none()
    if not world:
        t = get_translator()
        raise HTTPException(status_code=404, detail=t.t("world.not_found", getattr(request.state, "lang", "zh-CN")))
    
    # Cascade-delete all related records manually
    for model in [Event, Relationship, Chapter, Character]:
        result = await db.execute(select(model).where(model.world_id == world_id))
        for row in result.scalars().all():
            await db.delete(row)
    
    await db.delete(world)
    await db.flush()
