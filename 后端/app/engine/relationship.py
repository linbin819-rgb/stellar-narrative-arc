"""RelationshipEngine – manages dyadic social dynamics between characters."""

from __future__ import annotations

from typing import Any


class RelationshipEngine:
    """Calculates relationship updates based on narrative events.

    Each relationship is stored as a tuple of (affinity, trust, awe) per
    directed character pair.
    """

    def __init__(self) -> None:
        # Internal cache: { (char_a, char_b): {"affinity": ..., "trust": ..., "awe": ...} }
        self._rels: dict[tuple[str, str], dict[str, float]] = {}

    def get(self, char_a: str, char_b: str) -> dict[str, float]:
        """Return the relationship state from char_a -> char_b."""
        key = self._key(char_a, char_b)
        return self._rels.get(key, {"affinity": 0.0, "trust": 0.0, "awe": 0.0})

    def apply_event(
        self,
        char_a: str,
        char_b: str,
        event_type: str,
        event_importance: int = 1,
    ) -> dict[str, float]:
        """Update relationship based on an event involving both characters.

        Returns the delta applied.
        """
        delta: dict[str, float] = {"affinity": 0.0, "trust": 0.0, "awe": 0.0}
        i = float(event_importance)

        if event_type == "help":
            delta = {"affinity": 0.05 * i, "trust": 0.08 * i, "awe": 0.02 * i}
        elif event_type == "conflict":
            delta = {"affinity": -0.08 * i, "trust": -0.05 * i, "awe": 0.03 * i}
        elif event_type == "cooperate":
            delta = {"affinity": 0.06 * i, "trust": 0.06 * i, "awe": 0.01 * i}
        elif event_type == "betray":
            delta = {"affinity": -0.15 * i, "trust": -0.12 * i, "awe": -0.05 * i}

        key = self._key(char_a, char_b)
        current = self._rels.get(key, {"affinity": 0.0, "trust": 0.0, "awe": 0.0})
        updated = {
            "affinity": max(-1.0, min(1.0, current["affinity"] + delta["affinity"])),
            "trust": max(-1.0, min(1.0, current["trust"] + delta["trust"])),
            "awe": max(0.0, min(1.0, current["awe"] + delta["awe"])),
        }
        self._rels[key] = updated
        return updated

    def bulk_update_from_events(self, events: list[dict]) -> None:
        """Process multiple events and update all relationships."""
        for ev in events:
            chars = ev.get("characters", [])
            if len(chars) >= 2:
                for i in range(len(chars)):
                    for j in range(i + 1, len(chars)):
                        self.apply_event(chars[i], chars[j], ev.get("event_type", ""))

    @staticmethod
    def _key(a: str, b: str) -> tuple[str, str]:
        return (a, b) if a <= b else (b, a)
