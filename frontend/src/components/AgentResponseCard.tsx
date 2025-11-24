import type { AgentExecutionResult } from "../types";

interface AgentCardProps {
  agentKey: string;
  response: AgentExecutionResult;
}

const statusToBadge = (status: string) => {
  switch (status) {
    case "success":
      return "badge success";
    case "warning":
      return "badge warning";
    case "error":
      return "badge error";
    default:
      return "badge";
  }
};

export const AgentResponseCard = ({ agentKey, response }: AgentCardProps) => {
  return (
    <article className="card">
      <header style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        <div>
          <p style={{ margin: 0, fontSize: "0.85rem", color: "#64748b" }}>{agentKey}</p>
          <h3 style={{ margin: "0.15rem 0" }}>{response.agent_name}</h3>
        </div>
        <span className={statusToBadge(response.status)}>{response.status}</span>
      </header>

      <section style={{ marginTop: "1rem", fontSize: "0.95rem", color: "#1e293b" }}>
        {response.data ? (
          <pre style={{ whiteSpace: "pre-wrap", fontFamily: "inherit" }}>{JSON.stringify(response.data, null, 2)}</pre>
        ) : response.error ? (
          <p style={{ color: "#b91c1c" }}>{response.error}</p>
        ) : (
          <p>No data returned.</p>
        )}
      </section>
    </article>
  );
};

