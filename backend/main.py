from contextlib import asynccontextmanager
from typing import List, Optional
from fastapi import FastAPI, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware

try:
    from backend.config import get_settings
    from backend.database import (
        close_neo4j_driver,
        get_neo4j_driver,
        retrieve_graph_facts,
        verify_neo4j_connectivity,
    )
    from backend.evaluation import (
        DEFAULT_BENCHMARK_CASES,
        get_latest_evaluation,
        run_ragas_evaluation,
    )
    from backend.schemas import (
        AskRequest,
        AskResponse,
        EvaluationResponse,
        EvaluationRunRequest,
        FactItem,
        FactsResponse,
        HealthResponse,
        TestCase,
        WorkflowInfoResponse,
    )
    from backend.services import (
        generate_answer,
        get_openai_client,
        run_graph_rag_pipeline,
    )
    from backend.workflow import get_workflow_mermaid
except ImportError:
    from config import get_settings
    from database import (
        close_neo4j_driver,
        get_neo4j_driver,
        retrieve_graph_facts,
        verify_neo4j_connectivity,
    )
    from evaluation import (
        DEFAULT_BENCHMARK_CASES,
        get_latest_evaluation,
        run_ragas_evaluation,
    )
    from schemas import (
        AskRequest,
        AskResponse,
        EvaluationResponse,
        EvaluationRunRequest,
        FactItem,
        FactsResponse,
        HealthResponse,
        TestCase,
        WorkflowInfoResponse,
    )
    from services import (
        generate_answer,
        get_openai_client,
        run_graph_rag_pipeline,
    )
    from workflow import get_workflow_mermaid

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager to handle startup and shutdown."""
    # Startup: Validate configurations (non-blocking)
    missing_neo4j = settings.validate_neo4j()
    missing_openai = settings.validate_openai()
    if missing_neo4j:
        print(f"[WARNING] Missing Neo4j configuration: {', '.join(missing_neo4j)}")
    if missing_openai:
        print(f"[WARNING] Missing OpenAI configuration: {', '.join(missing_openai)}")

    print("[INFO] 🕸️ LangGraph state machine orchestration active.")

    if settings.is_langsmith_enabled():
        print(f"[INFO] 🔍 LangSmith tracing ACTIVE for project: {settings.LANGCHAIN_PROJECT}")
    else:
        print("[INFO] LangSmith tracing disabled. Set LANGCHAIN_TRACING_V2=true and LANGCHAIN_API_KEY to enable.")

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
            "description": "Endpoints to query the knowledge graph and generate LLM answers orchestrated by LangGraph.",
        },
        {
            "name": "Workflow (LangGraph)",
            "description": "Inspect the LangGraph state machine topology, nodes, and Mermaid diagrams.",
        },
        {
            "name": "Knowledge Graph",
            "description": "Endpoints to inspect graph facts and relationships directly.",
        },
        {
            "name": "Evaluation (RAGAS)",
            "description": "Evaluate RAG pipeline metrics (Faithfulness, Answer Relevancy, Precision, Recall).",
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


@app.get(
    "/",
    tags=["System"],
    summary="Root / Overview",
    description="Returns API status, active features, and directs users to Swagger documentation.",
)
def root():
    return {
        "message": f"Welcome to {settings.API_TITLE} v{settings.API_VERSION}",
        "swagger_docs": "/docs",
        "redoc_docs": "/redoc",
        "health_check": "/health",
        "frameworks": {
            "orchestrator": "LangGraph (StateGraph)",
            "observability": "LangSmith",
            "evaluation": "RAGAS",
        },
        "endpoints": {
            "GET /facts": "Retrieve facts stored as nodes and relationships from Neo4j",
            "POST /ask": "Ask a question answered by OpenAI orchestrated by LangGraph",
            "POST /query": "Alias for /ask",
            "GET /workflow/graph": "Inspect the LangGraph state machine topology and Mermaid flowchart",
            "POST /eval/run": "Run RAGAS evaluation over benchmark dataset",
            "GET /eval/latest": "Get latest RAGAS evaluation results",
            "GET /eval/benchmark": "Get default evaluation benchmark questions",
        },
    }


@app.get(
    "/health",
    response_model=HealthResponse,
    tags=["System"],
    summary="Health check & connectivity status",
    description="Checks whether Neo4j, OpenAI, LangSmith, and LangGraph are configured and operational.",
)
def health_check():
    missing = settings.validate_neo4j() + settings.validate_openai()
    neo4j_connected = False

    if not settings.validate_neo4j():
        neo4j_connected = verify_neo4j_connectivity()

    openai_configured = bool(settings.OPENAI_API_KEY)
    is_healthy = neo4j_connected and openai_configured

    return HealthResponse(
        status="healthy" if is_healthy else "degraded",
        neo4j_connected=neo4j_connected,
        openai_configured=openai_configured,
        langsmith_tracing=settings.is_langsmith_enabled(),
        langsmith_project=settings.LANGCHAIN_PROJECT,
        langgraph_orchestration=True,
        ragas_available=True,
        neo4j_uri=settings.NEO4J_URI if settings.NEO4J_URI else None,
        openai_model=settings.OPENAI_MODEL,
        missing_configurations=missing,
        message=(
            "Graph RAG API is operational, orchestrated by LangGraph with LangSmith & RAGAS telemetry."
            if is_healthy
            else f"API running but incomplete setup. Missing: {missing or 'Neo4j connection failed'}"
        ),
    )


@app.get(
    "/workflow/graph",
    response_model=WorkflowInfoResponse,
    tags=["Workflow (LangGraph)"],
    summary="Inspect LangGraph workflow topology",
    description="Returns the nodes, conditional routing rules, and Mermaid flowchart definition of the LangGraph state machine.",
)
def get_workflow_info():
    mermaid_diagram = get_workflow_mermaid()
    return WorkflowInfoResponse(
        orchestrator="LangGraph StateGraph",
        nodes=["retrieve_facts", "handle_empty_facts", "generate_answer", "finalize_response"],
        routing_rules=[
            "START -> retrieve_facts",
            "retrieve_facts -> if facts present -> generate_answer",
            "retrieve_facts -> if empty facts -> handle_empty_facts",
            "generate_answer -> finalize_response -> END",
            "handle_empty_facts -> finalize_response -> END",
        ],
        mermaid_diagram=mermaid_diagram,
    )


@app.get(
    "/facts",
    response_model=FactsResponse,
    tags=["Knowledge Graph"],
    summary="Retrieve facts from Neo4j",
    description="Fetches relationships stored in Neo4j up to the specified limit.",
)
def get_facts(
    limit: int = Query(
        default=200,
        ge=1,
        le=1000,
        description="Maximum number of relationships to retrieve",
    )
):
    missing = settings.validate_neo4j()
    if missing:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Missing Neo4j configuration: {', '.join(missing)}. Please update your .env file.",
        )

    try:
        driver = get_neo4j_driver()
        facts, structured = retrieve_graph_facts(driver, limit=limit)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Could not connect to Neo4j database: {str(exc)}",
        )

    if not facts:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No relationships found. Add graph data in Neo4j first.",
        )

    structured_items = [FactItem(**item) for item in structured]
    return FactsResponse(
        facts=facts,
        structured_facts=structured_items,
        count=len(facts),
    )


@app.post(
    "/ask",
    response_model=AskResponse,
    tags=["Graph RAG"],
    summary="Ask a question using Graph RAG (LangGraph)",
    description=(
        "Executes the LangGraph Graph RAG state machine: retrieves facts from Neo4j, "
        "evaluates context, conditionally routes to answer generation or empty fallback, "
        "and validates the response. All nodes and steps are traced in LangSmith."
    ),
)
def ask_question(request: AskRequest):
    question = request.question.strip()
    if not question:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Question cannot be empty.",
        )

    # 1. Check configurations
    missing_neo4j = settings.validate_neo4j()
    if missing_neo4j:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Missing Neo4j configuration: {', '.join(missing_neo4j)}. Check your .env file.",
        )

    missing_openai = settings.validate_openai()
    if missing_openai:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Missing OpenAI configuration: {', '.join(missing_openai)}. Check your .env file.",
        )

    # 2. Run LangGraph pipeline
    try:
        driver = get_neo4j_driver()
        client = get_openai_client()
        result = run_graph_rag_pipeline(
            question=question,
            limit=request.limit or 200,
            driver=driver,
            client=client,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"LangGraph execution failed: {str(exc)}",
        )

    return AskResponse(
        question=result["question"],
        answer=result["answer"],
        facts_count=result["facts_count"],
        facts=result["facts"],
        workflow_steps=result.get("workflow_steps", []),
        langsmith_traced=settings.is_langsmith_enabled(),
    )


@app.post(
    "/query",
    response_model=AskResponse,
    tags=["Graph RAG"],
    summary="Query Graph RAG (alias for /ask)",
    description="Convenience alias for /ask endpoint.",
)
def query_graph(request: AskRequest):
    return ask_question(request)


# ==============================================================================
# RAGAS Evaluation Endpoints
# ==============================================================================

@app.get(
    "/eval/benchmark",
    response_model=List[TestCase],
    tags=["Evaluation (RAGAS)"],
    summary="Get default evaluation benchmark cases",
    description="Returns the standard benchmark dataset used to evaluate the Graph RAG pipeline with RAGAS.",
)
def get_benchmark():
    return [TestCase(**c) for c in DEFAULT_BENCHMARK_CASES]


@app.get(
    "/eval/latest",
    response_model=Optional[EvaluationResponse],
    tags=["Evaluation (RAGAS)"],
    summary="Get latest RAGAS evaluation results",
    description="Returns the most recently executed RAGAS evaluation report, scores, and diagnostics.",
)
def get_latest_eval():
    latest = get_latest_evaluation()
    if not latest:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No evaluation run found yet. Call POST /eval/run to execute an evaluation.",
        )
    return latest


@app.post(
    "/eval/run",
    response_model=EvaluationResponse,
    tags=["Evaluation (RAGAS)"],
    summary="Run RAGAS evaluation on Graph RAG pipeline",
    description=(
        "Executes RAGAS evaluation computing numeric scores for Faithfulness, "
        "Answer Relevancy, Context Precision, and Context Recall. "
        "All evaluator traces are automatically sent to LangSmith."
    ),
)
def trigger_evaluation(request: Optional[EvaluationRunRequest] = None):
    missing_openai = settings.validate_openai()
    if missing_openai:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Missing OpenAI configuration: {', '.join(missing_openai)}. Evaluation requires OPENAI_API_KEY.",
        )

    missing_neo4j = settings.validate_neo4j()
    if missing_neo4j:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Missing Neo4j configuration: {', '.join(missing_neo4j)}. Evaluation requires Neo4j connection.",
        )

    custom_cases = None
    limit = 200
    if request:
        limit = request.limit or 200
        if request.custom_cases:
            custom_cases = [c.dict() for c in request.custom_cases]

    try:
        results = run_ragas_evaluation(test_cases=custom_cases, limit=limit)
        return results
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"RAGAS evaluation failed: {str(exc)}",
        )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
