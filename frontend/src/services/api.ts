import {
  AskRequest,
  AskResponse,
  BenchmarkCase,
  EvaluationResponse,
  FactsResponse,
  HealthResponse,
  WorkflowInfo,
} from "@/types";

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL ||
  (typeof window !== "undefined" ? "http://127.0.0.1:8000" : "http://backend:8000");

class ApiService {
  private getUrl(path: string): string {
    return `${API_BASE_URL.replace(/\/$/, "")}${path}`;
  }

  async checkHealth(): Promise<HealthResponse> {
    try {
      const res = await fetch(this.getUrl("/health"), {
        method: "GET",
        headers: { "Content-Type": "application/json" },
        cache: "no-store",
      });

      if (!res.ok) {
        const errorData = await res.json().catch(() => ({}));
        throw new Error(errorData.detail || `Server returned ${res.status}`);
      }

      return await res.json();
    } catch (err: any) {
      throw new Error(
        err.message || "Failed to connect to FastAPI backend. Is it running on port 8000?"
      );
    }
  }

  async getFacts(limit: number = 200): Promise<FactsResponse> {
    try {
      const res = await fetch(this.getUrl(`/facts?limit=${limit}`), {
        method: "GET",
        headers: { "Content-Type": "application/json" },
        cache: "no-store",
      });

      if (!res.ok) {
        const errorData = await res.json().catch(() => ({}));
        throw new Error(errorData.detail || `Facts request failed with code ${res.status}`);
      }

      return await res.json();
    } catch (err: any) {
      throw new Error(err.message || "Failed to retrieve graph facts.");
    }
  }

  async askQuestion(data: AskRequest): Promise<AskResponse> {
    try {
      const res = await fetch(this.getUrl("/ask"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(data),
      });

      if (!res.ok) {
        const errorData = await res.json().catch(() => ({}));
        throw new Error(errorData.detail || `Ask request failed with code ${res.status}`);
      }

      return await res.json();
    } catch (err: any) {
      throw new Error(err.message || "Failed to generate answer from Graph RAG backend.");
    }
  }

  async runEvaluation(limit: number = 200, preferredProvider?: string): Promise<EvaluationResponse> {
    try {
      const res = await fetch(this.getUrl("/eval/run"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          limit,
          preferred_provider: preferredProvider || undefined,
        }),
      });

      if (!res.ok) {
        const errorData = await res.json().catch(() => ({}));
        throw new Error(errorData.detail || `Evaluation request failed with code ${res.status}`);
      }

      return await res.json();
    } catch (err: any) {
      throw new Error(err.message || "Failed to run RAGAS evaluation.");
    }
  }

  async getLatestEvaluation(): Promise<EvaluationResponse | null> {
    try {
      const res = await fetch(this.getUrl("/eval/latest"), {
        method: "GET",
        headers: { "Content-Type": "application/json" },
        cache: "no-store",
      });

      if (res.status === 404) {
        return null;
      }

      if (!res.ok) {
        const errorData = await res.json().catch(() => ({}));
        throw new Error(errorData.detail || `Failed to fetch latest evaluation (${res.status})`);
      }

      return await res.json();
    } catch (err: any) {
      return null;
    }
  }

  async getBenchmark(): Promise<BenchmarkCase[]> {
    try {
      const res = await fetch(this.getUrl("/eval/benchmark"), {
        method: "GET",
        headers: { "Content-Type": "application/json" },
        cache: "no-store",
      });

      if (!res.ok) {
        return [];
      }

      return await res.json();
    } catch (err: any) {
      return [];
    }
  }

  async getWorkflowInfo(): Promise<WorkflowInfo | null> {
    try {
      const res = await fetch(this.getUrl("/workflow/graph"), {
        method: "GET",
        headers: { "Content-Type": "application/json" },
        cache: "no-store",
      });

      if (!res.ok) {
        return null;
      }

      return await res.json();
    } catch (err: any) {
      return null;
    }
  }
}

export const api = new ApiService();
