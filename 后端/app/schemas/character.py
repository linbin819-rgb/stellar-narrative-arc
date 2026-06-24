"""Character request/response schemas."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class CharacterBase(BaseModel):
    """Shared character fields."""

    name: str = Field(..., min_length=1, max_length=255)
    age: int = 0
    gender: str = ""
    title: str = ""
    openness: float = Field(0.5, ge=0.0, le=1.0)
    conscientiousness: float = Field(0.5, ge=0.0, le=1.0)
    extraversion: float = Field(0.5, ge=0.0, le=1.0)
    agreeableness: float = Field(0.5, ge=0.0, le=1.0)
    neuroticism: float = Field(0.5, ge=0.0, le=1.0)
    role_archetype: str = ""
    core_values: list = []
    core_fears: list = []
    core_desires: list = []
    speech_style: str = ""
    backstory: str = ""
    goals: list = []
    secrets: list = []
    abilities: list = []
    status: str = "alive"
    entry_tick: int = 0
    location: str = ""
    faction_id: str = ""
    model_provider: str = "deepseek"
    avatar_url: str = ""


class CreateCharacter(CharacterBase):
    """Request body for POST /worlds/{world_id}/characters."""

    pass


class UpdateCharacter(BaseModel):
    """Request body for PATCH /characters/{id}. All fields optional."""

    name: str | None = None
    age: int | None = None
    gender: str | None = None
    title: str | None = None
    openness: float | None = Field(None, ge=0.0, le=1.0)
    conscientiousness: float | None = Field(None, ge=0.0, le=1.0)
    extraversion: float | None = Field(None, ge=0.0, le=1.0)
    agreeableness: float | None = Field(None, ge=0.0, le=1.0)
    neuroticism: float | None = Field(None, ge=0.0, le=1.0)
    role_archetype: str | None = None
    core_values: list | None = None
    core_fears: list | None = None
    core_desires: list | None = None
    speech_style: str | None = None
    backstory: str | None = None
    goals: list | None = None
    secrets: list | None = None
    abilities: list | None = None
    status: str | None = None
    entry_tick: int | None = None
    location: str | None = None
    faction_id: str | None = None
    model_provider: str | None = None
    avatar_url: str | None = None


class CharacterResponse(CharacterBase):
    """Full character representation returned by the API."""

    id: UUID
    world_id: UUID
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
