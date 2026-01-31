"""Gemini embedding provider (optional, for when EMBEDDING_PROVIDER=gemini)."""
from __future__ import annotations

from typing import List

import google.generativeai as genai

from server.core.config import get_settings
from server.embeddings.base import EmbedderBase

settings = get_settings()


class GeminiEmbedder(EmbedderBase):
    """Embedder using Google Gemini embedding API."""

    def __init__(self):
        genai.configure(api_key=settings.gemini_api_key)
        self._dim = 768  # Gemini embedding-001 dimension

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        results = []
        for text in texts:
            resp = genai.embed_content(
                model="models/embedding-001",
                content=text,
                task_type="retrieval_document",
            )
            results.append(resp["embedding"])
        return results

    def embed_query(self, text: str) -> List[float]:
        resp = genai.embed_content(
            model="models/embedding-001",
            content=text,
            task_type="retrieval_query",
        )
        return resp["embedding"]

    @property
    def dimension(self) -> int:
        return self._dim
