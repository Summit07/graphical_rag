import logging
from typing import Any, Dict, List, Optional
from openai import OpenAI

logger = logging.getLogger(__name__)

try:
    from langsmith import traceable
except ImportError:
    def traceable(*args, **kwargs):
        def decorator(fn):
            return fn
        return decorator

try:
    from backend.core.config import get_settings
    from backend.services.llm_service import call_groq_llm, call_openai_llm
except ImportError:
    from core.config import get_settings
    from services.llm_service import call_groq_llm, call_openai_llm


@traceable(name="LLM Answer Generation", run_type="llm")
def generate_answer(
    question: str,
    facts: List[str],
    client: Optional[OpenAI] = None,
    model: Optional[str] = None,
    provider: Optional[str] = None,
) -> str:
    """
    Generate an answer using the specified or default LLM provider.
    Maintains full backward compatibility with previous call signatures.
    """
    settings = get_settings()
    target_provider = (provider or settings.PRIMARY_LLM_PROVIDER).lower()

    if target_provider == "groq" or (not settings.has_openai() and settings.has_groq()):
        return call_groq_llm(question=question, facts=facts, model=model)
    return call_openai_llm(question=question, facts=facts, model=model)


@traceable(name="Graph RAG Pipeline (LangGraph)", run_type="chain")
def run_graph_rag_pipeline(
    question: str,
    limit: int = 200,
    driver: Optional[Any] = None,
    client: Optional[OpenAI] = None,
    model: Optional[str] = None,
    provider: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Executes the Graph RAG pipeline orchestrated by LangGraph with multi-LLM failover.
    Traced in LangSmith as a state machine chain:
      START ➔ retrieve_facts ➔ (router) ➔ generate_answer_primary ➔ (fallback if error) ➔ finalize_response ➔ END
    """
    try:
        from workflows.graph_rag import execute_graphrag_workflow
    except ImportError:
        from workflows.graph_rag import execute_graphrag_workflow

    state_result = execute_graphrag_workflow(
        question=question,
        limit=limit,
        model=model,
        preferred_provider=provider,
    )

    return {
        "question": state_result["question"],
        "answer": state_result["answer"],
        "facts": state_result["facts"],
        "facts_count": state_result["facts_count"],
        "structured_facts": state_result["structured_facts"],
        "workflow_steps": state_result["workflow_steps"],
        "llm_provider": state_result["llm_provider"],
        "model_used": state_result["model_used"],
        "fallback_triggered": state_result["fallback_triggered"],
        "fallback_reason": state_result["fallback_reason"],
        "deterministic": state_result.get("deterministic", False),
        "jev_decision": state_result.get("jev_decision"),
        "jev_confidence": state_result.get("jev_confidence"),
        "tokens_spent": state_result.get("tokens_spent", 0),
        "execution_time_seconds": state_result["execution_time_seconds"],
        "retrieval_status": state_result["retrieval_status"],
        "error": state_result["error"],
    }
