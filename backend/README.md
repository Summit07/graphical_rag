# Graph RAG FastAPI Backend

This backend converts the Graph RAG logic from `app.py` into production-ready FastAPI endpoints with built-in interactive Swagger UI documentation.

---

## 🚀 Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements.txt
# or from inside the backend directory:
pip install -r backend/requirements.txt
```

### 2. Configure Environment Variables
Copy `.env.example` to `.env` (either in the project root or in `backend/`):
```bash
cp .env.example .env
```
Update `.env` with your actual Neo4j and OpenAI credentials:
```env
NEO4J_URI=neo4j+s://<your-instance>.databases.neo4j.io
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=<your-password>
OPENAI_API_KEY=<your-api-key>
OPENAI_MODEL=gpt-4.1-mini
```

### 3. Start the FastAPI Server
Run from the project root:
```bash
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```
Or run directly from inside the `backend` directory:
```bash
cd backend
python main.py
# or
uvicorn main:app --reload --port 8000
```

---

## 📖 Interactive Swagger UI & OpenAPI Docs

Once the server is running, open your browser:

- **Swagger UI (Interactive API Testing):** [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- **ReDoc:** [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc)
- **OpenAPI Schema:** [http://127.0.0.1:8000/openapi.json](http://127.0.0.1:8000/openapi.json)

---

## 🛠 Available Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/` | API status and overview of routes |
| `GET` | `/health` | Connectivity check for Neo4j & OpenAI configuration |
| `GET` | `/facts` | Retrieve facts (`source -[relationship]-> target`) stored in Neo4j |
| `POST` | `/ask` | Submit a question; retrieves graph facts and generates an answer via OpenAI |
| `POST` | `/query` | Alias for `/ask` |

---

## 🧪 Testing with Swagger UI

1. Open [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).
2. Click on `POST /ask`.
3. Click the **"Try it out"** button.
4. Use the pre-filled sample payload:
   ```json
   {
     "question": "Who sells the phone case related to iPhone 16?",
     "limit": 200
   }
   ```
5. Click **"Execute"** to view the response.

