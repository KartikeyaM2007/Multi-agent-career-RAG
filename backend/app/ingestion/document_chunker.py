from __future__ import annotations

import re
from typing import Any

from app.schemas.document import DocumentChunk


def clean_text(text: str) -> str:
    text = text.replace("\x00", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def chunk_text(
    text: str,
    *,
    title: str,
    source: str,
    metadata: dict[str, Any] | None = None,
    chunk_size: int = 900,
    overlap: int = 140,
) -> list[DocumentChunk]:
    text = clean_text(text)
    if not text:
        return []

    chunks: list[DocumentChunk] = []
    start = 0
    index = 0
    while start < len(text):
        end = min(len(text), start + chunk_size)
        window = text[start:end]
        if end < len(text):
            last_break = max(window.rfind("\n"), window.rfind(". "))
            if last_break > chunk_size * 0.55:
                end = start + last_break + 1
                window = text[start:end]
        chunks.append(
            DocumentChunk(
                text=window.strip(),
                source=source,
                title=title,
                metadata={**(metadata or {}), "chunk_index": index},
            )
        )
        index += 1
        if end >= len(text):
            break
        start = max(0, end - overlap)
    return chunks
