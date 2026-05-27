from __future__ import annotations

from app.retrieval.hybrid_search import HybridSearch


def run(state: dict) -> dict:
    query = state.get("query", "")
    search = HybridSearch()
    hits = search.search(query, top_k=7)
    best = max((hit.get("metadata", {}).get("retrieval_score", 0) for hit in hits), default=0)
    need_web = bool(state.get("use_web", True) and (not hits or best < 0.08))

    if hits:
        summary = f"Pulled {len(hits)} local chunks. Best retrieval score: {best:.2f}."
        status = "done"
    else:
        summary = "No strong local context found yet. I will ask the Web Agent if web mode is enabled."
        status = "warning"

    message = {
        "agent": "Retriever Agent",
        "title": "Local RAG context",
        "content": summary,
        "status": status,
        "metadata": {"best_score": best, "need_web": need_web},
    }
    return {
        "retrieved_context": hits,
        "need_web": need_web,
        "messages": state.get("messages", []) + [message],
    }
