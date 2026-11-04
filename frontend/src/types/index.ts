export interface HealthResponse {
  status: "healthy" | "degraded" | string;
  neo4j_connected: boolean;
  openai_configured: boolean;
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
}

