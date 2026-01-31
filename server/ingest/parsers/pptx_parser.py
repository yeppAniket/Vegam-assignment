"""PPTX parser using python-pptx."""
from __future__ import annotations

from pathlib import Path

from pptx import Presentation

from server.core.errors import ParseError
from server.ingest.normalize import Segment, normalize_text
from server.ingest.parsers import register_parser


@register_parser("pptx")
def parse(file_path: Path, doc_id: str, file_name: str) -> list[Segment]:
    """Extract text from PPTX, one segment per slide."""
    try:
        prs = Presentation(str(file_path))
    except Exception as e:
        raise ParseError(file_name, str(e))

    segments: list[Segment] = []
    for slide_num, slide in enumerate(prs.slides, start=1):
        slide_texts: list[str] = []
        for shape in slide.shapes:
            if shape.has_text_frame:
                for paragraph in shape.text_frame.paragraphs:
                    text = paragraph.text.strip()
                    if text:
                        slide_texts.append(text)
            if shape.has_table:
                table = shape.table
                for row in table.rows:
                    row_texts = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                    if row_texts:
                        slide_texts.append(" | ".join(row_texts))

        combined = normalize_text("\n".join(slide_texts))
        if not combined:
            continue

        segments.append(Segment(
            text=combined,
            locator={"type": "pptx", "slide": slide_num},
            metadata={"file_name": file_name, "file_type": "pptx", "doc_id": doc_id},
        ))

    return segments
