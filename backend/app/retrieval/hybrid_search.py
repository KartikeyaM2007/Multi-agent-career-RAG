from __future__ import annotations

from typing import Any

from app.retrieval.vector_store import LocalVectorStore, bucket_summary


class HybridSearch:
    def __init__(self, store: LocalVectorStore | None = None) -> None:
        self.store = store or LocalVectorStore()

    def search(self, query: str, top_k: int = 12, diverse: bool = True) -> list[dict[str, Any]]:
        if diverse:
            return self.store.search_diverse(query=query, top_k=top_k)
        return self.store.search(query=query, top_k=top_k)

    def summarize_sources(self, rows: list[dict[str, Any]]) -> dict[str, int]:
        return bucket_summary(rows)
