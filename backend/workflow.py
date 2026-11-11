import time
from typing import Any, Dict, List, Optional, TypedDict

from langgraph.graph import END, START, StateGraph

try:
    from backend.config import get_settings
    from backend.database import get_neo4j_driver, retrieve_graph_facts
    from backend.services import generate_answer, get_openai_client
except ImportError:
    from config import get_settings
    from database import get_neo4j_driver, retrieve_graph_facts
    from services import generate_answer, get_openai_client


class GraphRAGState(TypedDict):
    """
    State object passed between nodes in the LangGraph Graph RAG workflow.
    """
    question: str
    limit: int
    facts: List[str]
    structured_facts: List[Dict[str, Any]]
    facts_count: int
    retrieval_status: str              # "success" | "empty" | "error"
    answer: str
    workflow_steps: List[str]          # Node execution trail
    model: str
    execution_time_seconds: float
    error: Optional[str]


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
    Routes to 'handle_empty_facts' if no relationships were found or an error occurred,
    otherwise routes to 'generate_answer'.
    """
    status = state.get("retrieval_status", "")
    facts = state.get("facts", [])

    if status == "empty" or not facts or status == "error":
        return "handle_empty_facts"
    return "generate_answer"


def handle_empty_facts_node(state: GraphRAGState) -> Dict[str, Any]:
    """
    Node 2A (Fallback): Handles empty graph retrieval gracefully without wasting LLM tokens.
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
        "workflow_steps": steps,
    }


def generate_answer_node(state: GraphRAGState) -> Dict[str, Any]:
    """
    Node 2B: Synthesizes an answer using OpenAI based strictly on retrieved facts.
    """
    steps = state.get("workflow_steps", []) + ["generate_answer"]
    question = state["question"]
    facts = state["facts"]
    model = state.get("model")

    try:
        client = get_openai_client()
        answer = generate_answer(
            question=question,
            facts=facts,
            client=client,
            model=model,
        )
        return {
            "answer": answer,
            "workflow_steps": steps,
        }
    except Exception as exc:
        return {
            "answer": f"Error generating answer via OpenAI: {str(exc)}",
            "error": str(exc),
            "workflow_steps": steps,
        }


def finalize_response_node(state: GraphRAGState) -> Dict[str, Any]:
    """
    Node 3: Final validation and timing calculation.
    """
    steps = state.get("workflow_steps", []) + ["finalize_response"]
    return {
        "workflow_steps": steps,
    }


def create_graphrag_workflow() -> StateGraph:
    """
    Build and compile the LangGraph StateGraph orchestration pipeline.
    """
    workflow = StateGraph(GraphRAGState)

    # Add Nodes
    workflow.add_node("retrieve_facts", retrieve_facts_node)
    workflow.add_node("handle_empty_facts", handle_empty_facts_node)
    workflow.add_node("generate_answer", generate_answer_node)
    workflow.add_node("finalize_response", finalize_response_node)

    # Add Edges & Conditional Routing
    workflow.add_edge(START, "retrieve_facts")
    workflow.add_conditional_edges(
        "retrieve_facts",
        route_after_retrieval,
        {
            "generate_answer": "generate_answer",
            "handle_empty_facts": "handle_empty_facts",
        },
    )
    workflow.add_edge("generate_answer", "finalize_response")
    workflow.add_edge("handle_empty_facts", "finalize_response")
    workflow.add_edge("finalize_response", END)

    return workflow.compile()


# Singleton compiled graph instance
compiled_graph = create_graphrag_workflow()


def execute_graphrag_workflow(
    question: str,
    limit: int = 200,
    model: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Executes the full LangGraph Graph RAG workflow.
    Traced end-to-end automatically in LangSmith.
    """
    settings = get_settings()
    selected_model = model or settings.OPENAI_MODEL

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
        "model": selected_model,
        "execution_time_seconds": 0.0,
        "error": None,
    }

    final_state = compiled_graph.invoke(initial_state)
    duration = round(time.time() - start_time, 3)
    final_state["execution_time_seconds"] = duration

    return final_state


def get_workflow_mermaid() -> str:
    """Returns the Mermaid syntax diagram of the LangGraph workflow."""
    return compiled_graph.get_graph().draw_mermaid()
