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
