from __future__ import annotations

from typing import Any, TypedDict


class CareerRAGState(TypedDict, total=False):
    query: str
    mode: str
    use_web: bool
    llm_provider: str
    retrieved_context: list[dict[str, Any]]
    web_context: list[dict[str, Any]]
    builder_output: str
    critique: dict[str, Any]
    score: dict[str, Any]
    messages: list[dict[str, Any]]
    need_web: bool
