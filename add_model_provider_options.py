from pathlib import Path

ROOT = Path.cwd()

def write(rel: str, content: str) -> None:
    path = ROOT / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content.strip() + "\n", encoding="utf-8")
    print(f"patched {rel}")

def ensure_lines(rel: str, lines: list[str]) -> None:
    path = ROOT / rel
    existing = path.read_text(encoding="utf-8") if path.exists() else ""
    updated = existing
    for line in lines:
        if line and line not in updated:
            if updated and not updated.endswith("\n"):
                updated += "\n"
            updated += line + "\n"
    path.write_text(updated, encoding="utf-8")
    print(f"updated {rel}")

# ---------------- backend config ----------------
write("backend/app/config.py", """
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    app_name: str = "Multi-Agent Career + Codebase RAG Platform"
    data_dir: Path = Path(os.getenv("DATA_DIR", "./data"))

    # fallback | openai | gemini | ollama
    llm_provider: str = os.getenv("LLM_PROVIDER", "fallback").lower().strip()

    # OpenAI
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

    # Gemini
    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "")
    gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

    # Ollama / local
    ollama_base_url: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    ollama_model: str = os.getenv("OLLAMA_MODEL", "llama3")
    ollama_timeout: float = float(os.getenv("OLLAMA_TIMEOUT", "120"))

    web_search_enabled: bool = os.getenv("WEB_SEARCH_ENABLED", "false").lower() == "true"
    allowed_origins: list[str] = None  # type: ignore[assignment]

    def __post_init__(self) -> None:
        origins = os.getenv("ALLOWED_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000")
        object.__setattr__(self, "allowed_origins", [item.strip() for item in origins.split(",") if item.strip()])

        resolved = self.data_dir
        if not resolved.is_absolute():
            resolved = Path(__file__).resolve().parents[1] / resolved
        resolved.mkdir(parents=True, exist_ok=True)
        object.__setattr__(self, "data_dir", resolved)

    @property
    def store_path(self) -> Path:
        return self.data_dir / "documents.json"

    def effective_provider(self, override: str | None = None) -> str:
        provider = (override or self.llm_provider or "fallback").lower().strip()
        return provider if provider in {"fallback", "openai", "gemini", "ollama"} else "fallback"

    def provider_enabled(self, provider: str | None = None) -> bool:
        provider = self.effective_provider(provider)
        if provider == "openai":
            return bool(self.openai_api_key)
        if provider == "gemini":
            return bool(self.gemini_api_key)
        if provider == "ollama":
            return bool(self.ollama_model)
        return False

    def provider_status(self) -> dict[str, bool]:
        return {
            "fallback": True,
            "openai": bool(self.openai_api_key),
            "gemini": bool(self.gemini_api_key),
            "ollama": bool(self.ollama_model),
        }


settings = Settings()
""")

# ---------------- llm router ----------------
write("backend/app/agents/llm.py", """
from __future__ import annotations

import httpx

from app.config import settings


def generate_text(prompt: str, system: str | None = None, provider: str | None = None) -> str | None:
    selected = settings.effective_provider(provider)

    if selected == "openai":
        return _openai_responses(prompt=prompt, system=system)

    if selected == "gemini":
        return _gemini_generate(prompt=prompt, system=system)

    if selected == "ollama":
        return _ollama_chat(prompt=prompt, system=system)

    return None


def _openai_responses(prompt: str, system: str | None = None) -> str | None:
    if not settings.openai_api_key:
        return None

    try:
        from openai import OpenAI
    except Exception as exc:
        print(f"[OpenAI import error] {exc}")
        return None

    try:
        client = OpenAI(api_key=settings.openai_api_key)
        response = client.responses.create(
            model=settings.openai_model,
            instructions=system or "",
            input=prompt,
            temperature=0.2,
        )
        text = getattr(response, "output_text", None)
        return str(text).strip() if text else None
    except Exception as exc:
        print(f"[OpenAI error] {exc}")
        return None


def _gemini_generate(prompt: str, system: str | None = None) -> str | None:
    if not settings.gemini_api_key:
        return None

    try:
        from google import genai
        from google.genai import types
    except Exception as exc:
        print(f"[Gemini import error] {exc}")
        return None

    try:
        client = genai.Client(api_key=settings.gemini_api_key)
        config = types.GenerateContentConfig(
            system_instruction=system or None,
            temperature=0.2,
        )
        response = client.models.generate_content(
            model=settings.gemini_model,
            contents=prompt,
            config=config,
        )
        text = getattr(response, "text", None)
        return str(text).strip() if text else None
    except Exception as exc:
        print(f"[Gemini error] {exc}")
        return None


def _ollama_chat(prompt: str, system: str | None = None) -> str | None:
    messages: list[dict[str, str]] = []

    if system:
        messages.append({"role": "system", "content": system})

    messages.append({"role": "user", "content": prompt})

    payload = {
        "model": settings.ollama_model,
        "messages": messages,
        "stream": False,
        "options": {
            "temperature": 0.2,
            "num_ctx": 8192,
        },
    }

    try:
        with httpx.Client(timeout=settings.ollama_timeout) as client:
            response = client.post(
                f"{settings.ollama_base_url.rstrip('/')}/api/chat",
                json=payload,
            )
            response.raise_for_status()
            data = response.json()
            return data.get("message", {}).get("content", "").strip() or None
    except Exception as exc:
        print(f"[Ollama error] {exc}")
        return None
""")

# ---------------- schemas/state ----------------
write("backend/app/schemas/chat.py", """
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
""")

write("backend/app/agents/state.py", """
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
""")

# ---------------- builder ----------------
write("backend/app/agents/builder.py", """
from __future__ import annotations

from app.agents.llm import generate_text
from app.config import settings


def _context_block(state: dict) -> str:
    local = state.get("retrieved_context", [])[:7]
    web = state.get("web_context", [])[:3]

    lines: list[str] = []

    for item in local:
        title = item.get("title", "Untitled")
        text = (item.get("text") or "")[:1200]
        score = item.get("metadata", {}).get("retrieval_score")
        lines.append(f"LOCAL [{title} | score={score}]:\\n{text}")

    for item in web:
        lines.append(f"WEB [{item.get('title', 'Untitled')}]:\\n{item.get('snippet', '')}")

    return "\\n\\n---\\n\\n".join(lines)


def _llm_build(state: dict) -> str | None:
    context = _context_block(state)
    provider = state.get("llm_provider", "fallback")

    system = \"\"\"
You are the Builder Agent inside a Multi-Agent Career + Codebase RAG Platform.

Your job:
- Generate useful career, resume, README, and codebase analysis outputs.
- Use retrieved evidence first.
- Never invent project facts.
- Clearly say when evidence is weak.
- Prefer specific, recruiter-friendly, ATS-friendly wording.
- For codebase prompts, explain architecture, implementation choices, and improvement steps.
- For resume prompts, write tight impact bullets with strong verbs and technical keywords.
\"\"\".strip()

    prompt = f\"\"\"
Mode: {state.get("mode", "general")}
Selected LLM provider: {provider}

User task:
{state.get("query", "")}

Retrieved evidence:
{context or "No local evidence found."}

Now produce the best possible answer.
\"\"\".strip()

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

    return "\\n".join(body)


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
""")

# ---------------- critic ----------------
write("backend/app/agents/critic.py", """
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

    system = \"\"\"
You are the Critic Agent in a multi-agent RAG system.
Audit the Builder output for hallucinations, weak evidence, overclaiming, unclear wording, and missing proof.
Be direct, but do not be dramatic. Use bullets.
\"\"\".strip()

    prompt = f\"\"\"
Selected LLM provider: {provider}

Builder output:
{output[:5000]}

Rule-based risk hints:
{chr(10).join("- " + risk for risk in risks)}

Return:
- hallucination risks
- weak claims
- suggested fixes
\"\"\".strip()

    return generate_text(prompt=prompt, system=system, provider=provider)


def run(state: dict) -> dict:
    output = state.get("builder_output", "")
    local = state.get("retrieved_context", [])
    web = state.get("web_context", [])
    evidence_count = len(local) + len(web)

    risks = _rule_based_risks(output, evidence_count)
    provider = settings.effective_provider(state.get("llm_provider"))
    llm_content = _llm_critique(state, risks)
    content = llm_content or "\\n".join(f"- {risk}" for risk in risks)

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
""")

# ---------------- judge ----------------
write("backend/app/agents/judge.py", """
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
""")

# ---------------- graph ----------------
write("backend/app/agents/graph.py", """
from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from typing import Callable

from langgraph.graph import END, START, StateGraph

from app.agents import builder, critic, judge, retriever, router, web_agent
from app.agents.state import CareerRAGState
from app.config import settings


def _route_after_retriever(state: CareerRAGState) -> str:
    return "web" if state.get("need_web") else "build"


def build_graph():
    graph = StateGraph(CareerRAGState)
    graph.add_node("retriever", retriever.run)
    graph.add_node("web_agent", web_agent.run)
    graph.add_node("builder", builder.run)
    graph.add_node("critic", critic.run)
    graph.add_node("judge", judge.run)

    graph.add_edge(START, "retriever")
    graph.add_conditional_edges("retriever", _route_after_retriever, {"web": "web_agent", "build": "builder"})
    graph.add_edge("web_agent", "builder")
    graph.add_edge("builder", "critic")
    graph.add_edge("critic", "judge")
    graph.add_edge("judge", END)
    return graph.compile()


compiled_graph = build_graph()


def run_graph(query: str, mode: str = "general", use_web: bool = True, llm_provider: str | None = None) -> CareerRAGState:
    inferred_mode = router.infer_mode(query, mode)
    initial: CareerRAGState = {
        "query": query,
        "mode": inferred_mode,
        "use_web": use_web,
        "llm_provider": settings.effective_provider(llm_provider),
        "messages": [],
        "retrieved_context": [],
        "web_context": [],
    }
    return compiled_graph.invoke(initial)


async def _call_node(fn: Callable[[dict], dict], state: dict) -> dict:
    return await asyncio.to_thread(fn, state)


async def run_debate_stream(
    query: str,
    mode: str = "general",
    use_web: bool = True,
    llm_provider: str | None = None,
) -> AsyncIterator[dict]:
    state: dict = {
        "query": query,
        "mode": router.infer_mode(query, mode),
        "use_web": use_web,
        "llm_provider": settings.effective_provider(llm_provider),
        "messages": [],
        "retrieved_context": [],
        "web_context": [],
    }

    update = await _call_node(retriever.run, state)
    state.update(update)
    yield {"type": "agent_message", "node": "retriever", "message": state["messages"][-1]}
    await asyncio.sleep(0.12)

    if state.get("need_web"):
        update = await _call_node(web_agent.run, state)
        state.update(update)
        yield {"type": "agent_message", "node": "web_agent", "message": state["messages"][-1]}
        await asyncio.sleep(0.12)

    for node_name, node_fn in [("builder", builder.run), ("critic", critic.run), ("judge", judge.run)]:
        update = await _call_node(node_fn, state)
        state.update(update)
        yield {"type": "agent_message", "node": node_name, "message": state["messages"][-1]}
        await asyncio.sleep(0.12)

    yield {"type": "final", "state": state}
""")

# ---------------- main ----------------
write("backend/app/main.py", """
from __future__ import annotations

import asyncio
from typing import Any

from fastapi import FastAPI, File, HTTPException, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from app.agents.graph import run_debate_stream, run_graph
from app.config import settings
from app.ingestion.document_chunker import chunk_text
from app.ingestion.github_loader import load_github_repo
from app.ingestion.pdf_loader import load_pdf_bytes
from app.retrieval.vector_store import LocalVectorStore
from app.schemas.chat import ChatRequest, ChatResponse
from app.schemas.document import IngestTextRequest, RepoIngestRequest
from app.websocket.manager import manager

app = FastAPI(title=settings.app_name, version="0.2.0")
store = LocalVectorStore()

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins or ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "app": settings.app_name,
        "default_llm_provider": settings.llm_provider,
        "llm_provider_status": settings.provider_status(),
        "models": {
            "openai": settings.openai_model,
            "gemini": settings.gemini_model,
            "ollama": settings.ollama_model,
        },
        "web_search_enabled": settings.web_search_enabled,
    }


@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    provider = settings.effective_provider(request.llm_provider)
    state = await asyncio.to_thread(run_graph, request.query, request.mode, request.use_web, provider)
    return ChatResponse(
        query=request.query,
        mode=state.get("mode", request.mode),
        llm_provider=provider,
        messages=state.get("messages", []),
        output=state.get("builder_output", ""),
        score=state.get("score", {}),
        retrieved_context=state.get("retrieved_context", []),
        web_context=state.get("web_context", []),
    )


@app.post("/api/ingest/text")
async def ingest_text(request: IngestTextRequest) -> dict[str, Any]:
    chunks = chunk_text(request.text, title=request.title, source=request.source, metadata=request.metadata)
    ids = store.add_documents(chunks)
    return {"ok": True, "chunks": len(ids), "ids": ids[:10]}


@app.post("/api/ingest/pdf")
async def ingest_pdf(file: UploadFile = File(...)) -> dict[str, Any]:
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Upload a PDF file.")
    data = await file.read()
    chunks = await asyncio.to_thread(load_pdf_bytes, data, file.filename)
    ids = store.add_documents(chunks)
    return {"ok": True, "filename": file.filename, "chunks": len(ids), "ids": ids[:10]}


@app.post("/api/ingest/repo")
async def ingest_repo(request: RepoIngestRequest) -> dict[str, Any]:
    try:
        chunks = await asyncio.to_thread(
            load_github_repo,
            str(request.repo_url),
            request.branch,
            request.max_files,
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Repo ingestion failed: {exc}") from exc
    ids = store.add_documents(chunks)
    return {"ok": True, "repo_url": str(request.repo_url), "chunks": len(ids), "ids": ids[:10]}


@app.get("/api/documents")
def documents(limit: int = 50) -> dict[str, Any]:
    return {"documents": store.list_documents(limit=limit)}


@app.post("/api/reset-store")
def reset_store() -> dict[str, Any]:
    store.reset()
    return {"ok": True, "message": "Local document store reset."}


@app.websocket("/ws/debate")
async def debate_socket(websocket: WebSocket) -> None:
    await manager.connect(websocket)
    try:
        while True:
            payload = await websocket.receive_json()
            query = str(payload.get("query", "")).strip()
            if not query:
                await manager.send_json(websocket, {"type": "error", "message": "Query is required."})
                continue
            mode = str(payload.get("mode", "general"))
            use_web = bool(payload.get("use_web", True))
            llm_provider = str(payload.get("llm_provider", settings.llm_provider))
            async for event in run_debate_stream(query=query, mode=mode, use_web=use_web, llm_provider=llm_provider):
                await manager.send_json(websocket, event)
    except WebSocketDisconnect:
        manager.disconnect(websocket)
""")

# ---------------- frontend page ----------------
write("frontend/app/page.tsx", """
"use client";

import { useMemo, useRef, useState } from "react";
import { BrainCircuit, GitBranch, Play, Sparkles } from "lucide-react";
import AgentDebatePanel from "@/components/AgentDebatePanel";
import CodebaseGraph from "@/components/CodebaseGraph";
import ScoreDashboard from "@/components/ScoreDashboard";
import UploadPanel from "@/components/UploadPanel";
import { AgentMessage, ScoreCard } from "@/lib/types";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

function wsUrl() {
  return API_URL.replace(/^http/, "ws") + "/ws/debate";
}

export default function Home() {
  const [query, setQuery] = useState("Generate resume bullets for this platform and critique weak claims");
  const [mode, setMode] = useState("career");
  const [llmProvider, setLlmProvider] = useState("fallback");
  const [messages, setMessages] = useState<AgentMessage[]>([]);
  const [output, setOutput] = useState("");
  const [score, setScore] = useState<ScoreCard | null>(null);
  const [running, setRunning] = useState(false);
  const socketRef = useRef<WebSocket | null>(null);

  const grouped = useMemo(() => {
    return messages.reduce<Record<string, AgentMessage[]>>((acc, message) => {
      acc[message.agent] = acc[message.agent] || [];
      acc[message.agent].push(message);
      return acc;
    }, {});
  }, [messages]);

  function runDebate() {
    socketRef.current?.close();
    setMessages([]);
    setOutput("");
    setScore(null);
    setRunning(true);

    const socket = new WebSocket(wsUrl());
    socketRef.current = socket;

    socket.onopen = () => {
      socket.send(JSON.stringify({ query, mode, use_web: true, llm_provider: llmProvider }));
    };

    socket.onmessage = (event) => {
      const data = JSON.parse(event.data);
      if (data.type === "agent_message") {
        setMessages((prev) => [...prev, data.message]);
      }
      if (data.type === "final") {
        setOutput(data.state.builder_output || "");
        setScore(data.state.score || null);
        setRunning(false);
        socket.close();
      }
      if (data.type === "error") {
        setMessages((prev) => [
          ...prev,
          { agent: "System", title: "Error", content: data.message, status: "error", metadata: {} },
        ]);
        setRunning(false);
      }
    };

    socket.onerror = () => {
      setMessages((prev) => [
        ...prev,
        {
          agent: "System",
          title: "Connection failed",
          content: "Backend is not reachable. Start FastAPI on port 8000.",
          status: "error",
          metadata: {},
        },
      ]);
      setRunning(false);
    };
  }

  return (
    <main className="shell">
      <section className="hero">
        <div className="eyebrow"><Sparkles size={16} /> Agentic RAG · Career Intelligence · Codebase Debate</div>
        <h1>Multi-Agent Career + Codebase RAG Platform</h1>
        <p>
          Not another boring chatbot. This one retrieves your resume, PDFs, docs, and GitHub repos, then lets agents debate,
          critique, build, and score the final answer in real time.
        </p>
        <div className="heroBadges">
          <span><BrainCircuit size={15} /> LangGraph orchestration</span>
          <span><GitBranch size={15} /> GitHub repo analysis</span>
          <span>ATS scoring</span>
          <span>Hallucination checks</span>
        </div>
      </section>

      <section className="controlDeck card glow">
        <div className="promptArea">
          <label>Global WhatsApp-group prompt for the agents</label>
          <textarea value={query} onChange={(event) => setQuery(event.target.value)} />
        </div>
        <div className="runControls">
          <label>Mode</label>
          <select value={mode} onChange={(event) => setMode(event.target.value)}>
            <option value="career">Career</option>
            <option value="resume">Resume</option>
            <option value="code">Code</option>
            <option value="readme">README</option>
            <option value="general">Auto</option>
          </select>

          <label>Model</label>
          <select value={llmProvider} onChange={(event) => setLlmProvider(event.target.value)}>
            <option value="fallback">Fallback demo mode</option>
            <option value="ollama">Local Ollama</option>
            <option value="openai">OpenAI</option>
            <option value="gemini">Gemini</option>
          </select>

          <button onClick={runDebate} disabled={running || !query.trim()}>
            <Play size={16} /> {running ? "Agents fighting..." : "Run Debate"}
          </button>
        </div>
      </section>

      <section className="grid two">
        <UploadPanel apiUrl={API_URL} />
        <CodebaseGraph />
      </section>

      <AgentDebatePanel groupedMessages={grouped} running={running} />

      <section className="grid two bottomGrid">
        <div className="card outputCard">
          <h2>Builder Final Output</h2>
          <pre>{output || "Run the debate to generate a grounded answer."}</pre>
        </div>
        <ScoreDashboard score={score} />
      </section>
    </main>
  );
}
""")

# ---------------- env / requirements ----------------
ensure_lines("backend/requirements.txt", [
    "openai>=1.50.0",
    "google-genai>=1.0.0",
])

write("backend/.env.example", """
# Choose default provider: fallback | openai | gemini | ollama
# The frontend can override this per run using the Model dropdown.
LLM_PROVIDER=fallback

# OpenAI
OPENAI_API_KEY=
OPENAI_MODEL=gpt-4o-mini

# Gemini
GEMINI_API_KEY=
GEMINI_MODEL=gemini-2.5-flash

# Local Ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3
OLLAMA_TIMEOUT=120

# Optional local web search toggle for Web Agent.
WEB_SEARCH_ENABLED=false

# Local vector/document store path.
DATA_DIR=./data
ALLOWED_ORIGINS=http://localhost:3000,http://127.0.0.1:3000
""")

ensure_lines("backend/.env", [
    "LLM_PROVIDER=fallback",
    "OPENAI_API_KEY=",
    "OPENAI_MODEL=gpt-4o-mini",
    "GEMINI_API_KEY=",
    "GEMINI_MODEL=gemini-2.5-flash",
    "OLLAMA_BASE_URL=http://localhost:11434",
    "OLLAMA_MODEL=llama3",
    "OLLAMA_TIMEOUT=120",
])

print("\\nDone. Next commands:")
print(r"cd backend")
print(r".\venv\Scripts\activate")
print(r"python -m pip install -r requirements.txt")
print(r"uvicorn app.main:app --reload --port 8000")
print("\\nIn another terminal:")
print(r"cd frontend")
print(r"npm run dev")
