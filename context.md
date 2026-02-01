# context.md — Agentic RAG System 


---

## 1) Non-negotiable requirements (from assignment)
- Ingest data from:
  - Documents: **PDF, DOCX, PPT**
  - **Excel**
  - **Text file**
- Store information in a **vector database**
- Use **agentic workflows** to answer user queries (must demonstrate agent behavior)
- Use any **LLM** (free APIs like Gemini are acceptable)

### Bonus points (implement if time)
- **Milvus** as vector DB
- Advanced retrieval techniques (hybrid, rerank, query rewrite, parent expansion)
- Clean UI
- Comprehensive error handling
- Optional: self-hosted LLM (Ollama / vLLM)
- Optional: MCP servers (build or use)

### Submission artifacts
- Public GitHub repo with:
  - Working code
  - README + setup
  - requirements
  - sample data (if any)
- System Design Document PDF
- ~3 minute demo video

---

## 2) High-level architecture (minimum parts, maximum demo value)

### Components
1. **Streamlit UI** (`apps/streamlit_app.py`)
   - Upload docs
   - Ingest progress
   - Chat interface
   - Show citations + optional agent trace

2. **FastAPI backend** (`server/main.py`)
   - `/ingest` endpoint: parse → chunk → embed → upsert to vector DB
   - `/chat` endpoint: runs the agent workflow → returns answer + citations + trace

3. **Vector DB: Milvus** (Docker Compose)
   - One collection for chunks
   - Store embeddings + metadata for citations and filtering

4. **Metadata DB: SQLite** (local, simple)
   - Documents table (doc_id, filename, hash, type, created_at, stats)
   - Optional: chunks table (chunk_id, doc_id, locator, text_hash)

5. **Object store: local filesystem**
   - Store original uploaded files under `data/objects/{doc_id}/original.ext`
   - Store normalized extraction text under `data/objects/{doc_id}/extracted.jsonl`

### Why this architecture
- Easy to run locally (docker compose + python)
- Easy to demo (upload → ingest → ask → citations)
- Demonstrates “data engineering thinking” (parsing, chunking, metadata, citations, error handling)
- Shows real “agentic behavior” (routing, tool planning, retrieval, grounding)

---

## 3) Repo structure (expected)
.
├── apps/
│   └── streamlit_app.py
├── server/
│   ├── main.py
│   ├── core/
│   │   ├── config.py
│   │   ├── logging.py
│   │   └── errors.py
│   ├── ingest/
│   │   ├── pipeline.py
│   │   ├── parsers/
│   │   │   ├── pdf_parser.py
│   │   │   ├── docx_parser.py
│   │   │   ├── pptx_parser.py
│   │   │   ├── xlsx_parser.py
│   │   │   └── txt_parser.py
│   │   ├── chunking.py
│   │   └── normalize.py
│   ├── embeddings/
│   │   ├── base.py
│   │   ├── local_st.py
│   │   └── gemini.py
│   ├── retrieval/
│   │   ├── milvus_client.py
│   │   ├── bm25.py
│   │   ├── fusion.py
│   │   ├── rerank.py
│   │   └── context_builder.py
│   ├── agent/
│   │   ├── graph.py
│   │   ├── tools.py
│   │   ├── prompts.py
│   │   └── schemas.py
│   └── store/
│       ├── metadata_db.py
│       └── filestore.py
├── docs/
│   ├── System_Design_Doc_Agentic_RAG.pdf
│   └── agentic_rag_design.png
├── data/
│   ├── objects/
│   └── sample/
├── docker-compose.yml
├── requirements.txt
├── README.md
└── tests/
    ├── test_ingest.py
    ├── test_retrieval.py
    └── test_chat_grounding.py

---

## 4) Core data model (what every module should agree on)

### 4.1 Normalized extracted unit
Represent everything as a list of “segments”:
- `text`: string
- `locator`: where this came from
- `metadata`: file + structural info

Locator schema (examples):
- PDF: `{ "type":"pdf", "page": 3 }`
- DOCX: `{ "type":"docx", "section":"Heading 2", "paragraph": 12 }`
- PPTX: `{ "type":"pptx", "slide": 5, "shape": "title" }`
- XLSX: `{ "type":"xlsx", "sheet": "Sheet1", "range":"A1:D20", "row": 9 }`
- TXT: `{ "type":"txt", "line_start": 120, "line_end": 155 }`

### 4.2 Chunk record (stored in Milvus)
- `chunk_id`: UUID
- `doc_id`: stable hash of original bytes (SHA256)
- `parent_id`: optional (for parent expansion)
- `text`: chunk text
- `embedding`: vector
- `file_name`: original
- `file_type`: pdf/docx/pptx/xlsx/txt
- `locator_json`: JSON string
- `text_hash`: SHA256 of chunk text
- `created_at`: epoch ms

---

## 5) Ingestion pipeline (data engineering is critical)

### 5.1 Steps
1. Validate file (size, extension, basic corruption checks)
2. Compute `doc_id = sha256(file_bytes)`
3. Save original to filestore
4. Parse into normalized segments with locators
5. Clean & normalize:
   - normalize whitespace
   - remove repeated headers/footers if detectable
   - preserve tables / bullets semantics
6. Chunk:
   - target ~600–900 tokens per chunk
   - overlap 80–120 tokens
   - keep chunk boundaries aligned to structure where possible (page/slide/section/table)
7. Create parent-child mapping:
   - child chunks: for retrieval
   - parent blocks: for context expansion (page/slide/section/table)
8. Embed:
   - batch embeddings
   - cache by `text_hash` to avoid re-embedding duplicates
9. Upsert into Milvus:
   - create collection if missing
   - insert vectors + metadata
10. Update SQLite:
   - documents table: ingestion status, counts, errors, time taken

### 5.2 Parsers (recommended libraries)
- PDF: `pymupdf` (fitz) for robust extraction; fallback `pdfplumber`
- DOCX: `python-docx`
- PPTX: `python-pptx`
- XLSX: `openpyxl` (or pandas on top of it)
- TXT: standard file read

### 5.3 Excel handling (must be “sheet-aware”)
- Read each sheet
- Detect header row (simple heuristic: first non-empty row)
- Serialize each row as:
  - `"{Sheet} | row {i} | {col_name1}: {val1} | ..."`
- Store locator with sheet + row index + range
- Optional: also store “table summary chunk” per sheet for higher-level retrieval

---

## 6) Retrieval strategy (baseline + bonus)

### 6.1 Baseline (must work)
- Dense retrieval: topK=12 from Milvus by embedding similarity
- Filtering by doc_id optional

### 6.2 Bonus: hybrid + fusion (recommended)
- BM25 retrieval (in-memory index per doc or global) topK=12
- Dense retrieval topK=12
- Fuse via Reciprocal Rank Fusion (RRF) → topK=12 final
- Optional: rerank top 20 using:
  - cross-encoder local model (best), OR
  - LLM rerank prompt (acceptable)

### 6.3 Context construction strategy (must be explained + implemented)
- Dedupe chunks by `text_hash`
- For top chunks, expand to parent:
  - if chunk has `parent_id`, pull the parent text
  - cap total context tokens (e.g. 6k)
- Build “context pack” with:
  - chunk text
  - citation label: `[file_name | locator]`
  - chunk_id (for traceability)

---

## 7) Agentic workflow (this is the centerpiece)

### 7.1 Framework
Use **LangGraph** (recommended) or a simple state machine with explicit steps.

### 7.2 State machine (minimum)
State = {
  user_query,
  chat_history,
  route,                # "qa" | "summarize" | "lookup"
  subqueries,           # optional multi-query rewrite
  retrieved_chunks,
  final_context_pack,
  draft_answer,
  grounded,             # boolean
  citations,
  trace                 # list of steps for UI
}

### 7.3 Flow
1. **Route / intent classification**
   - Decide: QA vs summarize vs spreadsheet lookup
2. **Plan tools**
   - Decide which tools to call: vector_search, keyword_search, spreadsheet_lookup
3. **Query rewrite (optional)**
   - Generate 2–4 subqueries for recall improvement
4. **Retrieve**
   - Run hybrid retrieval (dense + BM25)
5. **Rerank & filter**
   - Remove irrelevant
6. **Context build**
   - Parent expansion + token budget
7. **Answer**
   - Produce answer WITH citations
8. **Grounding check**
   - If missing support: respond with partial + ask follow-up OR say “not found”
9. Return:
   - answer
   - citations (structured)
   - trace (for UI)

### 7.4 Tools (agent callable)
- `vector_search(query, top_k, filters)`
- `keyword_search(query, top_k)`
- `spreadsheet_lookup(query, doc_filter)` (optional but good)
- `get_chunk(chunk_id)`
- `list_documents()`

---

## 8) API contracts (FastAPI)

### 8.1 POST /ingest
Request: multipart form-data
- `files`: one or many
- optional `doc_tags`: JSON string

Response:
{
  "ingested": [
    {"doc_id": "...", "file_name": "...", "chunks": 123, "status": "ok"}
  ],
  "failed": [
    {"file_name": "...", "error": "..."}
  ]
}

### 8.2 POST /chat
Request:
{
  "query": "string",
  "filters": { "doc_ids": ["..."] },
  "return_trace": true
}

Response:
{
  "answer": "string",
  "citations": [
    {
      "file_name": "example.pdf",
      "file_type": "pdf",
      "locator": {"page": 3},
      "chunk_id": "uuid",
      "snippet": "short snippet..."
    }
  ],
  "trace": [
    {"step":"route", "detail":"qa"},
    {"step":"retrieve", "detail":"dense=12 bm25=12 rrf=12"}
  ]
}

---

## 9) UI requirements (Streamlit)

### Pages/sections
- Sidebar:
  - Upload multiple files
  - “Ingest” button
  - Document list (name, type, chunks, status)
- Main:
  - Chat input
  - Answer display
  - Citations in expanders (show locator + snippet)
  - Optional: “Show agent trace” toggle

### UX notes
- Always show “No evidence found” clearly instead of hallucinating
- Show ingestion progress + per-file errors
- Cap file sizes, show validation errors

---

## 10) Observability + error handling (bonus points)
- Structured logs (JSON) with:
  - request_id, doc_id, chunk counts, timings
- Clear exception types:
  - ParseError, EmbedError, VectorDBError
- Retry policy:
  - embedding API calls (exponential backoff)
  - vector DB upserts
- Graceful degradation:
  - if BM25 index not ready → fall back to dense only
  - if reranker fails → skip rerank

---

## 11) Configuration (env vars)
- `VECTOR_DB_HOST`, `VECTOR_DB_PORT`
- `MILVUS_COLLECTION=rag_chunks`
- `EMBEDDING_PROVIDER=local|gemini|openai`
- `LLM_PROVIDER=gemini|openai|ollama`
- `GEMINI_API_KEY` (if used)
- `OPENAI_API_KEY` (if used)
- `OLLAMA_BASE_URL` (if used)
- `MAX_CONTEXT_TOKENS=6000`
- `TOPK_DENSE=12`, `TOPK_BM25=12`, `TOPK_FINAL=12`

---

## 12) Local run instructions (must be in README but keep here too)

### Start Milvus
docker compose up -d

### Install & run backend
python -m venv .venv
source .venv/bin/activate  # (windows: .venv\Scripts\activate)
pip install -r requirements.txt
uvicorn server.main:app --reload --port 8000

### Run UI
streamlit run apps/streamlit_app.py

---

## 13) Testing & evaluation (small but credible)
Create `data/sample/` with 3–5 small docs + 1 xlsx.
Add tests:
- `test_ingest.py`: each parser produces non-empty segments + locators
- `test_retrieval.py`: known query retrieves expected doc_id
- `test_chat_grounding.py`: query with no evidence returns “not found” and follow-up prompt

Optional lightweight evaluation script:
- run 10 queries
- track:
  - retrieval hit-rate (contains expected doc)
  - groundedness (citations present)
  - latency

---

## 14) Demo script (3 minutes)
1. Open UI
2. Upload 2 docs + 1 excel + 1 txt → click Ingest
3. Ask:
   - a doc-specific QA question (shows citations)
   - a spreadsheet lookup question (shows sheet/row citations)
   - a “no evidence” question (shows safe response + follow-up)
4. Toggle “agent trace” to prove agentic steps

---

## 15) Limitations (state explicitly in design doc + README)
- No OCR for scanned PDFs (unless added explicitly)
- Table extraction fidelity varies by file
- Excel “header detection” is heuristic
- LLM may paraphrase; grounding step required to prevent hallucinations
- Large file support limited by local resources and token budgets

---

## 16) Notes about existing artifacts in this workspace
- A system design PDF may exist at: `docs/System_Design_Doc_Agentic_RAG.pdf`
- A diagram image may exist at: `docs/agentic_rag_design.png` (from `agentic_rag_design-1.png`)

---

## 17) Implementation defaults (choose these unless asked otherwise)
- Vector DB: **Milvus**
- UI: **Streamlit**
- Backend: **FastAPI**
- Agent orchestration: **LangGraph**
- Embeddings: local `sentence-transformers` by default (offline-friendly)
- LLM: Gemini by default (free), but keep provider-pluggable
- Retrieval: hybrid (dense + BM25) with RRF + optional rerank
- Always return citations and an explicit “not found” response when needed
