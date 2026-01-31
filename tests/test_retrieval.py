"""Tests for retrieval components — BM25, fusion."""
import pytest

from server.retrieval.bm25 import BM25Index
from server.retrieval.fusion import reciprocal_rank_fusion


# ---------- BM25 ----------

def test_bm25_index_basic():
    index = BM25Index()
    chunks = [
        {"chunk_id": "1", "text": "Python is a programming language"},
        {"chunk_id": "2", "text": "Java is also a programming language"},
        {"chunk_id": "3", "text": "The weather today is sunny and warm"},
    ]
    index.build(chunks)
    assert index.is_ready

    results = index.search("Python programming", top_k=2)
    assert len(results) > 0
    # Python chunk should rank highest
    assert results[0]["chunk_id"] == "1"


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
