"""Local filesystem storage for original files and extracted segments."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from server.core.config import get_settings
from server.core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()


def _objects_dir() -> Path:
    return Path(settings.data_dir) / "objects"


def save_original(doc_id: str, file_name: str, file_bytes: bytes) -> Path:
    """Save the original uploaded file and return the path."""
    ext = Path(file_name).suffix
    doc_dir = _objects_dir() / doc_id
    doc_dir.mkdir(parents=True, exist_ok=True)
    dest = doc_dir / f"original{ext}"
    dest.write_bytes(file_bytes)
    logger.info(f"Saved original: {dest}")
    return dest


def save_extracted(doc_id: str, segments: list[dict[str, Any]]) -> Path:
    """Save extracted segments as JSONL."""
    doc_dir = _objects_dir() / doc_id
    doc_dir.mkdir(parents=True, exist_ok=True)
    dest = doc_dir / "extracted.jsonl"
    with open(dest, "w", encoding="utf-8") as f:
        for seg in segments:
            f.write(json.dumps(seg, ensure_ascii=False) + "\n")
    logger.info(f"Saved extracted segments: {dest} ({len(segments)} segments)")
    return dest


def delete_doc_files(doc_id: str) -> bool:
    """Remove the entire directory for a document. Returns True if it existed."""
    import shutil

    doc_dir = _objects_dir() / doc_id
    if doc_dir.exists():
        shutil.rmtree(doc_dir)
        logger.info(f"Deleted file store for doc_id={doc_id}")
        return True
    return False


def get_original_path(doc_id: str) -> Path | None:
    """Return the path to the original file, or None if not found."""
    doc_dir = _objects_dir() / doc_id
    if not doc_dir.exists():
        return None
    for p in doc_dir.iterdir():
        if p.stem == "original":
            return p
    return None


def get_extracted_path(doc_id: str) -> Path | None:
    """Return the path to the extracted JSONL, or None if not found."""
    dest = _objects_dir() / doc_id / "extracted.jsonl"
    return dest if dest.exists() else None
