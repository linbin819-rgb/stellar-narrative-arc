"""ConflictSystem — detection, resolution, and fallout of character conflicts.

Conflict types (Phase 2-1):
  - battle:   武力对抗（武力值 + 战斗技能）
  - debate:   辩论对抗（口才 + 智力）
  - scheme:   计谋对抗（智力 + 人脉）
  - contest:  资源争夺（相关能力值）

Flow:
  1. detect()  → 在每轮 Tick 中调用，扫描角色间矛盾
  2. resolve() → 裁决冲突胜负
  3. apply()   → 更新关系值、情感状态、世界状态
"""

from __future__ import annotations

import enum
import random
import uuid
from typing import Any

from app.engine.emotion import EmotionState
from app.engine.orchestrator import EventBus
from app.engine.personality import PersonalityModel
from app.engine.relationship import RelationshipEngine


class ConflictType(str, enum.Enum):
    BATTLE = "battle"     # 武力
    DEBATE = "debate"     # 辩论
    SCHEME = "scheme"     # 计谋
    CONTEST = "contest"   # 资源


# ── Default base stats per conflict type ─────────────────────────────

CONFLICT_BASE_STATS: dict[str, list[str]] = {
    "battle": ["strength", "combat", "speed"],
    "debate": ["intelligence", "charisma", "rhetoric"],
    "scheme": ["intelligence", "cunning", "connections"],
    "contest": ["relevant_skill", "stamina", "luck"],
}


class ConflictResolver:
    """Resolves conflicts between characters using stats + personality + randomness."""

    @staticmethod
    def resolve(
        attacker_stats: dict[str, float],
        defender_stats: dict[str, float],
        conflict_type: ConflictType,
        attacker_personality: PersonalityModel | None = None,
        defender_personality: PersonalityModel | None = None,
    ) -> dict[str, Any]:
        """Resolve a conflict and return the result.

        Returns:
            {
                "winner": "attacker" | "defender" | "draw",
                "margin": float (0-1, how decisive),
                "critical": bool (大成功/大失败),
                "description": str (narrative description),
                "attacker_score": float,
                "defender_score": float,
            }
        """
        relevant_stats = CONFLICT_BASE_STATS.get(conflict_type.value, [])

        # Compute base scores from stats
        atk_score = ConflictResolver._compute_score(attacker_stats, relevant_stats)
        def_score = ConflictResolver._compute_score(defender_stats, relevant_stats)

        # Personality modulation
        if attacker_personality:
            atk_score *= ConflictResolver._personality_mod(attacker_personality, conflict_type, "attacker")
        if defender_personality:
            def_score *= ConflictResolver._personality_mod(defender_personality, conflict_type, "defender")

        # Random factor (luck)
        atk_luck = random.uniform(0.85, 1.15)
        def_luck = random.uniform(0.85, 1.15)

        atk_final = atk_score * atk_luck
        def_final = def_score * def_luck

        # Determine outcome
        margin = abs(atk_final - def_final) / max(atk_final, def_final, 0.01)
        critical = margin > 0.4  # Decisive victory

        if atk_final > def_final:
            winner = "attacker"
            desc = ConflictResolver._describe_outcome(conflict_type, "attacker", critical)
        elif def_final > atk_final:
            winner = "defender"
            desc = ConflictResolver._describe_outcome(conflict_type, "defender", critical)
        else:
            winner = "draw"
            margin = 0.0
            critical = False
            desc = ConflictResolver._describe_outcome(conflict_type, "draw", False)

        return {
            "winner": winner,
            "margin": round(margin, 3),
            "critical": critical,
            "description": desc,
            "attacker_score": round(atk_final, 2),
            "defender_score": round(def_final, 2),
        }

    @staticmethod
    def _compute_score(stats: dict[str, float], relevant: list[str]) -> float:
        """Compute a score from stats for the given conflict type."""
        if not stats:
            return 5.0  # default baseline
        score = 0.0
        count = 0
        for stat in relevant:
            if stat in stats:
                score += float(stats[stat])
                count += 1
        if count == 0:
            return sum(stats.values()) / max(len(stats), 1)  # fallback: average all stats
        return score / count * 10  # scale to 0-10

    @staticmethod
    def _personality_mod(personality: PersonalityModel, conflict_type: ConflictType, role: str) -> float:
        """Personality affects conflict performance."""
        mod = 1.0
        if conflict_type == ConflictType.BATTLE:
            # High extraversion → better in direct confrontation
            mod += (getattr(personality, "extraversion", 0.5) - 0.5) * 0.2
            # High neuroticism → worse in battle (trembling hands)
            mod -= (getattr(personality, "neuroticism", 0.5) - 0.5) * 0.15
        elif conflict_type == ConflictType.DEBATE:
            # High openness → better at argumentation
            mod += (getattr(personality, "openness", 0.5) - 0.5) * 0.2
            # High agreeableness → worse at heated debate
            mod -= (getattr(personality, "agreeableness", 0.5) - 0.5) * 0.15
        elif conflict_type == ConflictType.SCHEME:
            # High conscientiousness → better planning
            mod += (getattr(personality, "conscientiousness", 0.5) - 0.5) * 0.2
        return max(0.5, min(1.5, mod))

    @staticmethod
    def _describe_outcome(conflict_type: ConflictType, winner: str, critical: bool) -> str:
        """Generate a brief narrative description of the outcome."""
        templates = {
            "battle": {
                "attacker": ["以压倒性优势击败了对手", "经过激战获得了胜利", "一招制敌，干净利落"],
                "defender": ["顽强防守后反击成功", "在劣势中反败为胜", "巧妙的防守反击击败了对手"],
                "draw": ["双方势均力敌，难分胜负", "激战数百回合不分上下", "各自负伤退场"],
            },
            "debate": {
                "attacker": ["用无可辩驳的逻辑说服了众人", "言辞犀利，驳得对手哑口无言", "引经据典，完胜对手"],
                "defender": ["沉着应对，一一驳回了对方的论点", "用事实和逻辑反击了对方的质疑", "在辩论中逐渐占据上风"],
                "draw": ["双方各执一词，谁也说服不了谁", "辩论激烈但未分胜负"],
            },
            "scheme": {
                "attacker": ["计谋得逞，对手落入圈套", "运筹帷幄，成功算计了对手", "连环计步步紧逼，对手措手不及"],
                "defender": ["识破了对方的计谋并反将一军", "将计就计，让对手自食其果", "早已料到这一步，早已布下后手"],
                "draw": ["双方计谋相抵，谁也没占到便宜", "都在对方的算计之中，局面陷入僵持"],
            },
            "contest": {
                "attacker": ["成功夺得了目标资源", "在竞争中脱颖而出", "凭借实力赢得了胜利"],
                "defender": ["守住了自己的资源", "在竞争中后来居上", "保住了自己的优势地位"],
                "draw": ["双方各得所需，平分秋色", "资源被第三方渔翁得利"],
            },
        }
        tpl = templates.get(conflict_type.value, templates["battle"])
        opts = tpl.get(winner, tpl.get("draw", ["不分胜负"]))
        desc = random.choice(opts)
        if critical:
            return f"{desc}（决定性胜利）"
        return desc


class ConflictDetector:
    """Scans for potential conflicts between characters."""

    @staticmethod
    def detect_potential_conflicts(
        characters: list[dict],
        relationships: dict[tuple[str, str], float],
    ) -> list[dict]:
        """Detect potential conflicts based on character relationships and proximity.

        Args:
            characters: List of character dicts with id, name, personality, location, goals
            relationships: Dict of (char_a, char_b) → affinity value

        Returns:
            List of potential conflict dicts:
            [{char_a, char_b, type, reason, severity}]
        """
        conflicts = []

        for i, ca in enumerate(characters):
            for j, cb in enumerate(characters):
                if j <= i:
                    continue
                ca_id = ca.get("id", "")
                cb_id = cb.get("id", "")
                if not ca_id or not cb_id:
                    continue

                # Check relationship-based conflicts
                aff = relationships.get((ca_id, cb_id), 0.0)
                if aff is None:
                    aff = relationships.get((cb_id, ca_id), 0.0)

                # Enmity: negative affinity → potential conflict
                if aff < -0.3:
                    conflicts.append({
                        "char_a": ca_id,
                        "char_a_name": ca.get("name", ""),
                        "char_b": cb_id,
                        "char_b_name": cb.get("name", ""),
                        "type": ConflictType.BATTLE.value if aff < -0.6 else ConflictType.DEBATE.value,
                        "reason": f"长期敌对关系（好感度{aff:.1f}）",
                        "severity": min(10, max(1, int(abs(aff) * 10))),
                    })

                # Same location + opposing personality types → debate
                if ca.get("location") and ca.get("location") == cb.get("location"):
                    ca_extra = _get_personality_trait(ca, "extraversion", 0.5)
                    cb_extra = _get_personality_trait(cb, "extraversion", 0.5)
                    if abs(ca_extra - cb_extra) > 0.6:
                        conflicts.append({
                            "char_a": ca_id,
                            "char_a_name": ca.get("name", ""),
                            "char_b": cb_id,
                            "char_b_name": cb.get("name", ""),
                            "type": ConflictType.DEBATE.value,
                            "reason": "性格不合，同处一地容易产生摩擦",
                            "severity": 3,
                        })

        # Deduplicate and sort by severity
        seen = set()
        unique = []
        for c in sorted(conflicts, key=lambda x: x["severity"], reverse=True):
            key = (c["char_a"], c["char_b"], c["type"])
            if key not in seen:
                seen.add(key)
                unique.append(c)

        return unique[:5]  # Max 5 conflicts per tick


def _get_personality_trait(char: dict, trait: str, default: float) -> float:
    """Safely extract a personality trait from a character dict."""
    personality = char.get("personality", {})
    if isinstance(personality, dict):
        return float(personality.get(trait, default))
    return default


class ConflictManager:
    """High-level manager: detect → LLM narrate → resolve → apply fallout."""

    def __init__(
        self,
        event_bus: EventBus | None = None,
        relationship_engine: RelationshipEngine | None = None,
    ) -> None:
        self._event_bus = event_bus
        self._relationships = relationship_engine or RelationshipEngine()
        self._detector = ConflictDetector()
        self._resolver = ConflictResolver()

    async def process_tick(
        self,
        world_id: str,
        characters: list[dict],
        relationship_map: dict[tuple[str, str], float],
        emotion_map: dict[str, EmotionState],
    ) -> list[dict]:
        """Full conflict pipeline for one tick.

        Steps:
        1. Detect potential conflicts
        2. For each detected conflict, compute stats and resolve
        3. Apply emotional and relational fallout
        4. Return list of conflict events
        """
        # 1. Detect
        potentials = self._detector.detect_potential_conflicts(characters, relationship_map)
        if not potentials:
            return []

        # Build stats lookup
        char_stats: dict[str, dict[str, float]] = {}
        char_personalities: dict[str, PersonalityModel] = {}
        for c in characters:
            cid = c.get("id", "")
            char_stats[cid] = {
                "strength": float(c.get("strength", 5)),
                "combat": float(c.get("combat", 5)),
                "speed": float(c.get("speed", 5)),
                "intelligence": float(c.get("intelligence", 5)),
                "charisma": float(c.get("charisma", 5)),
                "cunning": float(c.get("cunning", 5)),
                "connections": float(c.get("connections", 5)),
                "stamina": float(c.get("stamina", 5)),
                "luck": float(c.get("luck", 5)),
            }
            pers = c.get("personality", {})
            if isinstance(pers, dict):
                char_personalities[cid] = PersonalityModel(
                    openness=float(pers.get("openness", 0.5)),
                    conscientiousness=float(pers.get("conscientiousness", 0.5)),
                    extraversion=float(pers.get("extraversion", 0.5)),
                    agreeableness=float(pers.get("agreeableness", 0.5)),
                    neuroticism=float(pers.get("neuroticism", 0.5)),
                )

        results = []
        for pot in potentials:
            # 2. Resolve
            result = self._resolver.resolve(
                attacker_stats=char_stats.get(pot["char_a"], {}),
                defender_stats=char_stats.get(pot["char_b"], {}),
                conflict_type=ConflictType(pot["type"]),
                attacker_personality=char_personalities.get(pot["char_a"]),
                defender_personality=char_personalities.get(pot["char_b"]),
            )

            conflict_event = {
                "conflict_id": str(uuid.uuid4()),
                "type": pot["type"],
                "char_a": pot["char_a"],
                "char_a_name": pot["char_a_name"],
                "char_b": pot["char_b"],
                "char_b_name": pot["char_b_name"],
                "reason": pot["reason"],
                "severity": pot["severity"],
                **result,
            }
            results.append(conflict_event)

            # 3. Apply fallout
            # Emotional impact
            for cid in (pot["char_a"], pot["char_b"]):
                if cid in emotion_map:
                    outcome = "victory" if (
                        (result["winner"] == "attacker" and cid == pot["char_a"]) or
                        (result["winner"] == "defender" and cid == pot["char_b"])
                    ) else "loss"
                    emotion_map[cid].apply_event(
                        event_type=outcome,
                        importance=pot["severity"],
                        trigger=result["description"],
                        target_character=pot["char_a_name"] if cid == pot["char_b"] else pot["char_b_name"],
                    )

            # Relationship impact
            aff_delta = -0.1 * pot["severity"]
            if self._relationships:
                old_aff = self._relationships.get_affinity(pot["char_a"], pot["char_b"])
                self._relationships.apply_event(pot["char_a"], pot["char_b"], "conflict", pot["severity"])
                new_aff = self._relationships.get_affinity(pot["char_a"], pot["char_b"])

                # Emit relationship change event
                if self._event_bus:
                    await self._event_bus.emit("relationship_change", {
                        "world_id": world_id,
                        "character_a": pot["char_a"],
                        "character_b": pot["char_b"],
                        "affinity_before": old_aff,
                        "affinity_after": new_aff,
                        "delta": new_aff - old_aff,
                        "reason": f"冲突：{result['description']}",
                    })

            # Emit conflict event
            if self._event_bus:
                await self._event_bus.emit("conflict", {
                    "world_id": world_id,
                    **conflict_event,
                })

        return results
