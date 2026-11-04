# Graph RAG Platform (FastAPI + Next.js + Neo4j + OpenAI)

A complete, production-ready Graph RAG (Retrieval-Augmented Generation) application featuring:
- **FastAPI Backend**: REST API with interactive Swagger UI at `/docs`.
- **Next.js 14 Frontend**: Interactive UI with radiant color gradients, dark/light theme switching (`next-themes`), and live knowledge graph explorer.
- **Neo4j Graph Database**: Local container or cloud instance holding entity-relationship knowledge facts.
- **Docker Compose**: Lightweight multi-stage containerized setup connected via a custom Docker bridge network.

---

## 🏗️ Architecture & Networking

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
                     │   └──────────────────┬───────────────────┘   │
                     │                      │ Bolt (Port 7687)      │
                     │   ┌──────────────────▼───────────────────┐   │
                     │   │   neo4j (Graph Database 5-community) │   │
                     │   │   Container: graphrag-neo4j          │   │
                     │   │   Ports: 7474 (HTTP), 7687 (Bolt)    │   │
                     │   └──────────────────────────────────────┘   │
                     └──────────────────────────────────────────────┘
```

---

## ⚡ Quick Start with Docker Compose

### 1. Set Up Environment Variables
Copy `.env.example` to `.env`:
```bash
cp .env.example .env
```
Edit `.env` and provide your OpenAI API key:
```env
OPENAI_API_KEY=sk-proj-your_actual_key_here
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
| **Next.js Web UI** | [http://localhost:3000](http://localhost:3000) | Full interactive Graph RAG dashboard |
| **FastAPI Swagger UI** | [http://localhost:8000/docs](http://localhost:8000/docs) | Interactive API documentation & testing |
| **FastAPI Health Check** | [http://localhost:8000/health](http://localhost:8000/health) | Backend & Neo4j connectivity diagnostic |
| **Neo4j Browser UI** | [http://localhost:7474](http://localhost:7474) | Database visual explorer (User: `neo4j`, Password: `password`) |

---

## 📊 Loading Knowledge Graph Data into Neo4j

To populate the local Neo4j database with the sample knowledge graph facts:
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

