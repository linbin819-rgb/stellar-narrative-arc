"""Goals API endpoints — generate, query, and update character goals."""

from __future__ import annotations

import uuid
from typing import Any, List

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.engine.goals import GoalGenerator, GoalTree, GoalType
from app.models.character import Character


router = APIRouter(prefix="/worlds/{world_id}/characters/{char_id}/goals", tags=["goals"])


# ── Response models ──────────────────────────────────────────────


class GoalNodeResponse(BaseModel):
    """A single goal node in serialized form."""

    id: str
    title: str
    description: str
    type: str  # ultimate / mid / short
    progress: int
    secret: bool
    parent_id: str | None = None
    children: list[str]
    blocked: bool
    created_at: float

    model_config = {"from_attributes": True}


class GoalTreeResponse(BaseModel):
    """Full goal tree for a character."""

    character_id: str
    character_name: str
    goals: list[GoalNodeResponse]
    tree: list[dict[str, Any]]  # nested tree structure


class GenerateGoalResponse(BaseModel):
    """Response after goal generation."""

    character_id: str
    character_name: str
    goals_generated: int
    secret_goals: int
    tree: GoalTreeResponse


class ProgressUpdateRequest(BaseModel):
    """Request to update goal progress."""

    amount: int = Field(10, ge=1, le=100, description="Progress increment (1-100)")


class ProgressUpdateResponse(BaseModel):
    """Response after progress update."""

    goal_id: str
    title: str
    type: str
    old_progress: int
    new_progress: int
    completed: bool
    parent_completed: bool | None = None


# ── In-memory store (per world, per character) ──────────────────
# NOTE: Phase 3 will migrate this to DB.
# Structure: {(world_id, char_id): GoalTree}
_goal_trees: dict[tuple[str, str], GoalTree] = {}


def _get_goal_tree(world_id: str, char_id: str) -> GoalTree | None:
    """Get the goal tree for a character, if it exists."""
    return _goal_trees.get((world_id, char_id))


def _set_goal_tree(world_id: str, char_id: str, tree: GoalTree) -> None:
    """Store a goal tree for a character."""
    _goal_trees[(world_id, char_id)] = tree


# ── Endpoints ───────────────────────────────────────────────────


@router.post("", response_model=GenerateGoalResponse)
async def generate_goals(
    world_id: uuid.UUID,
    char_id: uuid.UUID,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """Generate a complete goal tree for a character.

    Goals are generated based on the character's archetype, personality,
    backstory, and world context.
    """
    # Load character
    result = await db.execute(
        select(Character).where(Character.id == char_id, Character.world_id == world_id)
    )
    char = result.scalar_one_or_none()
    if not char:
        raise HTTPException(status_code=404, detail="Character not found")

    # Load world for context
    from app.models.world import World
    world_result = await db.execute(select(World).where(World.id == world_id))
    world = world_result.scalar_one_or_none()
    world_context = world.description if world else ""

    # Build personality dict
    personality = {
        "openness": char.openness,
        "conscientiousness": char.conscientiousness,
        "extraversion": char.extraversion,
        "agreeableness": char.agreeableness,
        "neuroticism": char.neuroticism,
    }

    # Generate goals
    tree = await GoalGenerator.generate(
        character_name=char.name,
        archetype=char.role_archetype,
        backstory=char.backstory,
        personality=personality,
        world_context=world_context,
    )
    tree.character_id = str(char.id)

    # Store tree
    _set_goal_tree(str(world_id), str(char.id), tree)

    goals = tree.get_all()
    secret_count = sum(1 for g in goals if g.get("secret", False))

    return GenerateGoalResponse(
        character_id=str(char.id),
        character_name=char.name,
        goals_generated=len(goals),
        secret_goals=secret_count,
        tree=GoalTreeResponse(
            character_id=str(char.id),
            character_name=char.name,
            goals=[GoalNodeResponse(**g) for g in goals],
            tree=tree.get_tree(),
        ),
    )


@router.get("", response_model=GoalTreeResponse)
async def get_goals(
    world_id: uuid.UUID,
    char_id: uuid.UUID,
):
    """View the goal tree for a character."""
    tree = _get_goal_tree(str(world_id), str(char_id))
    if not tree:
        raise HTTPException(
            status_code=404,
            detail="No goals found for this character. Generate goals first with POST.",
        )

    goals = tree.get_all()
    return GoalTreeResponse(
        character_id=tree.character_id,
        character_name=tree.character_name,
        goals=[GoalNodeResponse(**g) for g in goals],
        tree=tree.get_tree(),
    )


@router.put("/{goal_id}/progress", response_model=ProgressUpdateResponse)
async def update_goal_progress(
    world_id: uuid.UUID,
    char_id: uuid.UUID,
    goal_id: str,
    body: ProgressUpdateRequest,
):
    """Update goal progress for a specific goal node."""
    tree = _get_goal_tree(str(world_id), str(char_id))
    if not tree:
        raise HTTPException(status_code=404, detail="No goals found for this character. Generate first.")

    goal = tree.get_goal(goal_id)
    if not goal:
        raise HTTPException(status_code=404, detail=f"Goal {goal_id} not found.")

    old_progress = goal.progress
    result = tree.advance_goal(goal_id, body.amount)

    if not result:
        raise HTTPException(status_code=400, detail="Failed to advance goal.")

    return ProgressUpdateResponse(
        goal_id=goal_id,
        title=result["title"],
        type=result["type"],
        old_progress=old_progress,
        new_progress=result["progress"],
        completed=result.get("completed", False),
        parent_completed=result.get("parent_completed"),
    )


@router.post("/{goal_id}/block")
async def block_goal(
    world_id: uuid.UUID,
    char_id: uuid.UUID,
    goal_id: str,
    request: Request,
):
    """Manually mark a goal as blocked (encountered an obstacle)."""
    tree = _get_goal_tree(str(world_id), str(char_id))
    if not tree:
        raise HTTPException(status_code=404, detail="No goals found.")

    goal = tree.get_goal(goal_id)
    if not goal:
        raise HTTPException(status_code=404, detail=f"Goal {goal_id} not found.")

    from app.engine.goals import GoalGenerator
    adjustment = GoalGenerator.adjust_goal_on_obstacle(goal, "管理员手动设置的障碍")

    return adjustment


@router.get("/active", response_model=GoalNodeResponse | None)
async def get_active_goal(
    world_id: uuid.UUID,
    char_id: uuid.UUID,
):
    """Get the current active (in-progress, non-blocked) goal for a character."""
    tree = _get_goal_tree(str(world_id), str(char_id))
    if not tree:
        raise HTTPException(status_code=404, detail="No goals found.")

    active = tree.get_active_goal()
    if not active:
        raise HTTPException(status_code=404, detail="No active goal found. All goals may be completed or blocked.")

    return GoalNodeResponse(**active.to_dict())
