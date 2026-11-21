import sys
from pathlib import Path

# Ensure backend and project root directories are in sys.path
_backend_dir = Path(__file__).resolve().parent
if str(_backend_dir) not in sys.path:
    sys.path.insert(0, str(_backend_dir))
if str(_backend_dir.parent) not in sys.path:
    sys.path.insert(0, str(_backend_dir.parent))

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

try:
    from backend.api.router import api_router
    from backend.core.config import get_settings
    from backend.database.neo4j import close_neo4j_driver, get_neo4j_driver
    from backend.middleware.rate_limit import RateLimitMiddleware
    from backend.services.rate_limiter import get_rate_limiter
except ImportError:
    from api.router import api_router
    from core.config import get_settings
    from database.neo4j import close_neo4j_driver, get_neo4j_driver
    from middleware.rate_limit import RateLimitMiddleware
    from services.rate_limiter import get_rate_limiter

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifecycle management for the FastAPI application.
    Initializes connections, validates providers, and handles graceful shutdown.
    """
    # Startup validation
    missing_neo4j = settings.validate_neo4j()
    if missing_neo4j:
        print(f"[WARNING] Missing Neo4j configuration: {', '.join(missing_neo4j)}")
    else:
        try:
            driver = get_neo4j_driver()
            driver.verify_connectivity()
            print("[INFO] ✅ Connected to Neo4j database successfully.")
        except Exception as exc:
            print(f"[WARNING] Could not connect to Neo4j on startup: {exc}")

    missing_llm = settings.validate_llm_providers()
    if missing_llm:
        print(f"[WARNING] Missing LLM configuration: {', '.join(missing_llm)}")

    active_providers = settings.get_active_providers()
    print(f"[INFO] 🤖 Active LLM Providers: {active_providers} | Primary: {settings.PRIMARY_LLM_PROVIDER}")
    if len(active_providers) >= 2 and settings.ENABLE_LLM_FALLBACK:
        print(f"[INFO] 🛡️ Multi-LLM automated failover is ENABLED between {active_providers}")

    print("[INFO] 🕸️ LangGraph state machine orchestration active.")

    if settings.is_langsmith_enabled():
        print(f"[INFO] 🔍 LangSmith tracing ACTIVE for project: {settings.LANGCHAIN_PROJECT}")
    else:
        print("[INFO] LangSmith tracing disabled. Set LANGCHAIN_TRACING_V2=true and LANGCHAIN_API_KEY to enable.")

    # Rate Limiting & Ban Service Initialization
    limiter = get_rate_limiter()
    if settings.is_rate_limiting_enabled():
        mode = "Redis Distributed Store" if limiter.is_connected() else "In-Memory Fallback Store"
        print(
            f"[INFO] 🛡️ Rate Limiting ACTIVE ({mode}): "
            f"Limit 5 req/sec (30m ban) • Limit 250 req/min (40m ban) • TTL auto-recovery"
        )

    yield

    # Shutdown: Close database connections
    close_neo4j_driver()


app = FastAPI(
    title=settings.API_TITLE,
    version=settings.API_VERSION,
    description=settings.API_DESCRIPTION,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_tags=[
        {
            "name": "Graph RAG",
            "description": "Query knowledge graph with multi-LLM failover (OpenAI + Groq) orchestrated by LangGraph.",
        },
        {
            "name": "Workflow (LangGraph)",
            "description": "Inspect the LangGraph state machine topology, failover nodes, and Mermaid diagrams.",
        },
        {
            "name": "Knowledge Graph",
            "description": "Inspect graph facts and relationships directly from Neo4j.",
        },
        {
            "name": "Evaluation (DeepEval)",
            "description": "Evaluate RAG pipeline metrics (Faithfulness, Answer Relevancy, Contextual Precision, Contextual Recall) using DeepEval.",
        },
        {
            "name": "System",
            "description": "Health check and operational endpoints.",
        },
    ],
)

# Enable CORS for cross-origin frontend requests
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Enforce Redis-backed sliding-window rate limits and automated temporary bans
app.add_middleware(RateLimitMiddleware)

# Include all modular API endpoints
app.include_router(api_router)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
