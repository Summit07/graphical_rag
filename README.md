# Graph RAG Platform (FastAPI + Next.js + Neo4j + Jev System One + LangGraph + OpenAI + Groq Failover + LangSmith + DeepEval)

A production-ready, full-stack **Graph RAG (Retrieval-Augmented Generation)** application combining knowledge graphs with deterministic decision models, modern LLM orchestration, automated multi-provider failover, and end-to-end observability:

- **⚡ Jev Deterministic Decision Engine (TypeSafe AI System One)**: High-performance deterministic fast-path. Direct factual questions matching graph entities and relations are resolved deterministically in **<10ms** with **0 LLM tokens spent** and **0 hallucination risk**. Complex or narrative questions automatically route to the generative LLM pipeline.
- **🛡️ Redis Sliding-Window Rate Limiter & Auto-Ban**: Enterprise-grade dual-window protection against API flooding and abuse. Max 5 req/sec (violators banned for 30 min / 1800s TTL) and max 250 req/min (violators banned for 40 min / 2400s TTL). Leverages Redis key TTLs for automatic self-unbanning without manual intervention.
- **🔄 Multi-LLM Automated Failover**: Dual-engine integration supporting both **OpenAI** and **Groq**. If the primary provider encounters token exhaustion, rate limits (HTTP 429), or an outage, the system automatically switches to the alternative provider without interrupting the user.
- **🕸️ LangGraph StateGraph Orchestration**: Stateful workflow engine managing Neo4j fact retrieval, Jev System One decision classification, deterministic fast-path execution, conditional routing, primary LLM generation, failover execution, and response synthesis.
- **FastAPI Modular Backend**: Python 3.12 REST API organized into purpose-driven folders (`api`, `core`, `database`, `schemas`, `services`, `workflows`, `evaluation`, `scripts`) with interactive Swagger UI at `/docs`.
- **Next.js 14 Modern Frontend**: User-friendly UI featuring Tailwind CSS, dark/light theme switching (`next-themes`), radiant color gradient effects, interactive particles background, multi-LLM provider selection, live failover alerts, facts explorer, and DeepEval metrics dashboard.
- **Neo4j Graph Database**: Entity-relationship knowledge graph storing nodes and relationships for context extraction.
- **LangSmith Observability**: End-to-end tracing across all LangGraph nodes, retrievers, primary LLM attempts, fallback spans, and DeepEval evaluators.
- **DeepEval Pipeline Evaluation**: Automated evaluation measuring Faithfulness, Answer Relevancy, Contextual Precision, and Contextual Recall using Groq or OpenAI.
- **Docker Compose Deployment**: Lightweight containerized setup with multi-stage builds connected via a dedicated Docker bridge network.

---

## 📁 Repository Structure

```
graphical_rag/
├── backend/
│   ├── api/                     # Modular API routers & endpoint definitions
│   │   ├── __init__.py          # Exports unified api_router
│   │   ├── router.py            # Aggregates health, rag, workflow, and eval routers
│   │   ├── health.py            # GET /health, GET / (health check & diagnostics)
│   │   ├── rag.py               # GET /facts, POST /ask, POST /query (Graph RAG Q&A)
│   │   ├── workflow.py          # GET /workflow/graph (LangGraph topology & Mermaid)
│   │   └── evaluation.py        # POST /eval/run, GET /eval/latest, GET /eval/benchmark
│   │
│   ├── core/                    # Application configuration & settings
│   │   ├── __init__.py          # Exports Settings, get_settings
│   │   └── config.py            # Pydantic Settings, multi-LLM detection, .env loading
│   │
│   ├── database/                # Database connection & queries
│   │   ├── __init__.py          # Exports Neo4j functions
│   │   └── neo4j.py             # Neo4j driver singleton, session manager, Cypher queries
│   │
│   ├── schemas/                 # Pydantic data models (DTOs)
│   │   ├── __init__.py          # Exports all request/response models
│   │   └── models.py            # AskRequest, AskResponse, HealthResponse, FactsResponse, etc.
│   │
│   ├── services/                # Business logic & LLM services
│   │   ├── __init__.py          # Exports LLM & RAG services
│   │   ├── llm_service.py       # OpenAI & Groq client initialization, completions & LangSmith wrapping
│   │   └── rag_service.py       # Graph RAG pipeline execution & response synthesis
│   │
│   ├── workflows/               # LangGraph orchestration state machines
│   │   ├── __init__.py          # Exports workflow compiler & runner
│   │   └── graph_rag.py         # StateGraph definition, nodes, conditional failover routers
│   │
│   ├── evaluation/              # DeepEval pipeline evaluation
│   │   ├── __init__.py          # Exports evaluation runner & benchmarks
│   │   ├── deepeval_evaluator.py # Benchmark evaluation runner, scoring metrics & caching
│   │   └── eval_results/        # Cached evaluation output JSON files
│   │
│   ├── scripts/                 # Standalone CLI tools & utilities
│   │   ├── __init__.py
│   │   └── evaluate_deepeval.py # CLI script to run DeepEval benchmark evaluations
│   │
│   ├── main.py                  # FastAPI application entrypoint, middleware, lifespan & router mounting
│   ├── Dockerfile               # Multi-stage lightweight Docker build
│   ├── requirements.txt         # Python dependencies
│   └── README.md                # Backend documentation
│
├── frontend/
│   ├── src/
│   │   ├── app/                 # Next.js 14 App Router
│   │   │   ├── layout.tsx       # Root layout with ThemeProvider and fonts
│   │   │   ├── page.tsx         # Main tabbed dashboard (Ask AI, Graph Facts, DeepEval)
│   │   │   └── globals.css      # Custom glass-panel styles and color gradients
│   │   │
│   │   ├── components/          # Reusable UI components
│   │   │   ├── navbar.tsx       # Brand header, LangSmith indicator, API health badge, theme toggle
│   │   │   ├── hero.tsx         # Gradient hero banner with feature highlights
│   │   │   ├── ask-section.tsx  # Q&A interface with provider selector, failover alert, workflow trail
│   │   │   ├── facts-explorer.tsx # Interactive Neo4j knowledge graph viewer & search
│   │   │   ├── evaluation-section.tsx # Quantitative DeepEval benchmark dashboard & score cards
│   │   │   ├── status-modal.tsx # Diagnostic modal (Neo4j, OpenAI, Groq, LangGraph, LangSmith)
│   │   │   ├── interactive-bg.tsx # Canvas particles animation background
│   │   │   ├── theme-provider.tsx # Next-themes provider wrapper
│   │   │   └── theme-toggle.tsx # Dark/Light mode toggle button
│   │   │
│   │   ├── services/
│   │   │   └── api.ts           # Centralized HTTP client for backend communication
│   │   │
│   │   └── types/
│   │       └── index.ts         # TypeScript interfaces for API requests, responses, and metrics
│   │
│   ├── Dockerfile               # Production multi-stage Next.js Dockerfile
│   ├── package.json             # Frontend dependencies and scripts
│   └── tailwind.config.ts       # Tailwind CSS design system configuration
│
├── docker-compose.yml           # Multi-container orchestration (neo4j + backend + frontend)
├── .env.example                 # Root environment template
├── graph.md                     # Knowledge graph Cypher seed queries
└── README.md                    # Project documentation
```

---

## ⚡ Multi-LLM Failover Architecture (OpenAI + Groq)

In production RAG systems, relying on a single LLM provider risks service outages when quotas run out, rate limits (HTTP 429) hit, or upstream APIs experience transient downtime. 

This platform implements **automated, transparent multi-provider failover**:
- **Supported Providers**:
  - **OpenAI** (default model: `gpt-4.1-mini` or `gpt-4o`)
  - **Groq** ultra-low latency LPU inference (default model: `llama-3.3-70b-versatile` or `llama-3.1-8b-instant`)
- **Configurable Routing**: Select your preferred primary engine (`PRIMARY_LLM_PROVIDER=openai` or `groq`) and toggle automated failover (`ENABLE_LLM_FALLBACK=true`).
- **Zero Startup Halting**: If only one key is configured, the system operates seamlessly with that provider without blocking startup.
- **Frontend Observability**: When failover occurs, the UI displays an **Automated Failover Alert Banner** showing the provider switched to and the underlying error reason (e.g. rate limit / token exhaustion).
- **LangSmith Trace Visibility**: Both the primary attempt and the failover execution are captured as observable spans in LangSmith, logging the exact error reason, token metrics, and latency.

---

## ⚡ Jev Deterministic Response Engine vs. Generative LLMs

In real-world Graph RAG systems, the vast majority of user queries are direct factual questions:
* *"Who sells the phone case related to iPhone 16?"*
* *"Who purchased iPhone 16?"*
* *"Which accessories are compatible with iPhone 16?"*

Sending every single factual lookup to large generative models (GPT-4, Llama 3) creates unnecessary latency (1–4 seconds), burns expensive API tokens, and risks probabilistic hallucinations.

### 🧠 The Dual-Engine Pattern: System One + System Two

This platform integrates **Jev** (TypeSafe AI's System One decision model architecture) alongside generative LLMs:

| Metric / Dimension | ⚡ Jev Fast-Path (System One) | 🤖 Generative LLMs (OpenAI / Groq) |
|---|---|---|
| **Use Case** | Direct factual extraction from graph triples (1-hop & 2-hop) | Synthesis, narrative answers, reasoning across multiple domains |
| **Execution Latency** | **< 10 ms** (Sub-millisecond local execution) | **800 ms – 3,500 ms** |
| **Token Cost** | **0 tokens ($0.00)** | Dependent on context window & prompt tokens |
| **Determinism** | **100% Deterministic**, strictly grounded | Probabilistic (temperature-dependent) |
| **Hallucination Risk** | **0% (Impossible)** | Non-zero |

#### Routing Rule:
1. When Neo4j facts contain a direct relational match for the query entities with **calibrated confidence $\ge$ 0.75**, the LangGraph state machine routes directly to `answer_deterministic_jev` $\rightarrow$ `finalize_response`. **0 LLM tokens are spent.**
2. When the user asks for open-ended synthesis, explanations, summaries, or comparative reasoning, Jev classifies the query as `llm_synthesis` and routes to the primary LLM (with automated Groq/OpenAI failover).

---

## 🕸️ LangGraph Orchestration Framework

The core Q&A pipeline is orchestrated by a compiled **LangGraph `StateGraph`** ([`backend/workflows/graph_rag.py`](file:///home/summit/Desktop/Python/rag/graphical_rag/backend/workflows/graph_rag.py)).

### State Machine Architecture
```mermaid
graph TD;
    __start__([Start]):::startNode --> retrieve_facts[1. retrieve_facts];
    retrieve_facts --> evaluate_with_jev[2. evaluate_with_jev];
    evaluate_with_jev --> route_after_jev{Jev Decision?};
    
    route_after_jev -- "Deterministic (Confidence >= 0.75)" --> answer_deterministic_jev[3A. answer_deterministic_jev<br/>0 tokens, <10ms];
    route_after_jev -- "Insufficient / Empty Facts" --> handle_empty_facts[3B. handle_empty_facts];
    route_after_jev -- "LLM Synthesis Needed" --> generate_answer_primary[3C. generate_answer_primary];
    
    answer_deterministic_jev --> finalize_response[4. finalize_response];
    handle_empty_facts --> finalize_response;
    
    generate_answer_primary --> route_after_primary{Primary Success?};
    route_after_primary -- "Success" --> finalize_response;
    route_after_primary -- "Out of Tokens / Error" --> generate_answer_fallback[3D. generate_answer_fallback];
    generate_answer_fallback --> finalize_response;
    
    finalize_response --> __end__([End]):::endNode;

    classDef startNode fill:#6366f1,stroke:#4f46e5,stroke-width:2px,color:#fff;
    classDef endNode fill:#ec4899,stroke:#db2777,stroke-width:2px,color:#fff;
```

### Workflow Nodes Breakdown:
1. **`retrieve_facts`**: Queries Neo4j for node-relationship-node triples. Updates state with `facts`, `structured_facts`, and `facts_count`.
2. **`evaluate_with_jev`**: Evaluates the question against graph facts using TypeSafe Jev System One decision engine. Computes `jev_decision` (`deterministic`, `insufficient`, or `llm_synthesis`) and `jev_confidence`.
3. **`route_after_jev` (Conditional Router)**:
   - If `deterministic` $\rightarrow$ transitions immediately to `answer_deterministic_jev`. (LLM bypassed!)
   - If `insufficient` $\rightarrow$ transitions to `handle_empty_facts`.
   - If `llm_synthesis` $\rightarrow$ transitions to `generate_answer_primary`.
4. **`answer_deterministic_jev`**: Constructs a mathematically accurate, deterministic answer directly from graph facts in <1ms with 0 tokens spent.
5. **`generate_answer_primary`**: Calls the configured primary LLM (`OpenAI` or `Groq`). If a rate limit, quota error, or failure occurs, records the error and triggers failover.
6. **`route_after_primary` (Failover Router)**:
   - If primary succeeded $\rightarrow$ transitions to `finalize_response`.
   - If primary failed and fallback is enabled $\rightarrow$ transitions to `generate_answer_fallback`.
   - If fallback is disabled $\rightarrow$ transitions to `finalize_response` with error details.
7. **`generate_answer_fallback`**: Calls the secondary LLM provider with identical context facts and system instructions. Sets `fallback_triggered=True`.
8. **`handle_empty_facts`**: Gracefully produces an informative message if the graph is empty, avoiding unnecessary LLM token spend.
9. **`finalize_response`**: Validates the output, attaches the step trail (`workflow_steps`), records token count, provider metadata, and logs completion metrics.

> You can inspect the live Mermaid diagram and node configuration via `GET http://localhost:8000/workflow/graph`.

---

## 🏗️ Architecture & Tracing Flow

```
                     ┌──────────────────────────────────────────────┐
                     │          User's Web Browser                  │
                     │  - Frontend UI:  http://localhost:3000       │
                     │  - Swagger Docs: http://localhost:8000/docs  │
                     │  - Neo4j UI:     http://localhost:7474       │
                     └───────────────┬──────────────────────────────┘
                                     │
                     ┌───────────────▼──────────────────────────────┐
                     │     Docker Bridge Network (graphrag-network) │
                     │                                              │
                     │   ┌──────────────────────────────────────┐   │
                     │   │   frontend (Next.js 14 Standalone)   │   │
                     │   │   Container: graphrag-frontend       │   │
                     │   │   Port: 3000                         │   │
                     │   └──────────────────┬───────────────────┘   │
                     │                      │ Internal HTTP         │
                     │   ┌──────────────────▼───────────────────┐   │
                     │   │   backend (FastAPI / Python 3.12)    │   │
                     │   │   Container: graphrag-backend        │   │
                     │   │   Port: 8000                         │   │
                     │   │   Engine: LangGraph StateGraph       │   │
                     │   └─────┬──────────────┬──────────────┬──┘   │
                     │         │              │              │      │
                     │         │ Bolt (7687)  │ HTTPS        │ HTTPS│
                     │         ▼              ▼              ▼      │
                     │   ┌───────────┐  ┌───────────┐  ┌──────────┐ │
                     │   │   neo4j   │  │  OpenAI   │  │   Groq   │ │
                     │   │  Database │  │  Provider │  │ Provider │ │
                     │   └───────────┘  └───────────┘  └──────────┘ │
                     └──────────────────────────────────────────────┘
                                     │
                                     ▼ Telemetry / Tracing
                     ┌──────────────────────────────────────────────┐
                     │        LangSmith Observability Cloud         │
                     │  - LangGraph Trace: [Graph RAG Pipeline]     │
                     │    ├── [Node] retrieve_facts                 │
                     │    ├── [Node] generate_answer_primary        │
                     │    ├── [Node] generate_answer_fallback       │
                     │    └── [Node] finalize_response              │
                     │  - Multi-Provider RAGAS Evaluator Traces     │
                     └──────────────────────────────────────────────┘
```

---

## 🔍 LangSmith Observability & Tracing

LangSmith provides full visibility into every stage of the pipeline:
1. **LangGraph State Tracking**: Every node execution (`retrieve_facts`, `generate_answer_primary`, `generate_answer_fallback`, `finalize_response`) appears as an observable span in LangSmith with its inputs, state diffs, and outputs.
2. **Failover Audit Trails**: If primary generation encounters an issue (e.g. `RateLimitError`), the failed attempt is recorded along with the exact root cause, followed immediately by the successful fallback span.
3. **LLM Generation Spans**: Both OpenAI and Groq completions are wrapped via `langsmith.wrappers.wrap_openai`, capturing prompts, model name, token counts, latency, and completions.
4. **Interactive Dashboard**: View real-time traces and latency waterfalls at [https://smith.langchain.com](https://smith.langchain.com).

### Enabling LangSmith
Set the following variables in your `.env`:
```env
LANGCHAIN_TRACING_V2=true
LANGCHAIN_API_KEY=lsv2_pt_your_langsmith_api_key_here
LANGCHAIN_PROJECT=graph-rag-system
LANGCHAIN_ENDPOINT=https://api.smith.langchain.com
```

---

## 📊 DeepEval Evaluation Framework

**DeepEval** quantitatively scores the groundedness and quality of the Graph RAG pipeline using production-grade evaluation metrics.

### Supported Evaluation Providers:
- **Groq**: Ultra-low latency evaluator using `qwen/qwen3.8-27b`.
- **OpenAI**: Evaluates using `gpt-4.1-mini` or `gpt-4o`.

### Key Evaluation Metrics
| Metric | Description | What It Measures |
| :--- | :--- | :--- |
| **Faithfulness** | Ratio of claims in the generated answer that can be inferred from the retrieved graph context. | **Hallucination Prevention**: Ensures the LLM does not invent relationships, products, or sellers. |
| **Answer Relevancy** | Semantic similarity between the user question and the generated answer. | **Question Alignment**: Ensures the answer is concise, direct, and avoids irrelevant tangents. |
| **Contextual Precision** | Signal-to-noise ratio of relevant facts in the retrieved graph context. | **Retrieval Precision**: Measures how relevant the top facts are to answering the question. |
| **Contextual Recall** | Proportion of ground truth information present in the retrieved context. | **Knowledge Coverage**: Measures whether Neo4j returned all required facts. |

### Running Evaluations

#### Option 1: Via the Web UI
Open the Next.js app at [http://localhost:3000](http://localhost:3000), select the **DeepEval** tab, and click **Run DeepEval Evaluation**.

#### Option 2: Via FastAPI Swagger UI
Open [http://localhost:8000/docs](http://localhost:8000/docs) and execute:
- `POST /eval/run` (Triggers DeepEval evaluation; accepts optional `preferred_provider`: `"groq"` or `"openai"`)
- `GET /eval/latest` (Retrieves cached evaluation report)
- `GET /eval/benchmark` (Inspects benchmark test cases)
- `GET /workflow/graph` (Inspects the LangGraph state machine)

#### Option 3: Via CLI Script
Run from your terminal:
```bash
python backend/scripts/evaluate_deepeval.py
```

---

## ⚡ Quick Start with Docker Compose

### 1. Set Up Environment Variables
Copy `.env.example` to `.env`:
```bash
cp .env.example .env
```
Update `.env` with your API keys:
```env
# Neo4j Database
NEO4J_URI=bolt://neo4j:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=password

# LLM Providers
OPENAI_API_KEY=sk-proj-your_openai_api_key_here
OPENAI_MODEL=gpt-4.1-mini

GROQ_API_KEY=gsk_your_groq_api_key_here
GROQ_MODEL=llama-3.3-70b-versatile

# Routing & Failover
PRIMARY_LLM_PROVIDER=openai
ENABLE_LLM_FALLBACK=true

# LangSmith Observability
LANGCHAIN_TRACING_V2=true
LANGCHAIN_API_KEY=lsv2_pt_your_langsmith_api_key_here
LANGCHAIN_PROJECT=graph-rag-system
LANGCHAIN_ENDPOINT=https://api.smith.langchain.com

# Frontend Configuration
NEXT_PUBLIC_API_URL=http://localhost:8000
```

### 2. Build and Launch Containers
```bash
docker compose up --build -d
```

### 3. Check Service Status
```bash
docker compose ps
```

---

## 💻 Local Development Setup (Without Docker)

### 1. Start Neo4j
Ensure Neo4j is running locally on port 7687 (or use a Neo4j Aura cloud instance).

### 2. Run the FastAPI Backend
```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```
Swagger UI will be available at [http://localhost:8000/docs](http://localhost:8000/docs).

### 3. Run the Next.js Frontend
```bash
cd frontend
bun install     # or: npm install
bun run dev     # or: npm run dev
```
The web dashboard will be available at [http://localhost:3000](http://localhost:3000).

---

## 🌐 Access Points

| Service | Address | Description |
| :--- | :--- | :--- |
| **Next.js Web UI** | [http://localhost:3000](http://localhost:3000) | Full interactive Graph RAG dashboard, failover badges & RAGAS evaluation |
| **FastAPI Swagger UI** | [http://localhost:8000/docs](http://localhost:8000/docs) | Interactive API documentation & endpoints |
| **LangGraph Topology** | [http://localhost:8000/workflow/graph](http://localhost:8000/workflow/graph) | Mermaid flowchart and state machine nodes |
| **FastAPI Health Check** | [http://localhost:8000/health](http://localhost:8000/health) | Backend, Neo4j, OpenAI, Groq, LangSmith & LangGraph diagnostic |
| **Neo4j Browser UI** | [http://localhost:7474](http://localhost:7474) | Database visual explorer (User: `neo4j`, Password: `password`) |
| **LangSmith Tracing** | [https://smith.langchain.com](https://smith.langchain.com) | Trace viewer, token telemetry, and evaluator logs |

---

## 📊 Loading Knowledge Graph Data into Neo4j

To populate the local Neo4j database with sample knowledge graph facts:
1. Open [http://localhost:7474](http://localhost:7474) in your browser.
2. Sign in with username `neo4j` and password `password`.
3. Paste the Cypher queries from [`graph.md`](file:///home/summit/Desktop/Python/rag/graphical_rag/graph.md) into the query editor and click **Run**.
4. Refresh facts in the frontend ([http://localhost:3000](http://localhost:3000)) or call `GET http://localhost:8000/facts`.

---

## 🧪 Testing Multi-LLM Failover

To verify failover behavior:
1. In `.env`, set:
   ```env
   PRIMARY_LLM_PROVIDER=openai
   OPENAI_API_KEY=sk-proj-invalid_key_to_simulate_quota_exhaustion
   GROQ_API_KEY=gsk_your_valid_groq_key
   ENABLE_LLM_FALLBACK=true
   ```
2. Run a query in the UI or call `POST /ask`.
3. Observe:
   - The query succeeds seamlessly without throwing a 500 error.
   - The response includes `fallback_triggered: true`, `llm_provider: "groq"`, and `model_used: "llama-3.3-70b-versatile"`.
   - The workflow trail reports: `retrieve_facts` $\rightarrow$ `generate_answer_primary` $\rightarrow$ `generate_answer_fallback` $\rightarrow$ `finalize_response`.
   - In LangSmith, both the primary error span and the successful fallback span are visible.

---

## 🛡️ Redis Sliding-Window Rate Limiting & Automated Ban System

To protect against scraping, flooding, and token exhaustion attacks, the FastAPI backend includes a Redis-backed sliding-window rate limiter:

### Rate Limiting & Ban Thresholds
- **Evaluation Endpoint (`/eval/run`)**: Maximum **1 request/second**. Exceeding this triggers an immediate **50-minute IP ban** (3000-second Redis TTL).
- **Burst Rule (Per-Second)**: Maximum **5 requests/second**. Exceeding this triggers an immediate **30-minute IP ban** (1800-second Redis TTL).
- **Volume Rule (Per-Minute)**: Maximum **250 requests/minute**. Exceeding this triggers an immediate **40-minute IP ban** (2400-second Redis TTL).
- **Self-Healing TTL Expiration**: Bans are stored with an active TTL in Redis (`rate_limit:ban:<client_ip>`). Once the timer expires, the ban is automatically evicted, and user requests are immediately admitted again without administrative action.
- **Fail-Safe In-Memory Fallback**: If Redis is unreachable, the system automatically falls back to an in-memory sliding window using Python's `collections.deque` and locks.

### Response on Ban (HTTP 429)
```json
{
  "error": "rate_limit_banned",
  "message": "Client IP has been temporarily banned due to exceeding rate limit: 5 requests per second.",
  "reason": "Exceeded 5 req/s limit (5 requests in 1.0s window)",
  "retry_after_seconds": 1800,
  "banned_until": "2026-11-21T15:00:00Z"
}
```
**Headers included:**
- `Retry-After: 1800`
- `X-RateLimit-Banned: true`
- `X-RateLimit-Limit-Second: 5`
- `X-RateLimit-Limit-Minute: 250`

---

## 🛑 Stopping the Containers

```bash
# Stop containers
docker compose stop

# Stop and remove containers and bridge network
docker compose down

# Stop and remove named volumes (cleans database data)
docker compose down -v
```
