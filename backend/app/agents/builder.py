from __future__ import annotations

from app.agents.llm import generate_text
from app.config import settings


def _context_block(state: dict) -> str:
    local = state.get("retrieved_context", [])[:12]
    web = state.get("web_context", [])[:3]

    lines: list[str] = []

    for item in local:
        title = item.get("title", "Untitled")
        text = (item.get("text") or "")[:1200]
        metadata = item.get("metadata", {}) or {}
        score = metadata.get("retrieval_score")
        bucket = metadata.get("source_bucket", item.get("source_bucket", "unknown"))
        reason = metadata.get("retrieval_reason", "matched query")
        lines.append(f"LOCAL [{bucket} | {title} | score={score} | {reason}]:\n{text}")

    for item in web:
        lines.append(f"WEB [{item.get('title', 'Untitled')}]:\n{item.get('snippet', '')}")

    return "\n\n---\n\n".join(lines)


def _llm_build(state: dict) -> str | None:
    context = _context_block(state)
    provider = state.get("llm_provider", "fallback")

    system = """
You are the Builder Agent inside a Multi-Agent Career + Codebase RAG Platform.

Your job:
- Generate useful career, resume, README, and codebase analysis outputs.
- Use retrieved evidence first.
- Never invent project facts.
- Clearly say when evidence is weak.
- Prefer specific, recruiter-friendly, ATS-friendly wording.
- For codebase prompts, explain architecture, implementation choices, and improvement steps.
- For resume prompts, write tight impact bullets with strong verbs and technical keywords.
""".strip()

    prompt = f"""
Mode: {state.get("mode", "general")}
Selected LLM provider: {provider}

User task:
{state.get("query", "")}

Retrieved evidence:
{context or "No local evidence found."}

Now produce the best possible answer.
""".strip()

    return generate_text(prompt=prompt, system=system, provider=provider)


def _fallback_build(state: dict) -> str:
    query = state.get("query", "")
    mode = state.get("mode", "general")
    local = state.get("retrieved_context", [])
    web = state.get("web_context", [])

    evidence_titles = []
    for item in local[:5]:
        evidence_titles.append(item.get("title", "Untitled"))
    for item in web[:3]:
        evidence_titles.append(item.get("title", "Web result"))

    if mode in {"resume", "career"}:
        body = [
            "## Builder Output",
            "This is a portfolio-safe draft based on the retrieved evidence.",
            "",
            "### Suggested positioning",
            "Multi-Agent Career + Codebase RAG Platform that combines agent orchestration, local document retrieval, repo analysis, critique loops, scoring, and real-time debate visualization.",
            "",
            "### Resume bullets",
            "- Built a multi-agent RAG platform using FastAPI, LangGraph, and Next.js to retrieve resume, PDF, and GitHub context before generating career or codebase outputs.",
            "- Implemented Retriever, Web, Builder, Critic, and Judge agents with explicit hallucination checks, ATS scoring, clarity scoring, and impact evaluation.",
            "- Designed a real-time debate UI over WebSockets, allowing users to inspect each agent's reasoning stage instead of receiving a black-box chatbot answer.",
            "- Added PDF ingestion, GitHub repo chunking, hybrid TF-IDF retrieval, and JSON-backed vector storage for lightweight local demos.",
        ]
    elif mode == "readme":
        body = [
            "## Builder Output",
            "# Multi-Agent Career + Codebase RAG Platform",
            "A real-time agentic RAG platform for resume intelligence, repo analysis, README generation, and career artifact scoring.",
            "",
            "### Why it matters",
            "Normal chatbots answer once. This system retrieves evidence, lets agents debate, checks hallucinations, and scores the final output.",
        ]
    else:
        body = [
            "## Builder Output",
            f"Task understood: {query}",
            "",
            "### Implementation answer",
            "Use the local evidence first, escalate to the Web Agent only when retrieval confidence is weak, then route the result through Builder, Critic, and Judge before showing it in the UI.",
        ]

    body.extend([
        "",
        "### Evidence used",
        *(f"- {title}" for title in (evidence_titles or ["No ingested evidence yet. Add resume PDF, repo, or text context."])),
    ])

    return "\n".join(body)


def run(state: dict) -> dict:
    provider = settings.effective_provider(state.get("llm_provider"))
    used_llm = settings.provider_enabled(provider)

    output = _llm_build(state) or _fallback_build(state)

    message = {
        "agent": "Builder Agent",
        "title": f"Draft generated with {provider}",
        "content": output[:900] + ("..." if len(output) > 900 else ""),
        "status": "done" if used_llm or provider == "fallback" else "warning",
        "metadata": {
            "llm_provider": provider,
            "llm_enabled": used_llm,
            "openai_model": settings.openai_model,
            "gemini_model": settings.gemini_model,
            "ollama_model": settings.ollama_model,
        },
    }

    return {
        "builder_output": output,
        "messages": state.get("messages", []) + [message],
    }
