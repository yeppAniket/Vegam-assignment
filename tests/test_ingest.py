"""Tests for the ingestion pipeline — parsers, chunking, normalization."""
import os
import tempfile
from pathlib import Path

import pytest

from server.ingest.normalize import Segment, Chunk, normalize_text
from server.ingest.chunking import chunk_segments


# ---------- normalize_text ----------

def test_normalize_text_collapses_whitespace():
    text = "  hello   world  \n\n\n\nfoo  "
    result = normalize_text(text)
    assert "   " not in result
    assert result == "hello world\n\nfoo"


def test_normalize_text_empty():
    assert normalize_text("") == ""
    assert normalize_text("   ") == ""


# ---------- chunking ----------

def test_chunk_segments_basic():
    segments = [
        Segment(text="word " * 200, locator={"type": "txt", "line_start": 1, "line_end": 10}, metadata={"file_name": "test.txt"}),
        Segment(text="another " * 200, locator={"type": "txt", "line_start": 11, "line_end": 20}, metadata={"file_name": "test.txt"}),
    ]
    chunks = chunk_segments(segments, doc_id="test123", target_tokens=300, overlap_tokens=50)
    assert len(chunks) > 0
    for c in chunks:
        assert c.doc_id == "test123"
        assert c.text_hash
        assert c.chunk_id


def test_chunk_segments_small_segments_merge():
    """Small segments should be merged into one chunk."""
    segments = [
        Segment(text="Hello world.", locator={"type": "txt"}, metadata={}),
        Segment(text="Foo bar.", locator={"type": "txt"}, metadata={}),
    ]
    chunks = chunk_segments(segments, doc_id="abc", target_tokens=500)
    assert len(chunks) == 1


def test_chunk_preserves_locator():
    seg = Segment(text="Some text", locator={"type": "pdf", "page": 5}, metadata={"file_name": "doc.pdf"})
    chunks = chunk_segments([seg], doc_id="x")
    assert chunks[0].locator["page"] == 5


# ---------- TXT parser ----------

def test_txt_parser():
    from server.ingest.parsers.txt_parser import parse

    with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False, encoding="utf-8") as f:
        f.write("Line one\nLine two\nLine three\n")
        f.flush()
        path = Path(f.name)

    try:
        segments = parse(path, doc_id="hash123", file_name="test.txt")
        assert len(segments) > 0
        assert "Line one" in segments[0].text
        assert segments[0].locator["type"] == "txt"
    finally:
        os.unlink(path)


# ---------- XLSX parser ----------

def test_xlsx_parser():
    openpyxl = pytest.importorskip("openpyxl")
    from server.ingest.parsers.xlsx_parser import parse

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Sales"
    ws.append(["Product", "Revenue", "Year"])
    ws.append(["Widget A", 1000, 2024])
    ws.append(["Widget B", 2000, 2025])

    with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as f:
        wb.save(f.name)
        path = Path(f.name)

    try:
        segments = parse(path, doc_id="xlshash", file_name="sales.xlsx")
        assert len(segments) >= 3  # 1 summary + 2 data rows
        # Check summary segment
        summary = segments[0]
        assert "Sales" in summary.text
        assert "Product" in summary.text
        # Check row segment
        row_seg = segments[1]
        assert row_seg.locator["type"] == "xlsx"
        assert "sheet" in row_seg.locator
    finally:
        os.unlink(path)
