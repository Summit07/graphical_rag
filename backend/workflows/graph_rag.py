import logging
import time
from typing import Any, Dict, List, Optional, TypedDict

from langgraph.graph import END, START, StateGraph

logger = logging.getLogger(__name__)

try:
    from backend.core.config import get_settings
    from backend.database.neo4j import get_neo4j_driver, retrieve_graph_facts
    from backend.services.jev_service import evaluate_with_jev
    from backend.services.llm_service import call_groq_llm, call_openai_llm
except ImportError:
    from core.config import get_settings
    from database.neo4j import get_neo4j_driver, retrieve_graph_facts
    from services.jev_service import evaluate_with_jev
    from services.llm_service import call_groq_llm, call_openai_llm


class GraphRAGState(TypedDict):
    """
    State object passed between nodes in the LangGraph Graph RAG workflow.
    Supports Jev deterministic System One fast-path & multi-LLM failover tracking.
    """
    question: str
    limit: int
    facts: List[str]
    structured_facts: List[Dict[str, Any]]
    facts_count: int
    retrieval_status: str              # "success" | "empty" | "error"
    answer: str
    workflow_steps: List[str]          # Node execution trail
    preferred_provider: Optional[str]  # Requested provider ("auto" | "jev" | "openai" | "groq")
    llm_provider: str                  # Actual provider used ("jev" | "openai" | "groq" | "none")
    model_used: str                    # Actual model used
    fallback_triggered: bool           # True if failover occurred
    fallback_reason: Optional[str]     # Reason for failover (e.g. rate limit, quota)
    primary_failed: bool               # Internal flag for conditional routing
    execution_time_seconds: float
    error: Optional[str]
    deterministic: bool                # True if answered deterministically by Jev
    jev_decision: Optional[str]        # "deterministic" | "llm_synthesis" | "insufficient"
    jev_confidence: Optional[float]    # Confidence probability (0.0 to 1.0)
    deterministic_answer: Optional[str]
    jev_engine: Optional[str]
    tokens_spent: int


def _resolve_providers(state: GraphRAGState):
    """Determine primary and secondary fallback providers based on state & config."""
    settings = get_settings()
    pref = (state.get("preferred_provider") or settings.PRIMARY_LLM_PROVIDER).lower()

    if pref == "groq":
        primary = "groq" if settings.has_groq() else "openai"
        secondary = "openai" if settings.has_openai() and settings.ENABLE_LLM_FALLBACK else None
    else:
        primary = "openai" if settings.has_openai() else "groq"
        secondary = "groq" if settings.has_groq() and settings.ENABLE_LLM_FALLBACK else None

    # If primary has no credentials, fallback if secondary has credentials
    if primary == "openai" and not settings.has_openai() and settings.has_groq():
        primary = "groq"
        secondary = None
    elif primary == "groq" and not settings.has_groq() and settings.has_openai():
        primary = "openai"
        secondary = None

    return primary, secondary


def retrieve_facts_node(state: GraphRAGState) -> Dict[str, Any]:
    """
    Node 1: Retrieve knowledge graph facts from Neo4j.
    """
    steps = state.get("workflow_steps", []) + ["retrieve_facts"]
    limit = state.get("limit", 200)

    try:
        driver = get_neo4j_driver()
        facts, structured = retrieve_graph_facts(driver, limit=limit)

        if not facts:
            return {
                "facts": [],
                "structured_facts": [],
                "facts_count": 0,
                "retrieval_status": "empty",
                "workflow_steps": steps,
            }

        return {
            "facts": facts,
            "structured_facts": structured,
            "facts_count": len(facts),
            "retrieval_status": "success",
            "workflow_steps": steps,
        }
    except Exception as exc:
        logger.error(f"Error retrieving facts from Neo4j: {exc}")
        return {
            "facts": [],
            "structured_facts": [],
            "facts_count": 0,
            "retrieval_status": "error",
            "error": str(exc),
            "workflow_steps": steps,
        }


def route_after_retrieval(state: GraphRAGState) -> str:
    """
    Conditional edge router:
    If facts are found and Jev is enabled, route to Jev System One evaluation.
    If graph is empty or in error, route to 'handle_empty_facts'.
    """
    status = state.get("retrieval_status", "")
    facts = state.get("facts", [])

    if status == "empty" or not facts or status == "error":
        return "handle_empty_facts"

    settings = get_settings()
    pref = (state.get("preferred_provider") or "").lower()

    # If user explicitly asked for OpenAI or Groq, bypass Jev unless auto/jev
    if pref in ["openai", "groq"] and pref != "jev" and pref != "auto":
        return "generate_answer_primary"

    if settings.is_jev_enabled():
        return "evaluate_with_jev"

    return "generate_answer_primary"


def evaluate_with_jev_node(state: GraphRAGState) -> Dict[str, Any]:
    """
    Node 2: Evaluate question against facts using TypeSafe Jev System One decision framework.
    Determines whether the query can be answered deterministically (<10ms, 0 tokens)
    or requires full LLM synthesis.
    """
    steps = state.get("workflow_steps", []) + ["evaluate_with_jev"]
    question = state["question"]
    facts = state["facts"]
    structured = state.get("structured_facts", [])

    jev_result = evaluate_with_jev(
        question=question,
        facts=facts,
        structured_facts=structured,
    )

    return {
        "jev_decision": jev_result["decision"],
        "jev_confidence": jev_result["confidence"],
        "deterministic_answer": jev_result.get("deterministic_answer"),
        "jev_engine": jev_result.get("engine", "jev-system-one"),
        "workflow_steps": steps,
    }


def route_after_jev(state: GraphRAGState) -> str:
    """
    Conditional edge router after Jev evaluation:
    - If deterministic: routes to 'answer_deterministic_jev' (0 tokens spent).
    - If insufficient: routes to 'handle_empty_facts'.
    - If open-ended / generative synthesis: routes to 'generate_answer_primary'.
    """
    decision = state.get("jev_decision", "llm_synthesis")
    det_ans = state.get("deterministic_answer")

    if decision == "deterministic" and det_ans:
        return "answer_deterministic_jev"
    if decision == "insufficient":
        return "handle_empty_facts"
    return "generate_answer_primary"


def answer_deterministic_jev_node(state: GraphRAGState) -> Dict[str, Any]:
    """
    Node 3A: Produces ultra-fast, 100% deterministic, hallucination-free answer
    derived directly from knowledge graph relations without spending any LLM tokens.
    """
    steps = state.get("workflow_steps", []) + ["answer_deterministic_jev"]
    det_answer = state.get("deterministic_answer") or "Direct deterministic answer resolved by Jev."
    engine = state.get("jev_engine") or "jev-decision-engine"

    return {
        "answer": det_answer,
        "llm_provider": "jev",
        "model_used": engine,
        "deterministic": True,
        "tokens_spent": 0,
        "fallback_triggered": False,
        "workflow_steps": steps,
    }


def handle_empty_facts_node(state: GraphRAGState) -> Dict[str, Any]:
    """
    Node 3B (Fallback): Handles empty or insufficient graph retrieval gracefully without wasting LLM tokens.
    """
    steps = state.get("workflow_steps", []) + ["handle_empty_facts"]
    error = state.get("error")

    if error:
        fallback_msg = f"Could not retrieve facts from Neo4j: {error}"
    else:
        fallback_msg = (
            "No relationships found in the Neo4j knowledge graph. "
            "Please populate graph data in Neo4j first."
        )

    return {
        "answer": fallback_msg,
        "llm_provider": "none",
        "model_used": "none",
        "deterministic": True,
        "tokens_spent": 0,
        "fallback_triggered": False,
        "workflow_steps": steps,
    }


def generate_answer_primary_node(state: GraphRAGState) -> Dict[str, Any]:
    """
    Node 3C: Attempt answer generation with the primary LLM provider (OpenAI or Groq).
    Invoked when Jev determines that generative synthesis, comparison, or reasoning is required.
    """
    steps = state.get("workflow_steps", []) + ["generate_answer_primary"]
    question = state["question"]
    facts = state["facts"]
    settings = get_settings()

    primary, secondary = _resolve_providers(state)

    try:
        if primary == "groq":
            model = settings.GROQ_MODEL
            answer = call_groq_llm(question=question, facts=facts, model=model)
        else:
            model = settings.OPENAI_MODEL
            answer = call_openai_llm(question=question, facts=facts, model=model)

        return {
            "answer": answer,
            "llm_provider": primary,
            "model_used": model,
            "deterministic": False,
            "fallback_triggered": False,
            "primary_failed": False,
            "workflow_steps": steps,
        }

    except Exception as exc:
        logger.warning(
            f"Primary LLM ({primary}) failed: {exc}. "
            f"{'Failing over to ' + secondary if secondary else 'No fallback available.'}"
        )

        if secondary:
            return {
                "primary_failed": True,
                "fallback_reason": f"Primary {primary.upper()} error: {str(exc)}",
                "workflow_steps": steps,
            }
        else:
            return {
                "answer": f"Error generating answer with {primary.upper()}: {str(exc)}",
                "llm_provider": primary,
                "model_used": "error",
                "deterministic": False,
                "fallback_triggered": False,
                "primary_failed": False,
                "error": str(exc),
                "workflow_steps": steps,
            }


def route_after_primary(state: GraphRAGState) -> str:
    """
    Conditional edge router:
    If primary LLM failed (out of tokens, rate limit, quota, outage),
    dynamically switch and route to 'generate_answer_fallback'.
    """
    if state.get("primary_failed", False):
        return "generate_answer_fallback"
    return "finalize_response"


def generate_answer_fallback_node(state: GraphRAGState) -> Dict[str, Any]:
    """
    Node 3D (Failover): Executes generation with the secondary fallback LLM
    when the primary LLM is out of tokens, rate limited, or unavailable.
    """
    steps = state.get("workflow_steps", []) + ["generate_answer_fallback"]
    question = state["question"]
    facts = state["facts"]
    settings = get_settings()

    primary, secondary = _resolve_providers(state)
    target = secondary or "groq"

    try:
        if target == "groq":
            model = settings.GROQ_MODEL
            answer = call_groq_llm(question=question, facts=facts, model=model)
        else:
            model = settings.OPENAI_MODEL
            answer = call_openai_llm(question=question, facts=facts, model=model)

        return {
            "answer": answer,
            "llm_provider": target,
            "model_used": model,
            "deterministic": False,
            "fallback_triggered": True,
            "workflow_steps": steps,
        }
    except Exception as exc:
        combined_error = f"Both primary ({primary}) and fallback ({target}) failed. Fallback error: {str(exc)}"
        logger.error(combined_error)
        return {
            "answer": combined_error,
            "llm_provider": target,
            "model_used": "error",
            "deterministic": False,
            "fallback_triggered": True,
            "error": combined_error,
            "workflow_steps": steps,
        }


def finalize_response_node(state: GraphRAGState) -> Dict[str, Any]:
    """
    Node 4: Final validation and execution trail recording.
    """
    steps = state.get("workflow_steps", []) + ["finalize_response"]
    return {
        "workflow_steps": steps,
    }


def create_graphrag_workflow() -> StateGraph:
    """
    Build and compile the LangGraph StateGraph orchestration pipeline
    with Jev deterministic System One fast-path & automated multi-LLM failover.
    """
    workflow = StateGraph(GraphRAGState)

    # Add Nodes
    workflow.add_node("retrieve_facts", retrieve_facts_node)
    workflow.add_node("handle_empty_facts", handle_empty_facts_node)
    workflow.add_node("evaluate_with_jev", evaluate_with_jev_node)
    workflow.add_node("answer_deterministic_jev", answer_deterministic_jev_node)
    workflow.add_node("generate_answer_primary", generate_answer_primary_node)
    workflow.add_node("generate_answer_fallback", generate_answer_fallback_node)
    workflow.add_node("finalize_response", finalize_response_node)

    # Edge 1: START -> retrieve_facts
    workflow.add_edge(START, "retrieve_facts")

    # Edge 2: Check if facts exist -> evaluate_with_jev or handle_empty_facts or generate_answer_primary
    workflow.add_conditional_edges(
        "retrieve_facts",
        route_after_retrieval,
        {
            "evaluate_with_jev": "evaluate_with_jev",
            "generate_answer_primary": "generate_answer_primary",
            "handle_empty_facts": "handle_empty_facts",
        },
    )

    # Edge 3: Jev Decision Routing
    workflow.add_conditional_edges(
        "evaluate_with_jev",
        route_after_jev,
        {
            "answer_deterministic_jev": "answer_deterministic_jev",
            "generate_answer_primary": "generate_answer_primary",
            "handle_empty_facts": "handle_empty_facts",
        },
    )

    # Edge 4: Primary LLM Success or Failover
    workflow.add_conditional_edges(
        "generate_answer_primary",
        route_after_primary,
        {
            "generate_answer_fallback": "generate_answer_fallback",
            "finalize_response": "finalize_response",
        },
    )

    # Convergence to Finalize
    workflow.add_edge("answer_deterministic_jev", "finalize_response")
    workflow.add_edge("generate_answer_fallback", "finalize_response")
    workflow.add_edge("handle_empty_facts", "finalize_response")
    workflow.add_edge("finalize_response", END)

    return workflow.compile()


# Singleton compiled graph instance
compiled_graph = create_graphrag_workflow()


def execute_graphrag_workflow(
    question: str,
    limit: int = 200,
    model: Optional[str] = None,
    preferred_provider: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Executes the full LangGraph Graph RAG workflow with Jev deterministic fast-path & multi-LLM failover.
    Traced end-to-end automatically in LangSmith.
    """
    start_time = time.time()
    initial_state: GraphRAGState = {
        "question": question,
        "limit": limit,
        "facts": [],
        "structured_facts": [],
        "facts_count": 0,
        "retrieval_status": "pending",
        "answer": "",
        "workflow_steps": [],
        "preferred_provider": preferred_provider,
        "llm_provider": "pending",
        "model_used": model or "pending",
        "fallback_triggered": False,
        "fallback_reason": None,
        "primary_failed": False,
        "execution_time_seconds": 0.0,
        "error": None,
        "deterministic": False,
        "jev_decision": None,
        "jev_confidence": None,
        "deterministic_answer": None,
        "jev_engine": None,
        "tokens_spent": 0,
    }

    final_state = compiled_graph.invoke(initial_state)
    duration = round(time.time() - start_time, 3)
    final_state["execution_time_seconds"] = duration

    return final_state


def get_workflow_mermaid() -> str:
    """Returns the Mermaid syntax diagram of the LangGraph workflow."""
    return compiled_graph.get_graph().draw_mermaid()
