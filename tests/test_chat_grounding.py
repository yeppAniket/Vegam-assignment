"""Tests for the context builder and chat-related components."""
import pytest

from server.retrieval.context_builder import build_context_pack, _format_locator


# ---------- Context Builder ----------

def test_build_context_pack_basic():
    chunks = [
        {
            "chunk_id": "c1",
            "text": "Python was created by Guido van Rossum.",
            "text_hash": "hash1",
            "file_name": "python.pdf",
            "file_type": "pdf",
            "locator": {"type": "pdf", "page": 1},
        },
        {
            "chunk_id": "c2",
            "text": "Python is a high-level language.",
            "text_hash": "hash2",
            "file_name": "python.pdf",
            "file_type": "pdf",
            "locator": {"type": "pdf", "page": 2},
        },
    ]
    context_str, citations = build_context_pack(chunks, max_tokens=5000)

    assert "[1]" in context_str
    assert "[2]" in context_str
    assert len(citations) == 2
    assert citations[0]["file_name"] == "python.pdf"
    assert citations[0]["chunk_id"] == "c1"


def test_build_context_pack_deduplication():
    """Chunks with the same text_hash should be deduplicated."""
    chunks = [
        {"chunk_id": "c1", "text": "Same text", "text_hash": "dup", "file_name": "a.pdf", "file_type": "pdf", "locator": {}},
        {"chunk_id": "c2", "text": "Same text", "text_hash": "dup", "file_name": "a.pdf", "file_type": "pdf", "locator": {}},
    ]
    _, citations = build_context_pack(chunks)
    assert len(citations) == 1


def test_build_context_pack_token_budget():
    """Context should respect the max_tokens budget."""
    chunks = [
        {"chunk_id": f"c{i}", "text": "word " * 500, "text_hash": f"h{i}", "file_name": "f.txt", "file_type": "txt", "locator": {}}
        for i in range(10)
    ]
    _, citations = build_context_pack(chunks, max_tokens=1000)
    assert len(citations) < 10  # should not include all 10 chunks


def test_build_context_pack_empty():
    context_str, citations = build_context_pack([])
    assert citations == []
    assert "No relevant context" in context_str


# ---------- Locator Formatting ----------

def test_format_locator_pdf():
    assert "Page 3" in _format_locator({"type": "pdf", "page": 3})


def test_format_locator_xlsx():
    result = _format_locator({"type": "xlsx", "sheet": "Sales", "row": 5})
    assert "Sales" in result
    assert "5" in result


def test_format_locator_docx():
    assert "Introduction" in _format_locator({"type": "docx", "section": "Introduction"})


def test_format_locator_pptx():
    assert "Slide 2" in _format_locator({"type": "pptx", "slide": 2})


def test_format_locator_txt():
    result = _format_locator({"type": "txt", "line_start": 1, "line_end": 50})
    assert "1" in result
    assert "50" in result
