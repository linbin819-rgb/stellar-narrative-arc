"""Shared FastAPI dependencies."""

from __future__ import annotations

from fastapi import Request

from app.engine.orchestrator import Orchestrator


def get_orchestrator(request: Request) -> Orchestrator:
    """FastAPI dependency that returns the singleton Orchestrator instance.

    Uses ``request.app.state.orchestrator`` set during lifespan startup,
    avoiding both circular imports and module-level globals.
    """
    return request.app.state.orchestrator
