import { ScoreCard } from "@/lib/types";

function ScoreBar({ label, value }: { label: string; value: number }) {
  return (
    <div className="scoreRow">
      <div className="scoreLabel"><span>{label}</span><span>{value}/100</span></div>
      <div className="barTrack"><div className="barFill" style={{ width: `${value}%` }} /></div>
    </div>
  );
}

export default function ScoreDashboard({ score }: { score: ScoreCard | null }) {
  if (!score) {
    return (
      <section className="card">
        <h2>Judge Scoreboard</h2>
        <p className="smallStatus">No scores yet. Run a debate.</p>
      </section>
    );
  }

  return (
    <section className="card">
      <h2>Judge Scoreboard</h2>
      <div className="scoreBars">
        <ScoreBar label="Accuracy" value={score.accuracy} />
        <ScoreBar label="ATS" value={score.ats} />
        <ScoreBar label="Clarity" value={score.clarity} />
        <ScoreBar label="Impact" value={score.impact} />
      </div>
      <div className="verdict">{score.verdict}</div>
      <ul className="riskList">
        {score.risks?.slice(0, 3).map((risk) => <li key={risk}>{risk}</li>)}
      </ul>
    </section>
  );
}
