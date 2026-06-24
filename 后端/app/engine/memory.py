"""MemorySystem — ChromaDB-backed multi-tier memory for characters.

Architecture:
- Short-term: in-memory ring buffer (recent events, last N ticks).
- Long-term: ChromaDB vector store with semantic retrieval.
- Core: immutable personality facts (backstory, values, fears, desires).

Flow:
1. After each tick → index_event() stores the event in ChromaDB
2. Before each agent decision → retrieve_context() queries semantically
3. Consolidation → short-term overflow is flushed to ChromaDB
"""

from __future__ import annotations

import uuid
from typing import Any

from app.vector.chroma import ChromaStore


class MemorySystem:
    """ChromaDB-powered memory management for narrative characters.

    Architecture (Phase 2-3 three-tier):
    - Short-term:  in-memory ring buffer  (recent ~30 events, fast recall).
    - Long-term:   ChromaDB vector store  (semantic retrieval, persists).
    - Core:        immutable personality facts (backstory / values / fears / desires).

    Usage per world — one MemorySystem instance per world_id.
    """

    SHORT_TERM_CAPACITY = 30
    COLLECTION_NAME = "character_memories"
    # Low-importance events are pruned during consolidation
    IMPORTANCE_DECAY_THRESHOLD = 2  # events with importance <= this are candidates for pruning

    def __init__(self, world_id: str) -> None:
        self.world_id = world_id
        self._store = ChromaStore(collection_name=self.COLLECTION_NAME)
        # Per-character short-term ring buffers: {char_id: [dict, ...]}
        self._short_term: dict[str, list[dict]] = {}
        # Per-character core memory cache: {char_id: {field: str}}
        self._core_memory: dict[str, dict[str, str]] = {}

    # ===== 写操作 =====

    def index_event(
        self,
        character_id: str,
        character_name: str,
        tick: int,
        summary: str,
        content: str = "",
        event_type: str = "action",
        importance: int = 1,
        location: str = "",
    ) -> int:
        """Store a narrative event as a long-term memory in ChromaDB.

        Also adds to the character's short-term ring buffer.

        Returns:
            Total number of long-term memories for this character (approximate).
        """
        doc = f"[Tick {tick}] {character_name}{summary}"
        if content:
            doc += f"\n{content[:300]}"

        # Boost importance for battle / conflict / plot-critical events
        importance = self._score_importance(event_type, importance)

        # Long-term: ChromaDB (skip for very-low-importance events to save cost)
        if importance >= self.IMPORTANCE_DECAY_THRESHOLD:
            try:
                embedding = ChromaStore.embed_text(doc)
                self._store.add_memory(
                    memory_id=f"{self.world_id}_{character_id}_{tick}_{uuid.uuid4().hex[:8]}",
                    embedding=embedding,
                    metadata={
                        "world_id": self.world_id,
                        "character_id": character_id,
                        "character_name": character_name,
                        "tick": tick,
                        "event_type": event_type,
                        "importance": importance,
                        "location": location,
                    },
                    document=doc,
                )
            except Exception:
                pass  # Embedding failed — skip long-term but still do short-term

        # Short-term: in-memory (all events stored here for fast recall)
        if character_id not in self._short_term:
            self._short_term[character_id] = []
        buf = self._short_term[character_id]
        buf.append({"tick": tick, "summary": summary, "content": content[:200], "importance": importance})
        if len(buf) > self.SHORT_TERM_CAPACITY:
            buf.pop(0)
        
        return len(self._store.get_all(where={"character_id": character_id, "world_id": self.world_id}))

    @staticmethod
    def _score_importance(event_type: str, base_importance: int) -> int:
        """Dynamically score event importance based on type and base value."""
        boost = {
            "battle": 2,
            "conflict": 2,
            "betrayal": 3,
            "death": 3,
            "revelation": 2,
            "plot_advance": 2,
            "profile": 5,
        }.get(event_type, 0)
        return min(base_importance + boost, 10)

    def index_character_profile(
        self,
        character_id: str,
        character_name: str,
        backstory: str = "",
        values: str = "",
        fears: str = "",
        desires: str = "",
    ) -> None:
        """Store a character's core profile as structured core memory.

        Core memory is immutable and always returned in context.
        Stores both the full text in ChromaDB and a local cache.
        """
        # Build structured profile text
        parts = []
        if backstory:
            parts.append(f"背景：{backstory}")
        if values:
            parts.append(f"价值观：{values}")
        if fears:
            parts.append(f"恐惧：{fears}")
        if desires:
            parts.append(f"渴望：{desires}")
        
        if not parts:
            return
        
        profile_text = "\n".join(parts)
        doc = f"[核心设定 - 不可更改] {character_name}\n{profile_text}"

        # Local cache for instant access
        self._core_memory[character_id] = {
            "backstory": backstory,
            "values": values,
            "fears": fears,
            "desires": desires,
        }

        # ChromaDB (mark with tick=-1 to distinguish from events)
        try:
            embedding = ChromaStore.embed_text(doc)
            self._store.add_memory(
                memory_id=f"{self.world_id}_{character_id}_core_profile",
                embedding=embedding,
                metadata={
                    "world_id": self.world_id,
                    "character_id": character_id,
                    "character_name": character_name,
                    "tick": -1,
                    "event_type": "core_memory",
                    "importance": 10,  # highest importance — never pruned
                },
                document=doc,
            )
        except Exception:
            pass

    def get_core_memory(self, character_id: str) -> dict[str, str]:
        """Get a character's core profile as structured text (from cache).

        Returns dict with keys: backstory, values, fears, desires.
        Empty values if not set.
        """
        return self._core_memory.get(character_id, {
            "backstory": "",
            "values": "",
            "fears": "",
            "desires": "",
        })

    def get_core_memory_text(self, character_id: str) -> str:
        """Format core memory as prompt text for LLM context."""
        core = self.get_core_memory(character_id)
        lines = [f"- {k}：{v}" for k, v in core.items() if v]
        if lines:
            return "你的核心设定（不可违背）：\n" + "\n".join(lines)
        return ""

    # ===== 读操作 =====

    def retrieve_context(
        self,
        character_id: str,
        query_text: str,
        n_results: int = 5,
    ) -> list[str]:
        """Semantically retrieve relevant memories for a character.

        Returns:
            - Core memory (always first, if exists)
            - Long-term memories from ChromaDB (semantic search, hybrid-ranked)
            - Recent short-term memories (fallback)
        """
        results: list[str] = []

        # 1. Core memory — always included (immutable personality facts)
        core_text = self.get_core_memory_text(character_id)
        if core_text:
            results.append(core_text)

        # 2. Semantic search in ChromaDB
        try:
            query_embedding = ChromaStore.embed_text(query_text)
            raw = self._store.search(
                query_embedding=query_embedding,
                n_results=n_results * 2,
                where={"character_id": character_id, "world_id": self.world_id},
            )
            # Hybrid score: (1 - distance) * (importance / 10 + 1)
            for r in raw:
                if r["metadata"].get("character_id") == character_id:
                    imp = r["metadata"].get("importance", 1)
                    dist = r.get("distance", 0.5)
                    r["_score"] = (1.0 - min(dist, 1.0)) * (imp / 5.0 + 0.5)
            raw.sort(key=lambda r: r.get("_score", 0), reverse=True)
            results.extend([r["document"] for r in raw[:n_results]])
        except Exception:
            pass

        # 3. Fallback: recent short-term memories
        if not results:
            recent = self.get_recent_short_term(character_id, n_results)
            results = [f"[T{r['tick']}] {r['summary']}" for r in recent]

        return results[:n_results + 1]  # +1 for core memory

    def retrieve_other_character_memories(
        self,
        character_id: str,
        other_character_name: str,
        n_results: int = 3,
    ) -> list[str]:
        """Retrieve memories about another character that this character might recall."""
        query = f"{other_character_name}"
        return self.retrieve_context(character_id, query, n_results)

    def get_recent_short_term(self, character_id: str, n: int = 5) -> list[dict]:
        """Get the N most recent short-term memories for a character."""
        buf = self._short_term.get(character_id, [])
        return buf[-n:] if buf else []

    def get_recent_context_text(self, character_id: str, n: int = 5) -> str:
        """Format recent short-term memories as prompt text."""
        recent = self.get_recent_short_term(character_id, n)
        if not recent:
            return ""
        lines = [f"- [T{r['tick']}] {r['summary'][:100]}" for r in recent]
        return "你最近的经历：\n" + "\n".join(lines)

    def search_similar_events(
        self,
        world_id: str,
        query_text: str,
        n_results: int = 5,
    ) -> list[str]:
        """Cross-character semantic search for similar events in the world."""
        try:
            query_embedding = self._embed_fn([query_text])[0]
            results = self._store.search(
                query_embedding=list(query_embedding),
                n_results=n_results,
                where={"world_id": world_id},
            )
            return [r["document"] for r in results]
        except Exception:
            return []

    def _fallback_retrieval(self, character_id: str, n: int) -> list[str]:
        """If embedding search fails, return recent short-term memories."""
        recent = self.get_recent_short_term(character_id, n)
        return [f"[T{r['tick']}] {r['summary']}" for r in recent]

    # ===== 维护 =====

    def consolidate(self, character_id: str) -> dict:
        """Consolidate and prune memories for a character.

        Steps:
        1. Flush recent short-term events to ChromaDB (if not already stored).
        2. Prune low-importance long-term memories to save space.
        3. Return summary stats.
        """
        flushed = 0
        pruned = 0

        # 1. Flush short-term → long-term
        buf = self._short_term.get(character_id, [])
        for mem in buf:
            if mem.get("importance", 1) >= self.IMPORTANCE_DECAY_THRESHOLD:
                if "tick" in mem:
                    doc = f"[T{mem['tick']}] {mem.get('summary', '')}"
                    try:
                        embedding = ChromaStore.embed_text(doc)
                        self._store.add_memory(
                            memory_id=f"{self.world_id}_{character_id}_cons_{uuid.uuid4().hex[:8]}",
                            embedding=embedding,
                            metadata={
                                "world_id": self.world_id,
                                "character_id": character_id,
                                "tick": mem["tick"],
                                "event_type": "consolidated",
                                "importance": mem.get("importance", 1),
                            },
                            document=doc,
                        )
                        flushed += 1
                    except Exception:
                        pass

        # 2. Prune low-importance long-term memories
        try:
            all_mem = self._store.get_all(
                where={"character_id": character_id, "world_id": self.world_id},
                limit=200,
            )
            for m in all_mem:
                imp = m["metadata"].get("importance", 0)
                # Don't prune core memories
                if m["metadata"].get("event_type") == "core_memory":
                    continue
                if imp < self.IMPORTANCE_DECAY_THRESHOLD:
                    self._store.delete_by_metadata({
                        "character_id": character_id,
                        "world_id": self.world_id,
                    })
                    pruned += 1
        except Exception:
            pass

        return {"flushed": flushed, "pruned": pruned}

    def clear_character(self, character_id: str) -> int:
        """Delete all memories for a character (e.g., on world reset)."""
        deleted = 0
        try:
            deleted = self._store.delete_by_metadata({
                "character_id": character_id,
                "world_id": self.world_id,
            })
        except Exception:
            pass
        self._short_term.pop(character_id, None)
        return deleted



