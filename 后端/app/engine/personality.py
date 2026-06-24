"""PersonalityModel – OCEAN-based trait processing and influence calculation."""

from __future__ import annotations

import math


class PersonalityModel:
    """Encapsulates the OCEAN personality model for narrative applications.

    Each trait is a float in [0.0, 1.0].  The model can:
    - Compute trait-driven action biases.
    - Weight event emotional impact based on personality.
    - Generate personality profiles for LLM prompt injection.
    """

    TRAITS = ("openness", "conscientiousness", "extraversion", "agreeableness", "neuroticism")

    def __init__(self, **traits: float) -> None:
        for trait in self.TRAITS:
            raw = traits.get(trait, 0.5)
            setattr(self, trait, max(0.0, min(1.0, raw)))

    def as_dict(self) -> dict[str, float]:
        """Return trait values as a dict."""
        return {t: getattr(self, t) for t in self.TRAITS}

    def as_prompt_snippet(self) -> str:
        """Format OCEAN traits as a natural-language prompt injection."""
        labels: dict[str, tuple[str, str]] = {
            "openness": ("curious, imaginative", "practical, conventional"),
            "conscientiousness": ("organised, diligent", "spontaneous, carefree"),
            "extraversion": ("outgoing, energetic", "reserved, solitary"),
            "agreeableness": ("compassionate, trusting", "competitive, sceptical"),
            "neuroticism": ("sensitive, anxious", "calm, emotionally stable"),
        }
        parts: list[str] = []
        for trait, (high_desc, low_desc) in labels.items():
            val = getattr(self, trait)
            desc = high_desc if val >= 0.5 else low_desc
            strength = "very" if abs(val - 0.5) > 0.3 else "moderately"
            parts.append(f"{strength} {desc} ({trait}={val:.2f})")
        return "Personality: " + "; ".join(parts)

    def action_bias(self, action_type: str) -> float:
        """Return a multiplicative bias [0.5, 1.5] for a given action type.

        Action types: explore, socialise, cautious, aggressive, help, introspect.
        """
        bias_map: dict[str, list[tuple[str, float]]] = {
            "explore": [("openness", 0.4), ("extraversion", 0.2)],
            "socialise": [("extraversion", 0.5), ("agreeableness", 0.3)],
            "cautious": [("conscientiousness", 0.3), ("neuroticism", 0.3)],
            "aggressive": [("agreeableness", -0.4), ("neuroticism", 0.2)],
            "help": [("agreeableness", 0.5), ("extraversion", 0.1)],
            "introspect": [("openness", 0.2), ("extraversion", -0.3)],
        }
        traits = bias_map.get(action_type, [])
        bias = 1.0
        for trait_name, weight in traits:
            val = getattr(self, trait_name)
            # Normalise from [0,1] to [-0.5, +0.5] then scale by weight
            bias += (val - 0.5) * weight
        return max(0.5, min(1.5, bias))
