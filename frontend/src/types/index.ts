export interface HealthResponse {
  status: "healthy" | "degraded" | string;
  neo4j_connected: boolean;
  jev_enabled?: boolean;
  typesafe_configured?: boolean;
  openai_configured: boolean;
  groq_configured: boolean;
  active_providers: string[];
  primary_provider: string;
  fallback_enabled: boolean;
  langsmith_tracing: boolean;
  langsmith_project: string;
  langgraph_orchestration: boolean;
  deepeval_available?: boolean;
  ragas_available?: boolean;
  neo4j_uri?: string | null;
  openai_model: string;
  groq_model: string;
  jev_model?: string;
  missing_configurations: string[];
  message: string;
}

export interface FactItem {
  source: string;
  relationship: string;
  target: string;
  text: string;
}

export interface FactsResponse {
  facts: string[];
  structured_facts: FactItem[];
  count: number;
}

export interface AskRequest {
  question: string;
  limit?: number;
  provider?: string;
  model?: string;
}

export interface AskResponse {
  question: string;
  answer: string;
  facts_count: number;
  facts: string[];
  llm_provider: string;
  model_used: string;
  deterministic?: boolean;
  jev_decision?: "deterministic" | "insufficient" | "llm_synthesis" | string | null;
  jev_confidence?: number | null;
  tokens_spent?: number;
  fallback_triggered?: boolean;
  fallback_reason?: string | null;
  workflow_steps?: string[];
  langsmith_traced?: boolean;
}

export interface WorkflowInfo {
  orchestrator: string;
  nodes: string[];
  routing_rules: string[];
  primary_provider?: string;
  fallback_provider?: string | null;
  fallback_enabled?: boolean;
  jev_enabled?: boolean;
  mermaid_diagram: string;
}

export interface OverallScores {
  rag_score: number;
  faithfulness: number;
  answer_relevancy: number;
  context_precision: number;
  context_recall: number;
}

export interface EvaluationSample {
  index: number;
  question: string;
  answer: string;
  ground_truth: string;
  contexts_count: number;
  llm_provider?: string;
  faithfulness: number;
  answer_relevancy: number;
  context_precision: number;
  context_recall: number;
  reason?: string | null;
}

export interface EvaluationResponse {
  timestamp: string;
  evaluator_framework?: string;
  evaluator_model?: string;
  sample_count: number;
  duration_seconds: number;
  langsmith_tracing: boolean;
  langsmith_project: string;
  overall_scores: OverallScores;
  samples: EvaluationSample[];
}

export interface BenchmarkCase {
  question: string;
  ground_truth: string;
}

export interface EvaluationRunRequest {
  custom_cases?: BenchmarkCase[];
  limit?: number;
  preferred_provider?: string;
}
