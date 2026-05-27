# Architecture: Multi-Agent Career + Codebase RAG Platform

## Goal

This project demonstrates a practical agentic RAG system for career artifacts and codebase intelligence. It is designed to look stronger than a normal chatbot because the user can see evidence retrieval, agent debate, critique, scoring, and UI orchestration.

## Agents

| Agent | Responsibility |
|---|---|
| Retriever Agent | Searches local resume, PDF, docs, and GitHub chunks. |
| Web Agent | Optionally enriches weak local context with fresh web snippets. |
| Builder Agent | Generates resume bullets, README text, code guidance, or project explanations. |
| Critic Agent | Flags hallucination risk, weak evidence, and overclaiming. |
| Judge Agent | Scores accuracy, ATS quality, clarity, and impact. |

## Backend flow

1. User uploads/pastes text, PDF, or GitHub repo URL.
2. Ingestion splits content into chunks.
3. Chunks are stored in a local JSON-backed vector store.
4. User prompt triggers LangGraph orchestration.
5. Retriever checks local context quality.
6. If weak, Web Agent can attempt external lookup.
7. Builder creates output.
8. Critic audits claims.
9. Judge scores the result.
10. WebSocket streams each agent message to the frontend.

## Why this is portfolio-worthy

- Shows RAG and agent orchestration together.
- Shows evaluation instead of only generation.
- Shows real-time UI engineering with WebSockets.
- Supports career-specific use cases: resume bullets, ATS scoring, repo explanation, README drafting, and interview prep.

## Upgrade path

- Replace JSON store with Qdrant, Chroma, pgvector, LanceDB, or OpenSearch.
- Replace TF-IDF retrieval with embeddings and reranking.
- Add GitHub OAuth and private repo indexing.
- Add persistent user memory.
- Add LangSmith traces for graph observability.
- Add Playwright tests for the debate UI.
