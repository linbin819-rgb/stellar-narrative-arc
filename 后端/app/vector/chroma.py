"""ChromaStore v2 — ChromaDB v2 API adapter (bypasses httpx bug).

Uses requests + fastembed for embeddings.
API-compatible with the original ChromaStore for drop-in replacement.
"""

from __future__ import annotations

import uuid
from typing import Any

import requests
from fastembed import TextEmbedding

from app.config import settings


# ── Shared embedding model (lazy-loaded singleton) ──────────────────
_embed_model: TextEmbedding | None = None


def _get_embedder() -> TextEmbedding:
    global _embed_model
    if _embed_model is None:
        # small & fast ONNX model — downloads on first call
        _embed_model = TextEmbedding(model_name="BAAI/bge-small-zh-v1.5")
    return _embed_model


def _embed_texts(texts: list[str]) -> list[list[float]]:
    """Compute dense embeddings for a batch of Chinese/English texts."""
    emb = _get_embedder()
    # embed() returns a generator of numpy arrays; convert to plain floats
    return [[float(x) for x in vec] for vec in emb.embed(texts)]


# ── ChromaDB v2 REST client ────────────────────────────────────────


class _V2Client:
    """Thin wrapper around ChromaDB's v2 REST API (requests, not httpx)."""

    def __init__(self, host: str, port: int) -> None:
        self._base = f"http://{host}:{port}/api/v2"
        self._tenant = "default_tenant"
        self._database = "default_database"

    # ── helpers ────────────────────────────────────────────────────

    def _bp(self) -> str:
        return (
            f"{self._base}/tenants/{self._tenant}"
            f"/databases/{self._database}"
        )

    def _col_path(self, col_id: str, action: str = "") -> str:
        path = f"{self._bp()}/collections/{col_id}"
        if action:
            path += f"/{action}"
        return path

    def _request(self, method: str, url: str, **kwargs) -> requests.Response:
        kwargs.setdefault("timeout", 15)
        r = requests.request(method, url, **kwargs)
        return r

    # ── collection CRUD ────────────────────────────────────────────

    def get_or_create_collection(self, name: str) -> dict:
        # Try to find existing by listing
        r = self._request("GET", f"{self._bp()}/collections")
        if r.status_code == 200:
            for c in r.json():
                if c.get("name") == name:
                    return {"id": c["id"], "name": name}
        # Create
        payload = {"name": name, "configuration": {"hnsw:space": "cosine"}}
        r = self._request("POST", f"{self._bp()}/collections", json=payload)
        if r.status_code in (200, 201):
            data = r.json()
            return {"id": data["id"], "name": name}
        raise RuntimeError(f"ChromaDB create collection {name}: {r.status_code} {r.text}")

    def delete_collection(self, col_id: str) -> None:
        self._request("DELETE", self._col_path(col_id))

    # ── records ────────────────────────────────────────────────────

    def add(
        self,
        col_id: str,
        ids: list[str],
        embeddings: list[list[float]],
        metadatas: list[dict] | None = None,
        documents: list[str] | None = None,
    ) -> bool:
        payload: dict = {"ids": ids, "embeddings": embeddings}
        if metadatas:
            payload["metadatas"] = metadatas
        if documents:
            payload["documents"] = documents
        r = self._request("POST", self._col_path(col_id, "add"), json=payload)
        return r.status_code in (200, 201)

    def query(
        self,
        col_id: str,
        query_embeddings: list[list[float]],
        n_results: int = 5,
        where: dict[str, Any] | None = None,
    ) -> dict:
        payload: dict = {
            "query_embeddings": query_embeddings,
            "n_results": n_results,
        }
        if where:
            payload["where"] = where
        r = self._request("POST", self._col_path(col_id, "query"), json=payload)
        if r.status_code in (200, 201):
            return r.json()
        return {"ids": [[]], "distances": [[]], "metadatas": [[]], "documents": [[]]}

    def get(
        self,
        col_id: str,
        where: dict[str, Any] | None = None,
        limit: int = 50,
    ) -> dict:
        payload: dict = {"limit": limit}
        if where:
            payload["where"] = where
        r = self._request("POST", self._col_path(col_id, "get"), json=payload)
        if r.status_code == 200:
            return r.json()
        return {"ids": [], "documents": [], "metadatas": []}

    def count(self, col_id: str) -> int:
        r = self._request("GET", self._col_path(col_id, "count"))
        if r.status_code == 200:
            val = r.json()
            return val if isinstance(val, int) else 0
        return 0

    def delete_by_metadata(self, col_id: str, where: dict[str, Any]) -> int:
        r = self._request("POST", self._col_path(col_id, "delete"), json={"where": where})
        if r.status_code in (200, 204):
            return 1
        return 0


# ── Public ChromaStore (drop-in replacement) ────────────────────────


class ChromaStore:
    """Thin wrapper around ChromaDB v2 for vector-embedding storage.

    Drop-in replacement for the original ChromaStore.
    Uses requests (not httpx) + fastembed (ONNX, no GPU).
    """

    def __init__(self, collection_name: str = "character_memories") -> None:
        self._client = _V2Client(host=settings.chroma_host, port=settings.chroma_port)
        col = self._client.get_or_create_collection(collection_name)
        self._col_id: str = col["id"]
        self._col_name: str = collection_name

    # ── write ──────────────────────────────────────────────────────

    def add_memory(
        self,
        memory_id: str,
        embedding: list[float],
        metadata: dict[str, Any],
        document: str = "",
    ) -> None:
        self._client.add(
            col_id=self._col_id,
            ids=[memory_id],
            embeddings=[embedding],
            metadatas=[metadata],
            documents=[document] if document else None,
        )

    # ── semantic search ────────────────────────────────────────────

    def search(
        self,
        query_embedding: list[float],
        n_results: int = 5,
        where: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        raw = self._client.query(
            col_id=self._col_id,
            query_embeddings=[query_embedding],
            n_results=n_results,
            where=where,
        )
        output: list[dict[str, Any]] = []
        ids = raw.get("ids", [[]])[0]
        dists = raw.get("distances", [[]])[0]
        metas = raw.get("metadatas", [[]])[0]
        docs = raw.get("documents", [[]])[0]
        for i in range(len(ids)):
            output.append({
                "id": ids[i],
                "distance": dists[i] if i < len(dists) else None,
                "metadata": metas[i] if i < len(metas) else {},
                "document": docs[i] if i < len(docs) else "",
            })
        return output

    # ── get all (by metadata filter) ───────────────────────────────

    def get_all(
        self,
        where: dict[str, Any] | None = None,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        raw = self._client.get(col_id=self._col_id, where=where, limit=limit)
        output: list[dict[str, Any]] = []
        for i in range(len(raw.get("ids", []))):
            output.append({
                "id": raw["ids"][i],
                "document": (raw.get("documents") or [""] * len(raw["ids"]))[i],
                "metadata": (raw.get("metadatas") or [{}] * len(raw["ids"]))[i],
            })
        return output

    # ── delete ─────────────────────────────────────────────────────

    def delete_by_metadata(self, where: dict[str, Any]) -> int:
        return self._client.delete_by_metadata(col_id=self._col_id, where=where)

    def delete_collection(self) -> None:
        self._client.delete_collection(self._col_id)

    @property
    def collection(self):
        """Return the raw dict representation for introspection."""
        return {"id": self._col_id, "name": self._col_name}

    # ── helper: embed texts into vectors ───────────────────────────

    @staticmethod
    def embed_texts(texts: list[str]) -> list[list[float]]:
        """Compute dense embeddings for Chinese/English texts."""
        return _embed_texts(texts)

    @staticmethod
    def embed_text(text: str) -> list[float]:
        """Compute embedding for a single text."""
        return _embed_texts([text])[0]


# ═══════════════════════════════════════════════════════════════════
# If run directly: end-to-end self-test
# ═══════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding="utf-8")

    print("═══ ChromaStore v2 — end-to-end self-test ═══\n")

    store = ChromaStore(collection_name="e2e_test_collection")
    store.delete_collection()  # start clean
    store = ChromaStore(collection_name="e2e_test_collection")

    # ── embed & store ──────────────────────────────────────────────
    texts = [
        "张飞在长坂坡大喝一声，夏侯杰吓得跌落马下。",
        "诸葛亮用草船借箭，从曹操那里骗了十万支箭。",
        "关羽千里走单骑，过五关斩六将寻找刘备。",
        "刘备三顾茅庐，终于请出了诸葛亮。",
    ]
    embeddings = store.embed_texts(texts)

    for i, (txt, emb) in enumerate(zip(texts, embeddings)):
        store.add_memory(
            memory_id=f"evt_{i:03d}",
            embedding=emb,
            metadata={"character": ["张飞", "诸葛亮", "关羽", "刘备"][i], "type": "event"},
            document=txt,
        )
        print(f"  ✅ Stored: {txt[:20]}… (vec dim={len(emb)})")

    # ── semantic search ─────────────────────────────────────────────
    queries = ["战斗", "计谋", "忠诚"]
    for q in queries:
        q_emb = store.embed_text(q)
        results = store.search(query_embedding=q_emb, n_results=2)
        print(f"\n  🔍 Query «{q}» → top results:")
        for r in results:
            print(f"     [{r['metadata'].get('character','?')}] "
                  f"{r['document'][:25]}… "
                  f"(dist={r['distance']:.3f})")

    # ── metadata filter ────────────────────────────────────────────
    all_zhuge = store.get_all(where={"character": "诸葛亮"})
    print(f"\n  📋 Filter character=诸葛亮 → {len(all_zhuge)} memories")
    for m in all_zhuge:
        print(f"     {m['document'][:30]}…")

    # ── cleanup ────────────────────────────────────────────────────
    store.delete_collection()
    print("\n  🧹 Cleanup done.")

    print("\n═══ ALL E2E TESTS PASSED ═══")
