# Multi-Agent Career + Codebase RAG Platform

A real-time agentic RAG platform that combines resume intelligence, GitHub repo analysis, multi-agent critique, scoring, and a debate-style UI.

## What it does

- Ingests resume PDFs, pasted docs, job descriptions, and GitHub repos.
- Retrieves local context with lightweight hybrid search.
- Runs a LangGraph agent pipeline:
  - Retriever Agent
  - Web Agent
  - Builder Agent
  - Critic Agent
  - Judge Agent
- Streams the debate to the frontend over WebSockets.
- Scores output on accuracy, ATS quality, clarity, and impact.

## Local setup on Windows

From your root folder:

```powershell
cd E:\W
python create_mvp.py
```

### Backend

```powershell
cd E:\W\backend
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
uvicorn app.main:app --reload --port 8000
```

Backend health check:

```text
http://localhost:8000/api/health
```

### Frontend

Open a second terminal:

```powershell
cd E:\W\frontend
npm install
copy .env.example .env.local
npm run dev
```

Open:

```text
http://localhost:3000
```

## Optional LLM mode

The MVP works without an API key using deterministic fallback generation. For stronger Builder Agent prose, add this to `backend/.env`:

```env
OPENAI_API_KEY=your_key_here
OPENAI_MODEL=gpt-4o-mini
```

Then restart FastAPI.

## Optional web lookup

The Web Agent is disabled by default for stable demos. To enable basic live web snippets:

```env
WEB_SEARCH_ENABLED=true
```

## Best demo prompts

```text
Generate 4 ATS-friendly resume bullets for this platform and critique weak claims.
```

```text
Analyze my GitHub repo and generate a README section that is impressive but not fake.
```

```text
Explain this project architecture for a full-stack AI internship interview.
```

## Production upgrades

- Replace JSON store with Qdrant, pgvector, Chroma, or LanceDB.
- Add embedding reranking.
- Add GitHub OAuth for private repos.
- Add LangSmith traces.
- Add user memory and project workspaces.
- Add auth and persistent database.
