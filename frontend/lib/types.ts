export type AgentStatus = "thinking" | "done" | "warning" | "error";

export interface AgentMessage {
  agent: string;
  title: string;
  content: string;
  status: AgentStatus;
  metadata: Record<string, unknown>;
}

export interface ScoreCard {
  accuracy: number;
  ats: number;
  clarity: number;
  impact: number;
  verdict: string;
  risks: string[];
  improvements: string[];
}
