import { useState } from "react";
import clsx from "clsx";

interface QueryFormProps {
  agents: string[];
  loading: boolean;
  onSubmit: (payload: { query: string; agents?: string[] }) => void;
}

export const QueryForm = ({ agents, loading, onSubmit }: QueryFormProps) => {
  const [query, setQuery] = useState("");
  const [selectedAgents, setSelectedAgents] = useState<string[]>([]);

  const toggleAgent = (agent: string) => {
    setSelectedAgents((prev) =>
      prev.includes(agent) ? prev.filter((a) => a !== agent) : [...prev, agent],
    );
  };

  const handleSubmit = (event: React.FormEvent) => {
    event.preventDefault();
    if (!query.trim()) return;
    onSubmit({ query, agents: selectedAgents.length ? selectedAgents : undefined });
  };

  return (
    <form className="card" onSubmit={handleSubmit}>
      <header style={{ marginBottom: "1.5rem" }}>
        <p className="badge success">Market Intelligence</p>
        <h1 style={{ margin: "0.5rem 0 0", fontSize: "1.75rem" }}>Ask the Multi-Agent System</h1>
        <p style={{ color: "#475569" }}>
          Combine market research, real-time news, and stock signals in a single query.
        </p>
      </header>

      <div style={{ marginBottom: "1rem" }}>
        <label htmlFor="query" style={{ fontWeight: 600, display: "block", marginBottom: "0.5rem" }}>
          Market Intelligence Query
        </label>
        <textarea
          id="query"
          rows={4}
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          placeholder="e.g. Provide a briefing on Tesla with latest news sentiment and stock signals"
        />
      </div>

      <div style={{ marginBottom: "1.25rem" }}>
        <label style={{ fontWeight: 600, display: "block", marginBottom: "0.5rem" }}>Agents</label>
        <div className="grid grid-cols">
          {agents.map((agent) => (
            <button
              type="button"
              key={agent}
              onClick={() => toggleAgent(agent)}
              className={clsx("btn-secondary", { selected: selectedAgents.includes(agent) })}
            >
              {agent.replace("_", " ")}
            </button>
          ))}
        </div>
      </div>

      <button className="btn-primary" disabled={loading}>
        {loading ? "Processing..." : "Generate Intelligence Report"}
      </button>
    </form>
  );
};

