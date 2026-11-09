# Graph RAG FastAPI Backend

FastAPI backend providing REST endpoints, interactive Swagger UI, **LangSmith end-to-end tracing**, and **RAGAS automated pipeline evaluation**.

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
NEO4J_URI=bolt://localhost:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=password
OPENAI_API_KEY=sk-proj-your_api_key_here
OPENAI_MODEL=gpt-4.1-mini

# LangSmith Observability & Tracing
LANGCHAIN_TRACING_V2=true
LANGCHAIN_API_KEY=lsv2_pt_your_langsmith_api_key_here
LANGCHAIN_PROJECT=graph-rag-system
LANGCHAIN_ENDPOINT=https://api.smith.langchain.com
```

### 3. Start the FastAPI Server
```bash
uvicorn main:app --reload --port 8000
```

---

## 🔍 LangSmith Observability

Every query to the Graph RAG pipeline is automatically traced to LangSmith with the following structure:
```
[Chain] Graph RAG Pipeline
  ├── [Retriever] Neo4j Fact Retrieval (Cypher query, limit, returned graph context)
  └── [LLM] OpenAI Answer Generation (prompt, model, latency, token usage, completion)
```
View traces at [https://smith.langchain.com](https://smith.langchain.com).

---

## 📊 RAGAS Evaluation

Run automated evaluation to calculate quantitative metric scores:
- **Faithfulness**: Groundedness in graph facts (hallucination prevention).
- **Answer Relevancy**: Query semantic relevance.
- **Context Precision**: Fact retrieval precision.
- **Context Recall**: Coverage of required concepts.

### Running Evaluation via CLI
```bash
python evaluate_ragas.py
```

### Running Evaluation via API
```bash
curl -X POST http://localhost:8000/eval/run -H "Content-Type: application/json" -d '{"limit": 200}'
```

---

## 🛠 Available Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/` | API status and route overview |
| `GET` | `/health` | Connectivity check for Neo4j, OpenAI & LangSmith |
| `GET` | `/facts` | Retrieve facts (`source -[relationship]-> target`) stored in Neo4j |
| `POST` | `/ask` | Submit question; retrieves graph facts and generates answer (traced in LangSmith) |
| `POST` | `/query` | Alias for `/ask` |
| `POST` | `/eval/run` | Execute RAGAS pipeline evaluation |
| `GET` | `/eval/latest` | Retrieve latest cached RAGAS evaluation report |
| `GET` | `/eval/benchmark`| Retrieve benchmark evaluation dataset |
| `GET` | `/docs` | Interactive Swagger UI |
| `GET` | `/redoc` | Interactive ReDoc UI |
