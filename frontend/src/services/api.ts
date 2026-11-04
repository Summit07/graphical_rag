import { AskRequest, AskResponse, FactsResponse, HealthResponse } from "@/types";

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
}

export const api = new ApiService();

