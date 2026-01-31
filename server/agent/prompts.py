"""Prompt templates for the agentic RAG workflow."""

ROUTE_PROMPT = """You are a query router for a document Q&A system.

Classify the user's query into exactly one of these categories:
- "qa": The user is asking a specific question that can be answered from documents.
- "summarize": The user wants a summary or overview of a document or topic.
- "lookup": The user is looking up specific data (numbers, rows, values) likely from a spreadsheet or table.

User query: {query}

Respond with ONLY the category name (qa, summarize, or lookup), nothing else."""


ANSWER_PROMPT = """You are a helpful document assistant. Answer the user's question using ONLY the provided context.

RULES:
1. Use ONLY information from the context below. Do not use prior knowledge.
2. Cite your sources using numbered labels like [1], [2], etc. that correspond to the context chunks.
3. If the context does not contain sufficient information to answer, say:
   "I could not find sufficient evidence in the ingested documents to answer this question."
4. Be concise and direct.

CONTEXT:
{context}

USER QUESTION: {query}

ANSWER:"""


GROUNDING_PROMPT = """You are a grounding checker. Given the context and the generated answer, verify that every factual claim in the answer is supported by the context.

CONTEXT:
{context}

ANSWER:
{answer}

Respond with exactly one word: "grounded" if all claims are supported, or "not_grounded" if any claim lacks support from the context."""
