"""Local sentence-transformers embedder."""
from __future__ import annotations

from typing import List

from sentence_transformers import SentenceTransformer

from server.core.config import get_settings
from server.embeddings.base import EmbedderBase

settings = get_settings()


class SentenceTransformerEmbedder(EmbedderBase):
    """Embedder using a local sentence-transformers model."""

    def __init__(self, model_name: str | None = None):
        self._model_name = model_name or settings.embedding_model
        self._model = SentenceTransformer(self._model_name)
        self._dim = self._model.get_sentence_embedding_dimension()

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        embeddings = self._model.encode(texts, show_progress_bar=False, normalize_embeddings=True)
        return [e.tolist() for e in embeddings]

    def embed_query(self, text: str) -> List[float]:
        embedding = self._model.encode(text, normalize_embeddings=True)
        return embedding.tolist()

    @property
    def dimension(self) -> int:
        return self._dim
