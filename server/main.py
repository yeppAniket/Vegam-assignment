from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from typing import List, Optional

from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from server.core.config import get_settings
from server.core.errors import VectorDBError
from server.core.logging import get_logger
from server.store.metadata_db import init_db

logger = get_logger(__name__)
settings = get_settings()

# --- Singletons (initialized at startup) ---
_embedder = None
_milvus_store = None


def get_embedder():
    global _embedder
    if _embedder is None:
        if settings.embedding_provider == "gemini":
            from server.embeddings.gemini import GeminiEmbedder
            _embedder = GeminiEmbedder()
        else:
            from server.embeddings.local_st import SentenceTransformerEmbedder
            _embedder = SentenceTransformerEmbedder()
    return _embedder


def get_milvus():
    global _milvus_store
    if _milvus_store is None:
        from server.retrieval.milvus_client import MilvusStore
        embedder = get_embedder()
        _milvus_store = MilvusStore(dim=embedder.dimension)
        _milvus_store.connect()
        _milvus_store.ensure_collection()
    return _milvus_store


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown logic."""
    logger.info("Starting up Agentic RAG server")
    init_db()
    # Pre-initialize embedder and Milvus in background
    try:
        get_embedder()
        logger.info("Embedder initialized")
    except Exception as e:
        logger.error(f"Embedder init failed (will retry on first use): {e}")
    try:
        get_milvus()
        logger.info("Milvus connected")
    except Exception as e:
        logger.error(f"Milvus init failed (will retry on first use): {e}")
    yield
    logger.info("Shutting down Agentic RAG server")


app = FastAPI(
    title="Agentic RAG System",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------- Health ----------
@app.get("/health")
async def health():
    return {"status": "ok"}


# ---------- Documents ----------
@app.get("/documents")
async def list_documents():
    from server.store.metadata_db import list_documents as _list
    return _list()


@app.get("/documents/{doc_id}")
async def get_document(doc_id: str):
    from server.store.metadata_db import get_document as _get
    doc = _get(doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return doc


@app.delete("/documents/{doc_id}")
async def delete_document(doc_id: str):
    from server.store.metadata_db import get_document as _get, delete_document as _delete
    from server.store.filestore import delete_doc_files

    doc = _get(doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    file_name = doc.get("file_name", "unknown")

    # 1. Delete chunks from Milvus
    milvus = get_milvus()
    chunks_deleted = await asyncio.to_thread(milvus.delete_by_doc_id, doc_id)

    # 2. Delete metadata from SQLite
    _delete(doc_id)

    # 3. Delete files from local store
    await asyncio.to_thread(delete_doc_files, doc_id)

    # 4. Rebuild BM25 index
    try:
        from server.retrieval.bm25 import rebuild_bm25_index
        await asyncio.to_thread(rebuild_bm25_index)
    except Exception as e:
        logger.error(f"BM25 index rebuild failed after delete: {e}")

    return {
        "doc_id": doc_id,
        "file_name": file_name,
        "chunks_deleted": chunks_deleted,
        "status": "deleted",
    }


# ---------- Ingest ----------
@app.post("/ingest")
async def ingest(files: List[UploadFile] = File(...)):
    from server.ingest.pipeline import ingest_file
    from server.store.metadata_db import update_status

    embedder = get_embedder()
    milvus = get_milvus()

    ingested = []
    failed = []

    for f in files:
        file_bytes = await f.read()
        result, chunks = await asyncio.to_thread(ingest_file, f.filename, file_bytes)

        if result.status == "failed":
            failed.append({"file_name": result.file_name, "error": result.error})
            continue

        # Embed and upsert if we have new chunks
        if chunks:
            try:
                texts = [c.text for c in chunks]
                embeddings = await asyncio.to_thread(embedder.embed_texts, texts)
                await asyncio.to_thread(milvus.upsert_chunks, chunks, embeddings)
                update_status(result.doc_id, "done", chunk_count=len(chunks))
            except Exception as e:
                logger.error(f"Embed/upsert failed for {result.file_name}: {e}")
                update_status(result.doc_id, "failed", error_message=str(e))
                failed.append({"file_name": result.file_name, "error": str(e)})
                continue

        ingested.append({
            "doc_id": result.doc_id,
            "file_name": result.file_name,
            "chunks": result.chunks,
            "status": "ok",
        })

    # Rebuild BM25 index if any files were successfully ingested
    if ingested:
        try:
            from server.retrieval.bm25 import rebuild_bm25_index
            await asyncio.to_thread(rebuild_bm25_index)
        except Exception as e:
            logger.error(f"BM25 index rebuild failed: {e}")

    return {"ingested": ingested, "failed": failed}


# ---------- Chat ----------
class ChatRequest(BaseModel):
    query: str
    filters: Optional[dict] = None
    return_trace: bool = False


class ChatResponse(BaseModel):
    answer: str
    citations: list = []
    trace: list = []


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    from server.agent.graph import run_agent

    result = await asyncio.to_thread(
        run_agent,
        query=request.query,
        filters=request.filters,
        return_trace=request.return_trace,
    )
    return ChatResponse(**result)
