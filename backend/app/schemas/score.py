from __future__ import annotations

from pydantic import BaseModel, Field


class ScoreCard(BaseModel):
    accuracy: int = Field(..., ge=0, le=100)
    ats: int = Field(..., ge=0, le=100)
    clarity: int = Field(..., ge=0, le=100)
    impact: int = Field(..., ge=0, le=100)
    verdict: str
    risks: list[str] = Field(default_factory=list)
    improvements: list[str] = Field(default_factory=list)
