/** useWebSocket – WebSocket connection hook for real-time events (Phase 2). */

import { useEffect, useRef, useCallback } from "react";
import { useGameStore } from "../store/gameStore";
import type { Event } from "../types";

export function useWebSocket(worldId: string | null) {
  const wsRef = useRef<WebSocket | null>(null);
  const reconnectTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const pingTimer = useRef<ReturnType<typeof setInterval> | null>(null);
  const appendEvents = useGameStore((s) => s.appendEvents);

  const connect = useCallback(() => {
    if (!worldId) return;

    const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
    const host = window.location.host;
    const url = `${protocol}//${host}/ws/${worldId}`;

    const ws = new WebSocket(url);
    wsRef.current = ws;

    ws.onopen = () => {
      console.log(`[WS] Connected to world ${worldId}`);
      // Send periodic pings
      pingTimer.current = setInterval(() => {
        if (ws.readyState === WebSocket.OPEN) {
          ws.send(JSON.stringify({ type: "ping" }));
        }
      }, 25000);
    };

    ws.onmessage = (event) => {
      try {
        const msg = JSON.parse(event.data);

        if (msg.type === "pong") {
          return; // heartbeat response, ignore
        }

        // Phase 2 event format: { type: "event_type", data: {...} }
        if (msg.type && msg.data) {
          const { type, data } = msg;

          switch (type) {
            case "tick_result":
              if (data.events) {
                appendEvents(data.events as Event[]);
              }
              break;

            case "new_chapter":
              // Reload chapters list to show new chapter
              console.log("[WS] New chapter:", data.title);
              break;

            case "conflict":
              // Dispatch custom event for conflict display
              window.dispatchEvent(new CustomEvent("ws-conflict", { detail: data }));
              break;

            case "relationship_change":
              // Dispatch for star map animation
              window.dispatchEvent(new CustomEvent("ws-relationship-change", { detail: data }));
              break;

            case "memory_update":
              console.log("[WS] Memory update for", data.character_id);
              break;

            case "plot_advance":
              window.dispatchEvent(new CustomEvent("ws-plot-advance", { detail: data }));
              break;

            default:
              console.log("[WS] Unknown event:", type);
          }
          return;
        }

        // Legacy format: raw event list
        if (msg.events) {
          appendEvents(msg.events as Event[]);
        }
      } catch {
        // ignore malformed messages
      }
    };

    ws.onclose = () => {
      console.log(`[WS] Disconnected from world ${worldId}`);
      wsRef.current = null;
      if (pingTimer.current) {
        clearInterval(pingTimer.current);
        pingTimer.current = null;
      }
      // Auto-reconnect after 3 seconds
      reconnectTimer.current = setTimeout(() => {
        connect();
      }, 3000);
    };

    ws.onerror = () => {
      // onclose will fire after this, which triggers reconnect
    };
  }, [worldId, appendEvents]);

  const disconnect = useCallback(() => {
    if (reconnectTimer.current) {
      clearTimeout(reconnectTimer.current);
      reconnectTimer.current = null;
    }
    if (pingTimer.current) {
      clearInterval(pingTimer.current);
      pingTimer.current = null;
    }
    if (wsRef.current) {
      wsRef.current.close();
      wsRef.current = null;
    }
  }, []);

  useEffect(() => {
    connect();
    return () => disconnect();
  }, [connect, disconnect]);

  return { ws: wsRef.current, connect, disconnect };
}
