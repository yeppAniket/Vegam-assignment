# Agentic RAG System

An **Agentic Retrieval-Augmented Generation** system that ingests PDF, DOCX, PPTX, Excel, and TXT files, stores knowledge in a Milvus vector database, and answers user questions using an agentic workflow with planning, tool-use, grounding, and citations.

## Architecture

- **Frontend**: Streamlit chat UI with file upload and citation display
- **Backend**: FastAPI with ingestion and chat endpoints
- **Vector DB**: Milvus (via Docker)
- **Metadata DB**: SQLite
- **Agent**: LangGraph state machine with routing, retrieval, answer generation, and grounding
- **Embeddings**: sentence-transformers (`all-MiniLM-L6-v2`) — local, offline
- **LLM**: Google Gemini 2.0 Flash (free tier)
- **Retrieval**: Hybrid (dense + BM25) with Reciprocal Rank Fusion

## Quick Start

### 1. Start Milvus

```bash
docker compose up -d
```

### 2. Install Dependencies

```bash
python -m venv .venv
# Linux/Mac:
source .venv/bin/activate
# Windows:
.venv\Scripts\activate

pip install -r requirements.txt
```

### 3. Configure Environment

```bash
cp .env.example .env
# Edit .env and set your GEMINI_API_KEY
```

### 4. Run Backend

```bash
uvicorn server.main:app --reload --port 8000
```

### 5. Run UI

```bash
streamlit run apps/streamlit_app.py
```

## Usage

1. Open the Streamlit UI (default: http://localhost:8501)
2. Upload documents via the sidebar (PDF, DOCX, PPTX, XLSX, TXT)
3. Click **Ingest** to process and store documents
4. Ask questions in the chat interface
5. View answers with citations and optional agent trace

Sample files are available in `data/sample/` (hiring-focused profile documents for Aniket Mishra across PDF/DOCX/PPTX/XLSX/TXT).

## Project Structure

```
├── apps/streamlit_app.py          # Streamlit UI
├── server/
│   ├── main.py                    # FastAPI endpoints
│   ├── core/                      # Config, logging, errors
│   ├── ingest/                    # Ingestion pipeline & parsers
│   ├── embeddings/                # Embedding providers
│   ├── retrieval/                 # Milvus, BM25, fusion, rerank
│   ├── agent/                     # LangGraph agent workflow
│   └── store/                     # SQLite metadata + filestore
├── tests/                         # Test suite
├── data/sample/                   # Sample documents
├── docker-compose.yml             # Milvus setup
└── requirements.txt
```

## Limitations

- No OCR for scanned PDFs
- Table extraction fidelity varies by file format
- Excel header detection is heuristic-based
- LLM may paraphrase; grounding step mitigates hallucinations
- Large file support limited by local resources and token budgets
