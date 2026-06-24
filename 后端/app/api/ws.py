"""WebSocket endpoint — real-time event broadcasting for Phase 2.

Supports event types:
  - tick_result    → per-tick narrative results
  - new_chapter    → chapter text generated
  - conflict       → conflict detected / resolved
  - memory_update  → memory consolidation completed
  - relationship_change → relationship values updated
  - plot_advance   → main plot arc advanced
"""

from __future__ import annotations

import asyncio
import json
import time
from typing import Any

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.engine.orchestrator import EventBus

router = APIRouter(tags=["websocket"])


class ConnectionManager:
    """Manages active WebSocket connections per world with heartbeat."""

    HEARTBEAT_INTERVAL = 30  # seconds
    STALE_TIMEOUT = 90  # seconds — disconnect if no ping received

    def __init__(self) -> None:
        self._connections: dict[str, list[WebSocket]] = {}
        self._last_ping: dict[str, dict[str, float]] = {}  # {world_id: {client_id: timestamp}}

    async def connect(self, world_id: str, ws: WebSocket) -> None:
        await ws.accept()
        self._connections.setdefault(world_id, []).append(ws)
        # Track ping time
        client_id = str(id(ws))
        self._last_ping.setdefault(world_id, {})[client_id] = time.time()

    def disconnect(self, world_id: str, ws: WebSocket) -> None:
        conns = self._connections.get(world_id, [])
        if ws in conns:
            conns.remove(ws)
        # Clean up ping tracking
        client_id = str(id(ws))
        if world_id in self._last_ping and client_id in self._last_ping[world_id]:
            del self._last_ping[world_id][client_id]

    def record_ping(self, world_id: str, ws: WebSocket) -> None:
        """Record a ping from a client to mark it as alive."""
        client_id = str(id(ws))
        self._last_ping.setdefault(world_id, {})[client_id] = time.time()

    async def broadcast(self, world_id: str, data: dict) -> int:
        """Broadcast to all connections for a world. Returns count of successful sends."""
        sent = 0
        stale = []
        for ws in self._connections.get(world_id, []):
            try:
                await ws.send_json(data)
                sent += 1
            except Exception:
                stale.append(ws)
        # Remove stale connections
        for ws in stale:
            self.disconnect(world_id, ws)
        return sent

    async def broadcast_event(
        self, world_id: str, event_type: str, payload: dict
    ) -> int:
        """Broadcast a typed event (wraps payload with type metadata).
        
        Frontend receives: {"type": "conflict", "data": {...}}
        """
        return await self.broadcast(world_id, {
            "type": event_type,
            "data": payload,
            "timestamp": time.time(),
        })

    async def clean_stale(self) -> int:
        """Remove connections that haven't pinged in STALE_TIMEOUT. Returns count removed."""
        now = time.time()
        removed = 0
        for world_id, clients in list(self._last_ping.items()):
            for client_id, last_ts in list(clients.items()):
                if now - last_ts > self.STALE_TIMEOUT:
                    del clients[client_id]
                    removed += 1
        return removed

    @property
    def stats(self) -> dict:
        return {
            "worlds": len(self._connections),
            "connections": sum(len(v) for v in self._connections.values()),
        }


manager = ConnectionManager()


@router.websocket("/ws/{world_id}")
async def websocket_endpoint(ws: WebSocket, world_id: str):
    """WebSocket endpoint — clients connect to receive real-time narrative events."""
    await manager.connect(world_id, ws)
    try:
        while True:
            message = await ws.receive_text()
            # Handle JSON control messages from client
            try:
                msg = json.loads(message)
                msg_type = msg.get("type", "")
                
                if msg_type == "ping":
                    manager.record_ping(world_id, ws)
                    await ws.send_json({"type": "pong"})
                elif msg_type == "subscribe":
                    # Future: allow subscribing to specific event types
                    await ws.send_json({"type": "subscribed", "events": msg.get("events", [])})
            except json.JSONDecodeError:
                # Plain text = legacy ping
                manager.record_ping(world_id, ws)
    except WebSocketDisconnect:
        manager.disconnect(world_id, ws)
    except Exception:
        manager.disconnect(world_id, ws)


# ── EventBus integration ─────────────────────────────────────────────

_event_bus: EventBus | None = None
_cleanup_task: asyncio.Task | None = None


def set_event_bus(bus: EventBus) -> None:
    """Register EventBus and subscribe to all narrative event types."""
    global _event_bus
    _event_bus = bus

    # Subscribe to all event types
    bus.subscribe("tick", _on_tick)
    bus.subscribe("new_chapter", _on_new_chapter)
    bus.subscribe("conflict", _on_conflict)
    bus.subscribe("memory_update", _on_memory_update)
    bus.subscribe("relationship_change", _on_relationship_change)
    bus.subscribe("plot_advance", _on_plot_advance)

    # Start stale connection cleaner
    global _cleanup_task
    if _cleanup_task is None:
        _cleanup_task = asyncio.create_task(_stale_cleaner_loop())


async def _on_tick(data: dict) -> None:
    """Broadcast tick completion."""
    world_id = data.get("world_id", "")
    if world_id:
        await manager.broadcast_event(world_id, "tick_result", data)


async def _on_new_chapter(data: dict) -> None:
    """Broadcast new chapter generation."""
    world_id = data.get("world_id", "")
    if world_id:
        await manager.broadcast_event(world_id, "new_chapter", {
            "chapter_id": data.get("chapter_id", ""),
            "title": data.get("title", ""),
            "summary": data.get("summary", ""),
        })


async def _on_conflict(data: dict) -> None:
    """Broadcast conflict detection or resolution."""
    world_id = data.get("world_id", "")
    if world_id:
        await manager.broadcast_event(world_id, "conflict", {
            "conflict_id": data.get("conflict_id", ""),
            "type": data.get("type", ""),  # battle / debate / scheme
            "participants": data.get("participants", []),
            "status": data.get("status", ""),  # detected / resolved
            "result": data.get("result", ""),  # winner / loser (if resolved)
            "description": data.get("description", ""),
        })


async def _on_memory_update(data: dict) -> None:
    """Broadcast memory consolidation updates."""
    world_id = data.get("world_id", "")
    if world_id:
        await manager.broadcast_event(world_id, "memory_update", {
            "character_id": data.get("character_id", ""),
            "event_count": data.get("event_count", 0),
            "consolidation_type": data.get("consolidation_type", ""),
        })


async def _on_relationship_change(data: dict) -> None:
    """Broadcast relationship value changes (triggers star map updates)."""
    world_id = data.get("world_id", "")
    if world_id:
        await manager.broadcast_event(world_id, "relationship_change", {
            "character_a": data.get("character_a", ""),
            "character_b": data.get("character_b", ""),
            "affinity_before": data.get("affinity_before", 0),
            "affinity_after": data.get("affinity_after", 0),
            "delta": data.get("delta", 0),
            "reason": data.get("reason", ""),
        })


async def _on_plot_advance(data: dict) -> None:
    """Broadcast plot arc advancement."""
    world_id = data.get("world_id", "")
    if world_id:
        await manager.broadcast_event(world_id, "plot_advance", {
            "arc_name": data.get("arc_name", ""),
            "phase": data.get("phase", ""),  # setup / rising action / climax / resolution
            "chapter_number": data.get("chapter_number", 0),
            "description": data.get("description", ""),
        })


async def _stale_cleaner_loop() -> None:
    """Periodic task to clean stale connections."""
    while True:
        await asyncio.sleep(manager.HEARTBEAT_INTERVAL)
        removed = await manager.clean_stale()
        if removed:
            print(f"[ws] cleaned {removed} stale connection(s)")
