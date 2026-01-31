"""Custom exception types for the RAG system."""


class RAGBaseError(Exception):
    """Base exception for the RAG system."""


class ParseError(RAGBaseError):
    """Raised when a document cannot be parsed."""

    def __init__(self, file_name: str, detail: str = ""):
        self.file_name = file_name
        self.detail = detail
        super().__init__(f"Failed to parse '{file_name}': {detail}")


class EmbedError(RAGBaseError):
    """Raised when embedding generation fails."""

    def __init__(self, detail: str = ""):
        self.detail = detail
        super().__init__(f"Embedding error: {detail}")


class VectorDBError(RAGBaseError):
    """Raised when a vector database operation fails."""

    def __init__(self, detail: str = ""):
        self.detail = detail
        super().__init__(f"Vector DB error: {detail}")


class IngestError(RAGBaseError):
    """Raised when the ingestion pipeline fails."""

    def __init__(self, file_name: str, detail: str = ""):
        self.file_name = file_name
        self.detail = detail
        super().__init__(f"Ingestion failed for '{file_name}': {detail}")
