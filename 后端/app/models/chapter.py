"""Chapter model – a summarised narrative arc spanning a range of ticks."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database import Base


class Chapter(Base):
    """A high-level narrative chapter composed from many ticks."""

    __tablename__ = "chapters"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    world_id = Column(UUID(as_uuid=True), ForeignKey("worlds.id", ondelete="CASCADE"), nullable=False, index=True)
    index = Column(Integer, nullable=False)  # chapter number
    title = Column(String(255), default="")
    content = Column(Text, default="")
    start_tick = Column(Integer, nullable=False, default=0)
    end_tick = Column(Integer, nullable=False, default=0)
    summary = Column(Text, default="")
    word_count = Column(Integer, default=0)

    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    world = relationship("World", backref="chapters")

    def __repr__(self) -> str:
        return f"<Chapter id={self.id!r} world={self.world_id!r} index={self.index}>"
