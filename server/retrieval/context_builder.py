"""Build a context pack from retrieved chunks for the LLM."""
from __future__ import annotations

from typing import List, Tuple

from server.core.config import get_settings

settings = get_settings()


def _approx_tokens(text: str) -> int:
    return max(1, int(len(text.split()) * 1.33))


def build_context_pack(
    chunks: List[dict],
    max_tokens: int | None = None,
) -> Tuple[str, List[dict]]:
    """
    Build a formatted context string and citation list from retrieved chunks.

    Returns:
        (context_string, citations_list)
    """
    if max_tokens is None:
        max_tokens = settings.max_context_tokens

    # Deduplicate by text_hash
    seen_hashes: set[str] = set()
    unique_chunks: List[dict] = []
    for c in chunks:
        h = c.get("text_hash", "")
        if h and h in seen_hashes:
            continue
        seen_hashes.add(h)
        unique_chunks.append(c)

    # Build context with token budget
    context_parts: list[str] = []
    citations: list[dict] = []
    total_tokens = 0

    for i, chunk in enumerate(unique_chunks, start=1):
        text = chunk.get("text", "")
        chunk_tokens = _approx_tokens(text)
        if total_tokens + chunk_tokens > max_tokens:
            break

        label = f"[{i}]"
        file_name = chunk.get("file_name", "unknown")
        locator = chunk.get("locator", {})
        locator_str = _format_locator(locator)

        context_parts.append(f"{label} [{file_name} | {locator_str}]\n{text}\n")
        total_tokens += chunk_tokens

        citations.append({
            "file_name": file_name,
            "file_type": chunk.get("file_type", ""),
            "locator": locator,
            "chunk_id": chunk.get("chunk_id", ""),
            "snippet": text[:200] + ("..." if len(text) > 200 else ""),
        })

    context_string = "\n---\n".join(context_parts) if context_parts else "No relevant context found."
    return context_string, citations


def _format_locator(locator: dict) -> str:
    """Format a locator dict into a human-readable string."""
    loc_type = locator.get("type", "")
    if loc_type == "pdf":
        return f"Page {locator.get('page', '?')}"
    elif loc_type == "docx":
        return f"Section: {locator.get('section', '?')}"
    elif loc_type == "pptx":
        return f"Slide {locator.get('slide', '?')}"
    elif loc_type == "xlsx":
        sheet = locator.get("sheet", "?")
        row = locator.get("row", "")
        if row:
            return f"Sheet: {sheet}, Row {row}"
        return f"Sheet: {sheet}"
    elif loc_type == "txt":
        return f"Lines {locator.get('line_start', '?')}-{locator.get('line_end', '?')}"
    return str(locator)
