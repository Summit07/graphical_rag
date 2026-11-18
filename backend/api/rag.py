from fastapi import APIRouter, HTTPException, Query, status

try:
    from backend.core.config import get_settings
    from backend.database.neo4j import get_neo4j_driver, retrieve_graph_facts
    from backend.schemas.models import AskRequest, AskResponse, FactItem, FactsResponse
    from backend.services.rag_service import run_graph_rag_pipeline
except ImportError:
    from core.config import get_settings
    from database.neo4j import get_neo4j_driver, retrieve_graph_facts
    from schemas.models import AskRequest, AskResponse, FactItem, FactsResponse
    from services.rag_service import run_graph_rag_pipeline

router = APIRouter()


@router.get(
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
    settings = get_settings()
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


@router.post(
    "/ask",
    response_model=AskResponse,
    tags=["Graph RAG"],
    summary="Ask a question using Graph RAG (LangGraph + Multi-LLM Failover)",
    description=(
        "Executes the LangGraph Graph RAG state machine: retrieves facts from Neo4j, "
        "attempts primary LLM generation (OpenAI or Groq), and automatically switches to "
        "fallback LLM if the primary is out of tokens, rate-limited, or unavailable."
    ),
)
def ask_question(request: AskRequest):
    settings = get_settings()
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

    missing_llm = settings.validate_llm_providers()
    if missing_llm:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Missing LLM configuration: {', '.join(missing_llm)}. Provide OPENAI_API_KEY or GROQ_API_KEY in .env.",
        )

    # 2. Run LangGraph pipeline with automated failover
    try:
        driver = get_neo4j_driver()
        result = run_graph_rag_pipeline(
            question=question,
            limit=request.limit or 200,
            driver=driver,
            model=request.model,
            provider=request.provider,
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
        llm_provider=result.get("llm_provider", "unknown"),
        model_used=result.get("model_used", "unknown"),
        deterministic=result.get("deterministic", False),
        jev_decision=result.get("jev_decision"),
        jev_confidence=result.get("jev_confidence"),
        tokens_spent=result.get("tokens_spent", 0),
        fallback_triggered=result.get("fallback_triggered", False),
        fallback_reason=result.get("fallback_reason"),
        workflow_steps=result.get("workflow_steps", []),
        langsmith_traced=settings.is_langsmith_enabled(),
    )


@router.post(
    "/query",
    response_model=AskResponse,
    tags=["Graph RAG"],
    summary="Query Graph RAG (alias for /ask)",
    description="Convenience alias for /ask endpoint.",
)
def query_graph(request: AskRequest):
    return ask_question(request)
