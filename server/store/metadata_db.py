"""SQLite metadata database for document tracking."""
from __future__ import annotations

import sqlite3
import time
from typing import Optional

from server.core.config import get_settings
from server.core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()

_CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS documents (
    doc_id      TEXT PRIMARY KEY,
    file_name   TEXT NOT NULL,
    file_type   TEXT NOT NULL,
    file_size   INTEGER DEFAULT 0,
    chunk_count INTEGER DEFAULT 0,
    status      TEXT DEFAULT 'pending',
    error_message TEXT,
    created_at  REAL,
    updated_at  REAL
);
"""


def _get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(settings.sqlite_db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Create tables if they don't exist."""
    conn = _get_conn()
    try:
        conn.execute(_CREATE_TABLE)
        conn.commit()
        logger.info("Metadata DB initialized")
    finally:
        conn.close()


def upsert_document(
    doc_id: str,
    file_name: str,
    file_type: str,
    file_size: int = 0,
    status: str = "pending",
) -> None:
    """Insert or update a document record."""
    now = time.time()
    conn = _get_conn()
    try:
        conn.execute(
            """
            INSERT INTO documents (doc_id, file_name, file_type, file_size, status, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(doc_id) DO UPDATE SET
                file_name = excluded.file_name,
                status = excluded.status,
                updated_at = ?
            """,
            (doc_id, file_name, file_type, file_size, status, now, now, now),
        )
        conn.commit()
    finally:
        conn.close()


def update_status(
    doc_id: str,
    status: str,
    chunk_count: Optional[int] = None,
    error_message: Optional[str] = None,
) -> None:
    """Update status (and optionally chunk_count / error) for a document."""
    now = time.time()
    conn = _get_conn()
    try:
        if chunk_count is not None:
            conn.execute(
                "UPDATE documents SET status=?, chunk_count=?, error_message=?, updated_at=? WHERE doc_id=?",
                (status, chunk_count, error_message, now, doc_id),
            )
        else:
            conn.execute(
                "UPDATE documents SET status=?, error_message=?, updated_at=? WHERE doc_id=?",
                (status, error_message, now, doc_id),
            )
        conn.commit()
    finally:
        conn.close()


def get_document(doc_id: str) -> Optional[dict]:
    """Return a single document record or None."""
    conn = _get_conn()
    try:
        row = conn.execute("SELECT * FROM documents WHERE doc_id=?", (doc_id,)).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def delete_document(doc_id: str) -> bool:
    """Delete a document record. Returns True if a row was deleted."""
    conn = _get_conn()
    try:
        cursor = conn.execute("DELETE FROM documents WHERE doc_id=?", (doc_id,))
        conn.commit()
        return cursor.rowcount > 0
    finally:
        conn.close()


def list_documents() -> list[dict]:
    """Return all document records."""
    conn = _get_conn()
    try:
        rows = conn.execute("SELECT * FROM documents ORDER BY created_at DESC").fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()
