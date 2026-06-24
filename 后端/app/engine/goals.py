"""GoalSystem — long-term goals, plan generation, and dynamic adjustment.

Architecture (Phase 2-2):
- GoalTree:    hierarchical goal structure (ultimate → mid → short).
- GoalNode:    single goal with type (ultimate/mid/short), progress, secret flag.
- GoalGenerator: LLM-based or template-based generation of goals from personality + backstory.
- Secret goals: hidden objectives that shape character behavior without explicit visibility.
"""

from __future__ import annotations

import enum
import random
import uuid
from typing import Any

from app.config import settings
from app.llm.client import LLMClient


class GoalType(str, enum.Enum):
    ULTIMATE = "ultimate"   # 终极野心
    MID = "mid"             # 阶段目标
    SHORT = "short"         # 当前行动


class GoalNode:
    """A single goal node in the hierarchy.

    Attributes:
        id: Unique identifier.
        title: Short title of the goal.
        description: Detailed description.
        type: Level in the hierarchy (ultimate / mid / short).
        progress: Completion progress 0-100.
        secret: If True, this goal is hidden from other characters.
        parent_id: ID of the parent goal (None for ultimate).
        children: List of child goal IDs.
        blocked: If True, this goal has encountered obstacles.
        created_at: Timestamp of creation.
    """

    def __init__(
        self,
        title: str,
        description: str = "",
        goal_type: GoalType = GoalType.SHORT,
        progress: int = 0,
        secret: bool = False,
        parent_id: str | None = None,
    ) -> None:
        self.id: str = str(uuid.uuid4())
        self.title = title
        self.description = description
        self.type = goal_type
        self.progress = max(0, min(100, progress))
        self.secret = secret
        self.parent_id = parent_id
        self.children: list[str] = []
        self.blocked = False
        self.created_at: float = __import__("time").time()

    def to_dict(self) -> dict[str, Any]:
        """Serialize to API-friendly dict."""
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "type": self.type.value,
            "progress": self.progress,
            "secret": self.secret,
            "parent_id": self.parent_id,
            "children": self.children,
            "blocked": self.blocked,
            "created_at": self.created_at,
        }

    def advance(self, amount: int = 10) -> int:
        """Advance progress by given amount. Returns new progress value."""
        self.progress = min(100, self.progress + amount)
        return self.progress

    def set_blocked(self, blocked: bool = True) -> None:
        """Mark this goal as blocked (encountered obstacles)."""
        self.blocked = blocked

    def __repr__(self) -> str:
        return f"<GoalNode id={self.id[:8]!r} type={self.type.value} progress={self.progress} blocked={self.blocked}>"


class GoalTree:
    """A character's complete goal tree.

    Maintains the hierarchy and provides query methods.
    """

    def __init__(self, character_id: str, character_name: str = "") -> None:
        self.character_id = character_id
        self.character_name = character_name
        self._goals: dict[str, GoalNode] = {}
        self._root_ids: list[str] = []  # Ultimate goal IDs (roots)

    # ── Mutators ──────────────────────────────────────────────────

    def add_goal(
        self,
        title: str,
        description: str = "",
        goal_type: GoalType = GoalType.SHORT,
        secret: bool = False,
        parent_id: str | None = None,
    ) -> GoalNode:
        """Add a new goal node to the tree.

        Args:
            title: Short goal title.
            description: Detailed description.
            goal_type: Level in the hierarchy.
            secret: Hidden from other characters.
            parent_id: Parent goal ID (None for ultimate).

        Returns:
            The created GoalNode.
        """
        node = GoalNode(
            title=title,
            description=description,
            goal_type=goal_type,
            secret=secret,
            parent_id=parent_id,
        )
        self._goals[node.id] = node

        if parent_id and parent_id in self._goals:
            self._goals[parent_id].children.append(node.id)

        if node.type == GoalType.ULTIMATE:
            self._root_ids.append(node.id)

        return node

    def get_goal(self, goal_id: str) -> GoalNode | None:
        """Get a goal by ID."""
        return self._goals.get(goal_id)

    def remove_goal(self, goal_id: str) -> bool:
        """Remove a goal and its children. Returns True if found."""
        node = self._goals.get(goal_id)
        if not node:
            return False

        # Remove children recursively
        for child_id in node.children:
            self.remove_goal(child_id)

        # Remove from parent's children list
        if node.parent_id and node.parent_id in self._goals:
            parent = self._goals[node.parent_id]
            if goal_id in parent.children:
                parent.children.remove(goal_id)

        # Remove from root list
        if goal_id in self._root_ids:
            self._root_ids.remove(goal_id)

        del self._goals[goal_id]
        return True

    def advance_goal(self, goal_id: str, amount: int = 10) -> dict[str, Any] | None:
        """Advance progress on a goal. Returns updated goal dict or None if not found.

        If the goal reaches 100% after advancement, attempts to auto-advance
        to the next sibling goal (parent's next child).
        """
        node = self._goals.get(goal_id)
        if not node:
            return None

        old_progress = node.progress
        new_progress = node.advance(amount)
        completed = old_progress < 100 and new_progress >= 100

        result = node.to_dict()
        result["completed"] = completed

        # If completed and has parent, suggest advancing parent's progress
        if completed and node.parent_id:
            parent = self._goals.get(node.parent_id)
            if parent:
                result["parent_completed"] = parent.progress >= 100

        return result

    def get_active_goal(self) -> GoalNode | None:
        """Get the current active goal (first non-completed short-term goal).

        Walks the tree to find the highest-priority in-progress short goal.
        """
        for root_id in self._root_ids:
            result = self._dfs_first_active(root_id)
            if result:
                return result
        return None

    def _dfs_first_active(self, node_id: str) -> GoalNode | None:
        """Depth-first search for first non-completed goal starting from node_id."""
        node = self._goals.get(node_id)
        if not node:
            return None

        # Check children first (prefer more granular goals)
        for child_id in node.children:
            result = self._dfs_first_active(child_id)
            if result:
                return result

        # If this goal is active (in progress), return it
        if node.progress < 100 and not node.blocked:
            return node

        return None

    def get_blocked_goals(self) -> list[GoalNode]:
        """Get all goals that are currently blocked."""
        return [g for g in self._goals.values() if g.blocked]

    def get_secret_goals(self) -> list[GoalNode]:
        """Get all secret goals."""
        return [g for g in self._goals.values() if g.secret]

    def get_all(self) -> list[dict[str, Any]]:
        """Get the full goal tree as a flat list of dicts."""
        return [g.to_dict() for g in self._goals.values()]

    def get_tree(self) -> list[dict[str, Any]]:
        """Get the goal tree as a nested structure."""
        def _build_subtree(node_id: str) -> dict[str, Any] | None:
            node = self._goals.get(node_id)
            if not node:
                return None
            result = node.to_dict()
            result["subgoals"] = []
            for child_id in node.children:
                child_subtree = _build_subtree(child_id)
                if child_subtree:
                    result["subgoals"].append(child_subtree)
            return result

        trees = []
        for root_id in self._root_ids:
            subtree = _build_subtree(root_id)
            if subtree:
                trees.append(subtree)
        return trees

    def to_prompt_text(self) -> str:
        """Format goal tree as prompt text for LLM context."""
        lines: list[str] = []
        for root_id in self._root_ids:
            root = self._goals.get(root_id)
            if not root:
                continue
            secret_mark = " [秘密]" if root.secret else ""
            lines.append(f"◎ {root.title} ({root.progress}%){secret_mark}")
            for child_id in root.children:
                child = self._goals.get(child_id)
                if child:
                    cm = " [秘密]" if child.secret else ""
                    lines.append(f"  ◇ {child.title} ({child.progress}%){cm}")
                    for grandchild_id in child.children:
                        grand = self._goals.get(grandchild_id)
                        if grand:
                            gm = " [秘密]" if grand.secret else ""
                            lines.append(f"    · {grand.title} ({grand.progress}%){gm}")
        return "\n".join(lines) if lines else "暂无目标"


class GoalGenerator:
    """Generate goals for characters based on personality, backstory, and archetype.

    Uses LLM when available, falls back to template-based generation.
    """

    # ── Archetype → typical ultimate goals ─────────────────────────

    ARCHETYPE_GOALS: dict[str, list[dict[str, str]]] = {
        "hero": [
            {"title": "拯救世界", "description": "成为这个世界的关键守护者，抵御一切威胁"},
            {"title": "守护重要之人", "description": "保护身边的人不受伤害"},
            {"title": "实现正义", "description": "让正义伸张，惩治邪恶"},
        ],
        "villain": [
            {"title": "征服世界", "description": "建立自己的统治，让所有人臣服"},
            {"title": "复仇", "description": "向曾经伤害自己的人讨回公道"},
            {"title": "力量至上", "description": "不惜一切代价获取至高力量"},
        ],
        "sage": [
            {"title": "追寻真相", "description": "揭开世界的终极奥秘"},
            {"title": "传承知识", "description": "将毕生所学传授给值得托付的人"},
            {"title": "智慧启迪", "description": "用智慧引导世人走向更好的未来"},
        ],
        "jester": [
            {"title": "寻找快乐", "description": "让世界充满欢笑，打破沉闷的规则"},
            {"title": "自由不羁", "description": "不受任何约束，随心所欲地活着"},
            {"title": "改变规则", "description": "用看似荒诞的方式颠覆陈规"},
        ],
        "commoner": [
            {"title": "安稳生活", "description": "在这个危险的世界里平安地活下去"},
            {"title": "家人幸福", "description": "让家人过上更好的生活"},
            {"title": "证明自己", "description": "向所有人证明自己的价值"},
        ],
    }

    @staticmethod
    async def generate(
        character_name: str,
        archetype: str = "",
        backstory: str = "",
        personality: dict[str, float] | None = None,
        world_context: str = "",
    ) -> GoalTree:
        """Generate a complete goal tree for a character.

        Uses LLM when available, falls back to template-based generation.

        Args:
            character_name: Name of the character.
            archetype: Role archetype (hero/villain/sage/jester/commoner).
            backstory: Character backstory text.
            personality: OCEAN personality traits dict.
            world_context: World description for context.

        Returns:
            A populated GoalTree with generated goals.
        """
        tree = GoalTree(character_id="", character_name=character_name)

        try:
            # Attempt LLM-based generation
            await GoalGenerator._generate_with_llm(
                tree, character_name, archetype, backstory, personality, world_context,
            )
        except Exception:
            # Fallback to template-based generation
            GoalGenerator._generate_template(tree, character_name, archetype, backstory)

        return tree

    @staticmethod
    async def _generate_with_llm(
        tree: GoalTree,
        character_name: str,
        archetype: str,
        backstory: str,
        personality: dict[str, float] | None,
        world_context: str,
    ) -> None:
        """Generate goals via LLM."""

        personality_text = ""
        if personality:
            personality_text = (
                f"开放性{personality.get('openness', 0.5):.1f}、"
                f"尽责性{personality.get('conscientiousness', 0.5):.1f}、"
                f"外向性{personality.get('extraversion', 0.5):.1f}、"
                f"宜人性{personality.get('agreeableness', 0.5):.1f}、"
                f"神经质{personality.get('neuroticism', 0.5):.1f}"
            )

        prompt = f"""你是一名叙事设计师。请为角色「{character_name}」生成完整的目标树。

角色信息：
- 姓名：{character_name}
- 原形：{archetype or '通用'}
- 背景：{backstory or '无'}
- 性格：{personality_text}
- 世界：{world_context[:200] if world_context else '通用奇幻世界'}

要求生成三级目标结构：
1. **终极野心**（1-2个）：角色毕生追求的终极目标
2. **阶段目标**（每个终极目标下1-3个）：为了达成终极野心需要完成的中期目标
3. **当前行动**（每个阶段目标下1-2个）：目前正在做的具体事项

每个目标可以有秘密标志（secret: true），表示角色对外隐藏了这个目标。

输出严格JSON数组（不要markdown代码块）：
[
  {{
    "title": "终极目标标题",
    "description": "详细描述",
    "type": "ultimate",
    "secret": false,
    "subgoals": [
      {{
        "title": "阶段目标标题",
        "description": "详细描述",
        "type": "mid",
        "secret": false,
        "subgoals": [
          {{
            "title": "当前行动标题",
            "description": "详细描述",
            "type": "short",
            "secret": false
          }}
        ]
      }}
    ]
  }}
]
"""

        client = LLMClient(provider=settings.default_llm_provider)
        response = await client.chat(
            messages=[{"role": "user", "content": prompt}],
            temperature=0.8,
            max_tokens=3000,
        )

        response = response.strip()
        if response.startswith("```"):
            response = response.split("\n", 1)[1].rsplit("\n```", 1)[0]

        import json
        data = json.loads(response)

        def _build_subtree(tree: GoalTree, item: dict, parent_id: str | None = None) -> str:
            node = tree.add_goal(
                title=item.get("title", "未命名目标"),
                description=item.get("description", ""),
                goal_type=GoalType(item.get("type", "short")),
                secret=item.get("secret", False),
                parent_id=parent_id,
            )
            for sub in item.get("subgoals", []):
                _build_subtree(tree, sub, node.id)
            return node.id

        for root_item in data:
            _build_subtree(tree, root_item)

    @staticmethod
    def _generate_template(
        tree: GoalTree,
        character_name: str,
        archetype: str,
        backstory: str,
    ) -> None:
        """Fallback template-based goal generation when LLM is unavailable."""
        # Pick ultimate goals from archetype
        ultimate_templates = GoalGenerator.ARCHETYPE_GOALS.get(
            archetype,
            GoalGenerator.ARCHETYPE_GOALS["commoner"],
        )

        # Select 1-2 ultimate goals
        selected_ultimates = random.sample(ultimate_templates, min(2, len(ultimate_templates)))

        for ultimate in selected_ultimates:
            ult_node = tree.add_goal(
                title=ultimate["title"],
                description=ultimate["description"],
                goal_type=GoalType.ULTIMATE,
            )

            # Add 1-3 mid-term goals per ultimate
            mid_goals = GoalGenerator._generate_mid_goals(ultimate["title"])
            for mid in mid_goals:
                mid_node = tree.add_goal(
                    title=mid["title"],
                    description=mid["description"],
                    goal_type=GoalType.MID,
                    parent_id=ult_node.id,
                )

                # Add 1-2 short-term actions per mid goal
                short_goals = GoalGenerator._generate_short_goals(mid["title"])
                for short in short_goals:
                    tree.add_goal(
                        title=short["title"],
                        description=short["description"],
                        goal_type=GoalType.SHORT,
                        parent_id=mid_node.id,
                    )

        # Add a secret goal if archetype supports it
        if archetype in ("villain", "jester", "hero") and random.random() < 0.6:
            tree.add_goal(
                title=GoalGenerator._generate_secret_title(archetype),
                description="一个不能让他人知道的隐藏目标",
                goal_type=GoalType.ULTIMATE,
                secret=True,
            )

    @staticmethod
    def _generate_mid_goals(ultimate_title: str) -> list[dict[str, str]]:
        """Generate mid-term goals for a given ultimate goal."""
        templates = {
            "拯救世界": [
                {"title": "增强实力", "description": "提升自己的战斗能力和知识储备"},
                {"title": "寻找盟友", "description": "结识可靠的伙伴，建立联盟"},
                {"title": "调查威胁", "description": "查明世界面临的真正威胁是什么"},
            ],
            "守护重要之人": [
                {"title": "确保安全", "description": "为重要的人建立一个安全的庇护所"},
                {"title": "了解敌人", "description": "查明威胁来自何方"},
                {"title": "提升警觉", "description": "随时保持警惕，不放过任何可疑动向"},
            ],
            "复仇": [
                {"title": "寻找仇人", "description": "追踪仇人的行踪和下落"},
                {"title": "积蓄力量", "description": "变强，强大到足以复仇"},
                {"title": "布置陷阱", "description": "制定复仇计划，确保万无一失"},
            ],
            "追寻真相": [
                {"title": "收集线索", "description": "从各个渠道收集关键情报"},
                {"title": "解密古物", "description": "解读历史遗物中隐藏的秘密"},
                {"title": "寻找知情者", "description": "找到了解过去真相的人"},
            ],
        }
        return templates.get(ultimate_title, [
            {"title": "收集情报", "description": "搜集相关信息，了解当前局势"},
            {"title": "制定计划", "description": "制定详细的行动方案"},
        ])

    @staticmethod
    def _generate_short_goals(mid_title: str) -> list[dict[str, str]]:
        """Generate short-term goals for a given mid goal."""
        templates = {
            "增强实力": [
                {"title": "每日训练", "description": "每天坚持训练，提升基础能力"},
                {"title": "学习新技能", "description": "掌握一项新的战斗或辅助技能"},
            ],
            "寻找盟友": [
                {"title": "拜访潜在伙伴", "description": "主动接触可能有合作意向的人"},
                {"title": "建立信任", "description": "用实际行动赢得对方的信任"},
            ],
            "调查威胁": [
                {"title": "收集情报", "description": "在各地收集关于威胁的情报"},
                {"title": "勘察地形", "description": "实地勘察关键地点"},
            ],
            "收集情报": [
                {"title": "翻阅档案", "description": "查阅可能相关的历史档案"},
                {"title": "询问当地人", "description": "向本地人打听消息"},
            ],
            "制定计划": [
                {"title": "分析利弊", "description": "仔细分析各种行动方案的优劣"},
                {"title": "准备预案", "description": "为可能的突发情况做准备"},
            ],
        }
        return templates.get(mid_title, [
            {"title": "采取行动", "description": "开始执行当前阶段的计划"},
            {"title": "评估进展", "description": "定期评估目标的达成情况"},
        ])

    @staticmethod
    def _generate_secret_title(archetype: str) -> str:
        """Generate a secret goal title based on archetype."""
        secrets = {
            "hero": ["暗中掌控世界命运", "必要时牺牲少数人", "利用一切可利用的资源"],
            "villain": ["假装改邪归正", "在暗处操控他人", "收集所有人的弱点"],
            "jester": ["颠覆现有秩序", "让人在欢笑中失去警惕"],
        }
        return random.choice(secrets.get(archetype, ["暗中实现自己的目的"]))

    @staticmethod
    def adjust_goal_on_obstacle(goal: GoalNode, obstacle_description: str) -> dict[str, Any]:
        """Adjust a goal when it encounters an obstacle.

        Marks goal as blocked and returns adjustment suggestions.

        Args:
            goal: The blocked goal node.
            obstacle_description: Description of the obstacle.

        Returns:
            Dict with adjustment strategy suggestions.
        """
        goal.set_blocked(True)

        strategies = [
            "寻找替代方案",
            "变通执行方式",
            "暂时搁置，积蓄力量",
            "寻求盟友帮助",
            "改变策略方向",
        ]

        return {
            "goal_id": goal.id,
            "goal_title": goal.title,
            "obstacle": obstacle_description,
            "blocked": True,
            "suggestions": random.sample(strategies, 3),
        }
