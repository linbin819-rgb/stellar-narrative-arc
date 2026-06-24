"""Relationship model – dyadic affinity / trust / awe between characters."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, Float, ForeignKey, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database import Base


class Relationship(Base):
    """Quantified relationship between two characters in a world."""

    __tablename__ = "relationships"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    world_id = Column(UUID(as_uuid=True), ForeignKey("worlds.id", ondelete="CASCADE"), nullable=False)
    character_a = Column(UUID(as_uuid=True), ForeignKey("characters.id", ondelete="CASCADE"), nullable=False)
    character_b = Column(UUID(as_uuid=True), ForeignKey("characters.id", ondelete="CASCADE"), nullable=False)

    affinity = Column(Float, default=0.0)  # -1.0 … +1.0
    trust = Column(Float, default=0.0)  # -1.0 … +1.0
    awe = Column(Float, default=0.0)  # 0.0 … +1.0 (respect / fear)

    relationship_type = Column(String(64), default="neutral")  # ally, rival, etc.
    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    world = relationship("World", backref="relationships")

    def __repr__(self) -> str:
        return f"<Relationship {self.character_a} <-> {self.character_b} affinity={self.affinity:.2f}>"
