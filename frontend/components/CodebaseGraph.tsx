const nodes = [
  { title: "Input", body: "Resume · PDF · GitHub · Prompt" },
  { title: "Retriever", body: "Hybrid local RAG" },
  { title: "Web", body: "Optional fresh lookup" },
  { title: "Debate", body: "Builder ↔ Critic" },
  { title: "Judge", body: "ATS · clarity · impact" },
];

export default function CodebaseGraph() {
  return (
    <section className="card">
      <h2>System Flow</h2>
      <p className="smallStatus">The architecture is demo-friendly: simple enough to run, serious enough to discuss in interviews.</p>
      <div className="graphCanvas">
        {nodes.map((node, index) => (
          <div key={node.title} className="graphNode">
            <strong>{node.title}</strong>
            <span>{node.body}</span>
            {index < nodes.length - 1 && <div className="arrow">→</div>}
          </div>
        ))}
      </div>
    </section>
  );
}
