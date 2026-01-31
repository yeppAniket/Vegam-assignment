"""PDF parser using PyMuPDF (fitz)."""
from __future__ import annotations

from pathlib import Path

import fitz  # PyMuPDF

from server.core.errors import ParseError
from server.ingest.normalize import Segment, normalize_text
from server.ingest.parsers import register_parser


@register_parser("pdf")
def parse(file_path: Path, doc_id: str, file_name: str) -> list[Segment]:
    """Extract text from PDF, one segment per page."""
    segments: list[Segment] = []
    try:
        doc = fitz.open(str(file_path))
    except Exception as e:
        raise ParseError(file_name, str(e))

    try:
        for page_num in range(len(doc)):
            page = doc[page_num]
            text = page.get_text("text")
            text = normalize_text(text)
            if not text:
                continue
            segments.append(Segment(
                text=text,
                locator={"type": "pdf", "page": page_num + 1},
                metadata={"file_name": file_name, "file_type": "pdf", "doc_id": doc_id},
            ))
    finally:
        doc.close()

    return segments
