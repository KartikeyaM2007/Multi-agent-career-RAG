from __future__ import annotations

import io

from pypdf import PdfReader

from app.ingestion.document_chunker import chunk_text
from app.schemas.document import DocumentChunk


def load_pdf_bytes(data: bytes, filename: str) -> list[DocumentChunk]:
    reader = PdfReader(io.BytesIO(data))
    page_texts: list[str] = []
    for page_number, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        if text.strip():
            page_texts.append(f"\n\n[Page {page_number}]\n{text}")

    combined = "".join(page_texts).strip()
    return chunk_text(
        combined,
        title=filename,
        source="pdf",
        metadata={"filename": filename, "pages": len(reader.pages)},
        chunk_size=1100,
        overlap=180,
    )
