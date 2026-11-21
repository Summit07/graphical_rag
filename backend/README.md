# Graph RAG FastAPI Backend

FastAPI backend powered by **LangGraph StateGraph orchestration**, **Multi-LLM Automated Failover (Groq + OpenAI)**, **LangSmith end-to-end tracing**, and **DeepEval automated pipeline evaluation**.

---

## 📁 Modular Folder Structure

The backend code has been reorganized into clear, purpose-driven folders following modern FastAPI and clean architecture best practices:

```
backend/
├── api/                         # API routers and endpoints
│   ├── __init__.py              # Re-exports unified api_router
│   ├── router.py                # Aggregates all modular sub-routers
│   ├── health.py                # GET /health, GET /, GET /rate-limit/status, POST /rate-limit/unban
│   ├── rag.py                   # GET /facts, POST /ask, POST /query (Graph RAG Q&A)
│   ├── workflow.py              # GET /workflow/graph (LangGraph topology & Mermaid)
│   └── evaluation.py            # POST /eval/run, GET /eval/latest, GET /eval/benchmark
│
├── core/                        # Core configuration & environment management
│   ├── __init__.py              # Re-exports Settings, get_settings
│   └── config.py                # Pydantic Settings, Redis config, multi-LLM detection
│
├── database/                    # Database connection & queries
│   ├── __init__.py              # Re-exports Neo4j functions
│   └── neo4j.py                 # Neo4j driver singleton, session manager, Cypher queries
│
├── middleware/                  # HTTP Middleware
│   ├── __init__.py              # Exports RateLimitMiddleware
│   └── rate_limit.py            # Sliding-window rate limiter & ban verification middleware
│
├── schemas/                     # Pydantic request & response data models (DTOs)
│   ├── __init__.py              # Re-exports all data models
│   └── models.py                # AskRequest, AskResponse, HealthResponse, RateLimitStatusResponse, etc.
│
├── services/                    # Business logic & LLM services
│   ├── __init__.py              # Re-exports LLM, RAG & Jev services
│   ├── jev_service.py           # Jev System One decision engine & TypeSafe API integration
│   ├── llm_service.py           # OpenAI & Groq client initialization, completions & LangSmith wrapping
│   ├── rag_service.py           # Graph RAG pipeline execution & response synthesis
│   └── rate_limiter.py          # Redis sorted set sliding window & in-memory fallback rate limiter
│
├── workflows/                   # LangGraph orchestration state machines
│   ├── __init__.py              # Re-exports workflow compiler & runner
│   └── graph_rag.py             # StateGraph definition, nodes, conditional failover routers
│
├── evaluation/                  # DeepEval pipeline evaluation
│   ├── __init__.py              # Re-exports evaluation runner & benchmarks
│   ├── deepeval_evaluator.py    # Benchmark evaluation runner, scoring metrics & caching
│   └── eval_results/            # Cached evaluation output JSON files
│
├── scripts/                     # Standalone CLI tools & utilities
│   ├── __init__.py
│   └── evaluate_deepeval.py     # CLI script to run DeepEval benchmark evaluations
│
├── main.py                      # FastAPI application entrypoint, middleware, lifespan & router mounting
├── Dockerfile                   # Multi-stage lightweight Docker build
├── requirements.txt             # Python dependencies
└── README.md                    # Backend documentation
```

---

## 🚀 Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure Environment Variables
Copy `.env.example` to `.env`:
```bash
cp .env.example .env
```
Update `.env` with your actual credentials:
```env
# Neo4j Database
NEO4J_URI=bolt://localhost:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=password

# LLM Provider 1: OpenAI
OPENAI_API_KEY=sk-proj-your_openai_key_here
OPENAI_MODEL=gpt-4.1-mini

# LLM Provider 2: Groq
GROQ_API_KEY=gsk_your_groq_key_here
GROQ_MODEL=llama-3.3-70b-versatile

# Failover Routing
PRIMARY_LLM_PROVIDER=openai
ENABLE_LLM_FALLBACK=true

# LangSmith Observability & Tracing
LANGCHAIN_TRACING_V2=true
LANGCHAIN_API_KEY=lsv2_pt_your_langsmith_api_key_here
LANGCHAIN_PROJECT=graph-rag-system
LANGCHAIN_ENDPOINT=https://api.smith.langchain.com
```

### 3. Start the FastAPI Server
From the repository root:
```bash
uvicorn main:app --reload --port 8000
```
Or from the `backend/` directory:
```bash
uvicorn main:app --reload --port 8000
```

---

## ⚡ Jev Deterministic Decision Engine & Multi-LLM Failover Architecture

To minimize token spend and response latency, the pipeline features a dual-engine architecture:
- **Jev System One Fast-Path**: Direct factual queries matching 1-hop and 2-hop graph relations are answered deterministically in **<10ms** with **0 LLM tokens spent**.
- **Generative LLMs (OpenAI + Groq Failover)**: Open-ended questions requiring narrative synthesis or cross-domain reasoning are routed to the primary LLM (OpenAI or Groq), with automated failover if quotas or token limits are reached.

### LangGraph State Machine Workflow
```mermaid
graph TD;
    START --> retrieve_facts[1. retrieve_facts];
    retrieve_facts --> evaluate_with_jev[2. evaluate_with_jev];
    evaluate_with_jev --> route_after_jev{Jev Decision?};
    
    route_after_jev -- "Deterministic (Confidence >= 0.75)" --> answer_deterministic_jev[3A. answer_deterministic_jev<br/>0 tokens, <10ms];
    route_after_jev -- "Insufficient / Empty Facts" --> handle_empty_facts[3B. handle_empty_facts];
    route_after_jev -- "LLM Synthesis" --> generate_answer_primary[3C. generate_answer_primary];
    
    answer_deterministic_jev --> finalize_response[4. finalize_response];
    handle_empty_facts --> finalize_response;
    
    generate_answer_primary --> route_after_primary{Primary Success?};
    route_after_primary -- "Success" --> finalize_response;
    route_after_primary -- "Out of Tokens / Error" --> generate_answer_fallback[3D. generate_answer_fallback];
    generate_answer_fallback --> finalize_response;
    
    finalize_response --> END;
```

Inspect the live Mermaid diagram via `GET /workflow/graph`.

---

## 🔍 LangSmith Observability

Every query to the Graph RAG pipeline is automatically traced to LangSmith with the following structure:
```
[Chain] Graph RAG Pipeline (LangGraph)
  ├── [Node] retrieve_facts (Neo4j Cypher query, limit, returned graph context)
  ├── [Node] generate_answer_primary (Primary LLM attempt: OpenAI / Groq)
  ├── [Node] generate_answer_fallback (Fallback LLM execution if primary fails)
  └── [Node] finalize_response (latency, provider metadata & validation)
```
View traces at [https://smith.langchain.com](https://smith.langchain.com).

---

## 📊 DeepEval Evaluation

Run automated evaluation to calculate quantitative metric scores:
- **Faithfulness**: Groundedness in graph facts (hallucination prevention).
- **Answer Relevancy**: Query semantic relevance.
- **Contextual Precision**: Fact retrieval precision.
- **Contextual Recall**: Coverage of required concepts.

Supports evaluation using either Groq or OpenAI.

### Running Evaluation via CLI
```bash
python backend/scripts/evaluate_deepeval.py
```

### Running Evaluation via API
```bash
curl -X POST http://localhost:8000/eval/run \
  -H "Content-Type: application/json" \
  -d '{"limit": 200, "preferred_provider": "groq"}'
```

---

## 🛠 Available Endpoints

| Method | Endpoint | Router Module | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/` | `api/health.py` | API status and route overview |
| `GET` | `/health` | `api/health.py` | Connectivity check for Neo4j, OpenAI, Groq, LangSmith & LangGraph |
| `GET` | `/workflow/graph` | `api/workflow.py` | Inspect LangGraph state machine topology and Mermaid flowchart |
| `GET` | `/facts` | `api/rag.py` | Retrieve facts (`source -[relationship]-> target`) stored in Neo4j |
| `POST` | `/ask` | `api/rag.py` | Ask question orchestrated via LangGraph with multi-LLM failover (traced in LangSmith) |
| `POST` | `/query` | `api/rag.py` | Alias for `/ask` |
| `POST` | `/eval/run` | `api/evaluation.py` | Execute DeepEval pipeline evaluation (Groq / OpenAI) |
| `GET` | `/rate-limit/status` | `api/health.py` | Check current client IP rate limit status, requests in windows, and ban state |
| `POST` | `/rate-limit/unban` | `api/health.py` | Administratively unban a client IP (clears ban in Redis/memory) |

---

## 🛡️ Redis Sliding-Window Rate Limiting & Auto-Ban Architecture

To prevent API denial-of-service, automated scraping, and token-cost runaway, the application enforces strict multi-tier rate limiting via `RateLimitMiddleware` and `RedisRateLimiter`:

### Strict Enforcement Rules

| Window / Scope | Limit | Violation Penalty | Redis TTL | Behavior upon Expiration |
| :--- | :--- | :--- | :--- | :--- |
| **Endpoint `/eval/run`** | **1 request/second** | **50-minute IP ban** | 3000 seconds | **Automatic unban**: Redis key evicts at TTL 0; requests immediately allowed |
| **Global Per-Second Burst** | **5 requests/second** | **30-minute IP ban** | 1800 seconds | **Automatic unban**: Redis key evicts at TTL 0; requests immediately allowed |
| **Global Per-Minute Volume** | **250 requests/minute** | **40-minute IP ban** | 2400 seconds | **Automatic unban**: Redis key evicts at TTL 0; requests immediately allowed |

### Key Architectural Highlights
1. **Sliding-Window Sorted Sets (`ZSET`)**: Requests are stored with microsecond/millisecond timestamps. `ZREMRANGEBYSCORE` trims expired window entries atomically, avoiding fixed-window boundary doubling vulnerabilities.
2. **Native Redis TTL Expiration**: Ban records are stored under `rate_limit:ban:{client_ip}` with exact Redis expiration (`ex=1800` or `ex=2400`). There is no cron worker or background polling needed—Redis evicts the ban key at the exact second, instantly restoring API access.
3. **HTTP 429 Standard Headers**:
   - `Retry-After`: Remaining seconds until ban expiration.
   - `X-RateLimit-Banned: true`: Signals active temporary ban to downstream clients.
   - `X-RateLimit-Limit-Second: 5`: Burst window ceiling.
   - `X-RateLimit-Limit-Minute: 250`: Volume window ceiling.
4. **Dual-Mode Graceful Fallback**: If Redis is offline or undergoing maintenance, the limiter seamlessly falls back to a thread-safe `InMemoryRateLimiter` with matching sliding-window logic.

| `GET` | `/eval/latest` | `api/evaluation.py` | Retrieve latest cached DeepEval evaluation report |
| `GET` | `/eval/benchmark`| `api/evaluation.py` | Retrieve benchmark evaluation dataset |
| `GET` | `/docs` | `main.py` | Interactive Swagger UI |
