"""Narrative / tick / chapter request/response schemas."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class TickRequest(BaseModel):
    """Request body for batch tick or chapter generation."""

    batch_size: int = Field(10, ge=0, le=100)


class GenerateChapterRequest(BaseModel):
    """Request body for chapter generation."""

    world_id: UUID | None = None
    batch_size: int = Field(10, ge=0, le=100)


class TickResponse(BaseModel):
    """Result of one (or more) ticks."""

    world_id: UUID
    ticks_executed: int
    current_tick: int
    events: list[dict]
    chapter_id: UUID | None = None


class ChapterResponse(BaseModel):
    """A narrative chapter."""

    id: UUID
    world_id: UUID
    index: int
    title: str
    content: str
    start_tick: int
    end_tick: int
    summary: str
    word_count: int
    created_at: datetime

    model_config = {"from_attributes": True}
