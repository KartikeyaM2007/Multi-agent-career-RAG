from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field, HttpUrl


class DocumentChunk(BaseModel):
    id: str | None = None
    text: str
    source: str
    title: str = "Untitled"
    metadata: dict[str, Any] = Field(default_factory=dict)


class IngestTextRequest(BaseModel):
    title: str = "Pasted context"
    text: str = Field(..., min_length=10)
    source: str = "manual"
    metadata: dict[str, Any] = Field(default_factory=dict)


class RepoIngestRequest(BaseModel):
    repo_url: HttpUrl
    branch: str | None = None
    max_files: int = Field(120, ge=1, le=500)
