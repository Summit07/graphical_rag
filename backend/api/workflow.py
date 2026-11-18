from fastapi import APIRouter

try:
    from backend.core.config import get_settings
    from backend.schemas.models import WorkflowInfoResponse
    from backend.workflows.graph_rag import get_workflow_mermaid
except ImportError:
    from core.config import get_settings
    from schemas.models import WorkflowInfoResponse
    from workflows.graph_rag import get_workflow_mermaid

router = APIRouter(tags=["Workflow (LangGraph)"])


@router.get(
    "/workflow/graph",
    response_model=WorkflowInfoResponse,
    summary="Inspect LangGraph workflow topology",
    description="Returns the nodes, conditional routing rules, failover configuration, and Mermaid flowchart of the LangGraph state machine.",
)
def get_workflow_info():
    settings = get_settings()
    mermaid_diagram = get_workflow_mermaid()
    active_providers = settings.get_active_providers()
    fallback_provider = None
    if len(active_providers) > 1 and settings.ENABLE_LLM_FALLBACK:
        fallback_provider = "groq" if settings.PRIMARY_LLM_PROVIDER == "openai" else "openai"

    return WorkflowInfoResponse(
        orchestrator="LangGraph StateGraph",
        nodes=[
            "retrieve_facts",
            "evaluate_with_jev",
            "answer_deterministic_jev",
            "handle_empty_facts",
            "generate_answer_primary",
            "generate_answer_fallback",
            "finalize_response",
        ],
        routing_rules=[
            "START -> retrieve_facts -> evaluate_with_jev",
            "evaluate_with_jev -> if deterministic (Jev match >= 0.75) -> answer_deterministic_jev (0 tokens, <10ms) -> finalize_response -> END",
            "evaluate_with_jev -> if empty/insufficient facts -> handle_empty_facts -> finalize_response -> END",
            "evaluate_with_jev -> if llm_synthesis -> generate_answer_primary",
            "generate_answer_primary -> if primary success -> finalize_response -> END",
            "generate_answer_primary -> if primary out of tokens / error -> generate_answer_fallback -> finalize_response -> END",
            "handle_empty_facts -> finalize_response -> END",
        ],
        primary_provider=settings.PRIMARY_LLM_PROVIDER,
        fallback_provider=fallback_provider,
        fallback_enabled=settings.ENABLE_LLM_FALLBACK,
        jev_enabled=settings.is_jev_enabled(),
        mermaid_diagram=mermaid_diagram,
    )
