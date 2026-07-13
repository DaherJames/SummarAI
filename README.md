# SummarAI — Enterprise-Grade Local Document RAG Platform

An asynchronous, memory-optimized Retrieval-Augmented Generation (RAG) workspace. This platform allows users to ingest unstructured text documents, automatically chunk and embed them into a local vector database, and query them with multi-turn conversational memory.

Built with a modern, responsive split-screen dashboard resembling production SaaS workspaces.

---

## 🛠️ System Architecture

```text
                                  +-----------------------+
                                  |      Frontend UI      |
                                  |(HTML5/Tailwind/Marked)|
                                  +-----------+-----------+
                                              |
                                     (JSON / Multipart)
                                              |
                                              v
                                  +-----------+-----------+
                                  |    FastAPI Backend    |
                                  | (Asynchronous Engine) |
                                  +-----+-----------+-----+
                                        |           |
               (Vector / Metadata Queries)         (SQL Transactions)
                                        |           |
                                        v           v
                                  +-----+-----------+-----+
                                  |      PostgreSQL       |
                                  |   (pgvector + DB)     |
                                  +-----------------------+
```

## Key Engineering Decisions

- **Asynchronous Execution Pipeline**: Built entirely using FastAPI's async endpoints and SQLAlchemy's `AsyncSession` to maximize concurrent request throughput and prevent blocking DB operations during vector calculations.

- **Multi-Turn Conversational Memory (Sliding Window)**: Implemented a database-backed conversation history buffer. Instead of passing stateless questions, the engine queries the chat log for the active session, reconstructs a historical context window, and resolves pronoun references (e.g., "What did I say earlier?") with the LLM.

- **Strict RAG Guardrails & UX-Optimized Fallbacks**: To eliminate hallucinations, the system enforces a strict document context-boundary prompt. When queries fall out of the document's distribution, the system returns a polite, professional UX fallback rather than making up answers.

- **Decoupled Relational Hierarchy**: Implemented proper SQL cascading. Deleting a chat session triggers a cascading delete across message threads, preventing dangling records and keeping index spaces clean.

## 🚀 Tech Stack

- **Frontend**: Tailwind CSS, Marked.js (Markdown parsing), FontAwesome Icons
- **Backend Framework**: FastAPI, Uvicorn
- **Database & Vector Search**: PostgreSQL, pgvector
- **ORMs & Database Drivers**: SQLAlchemy (Async), Alembic
- **LLM Orchestration**: LangChain, LangChain Core
- **Package Management**: UV (High-performance python package installer)

## 📦 Local Installation & Setup

### Prerequisites

- Python 3.10+
- PostgreSQL with the pgvector extension installed

### 1. Clone the Repository

```bash
git clone https://github.com/YOUR_USERNAME/summarai.git
cd summarai
```

### 2. Set Up the Virtual Environment

Using `uv` (highly recommended for ultra-fast package management) or standard pip:

```bash
# Create the virtual environment
uv venv

# Activate the virtual environment
# On Windows (PowerShell):
.venv\Scripts\Activate.ps1

# On Windows (CMD):
.venv\Scripts\activate.bat

# On macOS/Linux:
source .venv/bin/activate

# Install requirements
uv pip install -r requirements.txt
```

### 3. Configure Environment Variables

Create a `.env` file in the root directory of your backend:

```env
APP_NAME="SummarAI"
VERSION="1.0.0"
DEBUG=True
DATABASE_URL="postgresql+asyncpg://YOUR_DB_USER:YOUR_DB_PASSWORD@localhost:5432/summarai"
API_V1_STR="/api/v1"
```

### 4. Run the Application

```bash
uv run uvicorn app.main:app --reload
```

Once the backend is running:

1. Open [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs) in your browser to inspect your FastAPI Swagger documentation.
2. Open your `index.html` file directly in any browser to launch the split-screen UI!