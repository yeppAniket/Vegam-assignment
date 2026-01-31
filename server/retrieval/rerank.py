"""Optional reranking of retrieved chunks using LLM-based scoring."""
from __future__ import annotations

from typing import List

from server.core.logging import get_logger

logger = get_logger(__name__)


def llm_rerank(query: str, chunks: List[dict], top_k: int = 12) -> List[dict]:
    """
    Rerank chunks using the LLM to score relevance.

    Falls back to returning chunks as-is if reranking fails.
    """
    if not chunks or len(chunks) <= top_k:
        return chunks

    try:
        from langchain_google_genai import ChatGoogleGenerativeAI
        from server.core.config import get_settings

        settings = get_settings()
        llm = ChatGoogleGenerativeAI(
            model=settings.llm_model,
            google_api_key=settings.gemini_api_key,
            temperature=0.0,
        )

        # Score each chunk's relevance
        scored = []
        for chunk in chunks[:top_k * 2]:  # only rerank top candidates
            snippet = chunk.get("text", "")[:300]
            prompt = (
                f"Rate the relevance of this document chunk to the query on a scale of 0-10.\n"
                f"Query: {query}\n"
                f"Chunk: {snippet}\n"
                f"Respond with ONLY a number 0-10."
            )
            response = llm.invoke(prompt)
            try:
                score = float(response.content.strip())
            except (ValueError, AttributeError):
                score = 5.0
            chunk_copy = chunk.copy()
            chunk_copy["rerank_score"] = score
            scored.append(chunk_copy)

        scored.sort(key=lambda x: x.get("rerank_score", 0), reverse=True)
        return scored[:top_k]

    except Exception as e:
        logger.error(f"Reranking failed, returning original order: {e}")
        return chunks[:top_k]
