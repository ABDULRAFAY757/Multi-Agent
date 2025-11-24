interface InsightsPanelProps {
  summary: string;
  totalTime?: number;
}

export const InsightsPanel = ({ summary, totalTime }: InsightsPanelProps) => {
  if (!summary) return null;

  return (
    <section className="card">
      <header style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        <div>
          <p className="badge success">Executive Summary</p>
          <h2 style={{ margin: "0.25rem 0" }}>Synthesized Intelligence</h2>
        </div>
        {typeof totalTime === "number" && (
          <span style={{ color: "#475569", fontWeight: 600 }}>{totalTime.toFixed(2)}s total</span>
        )}
      </header>

      <article style={{ marginTop: "1rem", whiteSpace: "pre-wrap" }}>{summary}</article>
    </section>
  );
};

