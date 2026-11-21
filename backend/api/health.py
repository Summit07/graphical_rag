from fastapi import APIRouter

try:
    from backend.core.config import get_settings
    from backend.database.neo4j import verify_neo4j_connectivity
    from backend.schemas.models import HealthResponse
except ImportError:
    from core.config import get_settings
    from database.neo4j import verify_neo4j_connectivity
    from schemas.models import HealthResponse

router = APIRouter(tags=["System"])


@router.get(
    "/",
    summary="Root / Overview",
    description="Returns API status, active features, and directs users to Swagger documentation.",
)
def root():
    settings = get_settings()
    active_providers = settings.get_active_providers()
    return {
        "message": f"Welcome to {settings.API_TITLE} v{settings.API_VERSION}",
        "swagger_docs": "/docs",
        "redoc_docs": "/redoc",
        "health_check": "/health",
        "frameworks": {
            "orchestrator": "LangGraph (StateGraph)",
            "decision_engine": "Jev (TypeSafe System One deterministic fast-path)",
            "jev_enabled": settings.is_jev_enabled(),
            "llm_providers": active_providers,
            "primary_llm": settings.PRIMARY_LLM_PROVIDER,
            "failover_enabled": settings.ENABLE_LLM_FALLBACK and len([p for p in active_providers if p != "jev"]) > 1,
            "observability": "LangSmith",
            "evaluation": "DeepEval",
        },
        "endpoints": {
            "GET /facts": "Retrieve facts stored as nodes and relationships from Neo4j",
            "POST /ask": "Ask a question with automatic multi-LLM failover (OpenAI <-> Groq)",
            "POST /query": "Alias for /ask",
            "GET /workflow/graph": "Inspect the LangGraph state machine topology and Mermaid flowchart",
            "POST /eval/run": "Run DeepEval evaluation over benchmark dataset",
            "GET /eval/latest": "Get latest DeepEval evaluation results",
            "GET /eval/benchmark": "Get default evaluation benchmark questions",
        },
    }


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Health check & connectivity status",
    description="Checks whether Neo4j, OpenAI, Groq, LangSmith, and LangGraph are configured and operational.",
)
def health_check():
    settings = get_settings()
    missing = settings.validate_neo4j() + settings.validate_llm_providers()
    neo4j_connected = False

    if not settings.validate_neo4j():
        neo4j_connected = verify_neo4j_connectivity()

    active_providers = settings.get_active_providers()
    is_healthy = neo4j_connected and len(active_providers) > 0

    return HealthResponse(
        status="healthy" if is_healthy else "degraded",
        neo4j_connected=neo4j_connected,
        jev_enabled=settings.is_jev_enabled(),
        typesafe_configured=settings.has_typesafe(),
        openai_configured=settings.has_openai(),
        groq_configured=settings.has_groq(),
        active_providers=active_providers,
        primary_provider=settings.PRIMARY_LLM_PROVIDER,
        fallback_enabled=settings.ENABLE_LLM_FALLBACK,
        langsmith_tracing=settings.is_langsmith_enabled(),
        langsmith_project=settings.LANGCHAIN_PROJECT,
        langgraph_orchestration=True,
        ragas_available=True,
        neo4j_uri=settings.NEO4J_URI if settings.NEO4J_URI else None,
        openai_model=settings.OPENAI_MODEL,
        groq_model=settings.GROQ_MODEL,
        jev_model=settings.JEV_MODEL,
        missing_configurations=missing,
        message=(
            f"Graph RAG API is operational with Jev deterministic decision engine + LLM providers: {active_providers}."
            if is_healthy
            else f"API running but incomplete setup. Missing: {missing or 'Neo4j connection failed'}"
        ),
    )
