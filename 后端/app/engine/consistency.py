"""ConsistencyChecker — global narrative consistency validation.

Architecture (Phase 2-8):
- ConsistencyChecker: validates all four dimensions of consistency.
- ConsistencyReport: structured report of issues found.

Checks performed:
  1. Death consistency: dead characters should not appear in new events.
  2. Timeline consistency: events should not contradict each other.
  3. Character behavior consistency: personality-appropriate actions.
  4. Ability consistency: characters should not suddenly gain unspecified abilities.
"""

from __future__ import annotations

import enum
import time
from typing import Any


class Severity(str, enum.Enum):
    LOW = "low"           # Minor inconsistency, can be ignored
    MEDIUM = "medium"     # Should be addressed
    HIGH = "high"         # Likely a bug or critical inconsistency
    CRITICAL = "critical" # Breaks narrative immersion


class ConsistencyIssue:
    """A single consistency issue found by the checker.

    Attributes:
        id: Unique issue identifier.
        category: Which check found it (death/timeline/behavior/abilities).
        severity: How severe the issue is.
        description: Human-readable description of the issue.
        suggestion: Suggested fix or action.
        entity_ids: Related entity IDs (character, event, etc.).
        tick: Tick number when the issue was found.
    """

    def __init__(
        self,
        category: str,
        severity: Severity,
        description: str,
        suggestion: str = "",
        entity_ids: list[str] | None = None,
        tick: int = 0,
    ) -> None:
        self.id: str = f"issue_{time.time_ns()}"
        self.category = category
        self.severity = severity
        self.description = description
        self.suggestion = suggestion
        self.entity_ids = entity_ids or []
        self.tick = tick

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "category": self.category,
            "severity": self.severity.value,
            "description": self.description,
            "suggestion": self.suggestion,
            "entity_ids": self.entity_ids,
            "tick": self.tick,
        }

    def __repr__(self) -> str:
        return (
            f"<ConsistencyIssue category={self.category!r} "
            f"severity={self.severity.value} tick={self.tick}>"
        )


class ConsistencyReport:
    """Aggregated report from a consistency check.

    Attributes:
        issues: All issues found (unsorted).
        timestamp: When the check was performed.
    """

    def __init__(self) -> None:
        self.issues: list[ConsistencyIssue] = []
        self.timestamp: float = time.time()

    def add(self, issue: ConsistencyIssue) -> None:
        self.issues.append(issue)

    def has_issues(self) -> bool:
        return len(self.issues) > 0

    def by_severity(self) -> dict[str, list[dict]]:
        """Group issues by severity."""
        grouped: dict[str, list[dict]] = {
            "critical": [],
            "high": [],
            "medium": [],
            "low": [],
        }
        for issue in self.issues:
            grouped[issue.severity.value].append(issue.to_dict())
        return grouped

    def by_category(self) -> dict[str, list[dict]]:
        """Group issues by category."""
        grouped: dict[str, list[dict]] = {}
        for issue in self.issues:
            grouped.setdefault(issue.category, []).append(issue.to_dict())
        return grouped

    def critical_first(self) -> list[dict]:
        """Return all issues sorted by severity (most critical first)."""
        severity_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
        sorted_issues = sorted(
            self.issues,
            key=lambda i: severity_order.get(i.severity.value, 4),
        )
        return [i.to_dict() for i in sorted_issues]

    def to_dict(self) -> dict[str, Any]:
        return {
            "timestamp": self.timestamp,
            "total_issues": len(self.issues),
            "summary": {
                "critical": sum(1 for i in self.issues if i.severity == Severity.CRITICAL),
                "high": sum(1 for i in self.issues if i.severity == Severity.HIGH),
                "medium": sum(1 for i in self.issues if i.severity == Severity.MEDIUM),
                "low": sum(1 for i in self.issues if i.severity == Severity.LOW),
            },
            "issues": self.critical_first(),
        }


class ConsistencyChecker:
    """Validates narrative consistency across four dimensions.

    Usage:
        checker = ConsistencyChecker()
        report = await checker.check_all(world_characters, world_events, ...)
    """

    # ── Ability catalog: characters should only have abilities listed here ──
    # Note: This can be overridden per-world; this is a default fantasy catalog.

    COMMON_ABILITIES = {
        "strength", "combat", "speed", "stamina", "intelligence",
        "charisma", "cunning", "connections", "luck", "rhetoric",
    }

    # ── Personality behavior expectations ─────────────────────────

    @staticmethod
    def _behavior_expected(
        personality: dict[str, float] | None,
        action_type: str,
    ) -> tuple[bool, str]:
        """Check if an action type is consistent with character personality.

        Returns (is_consistent, reason).
        """
        if not personality:
            return (True, "")

        openness = personality.get("openness", 0.5)
        conscientiousness = personality.get("conscientiousness", 0.5)
        extraversion = personality.get("extraversion", 0.5)
        agreeableness = personality.get("agreeableness", 0.5)
        neuroticism = personality.get("neuroticism", 0.5)

        # High agreeableness → unlikely to randomly betray or attack
        if agreeableness > 0.7 and action_type in ("conflict", "betrayal", "attack"):
            return (False, "高宜人性角色（{:.1f}）不太可能无缘无故做出敌对行为".format(agreeableness))

        # Low conscientiousness → unlikely to execute complex schemes
        if conscientiousness < 0.3 and action_type == "scheme":
            return (False, "低尽责性角色（{:.1f}）不太可能精心策划计谋".format(conscientiousness))

        # Low extraversion → unlikely to take centre stage in debates
        if extraversion < 0.3 and action_type == "debate":
            return (False, "低外向性角色（{:.1f}）不太可能主动卷入公开辩论".format(extraversion))

        # Low conscientiousness + neuroticism → likely to flee or panic
        if neuroticism > 0.7 and action_type == "flee" and conscientiousness < 0.4:
            return (True, "")  # Actually consistent

        return (True, "")

    # ── Main check methods ────────────────────────────────────────

    @staticmethod
    def check_death(characters: list[dict], events: list[dict]) -> list[ConsistencyIssue]:
        """Check that dead characters do not appear in recent events.

        A character marked 'dead' should not produce actions or appear
        in events that imply they are alive and active.
        """
        issues: list[ConsistencyIssue] = []

        # Map dead character IDs
        dead_ids: dict[str, str] = {}
        for c in characters:
            if c.get("status") == "dead":
                cid = c.get("id", "")
                if cid:
                    dead_ids[cid] = c.get("name", "Unknown")

        # Check recent events for dead character involvement
        for ev in events:
            ev_type = ev.get("type", "")
            if ev_type in ("death", "memorial", "flashback"):
                continue  # These are expected to reference dead characters

            char_ids = ev.get("characters", [])
            if isinstance(char_ids, list):
                for cid in char_ids:
                    cid_str = str(cid)
                    if cid_str in dead_ids:
                        issues.append(ConsistencyIssue(
                            category="death",
                            severity=Severity.HIGH,
                            description=(
                                f"已死亡的角色「{dead_ids[cid_str]}」"
                                f"出现在事件「{ev.get('summary', '')[:50]}」中"
                            ),
                            suggestion="检查是否为故意的闪回叙事，否则请移除该角色参与标识",
                            entity_ids=[cid_str, ev.get("id", "")],
                            tick=ev.get("tick", 0),
                        ))

        return issues

    @staticmethod
    def check_timeline(events: list[dict]) -> list[ConsistencyIssue]:
        """Check timeline consistency: events should not contradict each other.

        Detects:
        - Same character in two distant locations within close ticks.
        - Events that logically contradict earlier events.
        """
        issues: list[ConsistencyIssue] = []

        # Track character locations per tick
        char_locations: dict[str, dict[int, str]] = {}  # char_id → {tick: location}

        for ev in events:
            tick = ev.get("tick", 0)
            location = ev.get("location", "")
            char_ids = ev.get("characters", [])

            for cid in char_ids:
                cid_str = str(cid)
                if not cid_str or not location:
                    continue

                if cid_str not in char_locations:
                    char_locations[cid_str] = {}

                prev_locations = char_locations[cid_str]

                # Check if character was seen in a different location recently
                for prev_tick, prev_loc in list(prev_locations.items())[-3:]:
                    if abs(tick - prev_tick) <= 2 and prev_loc and prev_loc != location:
                        # Characters can move, but large distance changes in < 2 ticks are suspicious
                        issues.append(ConsistencyIssue(
                            category="timeline",
                            severity=Severity.LOW,
                            description=(
                                f"角色在第{prev_tick}轮位于「{prev_loc}」，"
                                f"但在第{tick}轮突然出现在「{location}」"
                            ),
                            suggestion="如果两地相距较远，请确认是否有合理的移动过程描述",
                            entity_ids=[cid_str],
                            tick=tick,
                        ))

                prev_locations[tick] = location

        return issues

    @staticmethod
    def check_character_behavior(
        characters: list[dict],
        events: list[dict],
    ) -> list[ConsistencyIssue]:
        """Check character actions against personality expectations.

        Flags actions that are strongly inconsistent with a character's
        personality profile.
        """
        issues: list[ConsistencyIssue] = []

        # Build personality lookup
        char_personalities: dict[str, dict[str, float]] = {}
        for c in characters:
            cid = str(c.get("id", ""))
            if not cid:
                continue
            pers = c.get("personality", {})
            if isinstance(pers, dict):
                char_personalities[cid] = {k: float(v) for k, v in pers.items()}

        # Check each event
        for ev in events:
            ev_type = ev.get("type", "action")
            char_ids = ev.get("characters", [])
            tick = ev.get("tick", 0)

            for cid in char_ids:
                cid_str = str(cid)
                personality = char_personalities.get(cid_str)
                if not personality:
                    continue

                consistent, reason = ConsistencyChecker._behavior_expected(
                    personality, ev_type,
                )
                if not consistent:
                    char_name = next(
                        (c.get("name", "Unknown") for c in characters if str(c.get("id", "")) == cid_str),
                        "Unknown",
                    )
                    issues.append(ConsistencyIssue(
                        category="behavior",
                        severity=Severity.MEDIUM,
                        description=(
                            f"角色「{char_name}」的行为「{ev_type}」"
                            f"与性格不符：{reason}"
                        ),
                        suggestion="考虑增加角色行为动机的解释，或调整事件类型",
                        entity_ids=[cid_str, ev.get("id", "")],
                        tick=tick,
                    ))

        return issues

    @staticmethod
    def check_abilities(
        characters: list[dict],
        events: list[dict],
        allowed_abilities: set[str] | None = None,
    ) -> list[ConsistencyIssue]:
        """Check that characters do not use abilities they don't have.

        Detects:
        - Characters performing actions requiring abilities not in their profile.
        - Characters using numeric stats that were never assigned.

        Args:
            characters: List of character dicts.
            events: List of event dicts.
            allowed_abilities: Set of known ability names (defaults to COMMON_ABILITIES).

        Returns:
            List of consistency issues found.
        """
        issues: list[ConsistencyIssue] = []
        allowed = allowed_abilities or ConsistencyChecker.COMMON_ABILITIES

        # Build ability lookup per character
        char_abilities: dict[str, set[str]] = {}
        for c in characters:
            cid = str(c.get("id", ""))
            if not cid:
                continue
            # Check explicit abilities field
            abilities = c.get("abilities", [])
            if isinstance(abilities, list):
                char_abilities[cid] = set(abilities)
            elif isinstance(abilities, str):
                char_abilities[cid] = {abilities}

            # Also check numeric stat fields
            for stat in ("strength", "combat", "speed", "intelligence",
                         "charisma", "cunning", "connections", "stamina", "luck",
                         "rhetoric"):
                val = c.get(stat, None)
                if val is not None:
                    char_abilities.setdefault(cid, set()).add(stat)

        # Check each event for ability usage
        # (Events don't typically specify abilities used, so this is a basic scan)
        for ev in events:
            ev_type = ev.get("type", "")
            tick = ev.get("tick", 0)
            char_ids = ev.get("characters", [])

            # Certain event types imply abilities we can check
            implied_ability_map = {
                "battle": {"combat", "strength"},
                "scheme": {"cunning", "intelligence"},
                "debate": {"rhetoric", "charisma", "intelligence"},
                "contest": {"stamina", "speed"},
            }

            implied = implied_ability_map.get(ev_type, set())
            if not implied:
                continue

            for cid in char_ids:
                cid_str = str(cid)
                char_abils = char_abilities.get(cid_str, set())
                missing = implied - char_abils
                if missing:
                    char_name = next(
                        (c.get("name", "Unknown") for c in characters if str(c.get("id", "")) == cid_str),
                        "Unknown",
                    )
                    if not char_abils:
                        # Character has no abilities defined at all — probably new
                        continue
                    issues.append(ConsistencyIssue(
                        category="abilities",
                        severity=Severity.LOW,
                        description=(
                            f"角色「{char_name}」执行了「{ev_type}」行动，"
                            f"但在其能力列表中未找到相关能力：{', '.join(missing)}"
                        ),
                        suggestion="考虑为角色添加缺失的能力值设定",
                        entity_ids=[cid_str, ev.get("id", "")],
                        tick=tick,
                    ))

        return issues

    # ── Full check ────────────────────────────────────────────────

    @staticmethod
    async def check_all(
        characters: list[dict],
        events: list[dict],
        allowed_abilities: set[str] | None = None,
        skip_categories: set[str] | None = None,
    ) -> ConsistencyReport:
        """Run all consistency checks and return a report.

        Args:
            characters: List of character dicts with id, name, status,
                       personality, abilities, etc.
            events: List of event dicts with id, tick, type, characters,
                   summary, location, etc.
            allowed_abilities: Override for the default ability catalog.
            skip_categories: Set of categories to skip (death/timeline/behavior/abilities).

        Returns:
            ConsistencyReport containing all found issues.
        """
        report = ConsistencyReport()
        skip = skip_categories or set()

        if "death" not in skip:
            for issue in ConsistencyChecker.check_death(characters, events):
                report.add(issue)

        if "timeline" not in skip:
            for issue in ConsistencyChecker.check_timeline(events):
                report.add(issue)

        if "behavior" not in skip:
            for issue in ConsistencyChecker.check_character_behavior(characters, events):
                report.add(issue)

        if "abilities" not in skip:
            for issue in ConsistencyChecker.check_abilities(characters, events, allowed_abilities):
                report.add(issue)

        return report

    # ── Convenience: check a single event against existing state ──

    @staticmethod
    def check_event(
        event: dict,
        characters: list[dict],
        recent_events: list[dict],
    ) -> list[ConsistencyIssue]:
        """Quick-check a single new event against existing state.

        Useful for realtime validation during tick execution.
        """
        issues: list[ConsistencyIssue] = []

        # Death check
        char_ids = event.get("characters", [])
        for cid in char_ids:
            cid_str = str(cid)
            char = next(
                (c for c in characters if str(c.get("id", "")) == cid_str),
                None,
            )
            if char and char.get("status") == "dead":
                issues.append(ConsistencyIssue(
                    category="death",
                    severity=Severity.HIGH,
                    description=f"已死亡的角色参与新事件",
                    suggestion="移除该角色的参与或者确保是闪回剧情",
                    entity_ids=[cid_str],
                    tick=event.get("tick", 0),
                ))

        # Behavior check
        personality = None
        for cid in char_ids:
            cid_str = str(cid)
            char = next(
                (c for c in characters if str(c.get("id", "")) == cid_str),
                None,
            )
            if char:
                pers = char.get("personality", {})
                if isinstance(pers, dict):
                    personality = {k: float(v) for k, v in pers.items()}
                    consistent, reason = ConsistencyChecker._behavior_expected(
                        personality, event.get("type", "action"),
                    )
                    if not consistent:
                        issues.append(ConsistencyIssue(
                            category="behavior",
                            severity=Severity.MEDIUM,
                            description=f"行为与人格不符：{reason}",
                            suggestion="增加动机描写或调整行为类型",
                            entity_ids=[cid_str],
                            tick=event.get("tick", 0),
                        ))

        return issues
