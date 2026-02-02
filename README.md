# Agentic RAG System

An **Agentic Retrieval-Augmented Generation** system that ingests multi-format documents (PDF, DOCX, PPTX, XLSX, TXT), stores chunk embeddings in a **Milvus** vector database, and answers user questions through an LLM-powered agent workflow with **intent routing**, **hybrid retrieval**, **grounding checks**, and **source citations**.

---

## Key Features

- **Multi-format ingestion** — PDF, DOCX, PPTX, XLSX, TXT with format-aware parsing and source locators
- **Hybrid retrieval** — Dense vector search (Milvus) + BM25 keyword search, fused via Reciprocal Rank Fusion
- **Agentic workflow** — LangGraph state machine with intent routing, adaptive retrieval, and conditional branching
- **Grounding verification** — Second-pass LLM check ensures answers are supported by document evidence
- **Source citations** — Every answer traces back to exact document locations (page, slide, section, sheet/row, line range)
- **Chitchat handling** — Greetings and off-topic queries get friendly responses without wasting retrieval calls
- **Observable trace** — Toggle agent trace in the UI to see each step the pipeline took

---

## Architecture

```
                         +------------------+
                         |   Streamlit UI   |
                         |  (Chat + Upload) |
                         +--------+---------+
                                  |
                    POST /ingest, POST /chat, GET /documents
                                  |
                         +--------v---------+
                         |  FastAPI Backend  |
                         +--+-----+------+--+
                            |     |      |
              +-------------+  +--+--+   +-------------+
              |                |     |                  |
     +--------v--------+ +----v---+ +----v-------+ +---v-----------+
     | Milvus Vector DB | | SQLite | | Filestore  | | Gemini LLM    |
     | chunk embeddings | | doc    | | originals  | | (routing,     |
     | + metadata       | | status | | + JSONL    | |  answering,   |
     +-----------------+ +--------+ +------------+ |  grounding)   |
                                                    +---------------+
```

| Component | Technology |
|---|---|
| Frontend | Streamlit (responsive custom CSS, chat UI, file upload, citation display) |
| Backend | FastAPI (async endpoints for ingestion and chat) |
| Vector DB | Milvus 2.4 (Docker, COSINE similarity, IVF_FLAT index) |
| Metadata DB | SQLite (document status tracking) |
| Agent | LangGraph state machine (6 nodes, conditional edges) |
| Embeddings | sentence-transformers `all-MiniLM-L6-v2` (384-dim, local, offline) |
| LLM | Google Gemini 2.0 Flash (free tier) |
| Retrieval | Hybrid dense + BM25 with Reciprocal Rank Fusion (k=60) |

---

## Quick Start

### Prerequisites
- Python 3.10+
- Docker & Docker Compose
- A [Google Gemini API key](https://aistudio.google.com/app/apikey) (free tier)

### Quick Run (copy-paste)

```bash
# 1. Start Milvus
docker compose up -d

# 2. Create virtual environment & install dependencies
python -m venv .venv
# Linux/Mac:
source .venv/bin/activate
# Windows:
# .venv\Scripts\activate
pip install -r requirements.txt

# 3. Configure environment (set your GEMINI_API_KEY in .env)
cp .env.example .env

# 4. Start backend (terminal 1)
uvicorn server.main:app --reload --port 8000

# 5. Start UI (terminal 2)
streamlit run apps/streamlit_app.py
```

Open http://localhost:8501 in your browser.

### Step-by-Step Details

<details>
<summary>Click to expand detailed setup instructions</summary>

#### 1. Start Milvus

```bash
docker compose up -d
```

#### 2. Install Dependencies

```bash
python -m venv .venv

# Linux/Mac:
source .venv/bin/activate
# Windows:
.venv\Scripts\activate

pip install -r requirements.txt
```

#### 3. Configure Environment

```bash
cp .env.example .env
```

Edit `.env` and set your Gemini API key:
```
GEMINI_API_KEY=your-actual-key-here
```

#### 4. Run the Backend

```bash
uvicorn server.main:app --reload --port 8000
```

#### 5. Run the UI

```bash
streamlit run apps/streamlit_app.py
```

Open http://localhost:8501 in your browser.

</details>

---

## Usage

1. **Upload documents** via the sidebar (supports PDF, DOCX, PPTX, XLSX, TXT; max 50 MB each)
2. **Click Ingest** to process files — they are parsed, chunked, embedded, and stored in Milvus
3. **Ask questions** in the chat input — the agent routes your query, retrieves relevant chunks, and generates a cited answer
4. **View citations** — expand the Citations section under any answer to see source files, locations, and snippets
5. **Toggle agent trace** — enable "Show agent trace" to see each pipeline step (route, retrieve, context, answer, grounding)

### Sample Documents

Pre-built sample files are included in `data/sample/` covering all five supported formats:

| File | Format | Content |
|---|---|---|
| `aniket_mishra_resume.docx` | DOCX | Resume with sections |
| `aniket_mishra_profile.xlsx` | XLSX | Profile data in spreadsheet |
| `Aniket_Mishra_portfolio.pdf` | PDF | Portfolio document |
| `aniket_mishra_pitch_deck.pptx` | PPTX | Slide deck |
| `aniket_mishra_hiring_faq.txt` | TXT | Hiring FAQ text |

---

## Agent Workflow

The system uses a **LangGraph state machine** with conditional routing:

```
User Query
  |
  v
Route (LLM classifies: qa / summarize / lookup / chitchat)
  |
  +--- chitchat -------> Friendly reply (no retrieval) ---> END
  |
  +--- qa / summarize / lookup
  |
  v
Retrieve (hybrid: dense + BM25 + RRF)
  v
Build Context (dedup, token budget, citations)
  v
Answer (LLM generates cited response)
  v
Grounding Check (LLM verifies factual support)
  v
Return {answer, citations, trace}
```

**What makes it agentic:**
- LLM-based intent routing with 4 routes
- Adaptive `top_k` and chunk prioritization per route
- Conditional branching (chitchat skips retrieval entirely)
- Grounding verification with automatic disclaimer injection
- Full observability via step-by-step trace

---

## Project Structure

```
├── apps/
│   └── streamlit_app.py              # Streamlit chat UI (custom CSS, responsive)
├── server/
│   ├── main.py                        # FastAPI endpoints
│   ├── core/                          # Config, logging, errors
│   ├── agent/                         # LangGraph workflow, prompts, schemas
│   ├── ingest/                        # Pipeline, parsers (PDF/DOCX/PPTX/XLSX/TXT), chunking
│   ├── retrieval/                     # Milvus client, BM25, RRF fusion, context builder
│   ├── embeddings/                    # sentence-transformers (local) + Gemini (optional)
│   └── store/                         # SQLite metadata + filestore
├── tests/                             # Ingestion, retrieval, and grounding tests
├── data/
│   ├── sample/                        # 5 sample documents (one per format)
│   ├── objects/                       # Stored documents by doc_id
│   └── metadata.db                    # SQLite database
├── docs/
│   └── System_Design_Doc_Agentic_RAG.md  # Full system design document
├── docker-compose.yml                 # Milvus standalone setup
├── requirements.txt                   # Python dependencies
└── .env.example                       # Environment variable template
```

---

## API Endpoints

| Endpoint | Method | Description |
|---|---|---|
| `/health` | GET | Health check |
| `/documents` | GET | List all ingested documents |
| `/documents/{doc_id}` | GET | Get single document metadata |
| `/ingest` | POST | Upload and ingest files (multipart) |
| `/chat` | POST | Query the agent (`{query, filters?, return_trace?}`) |

---

## Configuration

All settings are driven by environment variables (see `.env.example`):

| Variable | Default | Description |
|---|---|---|
| `GEMINI_API_KEY` | — | Google Gemini API key (required) |
| `EMBEDDING_PROVIDER` | `local` | `local` (sentence-transformers) or `gemini` |
| `LLM_MODEL` | `gemini-2.0-flash` | LLM model name |
| `VECTOR_DB_HOST` | `localhost` | Milvus host |
| `VECTOR_DB_PORT` | `19530` | Milvus gRPC port |
| `MAX_CONTEXT_TOKENS` | `6000` | Token budget for context pack |
| `TOPK_FINAL` | `12` | Number of chunks to retrieve |
| `MAX_FILE_SIZE_MB` | `50` | Max upload size per file |

---

## Running Tests

```bash
pytest tests/ -v
```

---

## Limitations

- No OCR for scanned/image-only PDFs
- XLSX header detection is heuristic-based
- BM25 index is in-memory (rebuilt after ingestion; not persisted across restarts)
- No multi-turn conversation memory (each query is independent)
- Token budget uses approximate word-count heuristic

---

## Documentation

- [System Design Document](docs/System_Design_Doc_Agentic_RAG.md) — full architecture, data model, ingestion pipeline, retrieval strategy, agent workflow, and technology rationale
