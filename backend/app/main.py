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
