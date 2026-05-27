from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    query: str = Field(..., min_length=2, description="User task for the agent graph")
    mode: Literal["career", "code", "readme", "resume", "general"] = "career"
    use_web: bool = True
    llm_provider: Literal["fallback", "openai", "gemini", "ollama"] = "fallback"


class AgentMessage(BaseModel):
    agent: str
    title: str
    content: str
    status: Literal["thinking", "done", "warning", "error"] = "done"
    metadata: dict[str, Any] = Field(default_factory=dict)


class ChatResponse(BaseModel):
    query: str
    mode: str
    llm_provider: str = "fallback"
    messages: list[AgentMessage]
    output: str
    score: dict[str, Any]
    retrieved_context: list[dict[str, Any]] = Field(default_factory=list)
    web_context: list[dict[str, Any]] = Field(default_factory=list)
