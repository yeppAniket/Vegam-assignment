"""Plain text parser."""
from __future__ import annotations

from pathlib import Path

from server.core.errors import ParseError
from server.ingest.normalize import Segment, normalize_text
from server.ingest.parsers import register_parser

LINES_PER_SEGMENT = 50  # group lines into segments of ~50 lines


@register_parser("txt")
def parse(file_path: Path, doc_id: str, file_name: str) -> list[Segment]:
    """Extract text from a plain text file, grouped into line-range segments."""
    try:
        text = file_path.read_text(encoding="utf-8", errors="replace")
    except Exception as e:
        raise ParseError(file_name, str(e))

    lines = text.split("\n")
    segments: list[Segment] = []

    for start in range(0, len(lines), LINES_PER_SEGMENT):
        end = min(start + LINES_PER_SEGMENT, len(lines))
        chunk_text = normalize_text("\n".join(lines[start:end]))
        if not chunk_text:
            continue
        segments.append(Segment(
            text=chunk_text,
            locator={"type": "txt", "line_start": start + 1, "line_end": end},
            metadata={"file_name": file_name, "file_type": "txt", "doc_id": doc_id},
        ))

    return segments
