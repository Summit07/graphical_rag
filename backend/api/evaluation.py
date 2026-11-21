from typing import List, Optional
from fastapi import APIRouter, HTTPException, status

try:
    from backend.core.config import get_settings
    from backend.evaluation.deepeval_evaluator import (
        DEFAULT_BENCHMARK_CASES,
        get_latest_evaluation,
        run_deepeval_evaluation,
    )
    from backend.schemas.models import EvaluationResponse, EvaluationRunRequest, TestCase
except ImportError:
    from core.config import get_settings
    from evaluation.deepeval_evaluator import (
        DEFAULT_BENCHMARK_CASES,
        get_latest_evaluation,
        run_deepeval_evaluation,
    )
    from schemas.models import EvaluationResponse, EvaluationRunRequest, TestCase

router = APIRouter(tags=["Evaluation (DeepEval)"])


@router.get(
    "/eval/benchmark",
    response_model=List[TestCase],
    summary="Get default evaluation benchmark cases",
    description="Returns the standard benchmark dataset used to evaluate the Graph RAG pipeline with DeepEval.",
)
def get_benchmark():
    return [TestCase(**c) for c in DEFAULT_BENCHMARK_CASES]


@router.get(
    "/eval/latest",
    response_model=Optional[EvaluationResponse],
    summary="Get latest DeepEval evaluation results",
    description="Returns the most recently executed DeepEval evaluation report, scores, and diagnostics.",
)
def get_latest_eval():
    latest = get_latest_evaluation()
    if not latest:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No evaluation run found yet. Call POST /eval/run to execute an evaluation.",
        )
    return latest


@router.post(
    "/eval/run",
    response_model=EvaluationResponse,
    summary="Run DeepEval evaluation on Graph RAG pipeline",
    description=(
        "Executes DeepEval evaluation computing numeric scores for Faithfulness, "
        "Answer Relevancy, Contextual Precision, and Contextual Recall. "
        "Uses Groq or OpenAI as the evaluator model and logs traces to LangSmith."
    ),
)
def trigger_evaluation(request: Optional[EvaluationRunRequest] = None):
    settings = get_settings()
    missing_llm = settings.validate_llm_providers()
    if missing_llm:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Missing LLM configuration: {', '.join(missing_llm)}. Evaluation requires an active LLM key.",
        )

    missing_neo4j = settings.validate_neo4j()
    if missing_neo4j:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Missing Neo4j configuration: {', '.join(missing_neo4j)}. Evaluation requires Neo4j connection.",
        )

    custom_cases = None
    limit = 200
    preferred_provider = None
    if request:
        limit = request.limit or 200
        preferred_provider = request.preferred_provider
        if request.custom_cases:
            custom_cases = [c.dict() for c in request.custom_cases]

    try:
        results = run_deepeval_evaluation(
            test_cases=custom_cases,
            limit=limit,
            preferred_provider=preferred_provider,
        )
        return results
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"DeepEval evaluation failed: {str(exc)}",
        )
