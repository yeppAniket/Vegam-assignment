"""Excel (XLSX) parser using openpyxl — sheet-aware row serialization."""
from __future__ import annotations

from pathlib import Path

from openpyxl import load_workbook

from server.core.errors import ParseError
from server.ingest.normalize import Segment, normalize_text
from server.ingest.parsers import register_parser


@register_parser("xlsx")
def parse(file_path: Path, doc_id: str, file_name: str) -> list[Segment]:
    """Extract text from XLSX, serializing each row with column headers."""
    try:
        wb = load_workbook(str(file_path), read_only=True, data_only=True)
    except Exception as e:
        raise ParseError(file_name, str(e))

    segments: list[Segment] = []

    try:
        for sheet_name in wb.sheetnames:
            ws = wb[sheet_name]
            rows = list(ws.iter_rows(values_only=True))
            if not rows:
                continue

            # Detect header row: first non-empty row
            headers: list[str] = []
            data_start = 0
            for idx, row in enumerate(rows):
                non_empty = [str(c).strip() for c in row if c is not None and str(c).strip()]
                if non_empty:
                    headers = [str(c).strip() if c is not None else f"Col{j+1}" for j, c in enumerate(row)]
                    data_start = idx + 1
                    break

            if not headers:
                continue

            # Table summary segment
            summary = f"{sheet_name} | Columns: {', '.join(headers)} | Rows: {len(rows) - data_start}"
            segments.append(Segment(
                text=normalize_text(summary),
                locator={"type": "xlsx", "sheet": sheet_name, "range": "summary"},
                metadata={"file_name": file_name, "file_type": "xlsx", "doc_id": doc_id},
            ))

            # Row segments
            for row_idx, row in enumerate(rows[data_start:], start=data_start + 1):
                parts: list[str] = []
                for col_idx, val in enumerate(row):
                    if val is None:
                        continue
                    col_name = headers[col_idx] if col_idx < len(headers) else f"Col{col_idx+1}"
                    parts.append(f"{col_name}: {val}")
                if not parts:
                    continue
                text = f"{sheet_name} | Row {row_idx} | " + " | ".join(parts)
                segments.append(Segment(
                    text=normalize_text(text),
                    locator={"type": "xlsx", "sheet": sheet_name, "row": row_idx},
                    metadata={"file_name": file_name, "file_type": "xlsx", "doc_id": doc_id},
                ))
    finally:
        wb.close()

    return segments
