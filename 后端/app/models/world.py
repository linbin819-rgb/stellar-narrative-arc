"""World model – top-level container for a narrative universe."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, Enum, JSON, String, Text
from sqlalchemy.dialects.postgresql import UUID

from app.database import Base


class World(Base):
    """A narrative world holding characters, events, and story state."""

    __tablename__ = "worlds"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False, index=True)
    description = Column(Text, default="")
    genre = Column(String(64), default="")  # fantasy/sci_fi/xianxia/etc.
    central_conflict = Column(Text, default="")  # core conflict of this world
    initial_scene = Column(Text, default="")  # opening scene description
    rules = Column(JSON, default=dict)  # world rules / physics
    factions = Column(JSON, default=list)  # faction definitions
    settings = Column(JSON, default=dict)  # genre, tone, era, etc.
    status = Column(Enum("active", "paused", "archived", name="world_status"), default="active", nullable=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    def __repr__(self) -> str:
        return f"<World id={self.id!r} name={self.name!r} status={self.status!r}>"
