from __future__ import annotations

import json
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.config import settings
from app.schemas.document import DocumentChunk

_TOKEN_RE = re.compile(r"[A-Za-z0-9_+#.-]{2,}")


def _tokens(text: str) -> set[str]:
    return {token.lower() for token in _TOKEN_RE.findall(text)}


class LocalVectorStore:
    """Simple JSON-backed hybrid store.

    It is intentionally boring: easy to inspect, easy to reset, and perfect for
    portfolio demos. For production, replace this with Qdrant, Chroma, LanceDB,
    Postgres pgvector, or OpenSearch.
    """

    def __init__(self, path: Path | None = None) -> None:
        self.path = path or settings.store_path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self.path.write_text("[]", encoding="utf-8")

    def _read(self) -> list[dict[str, Any]]:
        try:
            raw = self.path.read_text(encoding="utf-8")
            data = json.loads(raw or "[]")
            return data if isinstance(data, list) else []
        except Exception:
            return []

    def _write(self, rows: list[dict[str, Any]]) -> None:
        self.path.write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")

    def reset(self) -> None:
        self._write([])

    def add_documents(self, chunks: list[DocumentChunk]) -> list[str]:
        rows = self._read()
        ids: list[str] = []
        now = datetime.now(timezone.utc).isoformat()
        for chunk in chunks:
            record = chunk.model_dump()
            record["id"] = record.get("id") or str(uuid.uuid4())
            record["created_at"] = now
            rows.append(record)
            ids.append(record["id"])
        self._write(rows)
        return ids

    def list_documents(self, limit: int = 50) -> list[dict[str, Any]]:
        rows = list(reversed(self._read()))[:limit]
        return [
            {
                "id": row.get("id"),
                "title": row.get("title"),
                "source": row.get("source"),
                "metadata": row.get("metadata", {}),
                "created_at": row.get("created_at"),
                "preview": (row.get("text") or "")[:240],
            }
            for row in rows
        ]

    def search(self, query: str, top_k: int = 6) -> list[dict[str, Any]]:
        rows = self._read()
        if not rows or not query.strip():
            return []

        corpus = [(row.get("title", "") + "\n" + row.get("text", "")) for row in rows]
        try:
            vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), max_features=12000)
            matrix = vectorizer.fit_transform(corpus + [query])
            semantic_scores = cosine_similarity(matrix[-1], matrix[:-1]).flatten()
        except Exception:
            semantic_scores = np.zeros(len(rows))

        query_tokens = _tokens(query)
        scores: list[tuple[float, dict[str, Any]]] = []
        for idx, row in enumerate(rows):
            row_tokens = _tokens(row.get("title", "") + " " + row.get("text", ""))
            lexical = len(query_tokens & row_tokens) / max(1, len(query_tokens))
            score = float((0.72 * semantic_scores[idx]) + (0.28 * lexical))
            enriched = dict(row)
            enriched.setdefault("metadata", {})
            enriched["metadata"] = dict(enriched["metadata"], retrieval_score=round(score, 4))
            scores.append((score, enriched))

        scores.sort(key=lambda item: item[0], reverse=True)
        return [row for score, row in scores[:top_k] if score > 0]
