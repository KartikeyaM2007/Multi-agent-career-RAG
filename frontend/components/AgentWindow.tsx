import type { ReactNode } from "react";
import { Bot, ShieldAlert, Trophy, WandSparkles, Wifi } from "lucide-react";
import { AgentMessage } from "@/lib/types";

const icons: Record<string, ReactNode> = {
  "Retriever Agent": <Bot size={18} />,
  "Web Agent": <Wifi size={18} />,
  "Builder Agent": <WandSparkles size={18} />,
  "Critic Agent": <ShieldAlert size={18} />,
  "Judge Agent": <Trophy size={18} />,
};

export default function AgentWindow({ agent, messages }: { agent: string; messages: AgentMessage[] }) {
  const latest = messages[messages.length - 1];
  return (
    <div className="agentWindow">
      <div className="agentTop">
        <div className="agentName">{icons[agent]} {agent}</div>
        <span className={`statusDot ${latest?.status || ""}`} />
      </div>
      {messages.length === 0 ? (
        <p className="empty">Waiting for the global prompt...</p>
      ) : (
        messages.map((message, index) => (
          <article className="message" key={`${message.agent}-${index}`}>
            <h3>{message.title}</h3>
            <p>{message.content}</p>
          </article>
        ))
      )}
    </div>
  );
}
