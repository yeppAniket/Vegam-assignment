"""LangGraph agentic workflow: route → retrieve → build context → answer → grounding check."""
from __future__ import annotations

from typing import Optional

from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import END, StateGraph

from server.agent.prompts import ANSWER_PROMPT, CHITCHAT_PROMPT, GROUNDING_PROMPT, ROUTE_PROMPT
from server.agent.schemas import AgentState
from server.agent.tools import hybrid_search, vector_search
from server.core.config import get_settings
from server.core.logging import get_logger
from server.retrieval.context_builder import build_context_pack

logger = get_logger(__name__)
settings = get_settings()


def _get_llm() -> ChatGoogleGenerativeAI:
    return ChatGoogleGenerativeAI(
        model=settings.llm_model,
        google_api_key=settings.gemini_api_key,
        temperature=0.1,
    )


# ---------- Graph Nodes ----------

def route_node(state: AgentState) -> AgentState:
    """Classify user intent: qa, summarize, or lookup."""
    llm = _get_llm()
    prompt = ROUTE_PROMPT.format(query=state["user_query"])
    response = llm.invoke(prompt)
    route = response.content.strip().lower()

    if route not in ("qa", "summarize", "lookup", "chitchat"):
        route = "qa"  # default fallback

    trace_entry = {"step": "route", "detail": route}
    state["route"] = route
    state["trace"] = state.get("trace", []) + [trace_entry]
    logger.info(f"Route: {route}")
    return state


def retrieve_node(state: AgentState) -> AgentState:
    """Retrieve relevant chunks using hybrid search (dense + BM25 + RRF)."""
    query = state["user_query"]
    filters = state.get("filters") or {}
    doc_ids = filters.get("doc_ids")
    route = state.get("route", "qa")

    top_k = settings.topk_final
    if route == "summarize":
        top_k = min(top_k * 2, 24)

    # Use hybrid search (falls back to dense-only if BM25 not ready)
    results = hybrid_search(query, top_k=top_k, doc_ids=doc_ids)

    # For lookup route, prefer xlsx chunks
    if route == "lookup":
        xlsx_results = [r for r in results if r.get("file_type") == "xlsx"]
        other_results = [r for r in results if r.get("file_type") != "xlsx"]
        results = xlsx_results + other_results
        results = results[:top_k]

    trace_entry = {
        "step": "retrieve",
        "detail": f"hybrid={len(results)} chunks (top_k={top_k}, route={route})",
    }
    state["retrieved_chunks"] = results
    state["trace"] = state.get("trace", []) + [trace_entry]
    return state


def build_context_node(state: AgentState) -> AgentState:
    """Deduplicate, expand, and format context for the LLM."""
    chunks = state.get("retrieved_chunks", [])
    context_str, citations = build_context_pack(chunks)

    trace_entry = {
        "step": "build_context",
        "detail": f"{len(citations)} unique chunks in context",
    }
    state["context_pack"] = context_str
    state["citations"] = citations
    state["trace"] = state.get("trace", []) + [trace_entry]
    return state


def answer_node(state: AgentState) -> AgentState:
    """Generate answer using LLM with the context pack."""
    llm = _get_llm()
    context = state.get("context_pack", "No context available.")
    query = state["user_query"]

    prompt = ANSWER_PROMPT.format(context=context, query=query)
    response = llm.invoke(prompt)
    answer = response.content.strip()

    trace_entry = {"step": "answer", "detail": f"Generated {len(answer)} chars"}
    state["answer"] = answer
    state["trace"] = state.get("trace", []) + [trace_entry]
    return state


def grounding_node(state: AgentState) -> AgentState:
    """Verify that the answer is grounded in the provided context."""
    llm = _get_llm()
    context = state.get("context_pack", "")
    answer = state.get("answer", "")

    # Skip grounding check if answer already says "could not find"
    if "could not find" in answer.lower() or "no relevant context" in context.lower():
        state["grounded"] = True
        state["trace"] = state.get("trace", []) + [
            {"step": "grounding", "detail": "skipped (no-evidence answer)"}
        ]
        return state

    prompt = GROUNDING_PROMPT.format(context=context, answer=answer)
    response = llm.invoke(prompt)
    result = response.content.strip().lower()

    grounded = "grounded" in result and "not_grounded" not in result
    state["grounded"] = grounded

    if not grounded:
        # Revise to a more conservative answer
        state["answer"] = (
            f"{answer}\n\n"
            "**Note:** Some claims in this answer may not be fully supported "
            "by the ingested documents. Please verify with the original sources."
        )

    state["trace"] = state.get("trace", []) + [
        {"step": "grounding", "detail": "grounded" if grounded else "not_grounded — disclaimer added"}
    ]
    return state


def chitchat_node(state: AgentState) -> AgentState:
    """Handle greetings and casual messages without document retrieval."""
    llm = _get_llm()
    prompt = CHITCHAT_PROMPT.format(query=state["user_query"])
    response = llm.invoke(prompt)
    answer = response.content.strip()

    state["answer"] = answer
    state["citations"] = []
    state["grounded"] = True
    state["trace"] = state.get("trace", []) + [
        {"step": "chitchat", "detail": "Responded conversationally (no retrieval needed)"}
    ]
    return state


def _route_after_classify(state: AgentState) -> str:
    """Conditional edge: skip retrieval for chitchat, otherwise retrieve."""
    if state.get("route") == "chitchat":
        return "chitchat_step"
    return "retrieve_step"


# ---------- Build the Graph ----------

def _build_graph() -> StateGraph:
    graph = StateGraph(AgentState)

    graph.add_node("route_step", route_node)
    graph.add_node("chitchat_step", chitchat_node)
    graph.add_node("retrieve_step", retrieve_node)
    graph.add_node("build_context_step", build_context_node)
    graph.add_node("answer_step", answer_node)
    graph.add_node("grounding_step", grounding_node)

    graph.set_entry_point("route_step")
    graph.add_conditional_edges("route_step", _route_after_classify)
    graph.add_edge("chitchat_step", END)
    graph.add_edge("retrieve_step", "build_context_step")
    graph.add_edge("build_context_step", "answer_step")
    graph.add_edge("answer_step", "grounding_step")
    graph.add_edge("grounding_step", END)

    return graph


_compiled_graph = None


def _get_graph():
    global _compiled_graph
    if _compiled_graph is None:
        _compiled_graph = _build_graph().compile()
    return _compiled_graph


# ---------- Public entry point ----------

def run_agent(
    query: str,
    filters: Optional[dict] = None,
    return_trace: bool = False,
) -> dict:
    """
    Run the agentic RAG workflow.

    Returns dict with: answer, citations, trace.
    """
    graph = _get_graph()

    initial_state: AgentState = {
        "user_query": query,
        "chat_history": [],
        "route": "",
        "retrieved_chunks": [],
        "context_pack": "",
        "citations": [],
        "answer": "",
        "grounded": False,
        "trace": [],
        "filters": filters,
        "return_trace": return_trace,
    }

    final_state = graph.invoke(initial_state)

    return {
        "answer": final_state.get("answer", ""),
        "citations": final_state.get("citations", []),
        "trace": final_state.get("trace", []) if return_trace else [],
    }
