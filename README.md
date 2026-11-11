# Graph RAG Platform (FastAPI + Next.js + Neo4j + LangGraph + LangSmith + RAGAS)

A production-ready, full-stack **Graph RAG (Retrieval-Augmented Generation)** application featuring:
- **LangGraph Orchestration**: Stateful multi-actor workflow engine managing retrieval, routing, and generation.
- **FastAPI Backend**: Python 3.12 REST API with interactive Swagger UI at `/docs`.
- **Next.js 14 Frontend**: Interactive UI with radiant color gradients, dark/light theme switching (`next-themes`), live knowledge graph explorer, and evaluation dashboard.
- **Neo4j Graph Database**: Entity-relationship knowledge graph storing nodes and relationships.
- **LangSmith Observability**: End-to-end tracing across all LangGraph nodes, retrievers, and LLM completions.
- **RAGAS Pipeline Evaluation**: Automated evaluation measuring Faithfulness, Answer Relevancy, Context Precision, and Context Recall.
- **Docker Compose**: Lightweight multi-stage containerized setup connected via a custom Docker bridge network.

---

## 🕸️ LangGraph Orchestration Framework

The core Q&A pipeline is orchestrated by a compiled **LangGraph `StateGraph`** (`backend/workflow.py`). Rather than running an inflexible static script, LangGraph models the system as a stateful graph with conditional branching:

### State Machine Architecture
```mermaid
graph TD;
    __start__([Start]):::startNode --> retrieve_facts[1. retrieve_facts];
    retrieve_facts --> route_condition{Facts Found?};
    route_condition -- "Yes (Facts > 0)" --> generate_answer[2A. generate_answer];
    route_condition -- "No (Empty / Error)" --> handle_empty_facts[2B. handle_empty_facts];
    generate_answer --> finalize_response[3. finalize_response];
    handle_empty_facts --> finalize_response;
    finalize_response --> __end__([End]):::endNode;

    classDef startNode fill:#6366f1,stroke:#4f46e5,stroke-width:2px,color:#fff;
    classDef endNode fill:#ec4899,stroke:#db2777,stroke-width:2px,color:#fff;
```

### Workflow Nodes Breakdown:
1. **`retrieve_facts`**: Queries Neo4j for node-relationship-node triples. Updates state with `facts`, `structured_facts`, and `facts_count`.
2. **`route_after_retrieval` (Conditional Router)**:
   - If relationships exist $\rightarrow$ transitions to `generate_answer`.
   - If graph is empty or error occurred $\rightarrow$ transitions to `handle_empty_facts`.
3. **`generate_answer`**: Calls OpenAI with system prompt and retrieved graph context facts. Synthesizes an answer strictly grounded in the graph facts.
4. **`handle_empty_facts` (Fallback)**: Gracefully produces a helpful message advising the user to populate the graph, avoiding unnecessary LLM token spend.
5. **`finalize_response`**: Validates the answer, attaches execution trail (`workflow_steps`), and calculates total processing latency.

> You can inspect the live Mermaid diagram via `GET /workflow/graph`.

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
                     │   └─────────┬──────────────────┬─────────┘   │
                     │             │                  │             │
                     │             │ Bolt (7687)      │ HTTPS       │
                     │             ▼                  ▼             │
                     │   ┌──────────────────┐  ┌────────────────┐   │
                     │   │   neo4j Database │  │   OpenAI API   │   │
                     │   │   graphrag-neo4j │  │  (gpt-4.1-mini)│   │
                     │   └──────────────────┘  └────────────────┘   │
                     └──────────────────────────────────────────────┘
                                     │
                                     ▼ Telemetry / Tracing
                     ┌──────────────────────────────────────────────┐
                     │        LangSmith Observability Cloud         │
                     │  - LangGraph Trace: [Graph RAG Pipeline]     │
                     │    ├── [Node] retrieve_facts                 │
                     │    ├── [Node] generate_answer                │
                     │    └── [Node] finalize_response              │
                     │  - RAGAS Evaluator Traces (Auto-logged)      │
                     └──────────────────────────────────────────────┘
```

---

## 🔍 LangSmith Observability & Tracing

LangSmith provides full visibility into every stage of the LangGraph execution:
1. **LangGraph State Tracking**: Every node execution (`retrieve_facts`, `generate_answer`, `finalize_response`) appears as an observable span in LangSmith with its exact state inputs and outputs.
2. **Retriever Spans**: Neo4j Cypher queries, retrieval latency, and context facts are traced as retriever spans.
3. **LLM Generation Spans**: Calls to OpenAI are wrapped via `langsmith.wrappers.wrap_openai`, logging prompt messages, token usage, latency, and completions.
4. **Interactive Dashboard**: Inspect execution steps, latency bottlenecks, token consumption, and failure points in real time at [https://smith.langchain.com](https://smith.langchain.com).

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

**RAGAS** (Retrieval Augmented Generation Assessment) quantitatively evaluates the performance and groundedness of the pipeline:

> **Why LangGraph + LangSmith + RAGAS?**
> * **LangGraph** orchestrates the **end-to-end multi-step workflow**.
> * **LangSmith** gives you the trace to see **what went wrong at each node**.
> * **RAGAS** gives you a **numeric score** for how good the RAG pipeline is.
> * Since RAGAS is built on LangChain, **RAGAS evaluators automatically log their evaluation traces to LangSmith**.

### Key Evaluation Metrics
| Metric | Description | What It Measures |
| :--- | :--- | :--- |
| **Faithfulness** | Ratio of claims in the generated answer that can be inferred from the retrieved graph context. | **Hallucination Prevention**: Ensures the LLM does not invent relationships, products, or sellers. |
| **Answer Relevancy** | Semantic similarity between the user question and the generated answer. | **Question Alignment**: Ensures the answer is concise, direct, and avoids irrelevant tangents. |
| **Context Precision** | Signal-to-noise ratio of relevant facts in the retrieved graph context. | **Retrieval Precision**: Measures how relevant the top facts are to answering the question. |
| **Context Recall** | Proportion of ground truth information present in the retrieved context. | **Knowledge Coverage**: Measures whether Neo4j returned all required facts. |

### Running Evaluations

#### Option 1: Via the Web UI
Open the Next.js app at [http://localhost:3000](http://localhost:3000), click the **RAGAS Eval** tab, and click **Run RAGAS Evaluation**.

#### Option 2: Via FastAPI Swagger UI
Open [http://localhost:8000/docs](http://localhost:8000/docs) and execute:
- `POST /eval/run` (Triggers RAGAS evaluation over benchmark test cases)
- `GET /eval/latest` (Retrieves cached evaluation report)
- `GET /eval/benchmark` (Inspects the benchmark test dataset)
- `GET /workflow/graph` (Inspects the LangGraph state machine structure)

#### Option 3: Via CLI Script
Run from terminal:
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
Update `.env` with your OpenAI and LangSmith keys:
```env
OPENAI_API_KEY=sk-proj-your_openai_api_key_here
OPENAI_MODEL=gpt-4.1-mini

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
| **Next.js Web UI** | [http://localhost:3000](http://localhost:3000) | Full interactive Graph RAG dashboard + RAGAS evaluation view |
| **FastAPI Swagger UI** | [http://localhost:8000/docs](http://localhost:8000/docs) | Interactive API documentation & evaluation endpoints |
| **LangGraph Topology** | [http://localhost:8000/workflow/graph](http://localhost:8000/workflow/graph) | Mermaid flowchart and state machine nodes |
| **FastAPI Health Check** | [http://localhost:8000/health](http://localhost:8000/health) | Backend, Neo4j, OpenAI, LangSmith & LangGraph diagnostic |
| **Neo4j Browser UI** | [http://localhost:7474](http://localhost:7474) | Database visual explorer (User: `neo4j`, Password: `password`) |
| **LangSmith Tracing** | [https://smith.langchain.com](https://smith.langchain.com) | Trace viewer, token telemetry, and evaluator logs |

---

## 📊 Loading Knowledge Graph Data into Neo4j

To populate the local Neo4j database with sample knowledge graph facts:
1. Open [http://localhost:7474](http://localhost:7474) in your browser.
2. Sign in with username `neo4j` and password `password`.
3. Paste the Cypher queries from [`graph.md`](file:///home/summit/Desktop/Python/rag/graphical_rag/graph.md) into the query editor and click **Run**.
4. Refresh the facts in the frontend ([http://localhost:3000](http://localhost:3000)) or call `GET http://localhost:8000/facts`.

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
