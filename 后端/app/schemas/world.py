"""World request/response schemas."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class WorldBase(BaseModel):
    """Shared world fields."""

    name: str = Field(..., min_length=1, max_length=255)
    description: str = ""
    genre: str = ""
    central_conflict: str = ""
    initial_scene: str = ""
    rules: dict = {}
    factions: list = []
    settings: dict = {}


class CreateWorld(WorldBase):
    """Request body for POST /worlds."""

    pass


class UpdateWorld(BaseModel):
    """Request body for PATCH /worlds/{id}. All fields optional."""

    name: str | None = None
    description: str | None = None
    genre: str | None = None
    central_conflict: str | None = None
    initial_scene: str | None = None
    rules: dict | None = None
    factions: list | None = None
    settings: dict | None = None
    status: str | None = None


class WorldResponse(WorldBase):
    """Full world representation returned by the API."""

    id: UUID
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}
