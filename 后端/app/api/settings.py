"""Settings API – model/API-key configuration."""

from __future__ import annotations

import os
import re
from pathlib import Path
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.config import settings
from app.engine.archetypes import apply_archetype, get_archetypes

router = APIRouter(prefix="/settings", tags=["settings"])

ENV_FILE = Path(__file__).resolve().parent.parent.parent.parent / ".env"
BACKEND_ENV = Path(__file__).resolve().parent.parent.parent / ".env"

AVAILABLE_MODELS = {
    "deepseek": {"name": "DeepSeek", "key_env": "DEEPSEEK_API_KEY"},
    "openai": {"name": "OpenAI", "key_env": "OPENAI_API_KEY"},
    "gemini": {"name": "Google Gemini", "key_env": "GEMINI_API_KEY"},
}


def _read_env(filepath: Path) -> dict[str, str]:
    env = {}
    if not filepath.exists():
        return env
    for line in filepath.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip()
    return env


def _write_env(filepath: Path, updates: dict[str, str]) -> None:
    existing = _read_env(filepath)
    existing.update(updates)
    lines = [f"{k}={v}" for k, v in existing.items()]
    filepath.write_text("\n".join(lines) + "\n", encoding="utf-8")


class ModelInfo(BaseModel):
    id: str
    name: str
    has_key: bool


class ApiKeyUpdate(BaseModel):
    provider: str
    api_key: str


@router.get("/models")
async def list_models():
    """List available LLM models and whether they have API keys configured."""
    env = _read_env(ENV_FILE)
    if not env:
        env = _read_env(BACKEND_ENV)
    return [
        {
            "id": k,
            "name": v["name"],
            "has_key": bool(env.get(v["key_env"], "").strip() and len(env.get(v["key_env"], "").strip()) > 3),
        }
        for k, v in AVAILABLE_MODELS.items()
    ]


@router.post("/api-key")
async def set_api_key(data: ApiKeyUpdate):
    """Set API key for a model provider."""
    if data.provider not in AVAILABLE_MODELS:
        raise HTTPException(400, f"Unknown provider: {data.provider}")
    key_env = AVAILABLE_MODELS[data.provider]["key_env"]

    # Write to project root .env
    env_path = ENV_FILE if ENV_FILE.exists() else BACKEND_ENV
    _write_env(env_path, {key_env: data.api_key})

    # Also update backend .env if different
    if BACKEND_ENV.resolve() != env_path.resolve():
        _write_env(BACKEND_ENV, {key_env: data.api_key})

    # Update in-memory settings
    setattr(settings, AVAILABLE_MODELS[data.provider]["key_attr"], data.api_key)

    return {"ok": True, "provider": data.provider}


# ── Archetype presets ───────────────────────────────────────────────

@router.get("/archetypes")
async def list_archetypes():
    """Return all character archetype presets with full data."""
    return get_archetypes()


@router.get("/archetypes/{key}")
async def get_archetype(key: str):
    """Get a single archetype preset with full OCEAN + personality data."""
    result = apply_archetype(key)
    if not result:
        raise HTTPException(404, f"Archetype '{key}' not found")
    return result
