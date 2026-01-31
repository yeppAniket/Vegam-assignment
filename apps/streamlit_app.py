import streamlit as st
import httpx

BACKEND_URL = "http://localhost:8000"

st.set_page_config(page_title="Agentic RAG", page_icon="🔍", layout="wide")
st.title("Agentic RAG Assistant")

# --- Sidebar: Upload & Ingest ---
with st.sidebar:
    st.header("Documents")
    uploaded_files = st.file_uploader(
        "Upload documents",
        accept_multiple_files=True,
        type=["pdf", "docx", "pptx", "xlsx", "txt"],
    )

    if st.button("Ingest", disabled=not uploaded_files):
        with st.spinner("Ingesting documents..."):
            files = [
                ("files", (f.name, f.getvalue(), f.type or "application/octet-stream"))
                for f in uploaded_files
            ]
            try:
                resp = httpx.post(f"{BACKEND_URL}/ingest", files=files, timeout=300)
                resp.raise_for_status()
                result = resp.json()
                for doc in result.get("ingested", []):
                    st.success(f"✅ {doc['file_name']} — {doc['chunks']} chunks")
                for doc in result.get("failed", []):
                    st.error(f"❌ {doc['file_name']}: {doc['error']}")
            except Exception as e:
                st.error(f"Ingestion failed: {e}")

    st.divider()
    st.subheader("Ingested Documents")
    try:
        resp = httpx.get(f"{BACKEND_URL}/documents", timeout=10)
        resp.raise_for_status()
        docs = resp.json()
        if docs:
            for doc in docs:
                st.text(f"📄 {doc['file_name']} ({doc['file_type']}) — {doc['chunk_count']} chunks")
        else:
            st.caption("No documents ingested yet.")
    except Exception:
        st.caption("Backend not available.")

# --- Main: Chat ---
show_trace = st.toggle("Show agent trace", value=False)

if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg.get("citations"):
            with st.expander("Citations"):
                for c in msg["citations"]:
                    loc = c.get("locator", {})
                    st.markdown(f"**{c['file_name']}** — {loc}")
                    st.caption(c.get("snippet", ""))
        if msg.get("trace") and show_trace:
            with st.expander("Agent Trace"):
                for step in msg["trace"]:
                    st.text(f"[{step['step']}] {step.get('detail', '')}")

query = st.chat_input("Ask a question about your documents...")
if query:
    st.session_state.messages.append({"role": "user", "content": query})
    with st.chat_message("user"):
        st.markdown(query)

    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            try:
                resp = httpx.post(
                    f"{BACKEND_URL}/chat",
                    json={"query": query, "return_trace": show_trace},
                    timeout=120,
                )
                resp.raise_for_status()
                data = resp.json()
                answer = data.get("answer", "No response.")
                citations = data.get("citations", [])
                trace = data.get("trace", [])

                st.markdown(answer)
                if citations:
                    with st.expander("Citations"):
                        for c in citations:
                            loc = c.get("locator", {})
                            st.markdown(f"**{c['file_name']}** — {loc}")
                            st.caption(c.get("snippet", ""))
                if trace and show_trace:
                    with st.expander("Agent Trace"):
                        for step in trace:
                            st.text(f"[{step['step']}] {step.get('detail', '')}")

                st.session_state.messages.append({
                    "role": "assistant",
                    "content": answer,
                    "citations": citations,
                    "trace": trace,
                })
            except Exception as e:
                st.error(f"Error: {e}")
