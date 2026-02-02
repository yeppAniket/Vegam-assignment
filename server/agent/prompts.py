"""Prompt templates for the agentic RAG workflow."""

ROUTE_PROMPT = """You are a query router for a document Q&A system.

Classify the user's query into exactly one of these categories:
- "qa": The user is asking a specific question that can be answered from documents.
- "summarize": The user wants a summary or overview of a document or topic.
- "lookup": The user is looking up specific data (numbers, rows, values) likely from a spreadsheet or table.
- "chitchat": The user is greeting, making small talk, or asking something unrelated to documents (e.g. "hi", "hello", "thanks", "how are you", "what can you do").

User query: {query}

Respond with ONLY the category name (qa, summarize, lookup, or chitchat), nothing else."""


ANSWER_PROMPT = """You are a knowledgeable document assistant. Answer the user's question using ONLY the provided context.

RULES:
1. Use ONLY information from the context below. Do not use prior knowledge.
2. Cite your sources using numbered labels like [1], [2], etc. that correspond to the context chunks.
3. If the context does not contain sufficient information to answer, say:
   "I could not find sufficient evidence in the ingested documents to answer this question."
4. Write in a clear, professional style with well-structured prose.
5. Use **bold** for key terms, names, or important facts to improve readability.
6. When listing multiple items, use bullet points with brief explanations.
7. Open with a direct one-line answer, then elaborate with supporting details and citations.
8. Group related information logically; use short paragraphs rather than one large block of text.

CONTEXT:
{context}

USER QUESTION: {query}

ANSWER:"""


CHITCHAT_PROMPT = """You are a friendly document assistant. The user has sent a casual message (greeting, small talk, or a general question not about documents).

Respond warmly and briefly. Remind the user that you can help them ask questions about their uploaded documents. Keep it to 1-2 sentences.

User message: {query}

RESPONSE:"""


GROUNDING_PROMPT = """You are a grounding checker. Given the context and the generated answer, verify that every factual claim in the answer is supported by the context.

CONTEXT:
{context}

ANSWER:
{answer}

Respond with exactly one word: "grounded" if all claims are supported, or "not_grounded" if any claim lacks support from the context."""
