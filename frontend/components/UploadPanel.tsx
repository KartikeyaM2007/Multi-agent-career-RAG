"use client";

import { useState } from "react";
import { FileUp, GitBranch, Trash2 } from "lucide-react";
import { postJson } from "@/lib/api";

export default function UploadPanel({ apiUrl }: { apiUrl: string }) {
  const [title, setTitle] = useState("My resume / project context");
  const [text, setText] = useState("");
  const [repoUrl, setRepoUrl] = useState("https://github.com/KartikeyaM2007/kartik-portfolio");
  const [status, setStatus] = useState("");

  async function ingestText() {
    setStatus("Ingesting text...");
    const data = await postJson<{ chunks: number }>(`${apiUrl}/api/ingest/text`, { title, text, source: "manual" });
    setStatus(`Text ingested: ${data.chunks} chunks.`);
  }

  async function ingestRepo() {
    setStatus("Cloning and chunking repo...");
    const data = await postJson<{ chunks: number }>(`${apiUrl}/api/ingest/repo`, { repo_url: repoUrl, max_files: 120 });
    setStatus(`Repo ingested: ${data.chunks} chunks.`);
  }

  async function uploadPdf(file: File | null) {
    if (!file) return;
    setStatus("Uploading PDF...");
    const form = new FormData();
    form.append("file", file);
    const response = await fetch(`${apiUrl}/api/ingest/pdf`, { method: "POST", body: form });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "PDF upload failed");
    setStatus(`PDF ingested: ${data.chunks} chunks.`);
  }

  async function resetStore() {
    setStatus("Resetting store...");
    await fetch(`${apiUrl}/api/reset-store`, { method: "POST" });
    setStatus("Local document store reset.");
  }

  return (
    <section className="card">
      <h2>Ingest Evidence</h2>
      <p className="smallStatus">Feed the agents your resume, PDFs, docs, or GitHub repo before asking serious questions.</p>
      <div className="uploadGrid">
        <div>
          <label>Context title</label>
          <input value={title} onChange={(event) => setTitle(event.target.value)} />
        </div>
        <div>
          <label>PDF resume/doc</label>
          <input type="file" accept="application/pdf" onChange={(event) => uploadPdf(event.target.files?.[0] || null)} />
        </div>
        <div className="wide">
          <label>Paste resume / JD / notes</label>
          <textarea value={text} onChange={(event) => setText(event.target.value)} placeholder="Paste your resume, job description, or project notes..." />
        </div>
        <div className="wide">
          <label>GitHub repo URL</label>
          <input value={repoUrl} onChange={(event) => setRepoUrl(event.target.value)} />
        </div>
      </div>
      <div className="uploadActions">
        <button onClick={ingestText} disabled={text.trim().length < 10}><FileUp size={16} /> Ingest Text</button>
        <button onClick={ingestRepo} disabled={!repoUrl.trim()}><GitBranch size={16} /> Ingest Repo</button>
        <button onClick={resetStore}><Trash2 size={16} /> Reset</button>
      </div>
      <div className="smallStatus">{status}</div>
    </section>
  );
}
