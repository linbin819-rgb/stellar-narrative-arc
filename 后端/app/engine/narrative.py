"""Narrator – narrative weaving and chapter generation."""

from __future__ import annotations

from typing import Any


class ChapterGenerator:
    """Generates high-level chapter content from a sequence of events."""

    def __init__(self, chapter_index: int, title: str = "") -> None:
        self.chapter_index = chapter_index
        self.title = title or f"Chapter {chapter_index}"

    async def weave(self, events: list[dict], context: dict | None = None) -> dict[str, Any]:
        """Produce a narrative chapter from a batch of events.

        Returns a dict with keys: title, content, summary, word_count.
        """
        summary = self._summarise(events)
        return {
            "title": self.title,
            "content": summary,
            "summary": summary[:200] + "…" if len(summary) > 200 else summary,
            "word_count": len(summary.split()),
        }

    def _summarise(self, events: list[dict]) -> str:
        """Stub: concatenate event summaries into a rough chapter text."""
        lines: list[str] = []
        for ev in events:
            lines.append(f"[Tick {ev.get('tick', '?')}] {ev.get('summary', '')}")
        return "\n".join(lines)

    def should_start_chapter(self, events_since_chapter: int, world_tick: int) -> bool:
        """Heuristic: start a new chapter every N ticks or on major events."""
        return events_since_chapter >= 20


class Narrator:
    """Top-level narrator that manages chapter lifecycle."""

    def __init__(self) -> None:
        self._events_since_chapter: dict[str, int] = {}

    async def process_events(self, world_id: str, events: list[dict], current_tick: int) -> dict | None:
        """Check if events warrant a new chapter; if so, generate one.

        Returns chapter dict or None.
        """
        key = str(world_id)
        count = self._events_since_chapter.get(key, 0) + len(events)
        self._events_since_chapter[key] = count

        gen = ChapterGenerator(chapter_index=count // 20 + 1)
        if gen.should_start_chapter(count, current_tick):
            self._events_since_chapter[key] = 0
            return await gen.weave(events)
        return None
