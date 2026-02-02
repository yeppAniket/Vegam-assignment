# System Design Document — Agentic RAG System

## 1) Summary
An **agentic RAG** app that ingests `PDF/DOCX/PPTX/XLSX/TXT`, stores chunk embeddings in **Milvus**, and answers questions using an LLM with **citations** and an **agent trace**.

---

## 2) Architecture (diagram)
```
User
  |
  v
Streamlit UI (apps/streamlit_app.py)
  |  POST /ingest (files)
  |  POST /chat   (query)
  |  GET  /documents
  v
FastAPI Backend (server/main.py)
  |--> Local filestore (data/objects/{doc_id}/...)
  |--> SQLite metadata (data/metadata.db)
  |--> Milvus vectors  (docker-compose.yml)
  |--> LLM (Gemini API)
  '--> Embeddings (local sentence-transformers; optional Gemini embeddings)
```

**Backend API**
- `POST /ingest`: validate → store → parse → normalize → chunk → embed → upsert → rebuild BM25
- `POST /chat`: run agent workflow → return `answer + citations (+trace)`
- `GET /documents`: list ingested docs from SQLite

---

## 3) Data model (what’s stored)
**Document ID**
- `doc_id = sha256(file_bytes)` (stable dedup key)

**Segment (parser output)**
- `text`, `locator` (source location), `metadata` (`file_name/file_type/doc_id`)

Locator examples:
- PDF: `{"type":"pdf","page":3}`
- DOCX: `{"type":"docx","section":"Intro","paragraph_start":10,"paragraph_end":25}`
- PPTX: `{"type":"pptx","slide":5}`
- XLSX: `{"type":"xlsx","sheet":"Sales","row":12}` (plus per-sheet summary)
- TXT: `{"type":"txt","line_start":1,"line_end":50}`

**Chunk (Milvus record)**
- `chunk_id`, `doc_id`, `text`, `text_hash`, `file_name`, `file_type`, `locator_json`, `created_at`, `embedding`

---

## 4) Ingestion (data engineering)
Implemented in `server/ingest/pipeline.py`.

1. Validate extension + size (`Settings.max_file_size_mb`)
2. Compute `doc_id`
3. Save original to `data/objects/{doc_id}/original.*`
4. Parse into **segments** with locators (format-specific parsers)
5. Normalize text (`server/ingest/normalize.py`)
6. Save extraction (`data/objects/{doc_id}/extracted.jsonl`)
7. Chunk with overlap (`server/ingest/chunking.py`)
8. Embed (default local `all-MiniLM-L6-v2`)
9. Upsert chunks to Milvus; update SQLite status
10. Rebuild BM25 index for hybrid retrieval

Parsers:
- PDF: PyMuPDF page-by-page
- DOCX: grouped by heading
- PPTX: slide-by-slide (includes tables)
- XLSX: sheet-aware row serialization + sheet summary
- TXT: line-range segments

---

## 5) Retrieval + context construction

**Retrieval (hybrid)**
- Dense: Milvus vector search (optional `doc_id` filtering)
- Sparse: in-memory BM25 over chunk text (optional `doc_id` filtering)
- Fuse: Reciprocal Rank Fusion (RRF) in `server/retrieval/fusion.py`

**Context pack**
Built in `server/retrieval/context_builder.py`:
- Deduplicate by `text_hash`
- Enforce token budget (`Settings.max_context_tokens`)
- Format as numbered evidence blocks `[1]`, `[2]`, ...
- Return `citations[]` with `{file_name, locator, snippet, chunk_id}`

---

## 6) Agentic workflow (diagram + behavior)
Implemented in `server/agent/graph.py` (LangGraph).

### Workflow diagram
```
User Query
  |
  v
Route (qa | summarize | lookup)
  |
  v
Retrieve (hybrid: dense + BM25 + RRF; lookup prioritizes XLSX)
  |
  v
Build Context Pack (dedup + token budget + citations)
  |
  v
Answer (LLM uses ONLY context; cites [n])
  |
  v
Grounding Check (LLM: grounded/not_grounded)
  |
  v
Return answer + citations (+ optional trace)
```

**Agent behaviors (what makes it “agentic”)**
- Routing: chooses `qa/summarize/lookup` using `ROUTE_PROMPT`
- Adaptive retrieval: boosts `top_k` for summaries; prefers `xlsx` chunks for lookup
- Grounding: verifies answer against provided context; adds disclaimer if not grounded
- Trace: each step appends `{step, detail}` for UI display

---

## 7) Technology choices (rationale)
- FastAPI: clean service layer for ingest/chat
- Streamlit: simple demo UI (upload + chat + citations + trace)
- Milvus: vector DB (bonus requirement) with metadata fields for citations/filters
- SQLite: lightweight ingestion tracking
- sentence-transformers: free local embeddings; reproducible
- Gemini LLM: free-tier friendly for routing/answering/grounding

---

## 8) Key decisions and limitations
**Key decisions**
- `doc_id` hashing for idempotent ingestion
- Locator-first parsing to support citations across formats
- Hybrid retrieval (dense + BM25 + RRF) to improve recall
- Second-pass grounding to reduce hallucinations

**Limitations**
- No OCR for scanned PDFs
- XLSX header detection is heuristic-based
- BM25 index is in-memory (rebuild after ingestion; not persisted)
