export interface HealthResponse {
  status: "healthy" | "degraded" | string;
  neo4j_connected: boolean;
  openai_configured: boolean;
  langsmith_tracing: boolean;
  langsmith_project: string;
  ragas_available: boolean;
  neo4j_uri?: string | null;
  openai_model: string;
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
}

export interface AskResponse {
  question: string;
  answer: string;
  facts_count: number;
  facts: string[];
  workflow_steps?: string[];
  langsmith_traced?: boolean;
}

export interface WorkflowInfo {
  orchestrator: string;
  nodes: string[];
  routing_rules: string[];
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
  faithfulness: number;
  answer_relevancy: number;
  context_precision: number;
  context_recall: number;
}

export interface EvaluationResponse {
  timestamp: string;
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
