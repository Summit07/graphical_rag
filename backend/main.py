from contextlib import asynccontextmanager
from typing import Optional
from fastapi import FastAPI, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse

try:
    from backend.config import get_settings
    from backend.database import (
        close_neo4j_driver,
        get_neo4j_driver,
        retrieve_graph_facts,
        verify_neo4j_connectivity,
    )
    from backend.schemas import (
        AskRequest,
        AskResponse,
        FactItem,
        FactsResponse,
        HealthResponse,
    )
    from backend.services import generate_answer, get_openai_client
except ImportError:
    from config import get_settings
    from database import (
        close_neo4j_driver,
        get_neo4j_driver,
        retrieve_graph_facts,
        verify_neo4j_connectivity,
    )
    from schemas import (
        AskRequest,
        AskResponse,
        FactItem,
        FactsResponse,
        HealthResponse,
    )
    from services import generate_answer, get_openai_client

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
            "description": "Endpoints to query the knowledge graph and generate LLM answers.",
        },
        {
            "name": "Knowledge Graph",
            "description": "Endpoints to inspect graph facts and relationships directly.",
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
    description="Returns API status and directs users to Swagger documentation.",
)
def root():
    return {
        "message": f"Welcome to {settings.API_TITLE} v{settings.API_VERSION}",
        "swagger_docs": "/docs",
        "redoc_docs": "/redoc",
        "health_check": "/health",
        "endpoints": {
            "GET /facts": "Retrieve facts stored as nodes and relationships from Neo4j",
            "POST /ask": "Ask a question answered by OpenAI using Neo4j graph context",
            "POST /query": "Alias for /ask",
        },
    }


@app.get(
    "/health",
    response_model=HealthResponse,
    tags=["System"],
    summary="Health check & connectivity status",
    description="Checks whether Neo4j and OpenAI are configured and reachable.",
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
        neo4j_uri=settings.NEO4J_URI if settings.NEO4J_URI else None,
        openai_model=settings.OPENAI_MODEL,
        missing_configurations=missing,
        message=(
            "Graph RAG API is fully operational."
            if is_healthy
            else f"API running but incomplete setup. Missing: {missing or 'Neo4j connection failed'}"
        ),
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
    # Verify Neo4j configuration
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
    summary="Ask a question using Graph RAG",
    description=(
        "Retrieves context facts from the Neo4j knowledge graph "
        "and uses OpenAI to answer the question strictly from the retrieved graph facts."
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

    # 2. Retrieve graph facts from Neo4j
    try:
        driver = get_neo4j_driver()
        facts, _ = retrieve_graph_facts(driver, limit=request.limit or 200)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Failed to retrieve facts from Neo4j: {str(exc)}",
        )

    if not facts:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No relationships found in the Neo4j database. Add graph data first.",
        )

    # 3. Generate answer using OpenAI
    try:
        client = get_openai_client()
        answer = generate_answer(question=question, facts=facts, client=client)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Failed to generate answer via OpenAI: {str(exc)}",
        )

    return AskResponse(
        question=question,
        answer=answer,
        facts_count=len(facts),
        facts=facts,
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


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)

