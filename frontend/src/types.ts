export type AgentStatus = "success" | "warning" | "error" | "unknown";

export interface AgentExecutionResult {
  agent_name: string;
  agent_type: string;
  status: AgentStatus;
  data?: any;
  timestamp?: string;
  error?: string | null;
  execution_time?: number | null;
}

export interface QueryResult {
  query: string;
  timestamp: string;
  agents_activated: string[];
  agent_responses: Record<string, AgentExecutionResult>;
  final_response: string;
  total_execution_time: number;
  debug?: Record<string, any> | null;
}

export interface QueryRequestBody {
  query: string;
  agents?: string[];
  include_debug?: boolean;
}

