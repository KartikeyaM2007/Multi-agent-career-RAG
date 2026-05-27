from __future__ import annotations

from app.config import settings


def _clamp(value: int) -> int:
    return max(0, min(100, value))


def run(state: dict) -> dict:
    output = state.get("builder_output", "")
    critique = state.get("critique", {})
    evidence_count = critique.get("evidence_count", 0)
    word_count = len(output.split())
    provider = settings.effective_provider(state.get("llm_provider"))

    accuracy = _clamp(55 + evidence_count * 7 - (20 if evidence_count == 0 else 0))
    ats = _clamp(50 + sum(term in output.lower() for term in ["rag", "fastapi", "langgraph", "next.js", "websocket", "retrieval", "agent"]) * 6)
    clarity = _clamp(45 + min(35, word_count // 8))
    impact = _clamp(55 + sum(term in output.lower() for term in ["scoring", "real-time", "repo", "pdf", "hallucination", "multi-agent"]) * 5)

    score = {
        "accuracy": accuracy,
        "ats": ats,
        "clarity": clarity,
        "impact": impact,
        "verdict": "Strong MVP foundation" if min(accuracy, ats, clarity, impact) >= 65 else "Good scaffold; needs your real evidence ingested",
        "risks": critique.get("risks", []),
        "llm_provider": provider,
        "improvements": [
            "Add your resume PDF and top GitHub repos before recording a demo.",
            "Use the provider selector to compare OpenAI vs Gemini vs Ollama output quality.",
            "Replace JSON store with pgvector/Qdrant when scaling beyond local demo data.",
        ],
    }

    message = {
        "agent": "Judge Agent",
        "title": f"Scorecard using {provider}",
        "content": f"Accuracy {accuracy}/100 · ATS {ats}/100 · Clarity {clarity}/100 · Impact {impact}/100. Verdict: {score['verdict']}",
        "status": "done",
        "metadata": score,
    }

    return {"score": score, "messages": state.get("messages", []) + [message]}
