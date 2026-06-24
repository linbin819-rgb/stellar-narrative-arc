"""Character model – OCEAN personality, backstory, and state."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, Enum, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database import Base


class Character(Base):
    """A character agent in a narrative world."""

    __tablename__ = "characters"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    world_id = Column(UUID(as_uuid=True), ForeignKey("worlds.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    age = Column(Integer, default=0)
    gender = Column(String(32), default="")
    title = Column(String(255), default="")
    entry_tick = Column(Integer, default=0, nullable=False)  # the tick when character enters the story

    # OCEAN personality traits (0.0 – 1.0)
    openness = Column(Float, default=0.5, nullable=False)
    conscientiousness = Column(Float, default=0.5, nullable=False)
    extraversion = Column(Float, default=0.5, nullable=False)
    agreeableness = Column(Float, default=0.5, nullable=False)
    neuroticism = Column(Float, default=0.5, nullable=False)

    # Personality extras
    role_archetype = Column(String(32), default="")  # hero/villain/sage/jester/commoner
    core_values = Column(JSON, default=list)    # e.g. ["正义", "保护弱者"]
    core_fears = Column(JSON, default=list)     # e.g. ["失去控制"]
    core_desires = Column(JSON, default=list)   # e.g. ["被认可"]
    speech_style = Column(Text, default="")      # e.g. "果断坚定，偶尔激昂"

    # Narrative state
    backstory = Column(Text, default="")
    goals = Column(JSON, default=list)
    secrets = Column(JSON, default=list)
    abilities = Column(JSON, default=list)
    status = Column(Enum("alive", "dead", "missing", "unknown", name="char_status"), default="alive", nullable=False)
    location = Column(String(255), default="")
    faction_id = Column(String(64), default="")
    model_provider = Column(String(32), default="deepseek", nullable=False)
    avatar_url = Column(String(512), default="")

    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    world = relationship("World", backref="characters")

    def __repr__(self) -> str:
        return f"<Character id={self.id!r} name={self.name!r} status={self.status!r}>"
