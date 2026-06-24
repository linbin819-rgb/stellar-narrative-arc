"""Translator – i18n support with zh-CN and en dictionaries."""

from __future__ import annotations


# ── Translation Dictionaries ──────────────────────────────────────────

_ZH_CN: dict[str, str] = {
    # API 错误消息
    "world.not_found": "世界不存在",
    "character.not_found": "角色不存在",
    "chapter.not_found": "章节不存在",
    "invalid_request": "无效请求",
    "server_error": "服务器内部错误",
    "world.has_characters": "该世界还有角色，请先删除所有角色",
    "world.create.failed": "创建世界失败",
    "character.create.failed": "创建角色失败",
    "narrative.tick.failed": "推演失败",
    "narrative.world_not_active": "该世界未处于活跃状态，无法推演",

    # API 成功消息
    "world.reset_success": "世界已重置",
    "world.created": "世界创建成功",
    "character.created": "角色创建成功",
    "narrative.tick_complete": "推演完成",

    # 实体字段名
    "field.name": "名称",
    "field.description": "描述",
    "field.backstory": "背景故事",
    "field.personality": "人格特质",
    "field.goals": "目标",
    "field.secrets": "秘密",
    "field.abilities": "能力",
    "field.location": "位置",
    "field.faction": "阵营",
    "field.status": "状态",
    "field.age": "年龄",
    "field.gender": "性别",
    "field.title": "称号",
    "field.rules": "规则",
    "field.factions": "阵营设置",
    "field.settings": "设置",

    # 枚举值翻译
    "status.alive": "存活",
    "status.dead": "死亡",
    "status.missing": "失踪",
    "status.active": "活跃",
    "status.paused": "暂停",
    "status.completed": "完结",

    "relation.friend": "朋友",
    "relation.rival": "对手",
    "relation.family": "家人",
    "relation.lover": "恋人",
    "relation.enemy": "仇敌",
    "relation.neutral": "中立",

    "event_type.dialogue": "对话",
    "event_type.action": "行动",
    "event_type.conflict": "冲突",
    "event_type.discovery": "发现",
    "event_type.passage": "时间流逝",
    "event_type.relationship": "关系变化",
    "event_type.chapter_break": "章节分隔",

    # 通用
    "common.page": "页",
    "common.items": "项",
    "common.all": "全部",
}

_EN: dict[str, str] = {
    # API error messages
    "world.not_found": "World not found",
    "character.not_found": "Character not found",
    "chapter.not_found": "Chapter not found",
    "invalid_request": "Invalid request",
    "server_error": "Internal server error",
    "world.has_characters": "World still has characters, delete them first",
    "world.create.failed": "Failed to create world",
    "character.create.failed": "Failed to create character",
    "narrative.tick.failed": "Narrative tick failed",
    "narrative.world_not_active": "World is not active, cannot run tick",

    # API success messages
    "world.reset_success": "World has been reset",
    "world.created": "World created successfully",
    "character.created": "Character created successfully",
    "narrative.tick_complete": "Tick complete",

    # Field names
    "field.name": "Name",
    "field.description": "Description",
    "field.backstory": "Backstory",
    "field.personality": "Personality",
    "field.goals": "Goals",
    "field.secrets": "Secrets",
    "field.abilities": "Abilities",
    "field.location": "Location",
    "field.faction": "Faction",
    "field.status": "Status",
    "field.age": "Age",
    "field.gender": "Gender",
    "field.title": "Title",
    "field.rules": "Rules",
    "field.factions": "Factions",
    "field.settings": "Settings",

    # Enum value translations
    "status.alive": "Alive",
    "status.dead": "Dead",
    "status.missing": "Missing",
    "status.active": "Active",
    "status.paused": "Paused",
    "status.completed": "Completed",

    "relation.friend": "Friend",
    "relation.rival": "Rival",
    "relation.family": "Family",
    "relation.lover": "Lover",
    "relation.enemy": "Enemy",
    "relation.neutral": "Neutral",

    "event_type.dialogue": "Dialogue",
    "event_type.action": "Action",
    "event_type.conflict": "Conflict",
    "event_type.discovery": "Discovery",
    "event_type.passage": "Time Passage",
    "event_type.relationship": "Relationship Change",
    "event_type.chapter_break": "Chapter Break",

    # Common
    "common.page": "Page",
    "common.items": "Items",
    "common.all": "All",
}

_DICTIONARIES: dict[str, dict[str, str]] = {
    "zh-CN": _ZH_CN,
    "en": _EN,
}


class Translator:
    """Translation service with zh-CN and en support."""

    def __init__(self) -> None:
        self._dictionaries = _DICTIONARIES

    def t(self, key: str, lang: str = "zh-CN", **kwargs: str) -> str:
        """Translate a key into the given language.

        Supports template interpolation: ``t("hello {name}", lang="en", name="World")``

        Falls back to the key itself when no translation is found.
        """
        dict_ = self._dictionaries.get(lang, self._dictionaries.get("zh-CN", {}))
        text = dict_.get(key, key)
        if kwargs:
            text = text.format(**kwargs)
        return text

    def get_supported_languages(self) -> list[str]:
        """Return list of supported language codes."""
        return list(self._dictionaries.keys())


_INSTANCE: Translator | None = None


def get_translator() -> Translator:
    """Return the singleton Translator instance."""
    global _INSTANCE
    if _INSTANCE is None:
        _INSTANCE = Translator()
    return _INSTANCE
