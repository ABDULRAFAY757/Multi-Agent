import logging
from functools import lru_cache
from typing import Dict, List, Optional

from fastapi import APIRouter, FastAPI, HTTPException
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .agents import AgentType, Config, MainAgent, validate_api_keys
from .schemas import (
    AgentExecutionResult,
    ConfigResponse,
    HealthResponse,
    QueryRequest,
    QueryResult,
)

logger = logging.getLogger("multi_agent.api")
logging.basicConfig(level=logging.INFO)

api_router = APIRouter(prefix="/api", tags=["multi-agent"])


@lru_cache(maxsize=1)
def get_main_agent() -> MainAgent:
    """Create a singleton MainAgent instance for the API lifespan."""
    return MainAgent()


def map_agent_names(agent_list: Optional[List[AgentType]]) -> Optional[List[AgentType]]:
    """Return None or a sanitized list of AgentType values."""
    if not agent_list:
        return None
    return [AgentType(agent.value) for agent in agent_list]


def serialize_agent_responses(raw_responses: Dict[str, Dict]) -> Dict[str, AgentExecutionResult]:
    """Convert raw agent dictionaries into AgentExecutionResult models."""
    normalized: Dict[str, AgentExecutionResult] = {}
    for key, payload in raw_responses.items():
        try:
            normalized[key] = AgentExecutionResult(**payload)
        except Exception:
            logger.debug("Falling back to raw payload for %s", key)
            normalized[key] = AgentExecutionResult(
                agent_name=payload.get("agent_name", key),
                agent_type=payload.get("agent_type", key),
                status=payload.get("status", "unknown"),
                data=payload.get("data"),
                timestamp=payload.get("timestamp"),
                error=payload.get("error"),
                execution_time=payload.get("execution_time"),
            )
    return normalized


@api_router.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """Simple readiness probe for orchestration service."""
    api_keys_ok = validate_api_keys()
    return HealthResponse(
        status="ok",
        api_keys_ok=api_keys_ok,
        openai_available=Config.OPENAI_API_KEY is not None,
        news_api_configured=bool(Config.NEWS_API_KEY),
        alpha_vantage_configured=bool(Config.ALPHA_VANTAGE_KEY),
        cache_enabled=Config.CACHE_ENABLED,
    )


@api_router.get("/config", response_model=ConfigResponse)
async def get_config() -> ConfigResponse:
    """Expose non-sensitive configuration details for the frontend."""
    return ConfigResponse(
        model=Config.DEFAULT_MODEL,
        fallback_model=Config.FALLBACK_MODEL,
        cache_ttl=Config.CACHE_TTL,
        request_timeout=Config.REQUEST_TIMEOUT,
        max_retries=Config.MAX_RETRIES,
    )


@api_router.get("/agents", response_model=List[str])
async def list_agents() -> List[str]:
    """List available agent identifiers."""
    return [agent.value for agent in AgentType]


@api_router.post("/query", response_model=QueryResult)
async def run_query(request: QueryRequest) -> QueryResult:
    """Execute the orchestrator workflow for a given query."""
    agent = get_main_agent()

    try:
        results = await run_in_threadpool(
            agent.process_query,
            request.query,
            map_agent_names(request.agents),
        )
    except Exception as exc:
        logger.exception("Failed to process query")
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    responses = serialize_agent_responses(results.get("agent_responses", {}))
    result_payload = QueryResult(
        query=results["query"],
        timestamp=results["timestamp"],
        agents_activated=results["agents_activated"],
        agent_responses=responses,
        final_response=results.get("final_response"),
        total_execution_time=results.get("total_execution_time", 0.0),
        debug=results if request.include_debug else None,
    )

    return result_payload


def create_app() -> FastAPI:
    """Application factory so FastAPI can be run in different environments."""
    app = FastAPI(
        title="Multi-Agent Market Intelligence API",
        version="2.1.0",
        description="Enterprise-ready orchestration layer for market intelligence agents.",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(api_router)

    @app.get("/")
    async def root():
        """Provide a friendly landing page instead of a 404 on the root URL."""
        return {
            "message": "Multi-Agent Market Intelligence API is running.",
            "docs": "/docs",
            "openapi": "/openapi.json",
            "health": "/api/health",
            "query_endpoint": "/api/query",
        }

    return app


app = create_app()


@app.exception_handler(Exception)
async def unhandled_exception_handler(request, exc):
    logger.exception("Unhandled error during request: %s", request.url)
    return JSONResponse(status_code=500, content={"detail": "Internal Server Error"})