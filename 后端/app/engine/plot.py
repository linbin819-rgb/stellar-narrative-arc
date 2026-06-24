"""PlotSystem — story arc detection, foreshadowing, and automatic advancement.

Architecture (Phase 2-5):
- PlotArc:        A story arc with phase tracking and chapter ranges.
- PlotDetector:   Analyse event sequences to identify setup/rising/climax/resolution.
- ForeshadowManager: Track unresolved clues and check when they pay off.
- PlotPusher:     Inject events to drive the story forward when it stalls.

Flow:
  1. PlotDetector.analyse() → identifies current plot phase
  2. ForeshadowManager tracks unresolved clues
  3. PlotPusher detects story drift and injects push events
"""

from __future__ import annotations

import enum
import json
import random
import time
import uuid
from typing import Any

from app.config import settings
from app.llm.client import LLMClient


class PlotPhase(str, enum.Enum):
    SETUP = "setup"             # 起 — 引入冲突和角色
    RISING = "rising"           # 承 — 冲突升级，矛盾加深
    CLIMAX = "climax"           # 转 — 冲突爆发，转折点
    RESOLUTION = "resolution"   # 合 — 问题解决，新平衡


# ── Phase transition thresholds ──────────────────────────────────────

PHASE_THRESHOLDS: dict[PlotPhase, dict[str, int]] = {
    PlotPhase.SETUP: {
        "min_events": 5,
        "conflict_count": 1,
    },
    PlotPhase.RISING: {
        "min_events": 15,
        "conflict_count": 3,
        "event_types": {"conflict", "battle", "debate", "scheme"},
    },
    PlotPhase.CLIMAX: {
        "min_events": 30,
        "conflict_count": 6,
        "critical_event_types": {"betrayal", "death", "revelation"},
    },
    PlotPhase.RESOLUTION: {
        "min_events": 10,
        "conflict_count": 2,
    },
}


class PlotArc:
    """A story arc with phase tracking and associated events.

    Attributes:
        id: Unique identifier.
        name: Arc name/title.
        phase: Current narrative phase.
        description: Arc description.
        chapters: List of associated chapter numbers.
        start_tick: Tick when this arc started.
        completed: Whether the arc is finished.
        events_tracker: Internal counter of events per type.
        conflict_counter: Number of conflicts observed.
        foreshadow_hits: Number of foreshadowed events that paid off.
    """

    def __init__(
        self,
        name: str,
        description: str = "",
        phase: PlotPhase = PlotPhase.SETUP,
    ) -> None:
        self.id: str = str(uuid.uuid4())
        self.name = name
        self.phase = phase
        self.description = description
        self.chapters: list[int] = []
        self.start_tick: int = 0
        self.completed = False
        self._events_tracker: dict[str, int] = {}
        self.conflict_counter = 0
        self.foreshadow_hits = 0

    def to_dict(self) -> dict[str, Any]:
        """Serialize to API-friendly dict."""
        return {
            "id": self.id,
            "name": self.name,
            "phase": self.phase.value,
            "description": self.description,
            "chapters": self.chapters,
            "start_tick": self.start_tick,
            "completed": self.completed,
            "conflict_counter": self.conflict_counter,
            "foreshadow_hits": self.foreshadow_hits,
        }

    def record_event(self, event_type: str) -> None:
        """Record an event occurrence for phase detection."""
        self._events_tracker[event_type] = self._events_tracker.get(event_type, 0) + 1
        if event_type in ("conflict", "battle", "debate", "scheme"):
            self.conflict_counter += 1

    def add_chapter(self, chapter_index: int) -> None:
        """Associate a chapter with this arc."""
        if chapter_index not in self.chapters:
            self.chapters.append(chapter_index)

    def advance_phase(self) -> PlotPhase:
        """Advance to the next plot phase. Returns the new phase."""
        phases = list(PlotPhase)
        try:
            current_idx = phases.index(self.phase)
            if current_idx < len(phases) - 1:
                self.phase = phases[current_idx + 1]
        except ValueError:
            pass

        if self.phase == PlotPhase.RESOLUTION:
            self.completed = True

        return self.phase

    def __repr__(self) -> str:
        return (
            f"<PlotArc id={self.id[:8]!r} name={self.name!r} "
            f"phase={self.phase.value} completed={self.completed}>"
        )


class PlotDetector:
    """Analyse event sequences to detect the current plot phase and arc boundaries."""

    @staticmethod
    def analyse(
        arc: PlotArc,
        events: list[dict],
        total_events: int,
        characters: list[dict],
    ) -> dict[str, Any]:
        """Analyse events and detect the current plot phase.

        Args:
            arc: Current PlotArc being tracked.
            events: Recent event dicts with type, importance, etc.
            total_events: Total number of events in this world.
            characters: List of character dicts (for status checks).

        Returns:
            dict with phase, recommendations, warnings.
        """
        # Count events by type
        event_type_counts: dict[str, int] = {}
        critical_events = 0
        for ev in events:
            ev_type = ev.get("type", "action")
            event_type_counts[ev_type] = event_type_counts.get(ev_type, 0) + 1
            if ev.get("importance", 1) >= 4:
                critical_events += 1
            arc.record_event(ev_type)

        # Count deaths for climax detection
        death_count = sum(1 for c in characters if c.get("status") == "dead")

        # Phase detection logic
        state: dict[str, Any] = {
            "current_phase": arc.phase.value,
            "total_events": total_events,
            "event_type_counts": event_type_counts,
            "conflict_count": arc.conflict_counter,
            "critical_events": critical_events,
            "deaths": death_count,
            "advancement_recommended": False,
            "warnings": [],
        }

        # Setup → Rising: enough events and at least one conflict
        if arc.phase == PlotPhase.SETUP:
            if total_events >= PHASE_THRESHOLDS[PlotPhase.RISING]["min_events"]:
                if arc.conflict_counter >= PHASE_THRESHOLDS[PlotPhase.RISING]["conflict_count"]:
                    state["advancement_recommended"] = True
                    state["next_phase"] = "rising"
                    state["reason"] = "冲突已出现，故事进入发展阶段"

        # Rising → Climax: significant conflicts, critical events, or deaths
        elif arc.phase == PlotPhase.RISING:
            if total_events >= PHASE_THRESHOLDS[PlotPhase.CLIMAX]["min_events"]:
                if arc.conflict_counter >= PHASE_THRESHOLDS[PlotPhase.CLIMAX]["conflict_count"]:
                    has_critical = any(
                        t in event_type_counts
                        for t in PHASE_THRESHOLDS[PlotPhase.CLIMAX]["critical_event_types"]
                    )
                    if has_critical or death_count > 0 or critical_events >= 3:
                        state["advancement_recommended"] = True
                        state["next_phase"] = "climax"
                        state["reason"] = "关键事件出现，故事即将进入高潮"

        # Climax → Resolution: conflicts resolving, critical events tapering
        elif arc.phase == PlotPhase.CLIMAX:
            if arc.conflict_counter >= PHASE_THRESHOLDS[PlotPhase.RESOLUTION]["conflict_count"]:
                state["advancement_recommended"] = True
                state["next_phase"] = "resolution"
                state["reason"] = "冲突高潮已过，故事走向尾声"

        # Resolution → completed (automatic)
        elif arc.phase == PlotPhase.RESOLUTION:
            if critical_events == 0 and arc.conflict_counter == 0:
                state["arc_completed"] = True

        # Check for plot drift warnings
        state["warnings"] = PlotDetector._check_drift_warnings(
            arc, event_type_counts, total_events,
        )

        return state

    @staticmethod
    def _check_drift_warnings(
        arc: PlotArc,
        event_type_counts: dict[str, int],
        total_events: int,
    ) -> list[str]:
        """Check for signs of plot drift or stalled progression."""
        warnings: list[str] = []

        # Too many idle/conversation events without plot-relevant action
        idle_ratio = event_type_counts.get("inner_thought", 0) + event_type_counts.get("dialogue", 0)
        total_tracked = sum(event_type_counts.values()) or 1
        if idle_ratio / total_tracked > 0.7 and total_tracked > 10:
            warnings.append("角色行动偏于闲聊和内省，缺乏实质性的剧情推进")

        # No conflicts for a long time in rising/climax
        if arc.phase in (PlotPhase.RISING, PlotPhase.CLIMAX):
            if arc.conflict_counter == 0 and total_events > 20:
                warnings.append("在冲突密集阶段未检测到冲突事件")

        # Too many events in setup without progressing
        if arc.phase == PlotPhase.SETUP and total_events > 25:
            warnings.append("开局铺垫过长，建议尽快引入冲突或转折事件")

        return warnings

    @staticmethod
    def classify_events(
        events: list[dict],
    ) -> dict[str, list[dict]]:
        """Classify events into main plot vs subplot.

        Simple heuristic:
        - Events involving the most frequently occurring characters → main plot.
        - Events with importance >= 3 → main plot.
        - Remaining → subplot / filler.
        """
        main: list[dict] = []
        subplot: list[dict] = []

        for ev in events:
            if ev.get("importance", 1) >= 3:
                main.append(ev)
            else:
                subplot.append(ev)

        return {"main_plot": main, "subplot": subplot, "total": len(events)}


class ForeshadowManager:
    """Manages foreshadowed events and tracks resolution status.

    Use cases:
    - add(): Record a new foreshadowed event/clue.
    - check_resolved(): Mark a foreshadowed event as resolved.
    - get_pending(): Get unresolved foreshadowed events.
    """

    def __init__(self) -> None:
        self._clues: dict[str, dict[str, Any]] = {}

    def add(
        self,
        description: str,
        clue_type: str = "foreshadow",
        expected_tick_range: tuple[int, int] | None = None,
        related_characters: list[str] | None = None,
    ) -> str:
        """Add a new foreshadowed clue.

        Args:
            description: What was foreshadowed.
            clue_type: Category (foreshadow / mystery / prophecy / hint).
            expected_tick_range: Expected tick window for resolution.
            related_characters: Character IDs involved.

        Returns:
            Clue ID.
        """
        clue_id = str(uuid.uuid4())
        self._clues[clue_id] = {
            "id": clue_id,
            "description": description,
            "type": clue_type,
            "expected_tick_range": expected_tick_range,
            "related_characters": related_characters or [],
            "resolved": False,
            "resolved_tick": None,
            "resolution": None,
            "created_at": time.time(),
        }
        return clue_id

    def check_resolved(
        self,
        clue_id: str,
        tick: int,
        resolution: str = "",
    ) -> bool:
        """Mark a foreshadowed clue as resolved.

        Returns False if clue_id not found or already resolved.
        """
        clue = self._clues.get(clue_id)
        if not clue or clue["resolved"]:
            return False

        clue["resolved"] = True
        clue["resolved_tick"] = tick
        clue["resolution"] = resolution
        return True

    def get_resolved(self) -> list[dict[str, Any]]:
        """Get all resolved clues."""
        return [c for c in self._clues.values() if c["resolved"]]

    def get_pending(self) -> list[dict[str, Any]]:
        """Get all unresolved clues, sorted by creation time."""
        pending = [c for c in self._clues.values() if not c["resolved"]]
        pending.sort(key=lambda c: c["created_at"])
        return pending

    def get_overdue(self, current_tick: int) -> list[dict[str, Any]]:
        """Get clues that are past their expected resolution window."""
        overdue = []
        for clue in self._clues.values():
            if clue["resolved"]:
                continue
            expected = clue.get("expected_tick_range")
            if expected and current_tick > expected[1]:
                overdue.append(clue)
        return overdue

    def get_all(self) -> list[dict[str, Any]]:
        """Get all clues (resolved and pending)."""
        return list(self._clues.values())

    def to_prompt_text(self, current_tick: int) -> str:
        """Format pending clues as prompt text for LLM context."""
        pending = self.get_pending()
        if not pending:
            return ""

        lines = ["## 尚未揭开的伏笔"]
        for clue in pending:
            overdue_mark = ""
            expected = clue.get("expected_tick_range")
            if expected and current_tick > expected[1]:
                overdue_mark = " [已过期]"
            chars = clue.get("related_characters", [])
            char_info = f"（相关角色：{', '.join(chars[:3])}）" if chars else ""
            lines.append(f"- {clue['description']}{overdue_mark} {char_info}")

        return "\n".join(lines)


class PlotPusher:
    """Inject events to drive the story forward when it stalls.

    Detects:
    - Stalled action: too many ticks without important events.
    - Character inactivity: specific characters haven't acted in N ticks.
    - Narrative drift: characters repeatedly doing similar actions.
    """

    STALL_TICK_THRESHOLD = 5  # Ticks without important events before injection needed
    INACTIVITY_THRESHOLD = 3  # Ticks a character can be idle before plot push

    # ── Push event templates ──────────────────────────────────────

    PUSH_EVENTS: dict[PlotPhase, list[dict[str, Any]]] = {
        PlotPhase.SETUP: [
            {
                "type": "conflict",
                "summary": "一名陌生人的出现打破了平静——他带来了一条令人不安的消息",
                "importance": 4,
            },
            {
                "type": "discovery",
                "summary": "角色发现了一件异常物品，似乎与某件远古传说有关",
                "importance": 3,
            },
            {
                "type": "revelation",
                "summary": "深夜，一个影子悄然出现，留下了一封只有三个字的信",
                "importance": 4,
            },
        ],
        PlotPhase.RISING: [
            {
                "type": "conflict",
                "summary": "两方势力的摩擦终于升级为正面冲突",
                "importance": 5,
            },
            {
                "type": "betrayal",
                "summary": "看似可靠的盟友在关键时刻露出了真面目",
                "importance": 6,
            },
            {
                "type": "discovery",
                "summary": "一个被隐藏已久的秘密被意外揭开",
                "importance": 5,
            },
        ],
        PlotPhase.CLIMAX: [
            {
                "type": "revelation",
                "summary": "所有线索指向同一个方向——最终的对决不可避免",
                "importance": 7,
            },
            {
                "type": "conflict",
                "summary": "最后的战役打响了，没有人能置身事外",
                "importance": 8,
            },
            {
                "type": "battle",
                "summary": "命运的时刻到来——必须做出无法回头的选择",
                "importance": 8,
            },
        ],
        PlotPhase.RESOLUTION: [
            {
                "type": "revelation",
                "summary": "尘埃落定，角色们开始反思这一路走来的一切",
                "importance": 3,
            },
            {
                "type": "discovery",
                "summary": "战争的代价终于在眼前展现——一片废墟中，新的希望正在萌芽",
                "importance": 4,
            },
        ],
    }

    @staticmethod
    def needs_push(arc: PlotArc, recent_events: list[dict], current_tick: int) -> bool:
        """Determine if plot push is needed.

        Args:
            arc: Current plot arc.
            recent_events: Recent event dicts.
            current_tick: Current tick number.

        Returns:
            True if a push event should be injected.
        """
        if not recent_events or arc.completed:
            return False

        # Check for stall: N most recent events are all low-importance
        recent = recent_events[-min(PlotPusher.STALL_TICK_THRESHOLD, len(recent_events)):]
        if recent:
            avg_importance = sum(e.get("importance", 1) for e in recent) / len(recent)
            if avg_importance < 2.0:
                return True

        # Check for phase-appropriate advancement
        if arc.phase == PlotPhase.SETUP and current_tick > 8:
            return True

        return False

    @staticmethod
    async def generate_push_event(arc: PlotArc, world_context: str = "") -> dict[str, Any]:
        """Generate a push event appropriate for the current arc phase.

        Uses LLM when available, falls back to templates.

        Args:
            arc: Current plot arc.
            world_context: World description for contextualized generation.

        Returns:
            Event dict with type, summary, importance.
        """
        try:
            return await PlotPusher._llm_generate_push(arc, world_context)
        except Exception:
            return PlotPusher._template_generate_push(arc)

    @staticmethod
    async def _llm_generate_push(arc: PlotArc, world_context: str) -> dict[str, Any]:
        """Generate push event via LLM."""
        prompt = f"""当前故事弧「{arc.name}」处于 **{arc.phase.value}** 阶段。
世界背景：{world_context[:300] if world_context else '通用奇幻世界'}

故事陷入了停滞——角色的行动缺乏推动力。需要你注入一个事件来推动主线。

请生成一个与当前阶段匹配、能推动剧情发展的关键事件。
输出严格JSON（不要markdown代码块）：
{{
  "type": "conflict|discovery|revelation|betrayal|battle",
  "summary": "事件描述（30-80字，紧凑有力，像小说的情节钩子）",
  "importance": 3-8的整数
}}
"""
        client = LLMClient(provider=settings.default_llm_provider)
        response = await client.chat(
            messages=[{"role": "user", "content": prompt}],
            temperature=0.9,
            max_tokens=500,
        )

        response = response.strip()
        if response.startswith("```"):
            response = response.split("\n", 1)[1].rsplit("\n```", 1)[0]

        return json.loads(response)

    @staticmethod
    def _template_generate_push(arc: PlotArc) -> dict[str, Any]:
        """Fallback: generate push event from templates."""
        events = PlotPusher.PUSH_EVENTS.get(arc.phase, PlotPusher.PUSH_EVENTS[PlotPhase.RISING])
        return random.choice(events)

    @staticmethod
    def get_participants_for_push(
        event: dict[str, Any],
        character_ids: list[str],
    ) -> list[str]:
        """Select character participants for a push event."""
        if not character_ids:
            return []

        event_type = event.get("type", "conflict")

        if event_type in ("conflict", "battle", "debate"):
            # Need at least 2 characters for conflict
            if len(character_ids) >= 2:
                return random.sample(character_ids, 2)
            return character_ids

        # Single-character events: pick one
        return random.sample(character_ids, min(1, len(character_ids)))


class PlotManager:
    """High-level manager for plot arc tracking, foreshadowing, and advancement."""

    def __init__(self) -> None:
        self._arcs: dict[str, PlotArc] = {}
        self._current_arc_id: str | None = None
        self._foreshadow = ForeshadowManager()

    # ── Arc management ────────────────────────────────────────────

    def start_arc(self, name: str, description: str = "", start_tick: int = 0) -> PlotArc:
        """Start a new main plot arc."""
        arc = PlotArc(name=name, description=description)
        arc.start_tick = start_tick
        self._arcs[arc.id] = arc
        self._current_arc_id = arc.id
        return arc

    def get_current_arc(self) -> PlotArc | None:
        """Get the currently active arc."""
        if self._current_arc_id:
            return self._arcs.get(self._current_arc_id)
        return None

    def get_arc(self, arc_id: str) -> PlotArc | None:
        """Get an arc by ID."""
        return self._arcs.get(arc_id)

    def get_all_arcs(self) -> list[PlotArc]:
        """Get all arcs (completed and active)."""
        return list(self._arcs.values())

    def advance_arc(self, arc_id: str | None = None) -> dict[str, Any]:
        """Advance the specified (or current) arc to its next phase.

        Returns dict with old/new phase info.
        """
        arc = self.get_arc(arc_id) if arc_id else self.get_current_arc()
        if not arc:
            return {"error": "No active arc found"}

        old_phase = arc.phase
        new_phase = arc.advance_phase()

        return {
            "arc_id": arc.id,
            "name": arc.name,
            "old_phase": old_phase.value,
            "new_phase": new_phase.value,
            "completed": arc.completed,
        }

    # ── Foreshadowing ─────────────────────────────────────────────

    def add_foreshadow(
        self,
        description: str,
        clue_type: str = "foreshadow",
        expected_tick_range: tuple[int, int] | None = None,
        related_characters: list[str] | None = None,
    ) -> str:
        """Add a foreshadowed clue."""
        return self._foreshadow.add(description, clue_type, expected_tick_range, related_characters)

    def resolve_foreshadow(self, clue_id: str, tick: int, resolution: str = "") -> bool:
        """Mark a clue as resolved."""
        return self._foreshadow.check_resolved(clue_id, tick, resolution)

    def get_pending_foreshadows(self) -> list[dict[str, Any]]:
        """Get all unresolved clues."""
        return self._foreshadow.get_pending()

    def get_all_foreshadows(self) -> list[dict[str, Any]]:
        """Get all foreshadowed clues (resolved + pending)."""
        return self._foreshadow.get_all()

    # ── Detection and push ────────────────────────────────────────

    async def analyse_and_push(
        self,
        world_id: str,
        events: list[dict],
        total_events: int,
        characters: list[dict],
        current_tick: int,
    ) -> dict[str, Any]:
        """Run the full detection + push pipeline.

        Returns analysis results + injected push events (if any).
        """
        arc = self.get_current_arc()
        if not arc:
            # Auto-create a default arc if none exists
            arc = self.start_arc("主线故事", "世界的主线叙事弧", start_tick=current_tick)

        # 1. Analyse current state
        analysis = PlotDetector.analyse(arc, events, total_events, characters)

        # 2. Check if push is needed
        push_events: list[dict] = []
        if PlotPusher.needs_push(arc, events, current_tick):
            push = await PlotPusher.generate_push_event(arc)
            if push:
                push_events.append(push)
                analysis["push_injected"] = True
                analysis["push_event"] = push

        analysis["arc"] = arc.to_dict()
        analysis["pending_foreshadows"] = len(self.get_pending_foreshadows())

        return analysis

    def get_state(self) -> dict[str, Any]:
        """Get full plot state summary."""
        arc = self.get_current_arc()
        return {
            "current_arc": arc.to_dict() if arc else None,
            "arcs": [a.to_dict() for a in self._arcs.values()],
            "pending_foreshadows": self._foreshadow.get_pending(),
            "resolved_foreshadows": self._foreshadow.get_resolved(),
        }
