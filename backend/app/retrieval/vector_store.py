from __future__ import annotations

import json
import re
import uuid
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.config import settings
from app.schemas.document import DocumentChunk

_TOKEN_RE = re.compile(r"[A-Za-z0-9_+#.-]{2,}")

README_NAMES = {"readme", "readme.md", "readme.mdx", "readme.txt"}
CONFIG_NAMES = {
    "package.json",
    "package-lock.json",
    "pnpm-lock.yaml",
    "yarn.lock",
    "requirements.txt",
    "pyproject.toml",
    "poetry.lock",
    "dockerfile",
    "docker-compose.yml",
    "docker-compose.yaml",
    "tsconfig.json",
    "next.config.js",
    "next.config.mjs",
    "next.config.ts",
    "vite.config.ts",
    "vite.config.js",
    "tailwind.config.js",
    "tailwind.config.ts",
    "postcss.config.js",
    "vercel.json",
    ".env.example",
    "makefile",
}
CODE_EXTENSIONS = {
    ".py",
    ".ts",
    ".tsx",
    ".js",
    ".jsx",
    ".java",
    ".go",
    ".rs",
    ".cpp",
    ".c",
    ".h",
    ".cs",
    ".php",
    ".rb",
    ".swift",
    ".kt",
    ".sql",
    ".css",
    ".scss",
    ".html",
}
DOC_EXTENSIONS = {".md", ".mdx", ".txt", ".rst"}

BUCKET_LABELS = {
    "resume_pdf": "Resume/PDF",
    "readme": "README",
    "source_code": "Source code",
    "package_config": "Package/config",
    "docs": "Docs",
    "manual_notes": "Manual notes",
    "other": "Other",
}

DEFAULT_BUCKET_QUOTAS = {
    "resume_pdf": 2,
    "readme": 2,
    "source_code": 3,
    "package_config": 2,
    "docs": 2,
    "manual_notes": 1,
    "other": 1,
}


def _tokens(text: str) -> set[str]:
    return {token.lower() for token in _TOKEN_RE.findall(text)}


def _norm_path(row: dict[str, Any]) -> str:
    metadata = row.get("metadata", {}) or {}
    path = str(metadata.get("path") or metadata.get("filename") or row.get("title") or "")
    return path.replace("\\", "/").strip()


def _path_name(path: str) -> str:
    return path.replace("\\", "/").split("/")[-1].lower()


def source_bucket(row: dict[str, Any]) -> str:
    """Classify a chunk so retrieval can intentionally mix evidence sources."""

    source = str(row.get("source") or "").lower()
    metadata = row.get("metadata", {}) or {}
    path = _norm_path(row)
    lowered = path.lower()
    name = _path_name(path)
    suffix = Path(name).suffix.lower()

    if source == "pdf" or name.endswith(".pdf") or str(metadata.get("filename", "")).lower().endswith(".pdf"):
        return "resume_pdf"

    if name in README_NAMES or name.startswith("readme."):
        return "readme"

    if name in CONFIG_NAMES or lowered.endswith(".env.example"):
        return "package_config"

    if "/docs/" in f"/{lowered}" or lowered.startswith("docs/") or suffix in DOC_EXTENSIONS:
        return "docs"

    if source in {"manual", "text", "pasted", "notes"}:
        return "manual_notes"

    if source in {"github", "repo", "code"} or suffix in CODE_EXTENSIONS:
        return "source_code"

    return "other"


def bucket_summary(rows: list[dict[str, Any]]) -> dict[str, int]:
    return dict(Counter((row.get("metadata", {}) or {}).get("source_bucket") or source_bucket(row) for row in rows))


class LocalVectorStore:
    """Simple JSON-backed hybrid store with source-diverse retrieval.

    The key upgrade is search_diverse(): it does not blindly return the highest
    scoring chunks overall. It intentionally mixes resume PDF, README, source
    code, package/config, docs, and pasted notes so the agents get balanced
    evidence instead of only one dominant source.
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
            record.setdefault("metadata", {})
            record["metadata"] = dict(record["metadata"] or {})
            record["metadata"]["source_bucket"] = source_bucket(record)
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
                "source_bucket": source_bucket(row),
                "metadata": row.get("metadata", {}),
                "created_at": row.get("created_at"),
                "preview": (row.get("text") or "")[:240],
            }
            for row in rows
        ]

    def _score_rows(self, query: str) -> list[tuple[float, dict[str, Any]]]:
        rows = self._read()
        if not rows or not query.strip():
            return []

        corpus = [
            "\n".join(
                [
                    str(row.get("title", "")),
                    str(row.get("source", "")),
                    source_bucket(row).replace("_", " "),
                    str((row.get("metadata", {}) or {}).get("path", "")),
                    str(row.get("text", "")),
                ]
            )
            for row in rows
        ]

        try:
            vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), max_features=18000)
            matrix = vectorizer.fit_transform(corpus + [query])
            semantic_scores = cosine_similarity(matrix[-1], matrix[:-1]).flatten()
        except Exception:
            semantic_scores = np.zeros(len(rows))

        query_tokens = _tokens(query)
        scored: list[tuple[float, dict[str, Any]]] = []

        for idx, row in enumerate(rows):
            bucket = source_bucket(row)
            row_text = " ".join(
                [
                    str(row.get("title", "")),
                    str(row.get("source", "")),
                    bucket.replace("_", " "),
                    str((row.get("metadata", {}) or {}).get("path", "")),
                    str(row.get("text", "")),
                ]
            )
            row_tokens = _tokens(row_text)
            lexical = len(query_tokens & row_tokens) / max(1, len(query_tokens))
            score = float((0.72 * semantic_scores[idx]) + (0.28 * lexical))

            enriched = dict(row)
            enriched.setdefault("metadata", {})
            enriched["metadata"] = dict(enriched["metadata"] or {})
            enriched["metadata"].update(
                {
                    "retrieval_score": round(score, 4),
                    "source_bucket": bucket,
                    "source_bucket_label": BUCKET_LABELS.get(bucket, bucket),
                }
            )
            scored.append((score, enriched))

        scored.sort(key=lambda item: item[0], reverse=True)
        return scored

    def search(self, query: str, top_k: int = 6) -> list[dict[str, Any]]:
        scored = self._score_rows(query)
        return [row for score, row in scored[:top_k] if score > 0]

    def search_diverse(
        self,
        query: str,
        top_k: int = 12,
        bucket_quotas: dict[str, int] | None = None,
        min_score_for_extra: float = 0.0,
    ) -> list[dict[str, Any]]:
        """Return a balanced evidence pack across source categories.

        Selection order:
        1. take the best rows from each important bucket using quotas;
        2. backfill remaining slots with globally strongest rows;
        3. annotate every row with bucket, strategy, rank, and reason.
        """

        scored = self._score_rows(query)
        if not scored:
            return []

        quotas = bucket_quotas or DEFAULT_BUCKET_QUOTAS
        by_bucket: dict[str, list[tuple[float, dict[str, Any]]]] = defaultdict(list)
        for score, row in scored:
            by_bucket[(row.get("metadata", {}) or {}).get("source_bucket") or source_bucket(row)].append((score, row))

        selected: list[dict[str, Any]] = []
        selected_ids: set[str] = set()

        # First pass: intentionally collect evidence from each source family.
        for bucket, quota in quotas.items():
            bucket_rows = by_bucket.get(bucket, [])
            taken = 0
            for score, row in bucket_rows:
                if taken >= quota or len(selected) >= top_k:
                    break
                row_id = str(row.get("id") or id(row))
                if row_id in selected_ids:
                    continue
                if score < min_score_for_extra and taken > 0:
                    continue
                row = dict(row)
                row["metadata"] = dict(row.get("metadata", {}) or {})
                row["metadata"]["retrieval_strategy"] = "source_diverse"
                row["metadata"]["retrieval_reason"] = f"best {BUCKET_LABELS.get(bucket, bucket)} evidence"
                selected.append(row)
                selected_ids.add(row_id)
                taken += 1

        # Second pass: fill remaining space with globally strongest chunks.
        for score, row in scored:
            if len(selected) >= top_k:
                break
            row_id = str(row.get("id") or id(row))
            if row_id in selected_ids:
                continue
            if score <= 0 and selected:
                continue
            bucket = (row.get("metadata", {}) or {}).get("source_bucket") or source_bucket(row)
            row = dict(row)
            row["metadata"] = dict(row.get("metadata", {}) or {})
            row["metadata"]["retrieval_strategy"] = "global_backfill"
            row["metadata"]["retrieval_reason"] = f"high global match from {BUCKET_LABELS.get(bucket, bucket)}"
            selected.append(row)
            selected_ids.add(row_id)

        for rank, row in enumerate(selected, start=1):
            row.setdefault("metadata", {})
            row["metadata"] = dict(row["metadata"] or {})
            row["metadata"]["retrieval_rank"] = rank

        return selected
