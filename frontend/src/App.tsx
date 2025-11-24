import { useMutation, useQuery } from "@tanstack/react-query";
import { useMemo, useState } from "react";

import { fetchAgents, fetchConfig, runQuery } from "./api/client";
import { AgentResponseCard } from "./components/AgentResponseCard";
import { InsightsPanel } from "./components/InsightsPanel";
import { QueryForm } from "./components/QueryForm";
import type { QueryResult } from "./types";

function App() {
  const [result, setResult] = useState<QueryResult | null>(null);

  const agentsQuery = useQuery({
    queryKey: ["agents"],
    queryFn: fetchAgents,
  });

  const configQuery = useQuery({
    queryKey: ["config"],
    queryFn: fetchConfig,
  });

  const mutation = useMutation({
    mutationFn: runQuery,
    onSuccess: (data) => setResult(data),
  });

  const agents = useMemo(() => agentsQuery.data ?? [], [agentsQuery.data]);

  return (
    <div className="app-shell">
      <QueryForm agents={agents} loading={mutation.isLoading} onSubmit={(payload) => mutation.mutate(payload)} />

      {configQuery.data && (
        <section className="card" style={{ display: "flex", gap: "2rem", flexWrap: "wrap" }}>
          <div>
            <p className="label">Primary Model</p>
            <p className="value">{configQuery.data.model}</p>
          </div>
          <div>
            <p className="label">Fallback Model</p>
            <p className="value">{configQuery.data.fallback_model}</p>
          </div>
          <div>
            <p className="label">Cache TTL</p>
            <p className="value">{configQuery.data.cache_ttl}s</p>
          </div>
          <div>
            <p className="label">Request Timeout</p>
            <p className="value">{configQuery.data.request_timeout}s</p>
          </div>
        </section>
      )}

      {mutation.isLoading && (
        <div className="card loading" aria-live="polite">
          Generating multi-agent briefing
        </div>
      )}

      {mutation.isError && <div className="card badge error">Unable to generate report. Please try again.</div>}

      {result && (
        <>
          <InsightsPanel summary={result.final_response} totalTime={result.total_execution_time} />
          <section className="results-grid">
            {Object.entries(result.agent_responses).map(([key, response]) => (
              <AgentResponseCard key={key} agentKey={key} response={response} />
            ))}
          </section>
        </>
      )}
    </div>
  );
}

export default App;

