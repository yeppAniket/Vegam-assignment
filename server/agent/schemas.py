"""Agent state and response schemas."""
from __future__ import annotations

from typing import Any, List, Optional, TypedDict


class AgentState(TypedDict, total=False):
    """State for the LangGraph agent."""
    user_query: str
    chat_history: List[dict]
    route: str                       # "qa" | "summarize" | "lookup"
    retrieved_chunks: List[dict]
    context_pack: str
    citations: List[dict]
    answer: str
    grounded: bool
    trace: List[dict]
    filters: Optional[dict]
    return_trace: bool


class Citation(TypedDict):
    file_name: str
    file_type: str
    locator: dict
    chunk_id: str
    snippet: str
