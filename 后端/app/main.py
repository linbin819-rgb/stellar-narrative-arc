"""FastAPI application entry point."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.engine.orchestrator import EventBus, Orchestrator
from app.i18n.middleware import I18nMiddleware


# ── Globals ───────────────────────────────────────────────────────────
event_bus = EventBus()
orchestrator = Orchestrator(event_bus=event_bus)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan: startup / shutdown hooks."""
    # ── Startup ──────────────────────────────────────────────────
    # Create database tables if they don't exist
    from app.database import engine, Base
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # Register WebSocket event bus broadcaster
    from app.api.ws import set_event_bus

    set_event_bus(event_bus)
    # Store orchestrator in app.state for API endpoints
    app.state.orchestrator = orchestrator

    yield

    # ── Shutdown ─────────────────────────────────────────────────
    # (cleanup connections, etc.)
    pass


app = FastAPI(
    title="Stellar Narrative Arc API",
    description="Multi-agent narrative simulation engine with LLM-driven characters.",
    version="0.1.0",
    lifespan=lifespan,
)

# ── CORS ──────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── i18n Middleware ────────────────────────────────────────────────────
app.add_middleware(I18nMiddleware)

# ── Routers ───────────────────────────────────────────────────────────
from app.api import characters, narrative, worlds, ws
from app.api.conflicts import router as conflicts_router
from app.api.goals import router as goals_router
from app.api.plot import router as plot_router
from app.api.intervention import router as intervention_router
from app.api.settings import router as settings_router

# Original routers
app.include_router(settings_router, prefix="/api/v1")
app.include_router(worlds.router, prefix="/api/v1")
app.include_router(characters.router, prefix="/api/v1")
app.include_router(narrative.router, prefix="/api/v1")
app.include_router(ws.router)

# Phase 2 additions
# Conflict API:  /api/v1/worlds/{world_id}/conflicts
app.include_router(conflicts_router, prefix="/api/v1")
# Goals API:  /api/v1/worlds/{world_id}/characters/{char_id}/goals
app.include_router(goals_router, prefix="/api/v1")
# Plot API:  /api/v1/narrative/{world_id}/plot
app.include_router(plot_router, prefix="/api/v1")
# Intervention API:  /api/v1/worlds/{world_id}/*
app.include_router(intervention_router, prefix="/api/v1")


# ── Health ────────────────────────────────────────────────────────────
@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "ok", "version": "0.1.0", "log_level": settings.log_level}

# (settings above is app.config.settings, imported at top of file)
