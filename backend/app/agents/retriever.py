from __future__ import annotations

from app.retrieval.hybrid_search import HybridSearch

BUCKET_ORDER = ["resume_pdf", "readme", "source_code", "package_config", "docs", "manual_notes", "other"]
BUCKET_NAMES = {
    "resume_pdf": "resume/PDF",
    "readme": "README",
    "source_code": "source code",
    "package_config": "package/config",
    "docs": "docs",
    "manual_notes": "manual notes",
    "other": "other",
}


def _format_bucket_counts(counts: dict[str, int]) -> str:
    parts = []
    for bucket in BUCKET_ORDER:
        count = counts.get(bucket, 0)
        if count:
            parts.append(f"{BUCKET_NAMES.get(bucket, bucket)}={count}")
    return ", ".join(parts) or "no source buckets"


def run(state: dict) -> dict:
    query = state.get("query", "")
    search = HybridSearch()

    # Source-diverse retrieval is the upgrade: do not let one PDF or README dominate.
    hits = search.search(query, top_k=12, diverse=True)
    best = max((hit.get("metadata", {}).get("retrieval_score", 0) for hit in hits), default=0)
    bucket_counts = search.summarize_sources(hits)

    # Web is still only a fallback/enrichment path.
    need_web = bool(state.get("use_web", True) and (not hits or best < 0.06))

    if hits:
        summary = (
            f"Pulled {len(hits)} source-diverse chunks. "
            f"Buckets: {_format_bucket_counts(bucket_counts)}. "
            f"Best score: {best:.2f}."
        )
        status = "done"
    else:
        summary = "No strong local context found yet. I will ask the Web Agent if web mode is enabled."
        status = "warning"

    message = {
        "agent": "Retriever Agent",
        "title": "Source-diverse RAG context",
        "content": summary,
        "status": status,
        "metadata": {
            "best_score": best,
            "need_web": need_web,
            "source_buckets": bucket_counts,
            "retrieval_strategy": "source_diverse",
        },
    }

    return {
        "retrieved_context": hits,
        "need_web": need_web,
        "messages": state.get("messages", []) + [message],
    }
