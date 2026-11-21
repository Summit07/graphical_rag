from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class FactItem(BaseModel):
    """Structured representation of a single graph fact."""
    source: str = Field(..., description="Source node name", example="iPhone 16")
    relationship: str = Field(..., description="Relationship type", example="FREQUENTLY_BOUGHT_WITH")
    target: str = Field(..., description="Target node name", example="Phone Case")
    text: str = Field(..., description="String representation", example="iPhone 16 -[FREQUENTLY_BOUGHT_WITH]-> Phone Case")


class FactsResponse(BaseModel):
    """Response containing retrieved graph facts."""
    facts: List[str] = Field(
        ...,
        description="List of graph facts formatted as: source -[RELATIONSHIP]-> target",
        example=[
            "Rahul -[PURCHASED]-> iPhone 16",
            "iPhone 16 -[FREQUENTLY_BOUGHT_WITH]-> Phone Case",
            "iPhone 16 -[MADE_BY]-> Apple",
            "iPhone 16 -[COMPATIBLE_WITH]-> AirPods Pro",
            "Phone Case -[SOLD_BY]-> Seller ABC",
        ],
    )
    structured_facts: List[FactItem] = Field(
        default_factory=list,
        description="Structured representation with source, relationship, and target",
    )
    count: int = Field(..., description="Total number of facts retrieved", example=5)


class AskRequest(BaseModel):
    """Request payload to ask a question using Graph RAG."""
    question: str = Field(
        ...,
        description="Question to answer using the Neo4j knowledge graph",
        example="Who sells the phone case related to iPhone 16?",
    )
    limit: Optional[int] = Field(
        default=200,
        ge=1,
        le=1000,
        description="Maximum number of graph facts to retrieve for context",
        example=200,
    )
    provider: Optional[str] = Field(
        default=None,
        description="Optional preferred LLM provider ('openai' or 'groq'). Automatically fails over if unavailable.",
        example="openai",
    )
    model: Optional[str] = Field(
        default=None,
        description="Optional model override",
        example="gpt-4.1-mini",
    )


class AskResponse(BaseModel):
    """Response containing the generated answer, context, and multi-LLM failover metadata."""
    question: str = Field(..., example="Who sells the phone case related to iPhone 16?")
    answer: str = Field(..., example="Seller ABC sells the phone case related to iPhone 16.")
    facts_count: int = Field(..., description="Number of facts used as context", example=5)
    facts: List[str] = Field(
        ...,
        description="Graph facts retrieved and used as context",
        example=[
            "Rahul -[PURCHASED]-> iPhone 16",
            "iPhone 16 -[FREQUENTLY_BOUGHT_WITH]-> Phone Case",
            "iPhone 16 -[MADE_BY]-> Apple",
            "iPhone 16 -[COMPATIBLE_WITH]-> AirPods Pro",
            "Phone Case -[SOLD_BY]-> Seller ABC",
        ],
    )
    llm_provider: str = Field(..., description="Provider that generated the answer ('jev', 'openai' or 'groq')", example="jev")
    model_used: str = Field(..., description="Model name used to generate the answer", example="jev-system-one")
    deterministic: bool = Field(default=False, description="Whether the answer was deterministically extracted via Jev (0 LLM tokens, <10ms)", example=True)
    jev_decision: Optional[str] = Field(default=None, description="Jev decision type ('deterministic', 'insufficient', or 'llm_synthesis')", example="deterministic")
    jev_confidence: Optional[float] = Field(default=None, description="Jev confidence score between 0.0 and 1.0", example=0.99)
    tokens_spent: int = Field(default=0, description="Total LLM tokens spent to produce this answer", example=0)
    fallback_triggered: bool = Field(default=False, description="Whether automated failover was triggered (e.g. rate limit / out of tokens)", example=False)
    fallback_reason: Optional[str] = Field(None, description="Reason for failover if triggered", example="OpenAI RateLimitError: Quota exceeded")
    workflow_steps: List[str] = Field(
        default_factory=list,
        description="LangGraph state machine execution steps visited",
        example=["retrieve_facts", "generate_answer_primary", "finalize_response"],
    )
    langsmith_traced: bool = Field(default=False, description="Whether this execution was traced in LangSmith", example=True)


class TestCase(BaseModel):
    """A test case for DeepEval RAG evaluation."""
    question: str = Field(..., example="Who sells the phone case related to iPhone 16?")
    ground_truth: str = Field(..., example="Seller ABC sells the phone case related to iPhone 16.")


class EvaluationRunRequest(BaseModel):
    """Request payload to trigger a DeepEval evaluation run."""
    custom_cases: Optional[List[TestCase]] = Field(
        default=None,
        description="Optional custom benchmark cases. If omitted, default benchmark cases are evaluated.",
    )
    limit: Optional[int] = Field(
        default=200,
        ge=1,
        le=1000,
        description="Max graph facts to retrieve per question",
        example=200,
    )
    preferred_provider: Optional[str] = Field(
        default=None,
        description="Optional preferred provider for evaluation ('groq' or 'openai')",
        example="groq",
    )


class OverallScores(BaseModel):
    """Composite and individual DeepEval metric scores."""
    rag_score: float = Field(..., description="Average composite RAG score", example=0.9450)
    faithfulness: float = Field(..., description="Factual consistency with retrieved graph facts", example=0.9800)
    answer_relevancy: float = Field(..., description="Relevance of answer to the user question", example=0.9250)
    context_precision: float = Field(..., description="Precision of retrieved graph context", example=0.9100)
    context_recall: float = Field(..., description="Recall of ground truth concepts in retrieved context", example=0.9650)


class EvaluationSample(BaseModel):
    """Evaluation breakdown for a single test case."""
    index: int = Field(..., example=1)
    question: str = Field(..., example="Who sells the phone case related to iPhone 16?")
    answer: str = Field(..., example="Seller ABC sells the phone case related to iPhone 16.")
    ground_truth: str = Field(..., example="Seller ABC sells the phone case related to iPhone 16.")
    contexts_count: int = Field(..., example=5)
    llm_provider: str = Field(..., description="LLM provider used for this sample", example="groq")
    faithfulness: float = Field(..., example=1.0)
    answer_relevancy: float = Field(..., example=0.95)
    context_precision: float = Field(..., example=0.92)
    context_recall: float = Field(..., example=1.0)
    reason: Optional[str] = Field(default=None, description="DeepEval explanation/rationale for the metric score")


class EvaluationResponse(BaseModel):
    """Comprehensive DeepEval evaluation response."""
    timestamp: str = Field(..., example="2026-11-20T12:00:00Z")
    evaluator_framework: str = Field(default="DeepEval", example="DeepEval")
    evaluator_model: Optional[str] = Field(default=None, example="qwen/qwen3.8-27b")
    sample_count: int = Field(..., example=4)
    duration_seconds: float = Field(..., example=14.32)
    langsmith_tracing: bool = Field(..., description="Whether evaluator logged traces to LangSmith", example=True)
    langsmith_project: str = Field(..., example="graph-rag-system")
    overall_scores: OverallScores
    samples: List[EvaluationSample]


class WorkflowInfoResponse(BaseModel):
    """Metadata and Mermaid diagram of the LangGraph state machine with multi-LLM failover and Jev deterministic fast-path."""
    orchestrator: str = Field(..., example="LangGraph StateGraph")
    nodes: List[str] = Field(
        ...,
        example=[
            "retrieve_facts",
            "evaluate_with_jev",
            "answer_deterministic_jev",
            "handle_empty_facts",
            "generate_answer_primary",
            "generate_answer_fallback",
            "finalize_response",
        ],
    )
    routing_rules: List[str] = Field(
        ...,
        example=[
            "START -> retrieve_facts -> evaluate_with_jev",
            "evaluate_with_jev -> if deterministic (Jev high-confidence) -> answer_deterministic_jev (0 tokens, <10ms) -> finalize_response -> END",
            "evaluate_with_jev -> if empty/insufficient facts -> handle_empty_facts -> finalize_response -> END",
            "evaluate_with_jev -> if llm_synthesis -> generate_answer_primary",
            "generate_answer_primary -> if primary success -> finalize_response -> END",
            "generate_answer_primary -> if primary out of tokens / error -> generate_answer_fallback -> finalize_response -> END",
        ],
    )
    primary_provider: str = Field(..., example="openai")
    fallback_provider: Optional[str] = Field(None, example="groq")
    fallback_enabled: bool = Field(..., example=True)
    jev_enabled: bool = Field(default=True, description="Whether Jev deterministic fast-path decision engine is active", example=True)
    mermaid_diagram: str = Field(
        ...,
        description="Mermaid diagram representing the LangGraph workflow topology",
    )


class RateLimitStatusResponse(BaseModel):
    """Client rate limit and ban status."""
    backend: str = Field(..., example="redis")
    client_ip: str = Field(..., example="127.0.0.1")
    requests_last_1s: int = Field(..., example=2)
    requests_last_60s: int = Field(..., example=15)
    is_banned: bool = Field(..., example=False)
    ban_remaining_seconds: int = Field(..., example=0)
    limits: Dict[str, Any] = Field(
        default_factory=dict,
        example={
            "rule_1_per_sec": 5,
            "rule_1_ban_duration_mins": 30,
            "rule_2_per_min": 250,
            "rule_2_ban_duration_mins": 40,
        },
    )


class HealthResponse(BaseModel):
    """Health check status of the backend, Neo4j, Jev, OpenAI, Groq, LangSmith, Redis, and LangGraph."""
    status: str = Field(..., example="healthy")
    neo4j_connected: bool = Field(..., example=True)
    redis_connected: bool = Field(default=False, description="Whether Redis is connected for rate limiting", example=True)
    rate_limiting_enabled: bool = Field(default=True, description="Whether rate limiting is active", example=True)
    jev_enabled: bool = Field(default=True, description="Whether Jev System One decision engine is active", example=True)
    typesafe_configured: bool = Field(default=False, description="Whether TypeSafe API key is configured", example=True)
    openai_configured: bool = Field(..., example=True)
    groq_configured: bool = Field(..., example=True)
    active_providers: List[str] = Field(default_factory=list, example=["jev", "groq", "openai"])
    primary_provider: str = Field(..., example="groq")
    fallback_enabled: bool = Field(..., example=True)
    langsmith_tracing: bool = Field(..., description="Whether LangSmith observability is active", example=True)
    langsmith_project: str = Field(..., example="graph-rag-system")
    langgraph_orchestration: bool = Field(..., description="Whether LangGraph workflow is active", example=True)
    deepeval_available: bool = Field(default=True, description="Whether DeepEval evaluation module is active", example=True)
    ragas_available: bool = Field(default=True, description="Legacy alias for evaluation module availability", example=True)
    neo4j_uri: Optional[str] = Field(None, example="neo4j+s://xxx.databases.neo4j.io")
    openai_model: str = Field(..., example="gpt-4.1-mini")
    groq_model: str = Field(..., example="qwen/qwen3.8-27b")
    jev_model: str = Field(default="jev-latest", example="jev-latest")
    missing_configurations: List[str] = Field(default_factory=list, example=[])
    message: str = Field(..., example="Graph RAG API is operational with Jev deterministic decision engine + OpenAI/Groq failover.")
