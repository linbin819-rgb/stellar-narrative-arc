"""LLMClient – unified interface to DeepSeek / OpenAI / Gemini."""

from __future__ import annotations

from typing import Any

from openai import AsyncOpenAI

from app.config import settings


class LLMClient:
    """Thin wrapper around OpenAI-compatible API clients.

    Supports DeepSeek, OpenAI, and Google Gemini (via OpenAI SDK
    compatibility layer).
    """

    PROVIDERS = ("deepseek", "openai", "gemini")

    BASE_URLS: dict[str, str] = {
        "deepseek": "https://api.deepseek.com/v1",
        "openai": "https://api.openai.com/v1",
        "gemini": "https://generativelanguage.googleapis.com/v1beta/openai/",
    }

    MODEL_MAP: dict[str, str] = {
        "deepseek": "deepseek-chat",
        "openai": "gpt-4o-mini",
        "gemini": "gemini-1.5-flash",
    }

    API_KEY_ATTR: dict[str, str] = {
        "deepseek": "deepseek_api_key",
        "openai": "openai_api_key",
        "gemini": "gemini_api_key",
    }

    def __init__(self, provider: str = "deepseek") -> None:
        if provider not in self.PROVIDERS:
            raise ValueError(f"Unsupported provider: {provider}. Choose from {self.PROVIDERS}")

        self.provider = provider
        api_key = getattr(settings, self.API_KEY_ATTR[provider], "")
        base_url = self.BASE_URLS[provider]
        self.model = self.MODEL_MAP[provider]

        self._client = AsyncOpenAI(api_key=api_key, base_url=base_url)

    async def chat(
        self,
        messages: list[dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 2048,
        **kwargs: Any,
    ) -> str:
        """Send a chat completion request and return the response text."""
        response = await self._client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            **kwargs,
        )
        return response.choices[0].message.content or ""
