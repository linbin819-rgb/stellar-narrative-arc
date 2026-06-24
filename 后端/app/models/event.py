"""Event model – one discrete tick's worth of narrative action."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database import Base


class Event(Base):
    """A single narrative event produced during a world tick."""

    __tablename__ = "events"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    world_id = Column(UUID(as_uuid=True), ForeignKey("worlds.id", ondelete="CASCADE"), nullable=False, index=True)
    tick = Column(Integer, nullable=False, index=True)
    event_type = Column(String(64), nullable=False)  # e.g. dialogue, conflict, discovery
    characters = Column(JSON, default=list)  # list of character ids involved
    summary = Column(Text, default="")
    content = Column(Text, default="")
    cause_id = Column(UUID(as_uuid=True), ForeignKey("events.id"), nullable=True)  # parent event
    location = Column(String(255), default="")
    importance = Column(Integer, default=1)  # 1=minor … 5=crisis

    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    world = relationship("World", backref="events")

    def __repr__(self) -> str:
        return f"<Event id={self.id!r} world={self.world_id!r} tick={self.tick}>"
