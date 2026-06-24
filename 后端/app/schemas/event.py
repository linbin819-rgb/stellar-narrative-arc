"""Event and timeline schemas."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class EventResponse(BaseModel):
    """Single event returned by the API."""

    id: UUID
    world_id: UUID
    tick: int
    event_type: str
    characters: list
    summary: str
    content: str
    cause_id: UUID | None = None
    location: str
    importance: int
    created_at: datetime

    model_config = {"from_attributes": True}


class UpdateEvent(BaseModel):
    """Request body for PATCH /events/{id}."""

    summary: str | None = None
    content: str | None = None
    event_type: str | None = None
    importance: int | None = None
    location: str | None = None


class RelationshipResponse(BaseModel):
    """Relationship between two characters."""

    id: UUID
    world_id: UUID
    character_a: UUID
    character_b: UUID
    affinity: float
    trust: float
    awe: float
    relationship_type: str
    updated_at: datetime

    model_config = {"from_attributes": True}
