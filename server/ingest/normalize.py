"""Core data models and text normalization for the ingestion pipeline."""
from __future__ import annotations

import hashlib
import re
import uuid
from dataclasses import dataclass, field


@dataclass
class Segment:
    """A normalized unit of extracted text with a locator."""
    text: str
    locator: dict  # e.g. {"type":"pdf","page":3}
    metadata: dict = field(default_factory=dict)  # file_name, file_type, etc.


@dataclass
class Chunk:
    """A chunk ready for embedding and storage."""
    chunk_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    doc_id: str = ""
    text: str = ""
    locator: dict = field(default_factory=dict)
    metadata: dict = field(default_factory=dict)
    text_hash: str = ""

    def __post_init__(self):
        if not self.text_hash and self.text:
            self.text_hash = hashlib.sha256(self.text.encode()).hexdigest()


def normalize_text(text: str) -> str:
    """Normalize whitespace and clean up extracted text."""
    # Collapse multiple whitespace / newlines
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    # Strip leading/trailing whitespace per line
    lines = [line.strip() for line in text.split("\n")]
    text = "\n".join(lines)
    return text.strip()
