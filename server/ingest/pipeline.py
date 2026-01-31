"""Ingestion pipeline orchestrator: validate → hash → save → parse → normalize → chunk."""
from __future__ import annotations

import hashlib
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from server.core.config import get_settings
from server.core.errors import IngestError, ParseError
from server.core.logging import get_logger
from server.ingest.chunking import chunk_segments
from server.ingest.normalize import Chunk
from server.ingest.parsers import get_parser
from server.store import filestore, metadata_db

logger = get_logger(__name__)
settings = get_settings()

ALLOWED_EXTENSIONS = {"pdf", "docx", "pptx", "xlsx", "txt"}


@dataclass
class IngestResult:
    doc_id: str = ""
    file_name: str = ""
    chunks: int = 0
    status: str = "ok"
    error: str = ""


def _validate(file_name: str, file_bytes: bytes) -> str:
    """Validate file extension and size. Return the extension."""
    ext = Path(file_name).suffix.lower().lstrip(".")
    if ext not in ALLOWED_EXTENSIONS:
        raise IngestError(file_name, f"Unsupported file type: .{ext}")
    max_bytes = settings.max_file_size_mb * 1024 * 1024
    if len(file_bytes) > max_bytes:
        raise IngestError(file_name, f"File exceeds {settings.max_file_size_mb}MB limit")
    return ext


def ingest_file(file_name: str, file_bytes: bytes) -> tuple[IngestResult, list[Chunk]]:
    """
    Run the full ingestion pipeline for a single file.

    Returns (IngestResult, list of Chunks ready for embedding).
    """
    result = IngestResult(file_name=file_name)

    try:
        # 1. Validate
        ext = _validate(file_name, file_bytes)

        # 2. Compute doc_id
        doc_id = hashlib.sha256(file_bytes).hexdigest()
        result.doc_id = doc_id

        # 3. Check for duplicate
        existing = metadata_db.get_document(doc_id)
        if existing and existing["status"] == "done":
            result.status = "ok"
            result.chunks = existing["chunk_count"]
            return result, []

        # 4. Register in metadata DB
        metadata_db.upsert_document(
            doc_id=doc_id,
            file_name=file_name,
            file_type=ext,
            file_size=len(file_bytes),
            status="processing",
        )

        # 5. Save original to filestore
        original_path = filestore.save_original(doc_id, file_name, file_bytes)

        # 6. Parse into segments
        parser = get_parser(ext)
        # For parsers that need a file path, write to a temp file if needed
        segments = parser(original_path, doc_id, file_name)

        if not segments:
            metadata_db.update_status(doc_id, "done", chunk_count=0)
            result.chunks = 0
            return result, []

        # 7. Save extracted segments
        seg_dicts = [{"text": s.text, "locator": s.locator, "metadata": s.metadata} for s in segments]
        filestore.save_extracted(doc_id, seg_dicts)

        # 8. Chunk
        chunks = chunk_segments(segments, doc_id=doc_id)
        result.chunks = len(chunks)

        logger.info(
            f"Ingested {file_name}: {len(segments)} segments → {len(chunks)} chunks",
            extra={"doc_id": doc_id, "chunk_count": len(chunks)},
        )

        return result, chunks

    except (IngestError, ParseError) as e:
        result.status = "failed"
        result.error = str(e)
        if result.doc_id:
            metadata_db.update_status(result.doc_id, "failed", error_message=str(e))
        logger.error(f"Ingestion failed: {e}")
        return result, []
    except Exception as e:
        result.status = "failed"
        result.error = str(e)
        if result.doc_id:
            metadata_db.update_status(result.doc_id, "failed", error_message=str(e))
        logger.error(f"Unexpected ingestion error: {e}", exc_info=True)
        return result, []
