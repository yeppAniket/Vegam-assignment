"""DOCX parser using python-docx."""
from __future__ import annotations

from pathlib import Path

from docx import Document

from server.core.errors import ParseError
from server.ingest.normalize import Segment, normalize_text
from server.ingest.parsers import register_parser


@register_parser("docx")
def parse(file_path: Path, doc_id: str, file_name: str) -> list[Segment]:
    """Extract text from DOCX, grouping by heading sections."""
    try:
        doc = Document(str(file_path))
    except Exception as e:
        raise ParseError(file_name, str(e))

    segments: list[Segment] = []
    current_section = "Document Start"
    current_paragraphs: list[str] = []
    para_start = 0

    def _flush(para_index: int):
        nonlocal current_paragraphs, para_start
        text = normalize_text("\n".join(current_paragraphs))
        if text:
            segments.append(Segment(
                text=text,
                locator={
                    "type": "docx",
                    "section": current_section,
                    "paragraph_start": para_start,
                    "paragraph_end": para_index,
                },
                metadata={"file_name": file_name, "file_type": "docx", "doc_id": doc_id},
            ))
        current_paragraphs = []

    for i, para in enumerate(doc.paragraphs):
        if para.style and para.style.name and para.style.name.startswith("Heading"):
            _flush(i)
            current_section = para.text.strip() or current_section
            para_start = i
        if para.text.strip():
            current_paragraphs.append(para.text)

    _flush(len(doc.paragraphs))
    return segments
