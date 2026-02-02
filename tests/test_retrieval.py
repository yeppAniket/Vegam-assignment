"""Tests for retrieval components — BM25, fusion."""
import pytest

from server.retrieval.bm25 import BM25Index
from server.retrieval.fusion import reciprocal_rank_fusion


# ---------- BM25 ----------

def test_bm25_index_basic():
    index = BM25Index()
    chunks = [
        {"chunk_id": "1", "doc_id": "d1", "text": "Python is a programming language"},
        {"chunk_id": "2", "doc_id": "d1", "text": "Java is also a programming language"},
        {"chunk_id": "3", "doc_id": "d2", "text": "The weather today is sunny and warm"},
    ]
    index.build(chunks)
    assert index.is_ready

    results = index.search("Python programming", top_k=2)
    assert len(results) > 0
    # Python chunk should rank highest
    assert results[0]["chunk_id"] == "1"

def test_bm25_doc_id_filtering():
    index = BM25Index()
    chunks = [
        {"chunk_id": "1", "doc_id": "alpha", "text": "Revenue for Widget A is 1000"},
        {"chunk_id": "2", "doc_id": "beta", "text": "Revenue for Widget A is 9999"},
    ]
    index.build(chunks)

    results = index.search("Widget A revenue", top_k=5, doc_ids=["alpha"])
    assert [r["chunk_id"] for r in results] == ["1"]


def test_bm25_empty_index():
    index = BM25Index()
    assert not index.is_ready
    results = index.search("test", top_k=5)
    assert results == []


# ---------- RRF ----------

def test_rrf_basic():
    list1 = [
        {"chunk_id": "a", "text": "alpha"},
        {"chunk_id": "b", "text": "beta"},
        {"chunk_id": "c", "text": "gamma"},
    ]
    list2 = [
        {"chunk_id": "b", "text": "beta"},
        {"chunk_id": "a", "text": "alpha"},
        {"chunk_id": "d", "text": "delta"},
    ]
    fused = reciprocal_rank_fusion([list1, list2], k=60)

    ids = [f["chunk_id"] for f in fused]
    # Both a and b appear in both lists, so they should rank higher
    assert "a" in ids[:3]
    assert "b" in ids[:3]
    # All 4 unique items should be present
    assert len(fused) == 4


def test_rrf_single_list():
    items = [{"chunk_id": "x"}, {"chunk_id": "y"}]
    fused = reciprocal_rank_fusion([items])
    assert len(fused) == 2
    assert fused[0]["chunk_id"] == "x"


def test_rrf_empty():
    fused = reciprocal_rank_fusion([[], []])
    assert fused == []
