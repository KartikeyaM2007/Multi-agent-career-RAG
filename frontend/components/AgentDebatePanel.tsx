import AgentWindow from "./AgentWindow";
import { AgentMessage } from "@/lib/types";

const agents = ["Retriever Agent", "Web Agent", "Builder Agent", "Critic Agent", "Judge Agent"];

export default function AgentDebatePanel({
  groupedMessages,
  running,
}: {
  groupedMessages: Record<string, AgentMessage[]>;
  running: boolean;
}) {
  return (
    <section className="card debate">
      <div className="debateHeader">
        <div>
          <h2>Agent Debate Arena</h2>
          <p className="smallStatus">Each agent has a job. The UI exposes orchestration instead of hiding it.</p>
        </div>
        {running && <span className="livePill">LIVE ARGUMENT MODE</span>}
      </div>
      <div className="agentGrid">
        {agents.map((agent) => (
          <AgentWindow key={agent} agent={agent} messages={groupedMessages[agent] || []} />
        ))}
      </div>
    </section>
  );
}
