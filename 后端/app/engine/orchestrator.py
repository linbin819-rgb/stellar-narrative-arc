"""Core narrative orchestrator – drives the tick-based simulation loop."""

from __future__ import annotations

import asyncio
import uuid
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any, Callable, Coroutine

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import async_session_factory
from app.engine.memory import MemorySystem
from app.engine.personality import PersonalityModel
from app.engine.emotion import EmotionState
from app.engine.relationship import RelationshipEngine

# Models imported at module level (no circular dependency)
from app.models.event import Event as EventModel
from app.models.world import World
from app.models.character import Character
from app.models.relationship import Relationship


from app.llm.client import LLMClient
from app.llm.prompts import PromptManager

import random
import json
import re
import difflib


class EventBus:
    """Simple pub-sub event bus for in-process tick events."""

    def __init__(self) -> None:
        self._subscribers: dict[str, list[Callable[[dict], Coroutine[Any, Any, None]]]] = defaultdict(list)

    def subscribe(self, event_type: str, callback: Callable[[dict], Coroutine[Any, Any, None]]) -> None:
        self._subscribers[event_type].append(callback)

    async def emit(self, event_type: str, data: dict) -> None:
        for cb in self._subscribers.get(event_type, []):
            try:
                await cb(data)
            except Exception:
                pass


class Orchestrator:
    """Top-level controller for tick-based narrative simulation."""

    def __init__(self, event_bus: EventBus | None = None) -> None:
        self.event_bus = event_bus or EventBus()
        self._tick_counters: dict[uuid.UUID, int] = {}
        self._memory_systems: dict[str, MemorySystem] = {}
        self._personalities: dict[str, PersonalityModel] = {}
        self._emotions: dict[str, EmotionState] = {}
        self._relationships = RelationshipEngine()
        self._last_tick_events: dict[uuid.UUID, list[str]] = {}

    def _get_memory(self, world_id: str) -> MemorySystem:
        """Get or create a MemorySystem for a world."""
        if world_id not in self._memory_systems:
            self._memory_systems[world_id] = MemorySystem(world_id)
        return self._memory_systems[world_id]

    def _get_personality(self, character) -> PersonalityModel:
        """Get or create a PersonalityModel for a character."""
        char_id = str(character.id)
        if char_id not in self._personalities:
            self._personalities[char_id] = PersonalityModel(
                openness=float(getattr(character, "openness", 0.5)),
                conscientiousness=float(getattr(character, "conscientiousness", 0.5)),
                extraversion=float(getattr(character, "extraversion", 0.5)),
                agreeableness=float(getattr(character, "agreeableness", 0.5)),
                neuroticism=float(getattr(character, "neuroticism", 0.5)),
            )
        return self._personalities[char_id]

    def _get_emotion(self, char_id: str) -> EmotionState:
        """Get or create an EmotionState for a character."""
        if char_id not in self._emotions:
            self._emotions[char_id] = EmotionState()
        return self._emotions[char_id]

    async def _sync_tick_counter(self, world_id: uuid.UUID) -> int:
        """Ensure tick counter is in sync with DB after restart/reload."""
        if world_id in self._tick_counters:
            return self._tick_counters[world_id]
        async with async_session_factory() as db:
            result = await db.execute(
                select(func.max(EventModel.tick)).where(EventModel.world_id == world_id)
            )
            max_tick = result.scalar() or 0
            self._tick_counters[world_id] = max_tick
            return max_tick

    async def run_tick(self, world_id: uuid.UUID) -> dict:
        """Execute a single simulation tick for *world_id*.

        Steps:
        1. Load world state.
        2. Gather active characters.
        3. Build context and detect conflicts.
        4. Let each character perceive + decide.
        5. Execute decisions → produce events.
        6. Update relationships.
        7. Store events.
        8. Check chapter boundaries → weave narrative.
        9. Return result dict.
        """
        async with async_session_factory() as db:
            # ── 1. Load world ──────────────────────────────────────

            result = await db.execute(select(World).where(World.id == world_id))
            world = result.scalar_one_or_none()
            if not world:
                return {"world_id": str(world_id), "error": "World not found"}

            # Sync tick counter from DB on first run after restart
            await self._sync_tick_counter(world_id)
            tick = self._tick_counters[world_id] + 1
            self._tick_counters[world_id] = tick

            # ── 2. Load active characters ──────────────────────────

            result = await db.execute(
                select(Character).where(
                    Character.world_id == world_id,
                    Character.status == "alive",
                    Character.entry_tick <= tick,
                )
            )
            characters = result.scalars().all()
            # Randomize order to prevent same character always acting first
            characters = list(characters)
            random.shuffle(characters)

            # ── 3. Build context & detect conflicts ────────────────
            # Load recent events for context

            ev_result = await db.execute(
                select(EventModel).where(EventModel.world_id == world_id).order_by(EventModel.created_at.desc()).limit(10)
            )
            recent_events_raw = ev_result.scalars().all()
            recent_events = [e.summary for e in reversed(recent_events_raw)]

            context = self._build_context(characters, tick)
            context["recent_events"] = recent_events
            context["characters_detail"] = [{"id": str(c.id), "name": c.name} for c in characters]
            conflicts = self._detect_conflicts(characters)

            # ── 4-6. Agent decisions ───────────────────────────────
            memory_sys = self._get_memory(str(world_id))
            events_data: list[dict] = []
            this_round_log: list[str] = []

            # Apply emotion decay to all characters before this tick
            for char in characters:
                self._get_emotion(str(char.id)).decay()

            for char in characters:
                decision = await self._agent_decide(char, context, db, memory_sys, this_round_log)
                if decision:
                    this_round_log.append(f"{char.name}：{decision.get('summary', '')[:60]}")
                    events_data.append({
                        "type": decision.get("type", "action"),
                        "character_id": str(char.id),
                        "summary": decision.get("summary", ""),
                        "content": decision.get("content", ""),
                        "location": decision.get("location", ""),
                        "importance": decision.get("importance", 1),
                    })
                    # Index this event into the character's long-term memory
                    mem_count = memory_sys.index_event(
                        character_id=str(char.id),
                        character_name=char.name,
                        tick=tick,
                        summary=decision.get("summary", ""),
                        content=decision.get("content", ""),
                        event_type=decision.get("type", "action"),
                        importance=decision.get("importance", 1),
                        location=decision.get("location", ""),
                    )
                    if tick % 5 == 0:  # periodic memory consolidation notification
                        await self.event_bus.emit("memory_update", {
                            "world_id": str(world_id),
                            "character_id": str(char.id),
                            "event_count": mem_count or 1,
                            "consolidation_type": "tick_index",
                        })
                    # Apply emotional impact of this action
                    self._get_emotion(str(char.id)).apply_event(
                        event_type=decision.get("type", "action"),
                        importance=decision.get("importance", 1),
                    )
                    # If the action targets another character, update relationships
                    target = decision.get("target")
                    if target:
                        # Find target character ID from name
                        target_char = next(
                            (c for c in characters if c.name == target), None
                        )
                        if target_char:
                            # Record old affinity before change
                            old_aff = self._relationships.get_affinity(
                                str(char.id), str(target_char.id)
                            )
                            self._relationships.apply_event(
                                str(char.id),
                                str(target_char.id),
                                decision.get("type", "action"),
                                decision.get("importance", 1),
                            )
                            new_aff = self._relationships.get_affinity(
                                str(char.id), str(target_char.id)
                            )
                            # Emit relationship change for star map
                            await self._emit_relationship_change(
                                world_id=str(world_id),
                                char_a=str(char.id),
                                char_b=str(target_char.id),
                                affinity_before=old_aff,
                                affinity_after=new_aff,
                                reason=decision.get("summary", "")[:80],
                            )
                            # Also apply emotional impact on target
                            self._get_emotion(str(target_char.id)).apply_event(
                                event_type="socialise" if decision.get("type") != "conflict" else "conflict",
                                importance=decision.get("importance", 1),
                            )

            # ── 6b. Deduplicate events ───────────────────────────
            events_data = self._deduplicate_events(world_id, tick, events_data)

            # ── 6c. Merge same-scene dialogue events ────────────────
            events_data = self._merge_dialogue_events(events_data)

            # ── 7. Store events in DB ──────────────────────────────

            stored_events: list[dict] = []
            for ev_data in events_data:
                ev = EventModel(
                    id=uuid.uuid4(),
                    world_id=world_id,
                    tick=tick,
                    event_type=ev_data["type"],
                    characters=[ev_data["character_id"]],
                    summary=ev_data["summary"],
                    content=ev_data["content"],
                    location=ev_data.get("location", ""),
                    importance=ev_data.get("importance", 1),
                )
                db.add(ev)
                stored_events.append({
                    "id": str(ev.id),
                    "tick": tick,
                    "type": ev.event_type,
                    "summary": ev.summary,
                    "content": ev.content,
                    "importance": ev.importance,
                })

            await db.commit()

            # ── 8. Chapter check (stub) ────────────────────────────
            chapter_id = None

            # Update last tick events for future dedup
            self._last_tick_events[world_id] = [ev["summary"] for ev in stored_events]

            # ── 9. Broadcast ───────────────────────────────────────
            result_data = {
                "world_id": str(world_id),
                "tick": tick,
                "events": stored_events,
                "chapter_id": chapter_id,
            }
            await self.event_bus.emit("tick", result_data)

            return {
                "world_id": world_id,
                "ticks_executed": 1,
                "current_tick": tick,
                "events": stored_events,
                "chapter_id": chapter_id,
            }

    def _build_context(self, characters: list, tick: int) -> dict:
        """Build situational context for character decision-making."""
        return {
            "tick": tick,
            "active_characters": [c.name for c in characters],
            "character_count": len(characters),
            "locations": list({c.location for c in characters if c.location}),
        }

    def _detect_conflicts(self, characters: list) -> list[dict]:
        """Detect potential conflicts based on proximity / rivalries.
        
        Phase 2-1 will implement: battle / debate / scheme conflict detection.
        Returns list of conflict dicts.
        """
        return []

    async def _emit_conflict_event(self, world_id: str, conflict_data: dict) -> None:
        """Emit a conflict event via EventBus (called by P2-1 conflict system)."""
        await self.event_bus.emit("conflict", {
            "world_id": world_id,
            **conflict_data,
        })

    async def _emit_relationship_change(
        self, world_id: str, char_a: str, char_b: str,
        affinity_before: float, affinity_after: float, reason: str = "",
    ) -> None:
        """Emit relationship change event (triggers star map animation)."""
        await self.event_bus.emit("relationship_change", {
            "world_id": world_id,
            "character_a": char_a,
            "character_b": char_b,
            "affinity_before": affinity_before,
            "affinity_after": affinity_after,
            "delta": affinity_after - affinity_before,
            "reason": reason,
        })

    async def _emit_new_chapter(self, world_id: str, chapter_id: str, title: str, summary: str) -> None:
        """Emit new chapter event."""
        await self.event_bus.emit("new_chapter", {
            "world_id": world_id,
            "chapter_id": chapter_id,
            "title": title,
            "summary": summary,
        })

    async def _agent_decide(self, character: object, context: dict, db: AsyncSession, memory_sys: MemorySystem, this_round_log: list[str] = None) -> dict | None:
        """Call LLM to decide the character's next action with full personality/relationship/memory context."""

        # Build relationships context
        rel_result = await db.execute(
            select(Relationship).where(
                Relationship.world_id == character.world_id,
                (Relationship.character_a == character.id) | (Relationship.character_b == character.id),
            )
        )
        rels = rel_result.scalars().all()
        relationships = []
        for r in rels:
            other_id = str(r.character_b) if str(r.character_a) == str(character.id) else str(r.character_a)
            # Try to get the other character's name from the characters loaded in context
            other_name = next((c["name"] for c in context.get("characters_detail", []) if c["id"] == other_id), other_id[:8])
            relationships.append({
                "name": other_name,
                "affinity": r.affinity,
                "trust": r.trust,
            })

        # Get goals as text
        goals = getattr(character, "goals", []) or []
        goals_text = "; ".join(g.get("name", g) for g in goals) if isinstance(goals, list) and len(goals) > 0 else ""

        # Load character's own recent events to prevent self-repetition
        # (Use context events + filter in Python to avoid JSON column issues)
        char_id = str(character.id)
        all_recent = context.get("recent_events", [])
        own_events_result = await db.execute(
            select(EventModel).where(
                EventModel.world_id == character.world_id,
            ).order_by(EventModel.tick.desc()).limit(20)
        )
        own_recent = []
        for ev in own_events_result.scalars().all():
            if char_id in (ev.characters or []):
                own_recent.append(ev.summary[:150])
                if len(own_recent) >= 3:
                    break
        own_recent = own_recent[::-1]  # chronological order

        # ── Personality & emotion context ─────────────────────
        char_id = str(character.id)
        personality = self._get_personality(character)
        emotion = self._get_emotion(char_id)
        personality_snippet = personality.as_prompt_snippet()
        emotion_label = emotion.label()
        emotion_vad = emotion.as_dict()

        # Use personality to bias action types (injects into prompt as guidance)
        # Also get from DB with simple tick range
        action_hints: list[str] = []
        for at in ["explore", "socialise", "cautious", "aggressive", "help", "introspect"]:
            bias = personality.action_bias(at)
            if bias > 1.1:
                action_hints.append(f"你很倾向于 {at} 型行动")
            elif bias < 0.9:
                action_hints.append(f"你不太倾向于 {at} 型行动")
        action_guidance = "\n".join(action_hints[:4]) if action_hints else ""

        # ── Semantic memory retrieval ──────────────────────────
        # Build a query from the character's current situation
        memory_query = f"{character.name} in {getattr(character, 'location', 'somewhere')}. Recent: {' '.join(own_recent[-2:])}"
        memory_context = memory_sys.retrieve_context(
            character_id=char_id,
            query_text=memory_query,
            n_results=5,
        )
        # Also get short-term context
        short_term_context = memory_sys.get_recent_context_text(char_id, n=5)

        prompt = PromptManager.character_decision(
            character_name=character.name,
            character_title=getattr(character, "title", ""),
            openness=getattr(character, "openness", 0.5),
            conscientiousness=getattr(character, "conscientiousness", 0.5),
            extraversion=getattr(character, "extraversion", 0.5),
            agreeableness=getattr(character, "agreeableness", 0.5),
            neuroticism=getattr(character, "neuroticism", 0.5),
            backstory=getattr(character, "backstory", ""),
            goals_text=goals_text,
            location=getattr(character, "location", ""),
            faction=getattr(character, "faction_id", ""),
            tick=context.get("tick", 1),
            nearby_characters=context.get("active_characters", []),
            recent_events=context.get("recent_events", [])[-8:],
            this_round_actions=this_round_log or [],
            own_recent_actions=own_recent or [],
            relationships=relationships,
            memory_context=memory_context,
            personality_snippet=personality_snippet,
            emotion_label=emotion_label,
            emotion_valence=emotion_vad["valence"],
            emotion_arousal=emotion_vad["arousal"],
            emotion_dominance=emotion_vad["dominance"],
            action_guidance=action_guidance,
        )

        # Call LLM with some randomness per character
        temperature_variation = 0.85 + random.random() * 0.35  # 0.85-1.2, higher = less predictable
        try:
            client = LLMClient(provider=getattr(character, "model_provider", None) or settings.default_llm_provider)
            response = await client.chat(
                messages=[{"role": "user", "content": prompt}],
                temperature=temperature_variation,
                max_tokens=2500,
            )
            # Try to parse JSON from the response
            response = response.strip()
            if response.startswith("```"):
                response = response.split("\n", 1)[1].rsplit("\n```", 1)[0]
            decision = json.loads(response)
            return {
                "type": decision.get("action", "action"),
                "summary": f"{character.name}{' 对 ' + decision.get('target', '') if decision.get('target') else ''}：{decision.get('content', '')[:200]}",
                "content": decision.get("content", ""),
                "location": getattr(character, "location", ""),
                "importance": decision.get("importance", 2),
            }
        except Exception as e:
            # Fallback: return a simple randomized action instead of idle
            actions = ["观察着周围", "整理着思绪", "感到一丝不安", "若有所思", "打量着其他人"]
            return {
                "type": "inner_thought",
                "summary": f"{character.name}{random.choice(actions)}。",
                "content": "",
                "location": getattr(character, "location", ""),
                "importance": 1,
            }

    # ── Deduplication & merge helpers ───────────────────────────

    @staticmethod
    def _text_similarity(a: str, b: str) -> float:
        """Compute word-overlap similarity between two strings (0.0 to 1.0)."""
        words_a = set(re.findall(r'[\w\u4e00-\u9fff]+', a.lower()))
        words_b = set(re.findall(r'[\w\u4e00-\u9fff]+', b.lower()))
        if not words_a or not words_b:
            return 0.0
        intersection = words_a & words_b
        return len(intersection) / max(len(words_a), len(words_b))

    def _deduplicate_events(self, world_id: uuid.UUID, tick: int, events_data: list[dict]) -> list[dict]:
        """Remove near-duplicate events vs last tick's stored events."""
        if not events_data:
            return events_data

        prev_summaries = self._last_tick_events.get(world_id, [])
        deduped: list[dict] = []
        for ev in events_data:
            summary = ev.get("summary", "")
            # Check against last tick's events
            is_dup = False
            for prev in prev_summaries:
                if self._text_similarity(summary, prev) > 0.80:
                    is_dup = True
                    break
            if not is_dup:
                deduped.append(ev)
        # If all events were filtered, keep at least the first one
        if not deduped and events_data:
            deduped.append(events_data[0])
        return deduped

    @staticmethod
    def _merge_dialogue_events(events_data: list[dict]) -> list[dict]:
        """Merge multiple dialogue events in the same tick into composite events.

        When multiple characters interact with each other (e.g. A→B, B→A),
        their decisions are merged into one composite event per conversation group.
        """
        if len(events_data) < 2:
            return events_data

        # Group events by detecting character A and character B interacting
        # Simple heuristic: events with the same 'target' or reciprocal targets
        merged: list[dict] = []
        used = set()

        for i, ev_a in enumerate(events_data):
            if i in used:
                continue
            group = [i]
            used.add(i)
            char_a = ev_a.get("character_id", "")
            summary_a = ev_a.get("summary", "")

            # Look for related events (reciprocal dialogue, same target)
            for j, ev_b in enumerate(events_data):
                if j in used or i == j:
                    continue
                char_b = ev_b.get("character_id", "")
                summary_b = ev_b.get("summary", "")
                # Similarity-based merge: if summaries share significant content
                if Orchestrator._text_similarity(summary_a, summary_b) > 0.35:
                    group.append(j)
                    used.add(j)
            
            if len(group) > 1:
                # Merge: combine summaries and content
                combined = {
                    "type": "dialogue_scene",
                    "character_id": ",".join(events_data[g]["character_id"] for g in group),
                    "summary": " | ".join(events_data[g]["summary"] for g in group),
                    "content": "\n".join(events_data[g]["content"] for g in group),
                    "location": events_data[group[0]].get("location", ""),
                    "importance": max(events_data[g].get("importance", 1) for g in group),
                }
                merged.append(combined)
            else:
                merged.append(ev_a)

        return merged

    def get_current_tick(self, world_id: uuid.UUID) -> int:
        """Return the current tick counter for *world_id*."""
        return self._tick_counters.get(world_id, 0)
