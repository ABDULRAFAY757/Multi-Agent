from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, constr

from .agents import AgentType


class QueryRequest(BaseModel):
    """Request payload for running a multi-agent query."""

    query: constr(strip_whitespace=True, min_length=3) = Field(
        ...,
        description="Natural language question or instruction for the agent network.",
    )
    agents: Optional[List[AgentType]] = Field(
        None,
        description="Optional subset of agents to run. Defaults to automatic selection.",
    )
    include_debug: bool = Field(
        False, description="When true, include verbose debug metadata in the response."
    )


class AgentExecutionResult(BaseModel):
    """Normalized agent execution response."""

    agent_name: str
    agent_type: str
    status: str
    data: Optional[Any] = None
    timestamp: Optional[str] = None
    error: Optional[str] = None
    execution_time: Optional[float] = None


class QueryResult(BaseModel):
    """Response payload returned to the frontend."""

    query: str
    timestamp: str
    agents_activated: List[str]
    agent_responses: Dict[str, AgentExecutionResult]
    final_response: Any
    total_execution_time: float
    debug: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Optional raw payload returned when include_debug=True.",
    )


class HealthResponse(BaseModel):
    """Health and readiness probe payload."""

    status: str
    api_keys_ok: bool
    openai_available: bool
    news_api_configured: bool
    alpha_vantage_configured: bool
    cache_enabled: bool


class ConfigResponse(BaseModel):
    """Frontend-friendly configuration payload."""

    model: str
    fallback_model: str
    cache_ttl: int
    request_timeout: int
    max_retries: int