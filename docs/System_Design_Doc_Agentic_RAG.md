# System Design Document — Agentic RAG System

## 1) Summary
An **agentic RAG** application that ingests `PDF/DOCX/PPTX/XLSX/TXT` documents, stores chunk embeddings in **Milvus**, and answers questions using an LLM-powered agent workflow with **intent routing**, **hybrid retrieval**, **grounding checks**, and **source citations**.

---

## 2) Architecture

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
                         |  (server/main.py) |
                         +--+-----+------+--+
                            |     |      |
              +-------------+  +--+--+   +-------------+
              |                |     |                  |
     +--------v--------+ +----v---+ +----v-------+ +---v-----------+
     | Milvus Vector DB | | SQLite | | Filestore  | | Gemini LLM    |
     | (docker-compose) | | (.db)  | | (data/obj) | | (routing,     |
     | chunk embeddings | | doc    | | originals  | |  answering,   |
     | + metadata       | | status | | + JSONL    | |  grounding)   |
     +-----------------+ +--------+ +------------+ +---------------+
```

### Backend API Endpoints
| Endpoint | Method | Description |
|---|---|---|
| `/health` | GET | Health check |
| `/documents` | GET | List all ingested documents from SQLite |
| `/documents/{doc_id}` | GET | Get single document metadata |
| `/ingest` | POST | Upload files -> parse -> chunk -> embed -> upsert -> rebuild BM25 |
| `/chat` | POST | Run agent workflow -> return `{answer, citations, trace}` |

---

## 3) Data Model

### Document Identity
- `doc_id = sha256(file_bytes)` — stable deduplication key; same file always gets the same ID.

### Segment (parser output)
Each parser produces segments with:
- `text` — the extracted text content
- `locator` — source location for citation tracing
- `metadata` — `{file_name, file_type, doc_id}`

Locator examples by format:
| Format | Locator |
|---|---|
| PDF | `{"type":"pdf", "page":3}` |
| DOCX | `{"type":"docx", "section":"Experience", "paragraph_start":10, "paragraph_end":25}` |
| PPTX | `{"type":"pptx", "slide":5}` |
| XLSX | `{"type":"xlsx", "sheet":"Skills", "row":12}` |
| TXT | `{"type":"txt", "line_start":1, "line_end":50}` |

### Chunk (Milvus record)
| Field | Type | Description |
|---|---|---|
| `chunk_id` | VARCHAR (PK) | Unique chunk identifier |
| `doc_id` | VARCHAR | Parent document hash |
| `text` | VARCHAR (65535) | Chunk text content |
| `text_hash` | VARCHAR | For deduplication |
| `file_name` | VARCHAR | Original file name |
| `file_type` | VARCHAR | File extension |
| `locator_json` | VARCHAR | JSON-encoded source location |
| `created_at` | INT64 | Unix timestamp |
| `embedding` | FLOAT_VECTOR (384) | Dense vector from sentence-transformers |

### SQLite Metadata
| Column | Type | Description |
|---|---|---|
| `doc_id` | TEXT (PK) | SHA256 hash |
| `file_name` | TEXT | Original file name |
| `file_type` | TEXT | Extension |
| `file_size` | INTEGER | Bytes |
| `chunk_count` | INTEGER | Number of chunks produced |
| `status` | TEXT | `pending` / `processing` / `done` / `failed` |
| `error_message` | TEXT | Failure reason (if any) |
| `created_at` | REAL | Timestamp |
| `updated_at` | REAL | Timestamp |

---

## 4) Ingestion Pipeline
Implemented in `server/ingest/pipeline.py`.

```
File Upload
  |
  v
1. Validate extension + size (max 50 MB)
  |
  v
2. Compute doc_id = sha256(bytes)
  |
  v
3. Check for duplicates in SQLite
  |
  v
4. Register document in SQLite (status: pending)
  |
  v
5. Save original to data/objects/{doc_id}/original.*
  |
  v
6. Parse into segments with locators (format-specific parser)
  |
  v
7. Normalize text (server/ingest/normalize.py)
  |
  v
8. Save extraction to data/objects/{doc_id}/extracted.jsonl
  |
  v
9. Chunk with overlap (750-token target, 100-token overlap)
  |
  v
10. Embed via sentence-transformers (all-MiniLM-L6-v2, 384-dim)
  |
  v
11. Upsert chunks to Milvus; update SQLite status -> done
  |
  v
12. Rebuild in-memory BM25 index for hybrid retrieval
```

### Format-Specific Parsers
| Format | Parser | Strategy |
|---|---|---|
| PDF | PyMuPDF | Page-by-page text extraction |
| DOCX | python-docx | Grouped by heading sections |
| PPTX | python-pptx | Slide-by-slide (includes tables) |
| XLSX | openpyxl | Sheet-aware row serialization + sheet summary |
| TXT | built-in | Line-range segments |

### Chunking Strategy
- Token-based: ~750 tokens per chunk with ~100-token overlap
- Respects document boundaries (pages, slides, sections)
- Approximation: 1 token ~ 0.75 words

---

## 5) Retrieval + Context Construction

### Hybrid Retrieval
| Component | Implementation | Description |
|---|---|---|
| Dense search | Milvus (COSINE, IVF_FLAT) | Vector similarity over 384-dim embeddings |
| Sparse search | In-memory BM25Okapi | Keyword matching over tokenized chunk text |
| Fusion | Reciprocal Rank Fusion (RRF) | `score = 1 / (k + rank + 1)`, k=60 |

Both dense and BM25 support optional `doc_id` filtering.

### Context Pack Construction (`server/retrieval/context_builder.py`)
1. Deduplicate retrieved chunks by `text_hash`
2. Enforce token budget (`max_context_tokens = 6000`)
3. Format as numbered evidence blocks: `[1] [file.pdf | Page 3]\n<text>`
4. Return `citations[]` with `{file_name, file_type, locator, chunk_id, snippet}`

---

## 6) Agentic Workflow

Implemented in `server/agent/graph.py` using **LangGraph** (state machine).

### Workflow Diagram
```
User Query
  |
  v
Route (LLM classifies intent)
  |
  +--- chitchat ---------> Chitchat Node ---> END
  |                        (friendly reply,
  |                         no retrieval)
  |
  +--- qa / summarize / lookup
  |
  v
Retrieve (hybrid: dense + BM25 + RRF)
  |  - summarize: 2x top_k for broader coverage
  |  - lookup: prioritizes XLSX chunks
  v
Build Context Pack (dedup + token budget + citations)
  |
  v
Answer (LLM generates response using ONLY context; cites [n])
  |
  v
Grounding Check (LLM verifies: grounded / not_grounded)
  |  - If not grounded: appends disclaimer to answer
  |  - If "could not find" in answer: skip check
  v
Return {answer, citations, trace}
```

### Intent Routes
| Route | Trigger | Behavior |
|---|---|---|
| `qa` | Specific factual question | Standard retrieval + answer |
| `summarize` | "Summarize...", overview requests | Doubles `top_k` for broader context |
| `lookup` | Data/number lookups | Prioritizes XLSX chunks in results |
| `chitchat` | Greetings, small talk, off-topic | Responds conversationally; skips retrieval entirely |

### What Makes It "Agentic"
- **Intent routing**: LLM-based query classification determines the processing path
- **Adaptive retrieval**: dynamically adjusts `top_k` and chunk prioritization based on route
- **Conditional branching**: chitchat queries bypass the full RAG pipeline
- **Grounding verification**: second LLM pass checks factual support; adds disclaimer if ungrounded
- **Observable trace**: each node appends `{step, detail}` for full pipeline visibility

### Prompt Templates (`server/agent/prompts.py`)
| Prompt | Purpose |
|---|---|
| `ROUTE_PROMPT` | Classify query into `qa / summarize / lookup / chitchat` |
| `ANSWER_PROMPT` | Generate cited answer from context (bold key terms, bullet points, structured prose) |
| `CHITCHAT_PROMPT` | Friendly conversational response for non-document queries |
| `GROUNDING_PROMPT` | Binary check: is the answer supported by the context? |

---

## 7) Technology Choices

| Component | Technology | Rationale |
|---|---|---|
| Web framework | FastAPI | Async-friendly, clean API layer, auto-generated docs |
| UI | Streamlit | Rapid prototyping for chat + upload + citations + trace |
| Vector DB | Milvus 2.4 (Docker) | Scalable vector search with metadata filtering; assignment requirement |
| Metadata DB | SQLite | Lightweight, zero-config ingestion tracking |
| Embeddings | sentence-transformers (`all-MiniLM-L6-v2`) | Free, local, fast, reproducible (384-dim) |
| LLM | Google Gemini 2.0 Flash | Free-tier friendly; handles routing, answering, and grounding |
| Agent framework | LangGraph | State machine with conditional edges; clean node-based workflow |
| Keyword search | rank-bm25 | Lightweight in-memory BM25 for hybrid retrieval |
| Doc parsing | PyMuPDF, python-docx, python-pptx, openpyxl | Format-specific extraction preserving structure and locators |

---

## 8) Key Decisions and Trade-offs

### Design Decisions
| Decision | Rationale |
|---|---|
| `doc_id = sha256(bytes)` | Idempotent ingestion; same file never re-processed |
| Locator-first parsing | Every chunk traces back to exact source location for citations |
| Hybrid retrieval (dense + BM25 + RRF) | Combines semantic understanding with keyword precision |
| Second-pass grounding check | Reduces hallucination; adds disclaimer rather than blocking |
| Chitchat short-circuit | Saves latency and cost by skipping retrieval for non-document queries |
| Local embeddings by default | No external API dependency for embeddings; fully reproducible |

### Limitations
| Limitation | Impact |
|---|---|
| No OCR for scanned PDFs | Image-only PDFs produce no text |
| XLSX header detection is heuristic | May misidentify header rows in unusual spreadsheets |
| BM25 index is in-memory | Rebuilt after each ingestion; not persisted across restarts |
| No multi-turn context | Each query is independent; no conversation memory yet |
| Token budget is approximate | Chunking uses word-count heuristic (~1.33 tokens/word) |

---

## 9) File Structure

```
agentic-rag/
├── apps/
│   └── streamlit_app.py              # Streamlit chat UI (custom CSS, responsive)
├── server/
│   ├── main.py                        # FastAPI application & endpoints
│   ├── core/
│   │   ├── config.py                  # Pydantic settings (env-driven)
│   │   ├── logging.py                 # Structured logging
│   │   └── errors.py                  # Custom exceptions
│   ├── agent/
│   │   ├── graph.py                   # LangGraph state machine (6 nodes)
│   │   ├── schemas.py                 # AgentState TypedDict
│   │   ├── prompts.py                 # All LLM prompt templates
│   │   └── tools.py                   # Retrieval tool wrappers
│   ├── ingest/
│   │   ├── pipeline.py                # End-to-end ingestion orchestrator
│   │   ├── normalize.py               # Segment/Chunk data models
│   │   ├── chunking.py                # Token-based chunking with overlap
│   │   └── parsers/
│   │       ├── pdf_parser.py          # PyMuPDF
│   │       ├── docx_parser.py         # python-docx
│   │       ├── pptx_parser.py         # python-pptx
│   │       ├── xlsx_parser.py         # openpyxl
│   │       └── txt_parser.py          # Plain text
│   ├── retrieval/
│   │   ├── milvus_client.py           # Milvus connection & CRUD
│   │   ├── bm25.py                    # In-memory BM25 index
│   │   ├── fusion.py                  # Reciprocal Rank Fusion
│   │   ├── context_builder.py         # Context pack + citation builder
│   │   └── rerank.py                  # (Optional) re-ranking
│   ├── embeddings/
│   │   ├── base.py                    # Embedder interface
│   │   ├── local_st.py                # sentence-transformers
│   │   └── gemini.py                  # Gemini embeddings (optional)
│   └── store/
│       ├── metadata_db.py             # SQLite CRUD
│       └── filestore.py               # File I/O (originals + JSONL)
├── tests/
│   ├── test_ingest.py                 # Ingestion pipeline tests
│   ├── test_retrieval.py              # Retrieval & fusion tests
│   └── test_chat_grounding.py         # Chat & grounding tests
├── data/
│   ├── sample/                        # Sample documents (5 formats)
│   ├── objects/                       # Stored docs by doc_id
│   └── metadata.db                    # SQLite database
├── docs/
│   └── System_Design_Doc_Agentic_RAG.md  # This document
├── docker-compose.yml                 # Milvus standalone
├── requirements.txt                   # Python dependencies
├── .env.example                       # Environment template
└── README.md                          # Setup & usage guide
```
