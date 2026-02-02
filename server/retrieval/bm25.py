"""In-memory BM25 index for keyword-based retrieval."""
from __future__ import annotations

import re
from typing import List, Optional

from rank_bm25 import BM25Okapi

from server.core.logging import get_logger

logger = get_logger(__name__)


class BM25Index:
    """Manages an in-memory BM25 index over chunk texts."""

    def __init__(self):
        self._index: Optional[BM25Okapi] = None
        self._chunk_ids: List[str] = []
        self._chunks: List[dict] = []

    @property
    def is_ready(self) -> bool:
        return self._index is not None and len(self._chunk_ids) > 0

    def build(self, chunks: List[dict]) -> None:
        """Build the BM25 index from a list of chunk dicts (must have 'text' and 'chunk_id')."""
        if not chunks:
            logger.warning("BM25: no chunks to index")
            return

        self._chunks = chunks
        self._chunk_ids = [c["chunk_id"] for c in chunks]
        tokenized = [_tokenize(c["text"]) for c in chunks]
        self._index = BM25Okapi(tokenized)
        logger.info(f"BM25 index built with {len(chunks)} chunks")

    def search(
        self,
        query: str,
        top_k: int = 12,
        doc_ids: Optional[List[str]] = None,
    ) -> List[dict]:
        """Search the BM25 index. Returns list of chunk dicts with 'bm25_score'."""
        if not self.is_ready:
            return []

        tokens = _tokenize(query)
        scores = self._index.get_scores(tokens)

        doc_id_set = set(doc_ids) if doc_ids else None

        # Get top-k indices by score (optionally filtered by doc_id)
        if doc_id_set is None:
            ranked = sorted(enumerate(scores), key=lambda x: x[1], reverse=True)[:top_k]
        else:
            filtered = []
            for idx, score in enumerate(scores):
                chunk_doc_id = self._chunks[idx].get("doc_id")
                if chunk_doc_id in doc_id_set:
                    filtered.append((idx, score))
            ranked = sorted(filtered, key=lambda x: x[1], reverse=True)[:top_k]

        results = []
        for idx, score in ranked:
            # rank_bm25 can produce negative scores (e.g., when terms appear in many documents).
            # Keep ordering signal; only drop true zero-score items.
            if score == 0:
                continue
            chunk = self._chunks[idx].copy()
            chunk["bm25_score"] = float(score)
            results.append(chunk)

        return results


def _tokenize(text: str) -> List[str]:
    """Simple whitespace + punctuation tokenizer."""
    text = text.lower()
    tokens = re.findall(r"\b\w+\b", text)
    return tokens


# Global singleton
_bm25_index = BM25Index()


def get_bm25_index() -> BM25Index:
    return _bm25_index


def rebuild_bm25_index() -> None:
    """Rebuild the BM25 index from all chunks in Milvus."""
    try:
        from server.main import get_milvus
        milvus = get_milvus()
        all_chunks = milvus.get_all_chunks()
        _bm25_index.build(all_chunks)
    except Exception as e:
        logger.error(f"Failed to rebuild BM25 index: {e}")
