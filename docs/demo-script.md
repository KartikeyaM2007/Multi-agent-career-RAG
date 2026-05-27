# Demo Script

## 1. Start the project

Backend:

```powershell
cd E:\W\backend
.\venv\Scripts\activate
uvicorn app.main:app --reload --port 8000
```

Frontend:

```powershell
cd E:\W\frontend
npm run dev
```

Open http://localhost:3000.

## 2. Ingest evidence

Use the left ingestion card:

1. Upload your resume PDF.
2. Paste a job description or your project notes.
3. Ingest your GitHub repo URL.

## 3. Run prompts

Try these:

```text
Generate 4 ATS-friendly resume bullets for my strongest AI projects. Critic must flag weak claims.
```

```text
Analyze my GitHub repo and produce a README section that sounds impressive but not fake.
```

```text
What should I say in an interview when asked about this project architecture?
```

## 4. What to highlight in a video

- The Retriever Agent cites local context.
- The Builder Agent creates the artifact.
- The Critic Agent calls out hallucination risk.
- The Judge Agent gives visible scores.
- The UI exposes the agent workflow instead of hiding everything behind one response.
