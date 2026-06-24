"""EmotionSystem — PAD-based emotion model with personality influence.

Architecture (Phase 2):
- PAD (Pleasure-Arousal-Dominance) continuous space
- Named emotion mapping: 6 basic + 4 social emotions
- Personality modulation: neuroticism ↔ emotional intensity
- Time decay with personality-influenced rate
- Emotion history for narrative consistency
"""

from __future__ import annotations

import math
import time
from typing import Any

from app.engine.personality import PersonalityModel


# ── Named emotion definitions (in PAD space) ─────────────────────────
# Source: Russell's circumplex model adapted for PAD
EMOTIONS: dict[str, dict[str, float]] = {
    # Basic emotions
    "joy":        {"valence": 0.8, "arousal": 0.4, "dominance": 0.3},
    "sadness":    {"valence": -0.7, "arousal": -0.3, "dominance": -0.4},
    "anger":      {"valence": -0.6, "arousal": 0.7, "dominance": 0.5},
    "fear":       {"valence": -0.5, "arousal": 0.6, "dominance": -0.6},
    "surprise":   {"valence": 0.2, "arousal": 0.8, "dominance": -0.1},
    "disgust":    {"valence": -0.5, "arousal": 0.2, "dominance": 0.1},
    # Social emotions
    "love":       {"valence": 0.9, "arousal": 0.5, "dominance": 0.1},
    "jealousy":   {"valence": -0.4, "arousal": 0.6, "dominance": -0.2},
    "gratitude":  {"valence": 0.7, "arousal": 0.1, "dominance": -0.1},
    "contempt":   {"valence": -0.3, "arousal": 0.1, "dominance": 0.7},
}

# Event type → emotion deltas (importance-scaled)
EVENT_DELTAS: dict[str, dict[str, float]] = {
    "conflict":     {"valence": -0.10, "arousal": 0.15, "dominance": -0.05},
    "battle":       {"valence": -0.15, "arousal": 0.20, "dominance": 0.00},
    "victory":      {"valence": 0.20, "arousal": 0.10, "dominance": 0.15},
    "loss":         {"valence": -0.25, "arousal": 0.05, "dominance": -0.20},
    "betrayal":     {"valence": -0.35, "arousal": 0.25, "dominance": -0.15},
    "discovery":    {"valence": 0.15, "arousal": 0.10, "dominance": 0.05},
    "revelation":   {"valence": 0.20, "arousal": 0.30, "dominance": 0.00},
    "socialise":    {"valence": 0.10, "arousal": 0.05, "dominance": 0.00},
    "insult":       {"valence": -0.20, "arousal": 0.15, "dominance": -0.10},
    "praise":       {"valence": 0.20, "arousal": 0.05, "dominance": 0.10},
    "death":        {"valence": -0.40, "arousal": 0.30, "dominance": -0.30},
    "idle":         {"valence": -0.02, "arousal": -0.02, "dominance": 0.00},
}


class EmotionState:
    """PAD-based emotional state with personality modulation.

    Maintains pleasure-arousal-dominance vector and provides
    event-driven updates, decay, and named emotion mapping.
    """

    NEUTRAL_VALENCE = 0.0
    NEUTRAL_AROUSAL = 0.0
    NEUTRAL_DOMINANCE = 0.0
    DECAY_RATE_BASE = 0.03

    def __init__(
        self,
        personality: PersonalityModel | None = None,
        valence: float = NEUTRAL_VALENCE,
        arousal: float = NEUTRAL_AROUSAL,
        dominance: float = NEUTRAL_DOMINANCE,
    ) -> None:
        self._personality = personality
        self.valence = max(-1.0, min(1.0, valence))
        self.arousal = max(-1.0, min(1.0, arousal))
        self.dominance = max(-1.0, min(1.0, dominance))
        # Emotion history for narrative context
        self._history: list[dict] = []  # {timestamp, emotion_name, intensity, trigger}
        self._max_history = 50

    # ── Queries ────────────────────────────────────────────────────

    def as_dict(self) -> dict[str, float]:
        return {
            "valence": round(self.valence, 3),
            "arousal": round(self.arousal, 3),
            "dominance": round(self.dominance, 3),
        }

    def as_full_dict(self) -> dict[str, Any]:
        """Full state including label, intensity, and recent history."""
        label, intensity = self.dominant_emotion()
        return {
            **self.as_dict(),
            "label": label,
            "intensity": round(intensity, 3),
            "recent_history": self._history[-5:] if self._history else [],
        }

    def dominant_emotion(self) -> tuple[str, float]:
        """Return (emotion_name, intensity) of the closest named emotion."""
        best_name = "neutral"
        best_sim = -1.0
        for name, target in EMOTIONS.items():
            sim = self._cosine_similarity(target)
            if sim > best_sim:
                best_sim = sim
                best_name = name
        return best_name, best_sim

    def _cosine_similarity(self, target: dict[str, float]) -> float:
        """Cosine similarity between current PAD and target PAD."""
        dot = (self.valence * target["valence"]
               + self.arousal * target["arousal"]
               + self.dominance * target["dominance"])
        n1 = math.sqrt(self.valence**2 + self.arousal**2 + self.dominance**2)
        n2 = math.sqrt(target["valence"]**2 + target["arousal"]**2 + target["dominance"]**2)
        if n1 * n2 == 0:
            return 0.0
        return dot / (n1 * n2)

    # ── Event-driven updates ───────────────────────────────────────

    def apply_event(
        self,
        event_type: str,
        importance: int = 1,
        trigger: str = "",
        target_character: str = "",
    ) -> dict[str, float]:
        """Update emotion in response to a narrative event.

        Args:
            event_type: Type key (conflict, victory, betrayal, etc.)
            importance: How impactful the event is (1-10)
            trigger: Optional description of what triggered it
            target_character: If the event involves another character

        Returns:
            dict of actual deltas applied (valence/arousal/dominance)
        """
        delta = EVENT_DELTAS.get(event_type, {"valence": 0.0, "arousal": 0.0, "dominance": 0.0})

        # Personality modulation
        intensity_mult = self._personality_intensity_mult() if self._personality else 1.0

        scaled = {
            k: v * importance * intensity_mult for k, v in delta.items()
        }

        self.valence = max(-1.0, min(1.0, self.valence + scaled["valence"]))
        self.arousal = max(-1.0, min(1.0, self.arousal + scaled["arousal"]))
        self.dominance = max(-1.0, min(1.0, self.dominance + scaled["dominance"]))

        # Record in history
        label, intensity = self.dominant_emotion()
        self._history.append({
            "timestamp": time.time(),
            "event_type": event_type,
            "importance": importance,
            "emotion": label,
            "intensity": round(intensity, 3),
            "trigger": trigger[:100] if trigger else "",
            "target": target_character,
        })
        if len(self._history) > self._max_history:
            self._history.pop(0)

        return scaled

    def _personality_intensity_mult(self) -> float:
        """Personality modulates emotional intensity.

        - High neuroticism → stronger reactions (1.0-1.5x)
        - High extraversion → positive events hit harder
        - High agreeableness → social events hit harder
        """
        if not self._personality:
            return 1.0
        base = 1.0
        # Neuroticism: 0-1 range → multiplier 0.7-1.5
        neuro = getattr(self._personality, "neuroticism", 0.5)
        base += (neuro - 0.5) * 0.8
        return max(0.7, min(1.5, base))

    def apply_social_event(
        self,
        event_type: str,
        importance: int,
        target_character: str,
        affinity: float,
    ) -> dict[str, float]:
        """Apply emotion influenced by relationship affinity with target.

        - High affinity + negative event → stronger negative (betrayal hurts more)
        - Low affinity + positive event → weaker positive
        """
        base_delta = self.apply_event(event_type, importance, target_character=target_character)
        if affinity > 0.5 and event_type in ("conflict", "betrayal", "insult"):
            # Friends' betrayals hurt more
            multiplier = 1.0 + affinity * 0.5
            base_delta = {k: v * multiplier for k, v in base_delta.items()}
        elif affinity < -0.3 and event_type in ("victory", "praise"):
            # Enemies' victories matter less
            base_delta = {k: v * 0.5 for k, v in base_delta.items()}
        return base_delta

    # ── Decay ──────────────────────────────────────────────────────

    def decay(self, rate: float | None = None) -> None:
        """Gradually move toward neutral.

        Decay rate is influenced by personality:
        - High extraversion: emotions fade faster (bounce back quicker)
        - High neuroticism: emotions linger longer
        """
        if rate is None:
            rate = self.DECAY_RATE_BASE
            if self._personality:
                extra = getattr(self._personality, "extraversion", 0.5)
                neuro = getattr(self._personality, "neuroticism", 0.5)
                # Extraversion: faster decay (0.8x-1.2x)
                rate *= 0.8 + extra * 0.4
                # Neuroticism: slower decay (1.2x-0.8x)
                rate /= 0.8 + neuro * 0.4

        self.valence += (self.NEUTRAL_VALENCE - self.valence) * rate
        self.arousal += (self.NEUTRAL_AROUSAL - self.arousal) * rate
        self.dominance += (self.NEUTRAL_DOMINANCE - self.dominance) * rate

        # Snap to zero if very close (avoid floating point drift)
        for attr in ("valence", "arousal", "dominance"):
            if abs(getattr(self, attr)) < 0.001:
                setattr(self, attr, 0.0)

    # ── Mood label (for narrative description) ─────────────────────

    def label(self) -> str:
        """Return a human-readable mood label."""
        if self.valence > 0.3 and self.arousal > 0.3 and self.dominance > 0.3:
            return "激昂"
        if self.valence > 0.3 and self.arousal > 0.3:
            return "兴奋"
        if self.valence > 0.3 and self.dominance > 0.3:
            return "得意"
        if self.valence > 0.3:
            return "愉快"
        if self.valence < -0.3 and self.arousal > 0.3 and self.dominance > 0.3:
            return "愤怒"
        if self.valence < -0.3 and self.arousal > 0.3:
            return "焦虑"
        if self.valence < -0.3 and self.arousal < -0.3:
            return "悲伤"
        if self.valence < -0.3:
            return "低落"
        if self.arousal < -0.3 and self.dominance < -0.3:
            return "疲惫"
        return "平静"
