"""WorldStateManager – reads/writes world-level state from the database."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import async_session_factory
from app.models.event import Event
from app.models.world import World


class WorldStateManager:
    """Handles persistence and retrieval of world-level state."""

    async def get_world(self, world_id: uuid.UUID) -> World | None:
        """Load a World model by ID."""
        async with async_session_factory() as db:
            result = await db.execute(select(World).where(World.id == world_id))
            return result.scalar_one_or_none()

    async def update_world(self, world_id: uuid.UUID, **fields: Any) -> World | None:
        """Update world fields and return the updated model."""
        async with async_session_factory() as db:
            result = await db.execute(select(World).where(World.id == world_id))
            world = result.scalar_one_or_none()
            if world:
                for k, v in fields.items():
                    setattr(world, k, v)
                await db.flush()
                await db.commit()
            return world

    async def get_global_tick(self, world_id: uuid.UUID) -> int:
        """Return the highest tick number from the events table."""
        async with async_session_factory() as db:
            result = await db.execute(
                select(func.max(Event.tick)).where(Event.world_id == world_id)
            )
            return result.scalar() or 0
