"""ModelRouter – routes requests to the appropriate LLM provider."""

from __future__ import annotations

from typing import Any

from app.config import settings
from app.llm.client import LLMClient


class ModelRouter:
    """Routes chat requests based on a routing table / availability.

    Rules:
    - 'deepseek' → DeepSeek (cost-effective default)
    - 'openai'   → OpenAI (fallback / high-quality)
    - 'gemini'   → Google Gemini (alternative)
    - If the selected provider has no API key configured, fall through
      in order: deepseek → openai → gemini.
    """

    FALLBACK_ORDER = ("deepseek", "openai", "gemini")

    def __init__(self, preferred_provider: str | None = None) -> None:
        self._preferred = preferred_provider or settings.default_llm_provider

    async def chat(
        self,
        messages: list[dict[str, str]],
        provider_override: str | None = None,
        **kwargs: Any,
    ) -> str:
        """Route a chat request, falling back if the preferred provider has no key."""
        provider = provider_override or self._preferred

        for p in self._resolve_order(provider):
            if getattr(settings, LLMClient.API_KEY_ATTR[p], ""):
                client = LLMClient(p)
                try:
                    return await client.chat(messages, **kwargs)
                except Exception:
                    continue

        # Last resort: empty response
        return ""

    def _resolve_order(self, preferred: str) -> list[str]:
        """Return the provider lookup order, starting with *preferred*."""
        order = list(self.FALLBACK_ORDER)
        if preferred in order:
            order.remove(preferred)
            order.insert(0, preferred)
        return order
