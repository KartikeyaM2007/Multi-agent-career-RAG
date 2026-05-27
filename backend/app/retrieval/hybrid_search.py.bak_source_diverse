from __future__ import annotations

from app.retrieval.vector_store import LocalVectorStore


class HybridSearch:
    def __init__(self, store: LocalVectorStore | None = None) -> None:
        self.store = store or LocalVectorStore()

    def search(self, query: str, top_k: int = 6) -> list[dict]:
        return self.store.search(query=query, top_k=top_k)
