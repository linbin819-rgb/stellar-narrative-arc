"""CharacterAgent – LLM-backed decision-making for a single character."""

from __future__ import annotations

from typing import Any


class CharacterAgent:
    """An LLM-powered agent that perceives, decides, and acts in a narrative world."""

    def __init__(self, character_id: str, name: str, model_provider: str = "deepseek") -> None:
        self.character_id = character_id
        self.name = name
        self.model_provider = model_provider

    async def perceive(self, context: dict) -> dict:
        """Ingest world/event context and return a perception summary.

        Args:
            context: Dict with tick, active_characters, locations, recent_events, etc.

        Returns:
            Perception dict summarising what this character notices.
        """
        # Stub: returns a no-op perception
        return {
            "character_id": self.character_id,
            "character_name": self.name,
            "notices": [],
            "emotional_drift": 0.0,
        }

    async def decide(self, perception: dict, personality_traits: dict | None = None) -> dict:
        """Choose the next action based on current perception.

        Args:
            perception: Output of perceive().
            personality_traits: OCEAN trait dict to bias decision-making.

        Returns:
            Decision dict with keys: action_type, target, summary, reasoning.
        """
        # Stub: returns a default idle decision
        return {
            "character_id": self.character_id,
            "action_type": "idle",
            "target": None,
            "summary": f"{self.name} waits and observes.",
            "reasoning": "No stimuli detected.",
        }

    async def reflect(self, outcome: dict) -> None:
        """Post-action reflection – update internal state, memory, etc."""
        pass
