from __future__ import annotations

from app.agents.llm import generate_text
from app.config import settings


def _rule_based_risks(output: str, evidence_count: int) -> list[str]:
    risks: list[str] = []

    if evidence_count == 0:
        risks.append("Output is mostly scaffold-based because no resume/repo/PDF evidence has been ingested.")

    if any(word in output.lower() for word in ["best", "guaranteed", "perfect", "world-class"]):
        risks.append("Contains strong claims that may need evidence or softer phrasing.")

    if len(output.split()) < 80:
        risks.append("Output may be too thin for portfolio or resume use.")

    if not risks:
        risks.append("No major hallucination risk detected from the available evidence.")

    return risks


def _llm_critique(state: dict, risks: list[str]) -> str | None:
    provider = state.get("llm_provider", "fallback")
    output = state.get("builder_output", "")

    system = """
You are the Critic Agent in a multi-agent RAG system.
Audit the Builder output for hallucinations, weak evidence, overclaiming, unclear wording, and missing proof.
Be direct, but do not be dramatic. Use bullets.
""".strip()

    prompt = f"""
Selected LLM provider: {provider}

Builder output:
{output[:5000]}

Rule-based risk hints:
{chr(10).join("- " + risk for risk in risks)}

Return:
- hallucination risks
- weak claims
- suggested fixes
""".strip()

    return generate_text(prompt=prompt, system=system, provider=provider)


def run(state: dict) -> dict:
    output = state.get("builder_output", "")
    local = state.get("retrieved_context", [])
    web = state.get("web_context", [])
    evidence_count = len(local) + len(web)

    risks = _rule_based_risks(output, evidence_count)
    provider = settings.effective_provider(state.get("llm_provider"))
    llm_content = _llm_critique(state, risks)
    content = llm_content or "\n".join(f"- {risk}" for risk in risks)

    critique = {
        "evidence_count": evidence_count,
        "risks": risks,
        "recommended_fix": "Ingest your actual resume PDF and target GitHub repos, then rerun the same prompt for grounded output.",
        "llm_provider": provider,
        "llm_enabled": bool(llm_content),
    }

    message = {
        "agent": "Critic Agent",
        "title": f"Hallucination and claim check with {provider}",
        "content": content[:900] + ("..." if len(content) > 900 else ""),
        "status": "warning" if evidence_count == 0 else "done",
        "metadata": critique,
    }

    return {"critique": critique, "messages": state.get("messages", []) + [message]}
