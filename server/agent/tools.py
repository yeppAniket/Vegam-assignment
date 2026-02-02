"""Agent-callable tools for retrieval and document management."""
from __future__ import annotations

from typing import List, Optional

from server.core.config import get_settings
from server.core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()


def vector_search(
    query: str,
    top_k: int = 12,
    doc_ids: Optional[List[str]] = None,
) -> List[dict]:
    """Search Milvus for chunks similar to the query."""
    from server.main import get_embedder, get_milvus

    embedder = get_embedder()
    milvus = get_milvus()

    query_vector = embedder.embed_query(query)
    results = milvus.search(query_vector, top_k=top_k, doc_ids=doc_ids)
    logger.info(f"vector_search: query='{query[:50]}...' returned {len(results)} results")
    return results


def keyword_search(
    query: str,
    top_k: int = 12,
    doc_ids: Optional[List[str]] = None,
) -> List[dict]:
    """Search using BM25 keyword matching."""
    from server.retrieval.bm25 import get_bm25_index

    index = get_bm25_index()
    if not index.is_ready:
        logger.warning("BM25 index not ready, returning empty results")
        return []
    results = index.search(query, top_k=top_k, doc_ids=doc_ids)
    logger.info(f"keyword_search: query='{query[:50]}...' returned {len(results)} results")
    return results


def hybrid_search(
    query: str,
    top_k: int = 12,
    doc_ids: Optional[List[str]] = None,
) -> List[dict]:
    """Hybrid retrieval: dense + BM25 fused via RRF."""
    from server.retrieval.fusion import reciprocal_rank_fusion

    dense_results = vector_search(query, top_k=top_k, doc_ids=doc_ids)
    bm25_results = keyword_search(query, top_k=top_k, doc_ids=doc_ids)

    if not bm25_results:
        # Fallback to dense only
        return dense_results

    fused = reciprocal_rank_fusion([dense_results, bm25_results])
    logger.info(
        f"hybrid_search: dense={len(dense_results)} bm25={len(bm25_results)} fused={len(fused)}"
    )
    return fused[:top_k]


def get_chunk(chunk_id: str) -> Optional[dict]:
    """Retrieve a single chunk by its ID."""
    from server.main import get_milvus

    milvus = get_milvus()
    return milvus.get_chunk(chunk_id)


def list_documents() -> List[dict]:
    """List all ingested documents."""
    from server.store.metadata_db import list_documents as _list
    return _list()
