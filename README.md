# Graph RAG Platform (FastAPI + Next.js + Neo4j + LangSmith + RAGAS)

A production-ready, full-stack **Graph RAG (Retrieval-Augmented Generation)** application with end-to-end LLM observability and automated quantitative evaluation:
- **FastAPI Backend**: Python 3.12 REST API with interactive Swagger UI at `/docs`.
- **Next.js 14 Frontend**: Interactive UI with radiant color gradients, dark/light theme switching (`next-themes`), live knowledge graph explorer, and evaluation dashboard.
- **Neo4j Graph Database**: Entity-relationship knowledge graph storing nodes and relationships.
- **LangSmith Observability**: End-to-end tracing across all retrievers and LLM completions.
- **RAGAS Pipeline Evaluation**: Automated evaluation measuring Faithfulness, Answer Relevancy, Context Precision, and Context Recall.
- **Docker Compose**: Lightweight multi-stage containerized setup connected via a custom Docker bridge network.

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
                     │  - Chain Trace: [Graph RAG Pipeline]         │
                     │    ├── [Retriever] Neo4j Fact Retrieval      │
                     │    └── [LLM] OpenAI Answer Generation        │
                     │  - RAGAS Evaluator Traces (Auto-logged)      │
                     └──────────────────────────────────────────────┘
```

---

## 🔍 LangSmith Observability & Tracing

LangSmith provides full visibility into every stage of the Graph RAG pipeline:
1. **Root Chain Tracing**: The entire request is wrapped in a `@traceable(name="Graph RAG Pipeline", run_type="chain")` trace.
2. **Retriever Tracing**: Neo4j Cypher queries, retrieval latency, and context facts are traced as `[Retriever] Neo4j Fact Retrieval`.
3. **LLM Generation Tracing**: All calls to OpenAI are wrapped via `langsmith.wrappers.wrap_openai`, logging prompt messages, token usage, latency, and completions.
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

> **Why RAGAS + LangSmith?**
> * **LangSmith** gives you the trace to see **what went wrong**.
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
| **FastAPI Health Check** | [http://localhost:8000/health](http://localhost:8000/health) | Backend, Neo4j, OpenAI & LangSmith diagnostic |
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
