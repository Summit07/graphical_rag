# Graph RAG Platform (FastAPI + Next.js + Neo4j + LangGraph + OpenAI + Groq Failover + LangSmith + RAGAS)

A production-ready, full-stack **Graph RAG (Retrieval-Augmented Generation)** application featuring:
- **Multi-LLM Automated Failover**: Dual-engine integration supporting both **OpenAI** and **Groq**. If the primary provider hits a rate limit, quota exhaustion (out of tokens), or downtime, the system automatically falls back to the secondary LLM with zero downtime.
- **LangGraph Orchestration**: Stateful multi-actor workflow engine managing retrieval, router conditions, primary LLM generation, automated failover execution, and response synthesis.
- **FastAPI Backend**: Python 3.12 REST API with interactive Swagger UI at `/docs`.
- **Next.js 14 Frontend**: Interactive UI with radiant color gradients, dark/light theme switching (`next-themes`), live knowledge graph explorer, multi-LLM provider indicator, failover alert banners, and RAGAS evaluation dashboard.
- **Neo4j Graph Database**: Entity-relationship knowledge graph storing nodes and relationships.
- **LangSmith Observability**: End-to-end tracing across all LangGraph nodes, retrievers, primary LLM attempts, failover spans, and RAGAS evaluators.
- **RAGAS Pipeline Evaluation**: Automated evaluation measuring Faithfulness, Answer Relevancy, Context Precision, and Context Recall using either OpenAI or Groq.
- **Docker Compose**: Lightweight multi-stage containerized setup connected via a custom Docker bridge network.

---

## ⚡ Multi-LLM Failover Architecture (OpenAI + Groq)

In production RAG systems, relying on a single LLM provider risks service outages when quotas run out, rate limits (HTTP 429) hit, or upstream APIs experience transient downtime. 

This platform implements **automated, transparent multi-provider failover**:
- **Supported Providers**:
  - **OpenAI** (default model: `gpt-4.1-mini` or `gpt-4o`)
  - **Groq** ultra-low latency LPU inference (default model: `llama-3.3-70b-versatile` or `llama-3.1-8b-instant`)
- **Configurable Routing**: Select your preferred primary engine (`PRIMARY_LLM_PROVIDER=openai` or `groq`) and toggle automated failover (`ENABLE_LLM_FALLBACK=true`).
- **Zero Startup Halting**: If only one key is configured, the system operates seamlessly with that provider without blocking startup.
- **LangSmith Trace Visibility**: Both the primary attempt and the failover execution are captured as observable spans in LangSmith, logging the exact error reason, token metrics, and latency.

---

## 🕸️ LangGraph Orchestration Framework

The core Q&A pipeline is orchestrated by a compiled **LangGraph `StateGraph`** ([`backend/workflows/graph_rag.py`](file:///home/summit/Desktop/Python/rag/graphical_rag/backend/workflows/graph_rag.py)).

### State Machine Architecture
```mermaid
graph TD;
    __start__([Start]):::startNode --> retrieve_facts[1. retrieve_facts];
    retrieve_facts --> route_after_retrieval{Facts Found?};
    route_after_retrieval -- "Yes (Facts > 0)" --> generate_answer_primary[2A. generate_answer_primary];
    route_after_retrieval -- "No (Empty / Error)" --> handle_empty_facts[2B. handle_empty_facts];
    generate_answer_primary --> route_after_primary{Primary Success?};
    route_after_primary -- "Success" --> finalize_response[3. finalize_response];
    route_after_primary -- "Out of Tokens / Rate Limited / Error" --> generate_answer_fallback[2C. generate_answer_fallback];
    generate_answer_fallback --> finalize_response;
    handle_empty_facts --> finalize_response;
    finalize_response --> __end__([End]):::endNode;

    classDef startNode fill:#6366f1,stroke:#4f46e5,stroke-width:2px,color:#fff;
    classDef endNode fill:#ec4899,stroke:#db2777,stroke-width:2px,color:#fff;
```

### Workflow Nodes Breakdown:
1. **`retrieve_facts`**: Queries Neo4j for node-relationship-node triples. Updates state with `facts`, `structured_facts`, and `facts_count`.
2. **`route_after_retrieval` (Conditional Router)**:
   - If relationships exist $\rightarrow$ transitions to `generate_answer_primary`.
   - If graph is empty or error occurred $\rightarrow$ transitions to `handle_empty_facts`.
3. **`generate_answer_primary`**: Calls the configured primary LLM (`OpenAI` or `Groq`). If successful, passes the answer to `finalize_response`. If a rate limit, quota error, or failure occurs, records the error and sets `primary_failed=True`.
4. **`route_after_primary` (Failover Router)**:
   - If primary succeeded $\rightarrow$ transitions to `finalize_response`.
   - If primary failed and fallback is enabled $\rightarrow$ transitions to `generate_answer_fallback`.
   - If fallback is disabled $\rightarrow$ transitions to `finalize_response` with error details.
5. **`generate_answer_fallback`**: Calls the secondary LLM provider with the identical context facts and system instructions. Sets `fallback_triggered=True` and updates `llm_provider` and `model_used`.
6. **`handle_empty_facts`**: Gracefully produces an informative message if the graph is empty, avoiding unnecessary LLM token spend.
7. **`finalize_response`**: Validates the output, attaches the step trail (`workflow_steps`), records provider metadata, and logs completion metrics.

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

## 📊 RAGAS Evaluation Framework

**RAGAS** (Retrieval Augmented Generation Assessment) quantitatively scores the groundedness and quality of the Graph RAG pipeline.

### Supported Evaluation Providers:
- **OpenAI**: Evaluates using `ChatOpenAI` and `OpenAIEmbeddings`.
- **Groq**: Evaluates using `ChatGroq` (`llama-3.3-70b-versatile`).

### Key Evaluation Metrics
| Metric | Description | What It Measures |
| :--- | :--- | :--- |
| **Faithfulness** | Ratio of claims in the generated answer that can be inferred from the retrieved graph context. | **Hallucination Prevention**: Ensures the LLM does not invent relationships, products, or sellers. |
| **Answer Relevancy** | Semantic similarity between the user question and the generated answer. | **Question Alignment**: Ensures the answer is concise, direct, and avoids irrelevant tangents. |
| **Context Precision** | Signal-to-noise ratio of relevant facts in the retrieved graph context. | **Retrieval Precision**: Measures how relevant the top facts are to answering the question. |
| **Context Recall** | Proportion of ground truth information present in the retrieved context. | **Knowledge Coverage**: Measures whether Neo4j returned all required facts. |

### Running Evaluations

#### Option 1: Via the Web UI
Open the Next.js app at [http://localhost:3000](http://localhost:3000), select the **RAGAS Eval** tab, and click **Run RAGAS Evaluation**.

#### Option 2: Via FastAPI Swagger UI
Open [http://localhost:8000/docs](http://localhost:8000/docs) and execute:
- `POST /eval/run` (Triggers RAGAS evaluation; accepts optional `preferred_provider`: `"openai"` or `"groq"`)
- `GET /eval/latest` (Retrieves cached evaluation report)
- `GET /eval/benchmark` (Inspects benchmark test cases)
- `GET /workflow/graph` (Inspects the LangGraph state machine)

#### Option 3: Via CLI Script
Run from your terminal:
```bash
python backend/evaluate_ragas.py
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

## 🛑 Stopping the Containers

```bash
# Stop containers
docker compose stop

# Stop and remove containers and bridge network
docker compose down

# Stop and remove named volumes (cleans database data)
docker compose down -v
```
