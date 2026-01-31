from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Vector DB
    vector_db_host: str = "localhost"
    vector_db_port: int = 19530
    milvus_collection: str = "rag_chunks"

    # Embedding
    embedding_provider: str = "local"  # "local" | "gemini"
    embedding_model: str = "all-MiniLM-L6-v2"
    embedding_dim: int = 384

    # LLM
    llm_provider: str = "gemini"  # "gemini" | "openai" | "ollama"
    gemini_api_key: str = ""
    openai_api_key: str = ""
    ollama_base_url: str = "http://localhost:11434"
    llm_model: str = "gemini-2.0-flash"

    # Retrieval
    max_context_tokens: int = 6000
    topk_dense: int = 12
    topk_bm25: int = 12
    topk_final: int = 12

    # Server
    backend_url: str = "http://localhost:8000"

    # Storage
    data_dir: str = "data"
    sqlite_db_path: str = "data/metadata.db"

    # Limits
    max_file_size_mb: int = 50


@lru_cache()
def get_settings() -> Settings:
    return Settings()
