# Graph RAG Frontend (Next.js 14)

A modern, responsive Next.js 14 frontend application connected to the FastAPI Graph RAG backend. Features an interactive UI/UX with radiant color gradients, dark/light theme switching via `next-themes`, and knowledge graph exploration.

---

## ✨ Features

- **🌈 Interactive Color Gradients**: Dynamic mouse-following ambient mesh background, glowing borders, and radiant accent styling.
- **🌓 Dark & Light Mode**: Seamless theme toggling powered by `next-themes` and Tailwind CSS.
- **⚡ Knowledge Graph Q&A**: Submit queries to retrieve facts from Neo4j and synthesize verified answers with OpenAI.
- **💡 Sample Queries**: One-click prompt chips based on knowledge graph relationships.
- **🕸️ Knowledge Graph Explorer**: Live browser to filter and inspect nodes and relationships (`Source` ──`[RELATIONSHIP]`──> `Target`).
- **🩺 Backend Diagnostics Modal**: Real-time status indicator checking FastAPI, Neo4j connectivity, and OpenAI configuration.
- **📑 Direct Swagger Integration**: One-click shortcut in navbar to open interactive Swagger UI at `http://127.0.0.1:8000/docs`.

---

## 🚀 Getting Started

### 1. Start the FastAPI Backend
Ensure your backend is running on `http://127.0.0.1:8000`:
```bash
# In the project root or backend folder:
uvicorn backend.main:app --reload --port 8000
```

### 2. Configure Environment
A `.env.local` file is pre-configured with:
```env
NEXT_PUBLIC_API_URL=http://127.0.0.1:8000
```

### 3. Start the Next.js Development Server
Inside the `frontend` folder:
```bash
bun run dev
# or
npm run dev
```

Open [http://localhost:3000](http://localhost:3000) in your browser.

