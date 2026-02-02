"""Milvus vector database client for chunk storage and retrieval."""
from __future__ import annotations

import json
import time
from typing import List, Optional

from pymilvus import (
    Collection,
    CollectionSchema,
    DataType,
    FieldSchema,
    connections,
    utility,
)

from server.core.config import get_settings
from server.core.errors import VectorDBError
from server.core.logging import get_logger
from server.ingest.normalize import Chunk

logger = get_logger(__name__)
settings = get_settings()


class MilvusStore:
    """Manages a Milvus collection for chunk embeddings."""

    def __init__(self, dim: int | None = None, collection_name: str | None = None):
        self._collection_name = collection_name or settings.milvus_collection
        self._dim = int(dim or settings.embedding_dim)
        self._collection: Optional[Collection] = None

    def connect(self) -> None:
        """Connect to Milvus server."""
        try:
            connections.connect(
                alias="default",
                host=settings.vector_db_host,
                port=settings.vector_db_port,
            )
            logger.info(f"Connected to Milvus at {settings.vector_db_host}:{settings.vector_db_port}")
        except Exception as e:
            raise VectorDBError(f"Failed to connect to Milvus: {e}")

    def ensure_collection(self) -> Collection:
        """Create collection if it doesn't exist, load it, and return it."""
        if self._collection is not None:
            return self._collection

        if utility.has_collection(self._collection_name):
            self._collection = Collection(self._collection_name)
            existing_dim = None
            try:
                for f in self._collection.schema.fields:
                    if getattr(f, "name", None) == "embedding":
                        existing_dim = int((f.params or {}).get("dim"))
                        break
            except Exception:
                existing_dim = None

            if existing_dim is not None and existing_dim != self._dim:
                raise VectorDBError(
                    f"Milvus collection '{self._collection_name}' has embedding dim={existing_dim}, "
                    f"but this app is configured for dim={self._dim}. "
                    "Drop the collection or align your embedding model/dimension."
                )

            self._collection.load()
            return self._collection

        fields = [
            FieldSchema("chunk_id", DataType.VARCHAR, max_length=64, is_primary=True),
            FieldSchema("doc_id", DataType.VARCHAR, max_length=128),
            FieldSchema("text", DataType.VARCHAR, max_length=65535),
            FieldSchema("file_name", DataType.VARCHAR, max_length=512),
            FieldSchema("file_type", DataType.VARCHAR, max_length=16),
            FieldSchema("locator_json", DataType.VARCHAR, max_length=1024),
            FieldSchema("text_hash", DataType.VARCHAR, max_length=128),
            FieldSchema("created_at", DataType.INT64),
            FieldSchema("embedding", DataType.FLOAT_VECTOR, dim=self._dim),
        ]
        schema = CollectionSchema(fields, description="RAG chunk embeddings")
        self._collection = Collection(self._collection_name, schema)

        # Create index on embedding field
        self._collection.create_index(
            "embedding",
            {
                "index_type": "IVF_FLAT",
                "metric_type": "COSINE",
                "params": {"nlist": 128},
            },
        )
        self._collection.load()
        logger.info(f"Created Milvus collection: {self._collection_name}")
        return self._collection

    def upsert_chunks(self, chunks: List[Chunk], embeddings: List[List[float]]) -> int:
        """Insert chunks with their embeddings into Milvus. Returns count inserted."""
        if not chunks:
            return 0

        collection = self.ensure_collection()
        now = int(time.time() * 1000)

        data = [
            [c.chunk_id for c in chunks],                                    # chunk_id
            [c.doc_id for c in chunks],                                      # doc_id
            [c.text[:65000] for c in chunks],                                # text (truncate for safety)
            [c.metadata.get("file_name", "") for c in chunks],               # file_name
            [c.metadata.get("file_type", "") for c in chunks],               # file_type
            [json.dumps(c.locator, ensure_ascii=False) for c in chunks],     # locator_json
            [c.text_hash for c in chunks],                                   # text_hash
            [now for _ in chunks],                                           # created_at
            embeddings,                                                       # embedding
        ]

        try:
            collection.insert(data)
            collection.flush()
            logger.info(f"Upserted {len(chunks)} chunks into Milvus")
            return len(chunks)
        except Exception as e:
            raise VectorDBError(f"Failed to upsert chunks: {e}")

    def search(
        self,
        query_vector: List[float],
        top_k: int = 12,
        doc_ids: Optional[List[str]] = None,
    ) -> List[dict]:
        """Search for similar chunks. Returns list of dicts with chunk data and score."""
        collection = self.ensure_collection()

        search_params = {"metric_type": "COSINE", "params": {"nprobe": 16}}
        expr = None
        if doc_ids:
            ids_str = ", ".join(f'"{d}"' for d in doc_ids)
            expr = f"doc_id in [{ids_str}]"

        try:
            results = collection.search(
                data=[query_vector],
                anns_field="embedding",
                param=search_params,
                limit=top_k,
                expr=expr,
                output_fields=["chunk_id", "doc_id", "text", "file_name", "file_type", "locator_json", "text_hash"],
            )
        except Exception as e:
            raise VectorDBError(f"Search failed: {e}")

        hits = []
        for hit in results[0]:
            locator_raw = hit.entity.locator_json if hasattr(hit.entity, "locator_json") else "{}"
            hits.append({
                "chunk_id": hit.id,
                "doc_id": hit.entity.doc_id,
                "text": hit.entity.text,
                "file_name": hit.entity.file_name,
                "file_type": hit.entity.file_type,
                "locator": json.loads(locator_raw or "{}"),
                "text_hash": hit.entity.text_hash,
                "score": hit.distance,
            })
        return hits

    def get_chunk(self, chunk_id: str) -> Optional[dict]:
        """Retrieve a single chunk by ID."""
        collection = self.ensure_collection()
        try:
            results = collection.query(
                expr=f'chunk_id == "{chunk_id}"',
                output_fields=["chunk_id", "doc_id", "text", "file_name", "file_type", "locator_json", "text_hash"],
            )
            if not results:
                return None
            r = results[0]
            r["locator"] = json.loads(r.pop("locator_json", "{}"))
            return r
        except Exception as e:
            raise VectorDBError(f"Get chunk failed: {e}")

    def delete_by_doc_id(self, doc_id: str) -> int:
        """Delete all chunks belonging to a document. Returns count deleted."""
        collection = self.ensure_collection()
        try:
            # Query to count before deleting
            existing = collection.query(
                expr=f'doc_id == "{doc_id}"',
                output_fields=["chunk_id"],
            )
            count = len(existing)
            if count == 0:
                return 0
            collection.delete(expr=f'doc_id == "{doc_id}"')
            collection.flush()
            logger.info(f"Deleted {count} chunks for doc_id={doc_id}")
            return count
        except Exception as e:
            raise VectorDBError(f"Failed to delete chunks for doc {doc_id}: {e}")

    def get_all_chunks(self) -> List[dict]:
        """Retrieve all chunks (for BM25 index building)."""
        collection = self.ensure_collection()
        try:
            count = collection.num_entities
            if count == 0:
                return []
            results = collection.query(
                expr="chunk_id != ''",
                output_fields=["chunk_id", "doc_id", "text", "file_name", "file_type", "locator_json", "text_hash"],
                limit=count,
            )
            for r in results:
                r["locator"] = json.loads(r.pop("locator_json", "{}"))
            return results
        except Exception as e:
            raise VectorDBError(f"Get all chunks failed: {e}")
