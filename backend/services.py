from typing import Any, Dict, List, Optional
from openai import OpenAI

try:
    from langsmith import traceable
    from langsmith.wrappers import wrap_openai
except ImportError:
    def traceable(*args, **kwargs):
        def decorator(fn):
            return fn
        return decorator

    def wrap_openai(client):
        return client

try:
    from backend.config import get_settings
    from backend.database import get_neo4j_driver, retrieve_graph_facts
except ImportError:
    from config import get_settings
    from database import get_neo4j_driver, retrieve_graph_facts

_client: Optional[OpenAI] = None


def get_openai_client() -> OpenAI:
    """
    Get or create singleton OpenAI client wrapped with LangSmith observability.
    LangSmith wrapper automatically logs token usage, latency, prompt parameters,
    and completions to LangSmith.
    """
    global _client
    settings = get_settings()
    missing = settings.validate_openai()
    if missing:
        raise ValueError(f"Missing OpenAI configuration: {', '.join(missing)}")

    if _client is None:
        raw_client = OpenAI(api_key=settings.OPENAI_API_KEY)
        # Wrap OpenAI client for automatic LangSmith tracing
        _client = wrap_openai(raw_client)
    return _client


@traceable(name="OpenAI Answer Generation", run_type="llm")
def generate_answer(
    question: str,
    facts: List[str],
    client: Optional[OpenAI] = None,
    model: Optional[str] = None,
) -> str:
    """Generate an answer using retrieved graph facts and OpenAI."""
    if client is None:
        client = get_openai_client()

    settings = get_settings()
    selected_model = model or settings.OPENAI_MODEL

    context = "\n".join(facts)

    response = client.chat.completions.create(
        model=selected_model,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a helpful Graph RAG assistant. "
                    "Answer using only the supplied graph facts. "
                    "Do not invent products, relationships, or sellers. "
                    "If the facts do not answer the question, "
                    "say that the graph does not contain enough information."
                ),
            },
            {
                "role": "user",
                "content": (
                    f"Graph facts:\n{context}\n\n"
                    f"Question: {question}\n\n"
                    "Give a clear, simple answer."
                ),
            },
        ],
        temperature=0,
    )

    return response.choices[0].message.content


@traceable(name="Graph RAG Pipeline (LangGraph)", run_type="chain")
def run_graph_rag_pipeline(
    question: str,
    limit: int = 200,
    driver: Optional[Any] = None,
    client: Optional[OpenAI] = None,
    model: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Executes the Graph RAG pipeline orchestrated by LangGraph.
    Traced in LangSmith as a state machine chain:
      START ➔ retrieve_facts ➔ (router) ➔ generate_answer ➔ finalize_response ➔ END
    """
    try:
        from backend.workflow import execute_graphrag_workflow
    except ImportError:
        from workflow import execute_graphrag_workflow

    state_result = execute_graphrag_workflow(
        question=question,
        limit=limit,
        model=model,
    )

    return {
        "question": state_result["question"],
        "answer": state_result["answer"],
        "facts": state_result["facts"],
        "facts_count": state_result["facts_count"],
        "structured_facts": state_result["structured_facts"],
        "workflow_steps": state_result["workflow_steps"],
        "execution_time_seconds": state_result["execution_time_seconds"],
        "retrieval_status": state_result["retrieval_status"],
        "error": state_result["error"],
    }
