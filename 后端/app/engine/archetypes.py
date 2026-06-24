"""角色原型预设 — OCEAN 人格 + 核心价值观/恐惧/欲望/说话风格。

提供 5 种经典角色原型的一键加载配置。
用于 WorldBuilder 和 CharacterCreator 的角色快速创建。
"""

ARCHETYPES = {
    "hero": {
        "label": "英雄",
        "desc": "正义感强，勇于牺牲，领导力",
        "openness": 0.75,
        "conscientiousness": 0.90,
        "extraversion": 0.75,
        "agreeableness": 0.75,
        "neuroticism": 0.30,
        "core_values": ["正义", "保护弱者", "自我牺牲"],
        "core_fears": ["无法保护重要的人"],
        "core_desires": ["被认可", "实现使命"],
        "speech_style": "果断坚定，偶尔激昂",
        "title_hint": "流浪的骑士",
    },
    "villain": {
        "label": "反派",
        "desc": "自我中心，执着目标，善于操纵",
        "openness": 0.90,
        "conscientiousness": 0.90,
        "extraversion": 0.50,
        "agreeableness": 0.10,
        "neuroticism": 0.75,
        "core_values": ["权力", "秩序（自己的秩序）"],
        "core_fears": ["失去控制", "被遗忘"],
        "core_desires": ["统治", "证明自己"],
        "speech_style": "冷静优雅，暗藏威胁",
        "title_hint": "暗影中的谋士",
    },
    "sage": {
        "label": "智者",
        "desc": "好奇心强，理性客观，深谋远虑",
        "openness": 0.95,
        "conscientiousness": 0.60,
        "extraversion": 0.30,
        "agreeableness": 0.55,
        "neuroticism": 0.20,
        "core_values": ["知识", "真相", "智慧"],
        "core_fears": ["无知", "被蒙蔽"],
        "core_desires": ["理解万物", "传承知识"],
        "speech_style": "谨慎周密，引经据典",
        "title_hint": "隐居的学者",
    },
    "jester": {
        "label": "小丑/反叛者",
        "desc": "幽默锋利，反叛常规，看穿虚伪",
        "openness": 0.80,
        "conscientiousness": 0.25,
        "extraversion": 0.90,
        "agreeableness": 0.25,
        "neuroticism": 0.50,
        "core_values": ["自由", "真实（哪怕是丑陋的真实）"],
        "core_fears": ["无聊", "被忽视"],
        "core_desires": ["纯粹的快乐", "打破伪装"],
        "speech_style": "诙谐讽刺，话中带刺",
        "title_hint": "流浪的艺人",
    },
    "commoner": {
        "label": "普通人",
        "desc": "平凡真实，渴望幸福，不喜冲突",
        "openness": 0.50,
        "conscientiousness": 0.55,
        "extraversion": 0.45,
        "agreeableness": 0.70,
        "neuroticism": 0.45,
        "core_values": ["平安", "家庭", "稳定"],
        "core_fears": ["失去日常", "意外变故"],
        "core_desires": ["幸福", "被接纳"],
        "speech_style": "朴实自然",
        "title_hint": "小镇的居民",
    },
}


def get_archetypes() -> list[dict]:
    """返回所有原型供前端选择。"""
    return [
        {
            "value": key,
            "label": data["label"],
            "desc": data["desc"],
        }
        for key, data in ARCHETYPES.items()
    ]


def apply_archetype(archetype_key: str, base: dict | None = None) -> dict:
    """将原型预设覆盖到基础角色数据上。

    返回一个 dict，可直接用于 Character 创建。
    """
    preset = ARCHETYPES.get(archetype_key)
    if not preset:
        return base or {}

    result = base.copy() if base else {}
    for field in [
        "openness", "conscientiousness", "extraversion",
        "agreeableness", "neuroticism",
        "core_values", "core_fears", "core_desires",
        "speech_style",
    ]:
        result[field] = preset[field]

    result["role_archetype"] = archetype_key
    if preset.get("title_hint") and not result.get("title"):
        result["title"] = preset["title_hint"]

    return result


def get_archetype_label(key: str) -> str:
    """返回原型的中文标签。"""
    preset = ARCHETYPES.get(key)
    return preset["label"] if preset else key
