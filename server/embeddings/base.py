"""Abstract base class for embedding providers."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List


class EmbedderBase(ABC):
    """Interface for embedding providers."""

    @abstractmethod
    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """Embed a batch of texts and return their vectors."""
        ...

    @abstractmethod
    def embed_query(self, text: str) -> List[float]:
        """Embed a single query text."""
        ...

    @property
    @abstractmethod
    def dimension(self) -> int:
        """Return the embedding dimension."""
        ...
