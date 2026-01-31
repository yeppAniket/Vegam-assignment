"""Token-based text chunking with overlap, aligned to segment boundaries."""
from __future__ import annotations

import uuid
import hashlib
from typing import List

from server.ingest.normalize import Segment, Chunk


def _approx_token_count(text: str) -> int:
    """Approximate token count using whitespace splitting (~0.75 words per token)."""
    return max(1, int(len(text.split()) * 1.33))


def chunk_segments(
    segments: List[Segment],
    doc_id: str,
    target_tokens: int = 750,
    overlap_tokens: int = 100,
) -> List[Chunk]:
    """
    Chunk a list of segments into pieces of ~target_tokens with overlap.

    Strategy:
    - Try to keep segment boundaries (page/slide/section) intact.
    - If a single segment exceeds target_tokens, split it with overlap.
    - Small consecutive segments are merged up to target_tokens.
    """
    chunks: List[Chunk] = []

    buffer_text: list[str] = []
    buffer_tokens = 0
    buffer_locator = {}
    buffer_metadata = {}

    def _flush():
        nonlocal buffer_text, buffer_tokens, buffer_locator, buffer_metadata
        if not buffer_text:
            return
        text = "\n".join(buffer_text)
        chunks.append(Chunk(
            chunk_id=str(uuid.uuid4()),
            doc_id=doc_id,
            text=text,
            locator=buffer_locator,
            metadata=buffer_metadata,
            text_hash=hashlib.sha256(text.encode()).hexdigest(),
        ))
        buffer_text = []
        buffer_tokens = 0
        buffer_locator = {}
        buffer_metadata = {}

    for seg in segments:
        seg_tokens = _approx_token_count(seg.text)

        # If this single segment is larger than target, split it
        if seg_tokens > target_tokens:
            _flush()
            sub_chunks = _split_text(seg.text, doc_id, seg.locator, seg.metadata, target_tokens, overlap_tokens)
            chunks.extend(sub_chunks)
            continue

        # If adding this segment would exceed the target, flush first
        if buffer_tokens + seg_tokens > target_tokens and buffer_text:
            _flush()

        if not buffer_locator:
            buffer_locator = seg.locator.copy()
            buffer_metadata = seg.metadata.copy()

        buffer_text.append(seg.text)
        buffer_tokens += seg_tokens

    _flush()
    return chunks


def _split_text(
    text: str,
    doc_id: str,
    locator: dict,
    metadata: dict,
    target_tokens: int,
    overlap_tokens: int,
) -> List[Chunk]:
    """Split a single large text block into overlapping chunks."""
    words = text.split()
    # Approximate: 1 token ≈ 0.75 words
    words_per_chunk = int(target_tokens / 1.33)
    words_overlap = int(overlap_tokens / 1.33)

    chunks: List[Chunk] = []
    start = 0
    while start < len(words):
        end = min(start + words_per_chunk, len(words))
        chunk_text = " ".join(words[start:end])
        chunks.append(Chunk(
            chunk_id=str(uuid.uuid4()),
            doc_id=doc_id,
            text=chunk_text,
            locator=locator.copy(),
            metadata=metadata.copy(),
            text_hash=hashlib.sha256(chunk_text.encode()).hexdigest(),
        ))
        if end >= len(words):
            break
        start = end - words_overlap

    return chunks
