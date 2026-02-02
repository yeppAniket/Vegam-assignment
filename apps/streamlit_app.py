import streamlit as st
import httpx

BACKEND_URL = "http://localhost:8000"

st.set_page_config(page_title="Agentic RAG", page_icon="🔍", layout="wide")

# ── Custom CSS for polished, responsive UI ──────────────────────────────────
st.markdown("""
<style>
/* ---------- Global ---------- */
section[data-testid="stSidebar"] {
    min-width: 320px;
    max-width: 380px;
    background: linear-gradient(180deg, #0f172a 0%, #1e293b 100%);
}
section[data-testid="stSidebar"] * {
    color: #e2e8f0 !important;
}
section[data-testid="stSidebar"] .stMarkdown h1,
section[data-testid="stSidebar"] .stMarkdown h2,
section[data-testid="stSidebar"] .stMarkdown h3 {
    color: #f8fafc !important;
}

/* ---------- Upload area ---------- */
section[data-testid="stSidebar"] [data-testid="stFileUploader"] {
    border: 2px dashed #475569;
    border-radius: 12px;
    padding: 0.5rem;
    transition: border-color 0.2s;
}
section[data-testid="stSidebar"] [data-testid="stFileUploader"]:hover {
    border-color: #60a5fa;
}

/* ---------- Document cards ---------- */
.doc-card {
    background: rgba(255,255,255,0.06);
    border: 1px solid rgba(255,255,255,0.1);
    border-radius: 10px;
    padding: 10px 14px;
    margin-bottom: 8px;
    display: flex;
    align-items: center;
    gap: 10px;
    transition: background 0.15s;
}
.doc-card:hover {
    background: rgba(255,255,255,0.1);
}
.doc-icon {
    font-size: 1.5rem;
    flex-shrink: 0;
}
.doc-info {
    overflow: hidden;
}
.doc-name {
    font-weight: 600;
    font-size: 0.85rem;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
    color: #f1f5f9 !important;
}
.doc-meta {
    font-size: 0.72rem;
    color: #94a3b8 !important;
    margin-top: 2px;
}

/* ---------- Chat area ---------- */
[data-testid="stChatMessage"] {
    border-radius: 12px;
    margin-bottom: 0.5rem;
}

/* ---------- Ingest button ---------- */
section[data-testid="stSidebar"] .stButton > button {
    width: 100%;
    background: linear-gradient(135deg, #3b82f6 0%, #6366f1 100%);
    color: white !important;
    border: none;
    border-radius: 8px;
    padding: 0.5rem 1rem;
    font-weight: 600;
    transition: opacity 0.2s;
}
section[data-testid="stSidebar"] .stButton > button:hover {
    opacity: 0.9;
}
section[data-testid="stSidebar"] .stButton > button:disabled {
    background: #334155;
    color: #64748b !important;
}

/* ---------- Citation expander ---------- */
.citation-chip {
    background: #f0f9ff;
    border: 1px solid #bae6fd;
    border-radius: 8px;
    padding: 8px 12px;
    margin-bottom: 6px;
}
.citation-chip .cite-file {
    font-weight: 600;
    font-size: 0.82rem;
    color: #0369a1;
}
.citation-chip .cite-loc {
    font-size: 0.75rem;
    color: #64748b;
}
.citation-chip .cite-snippet {
    font-size: 0.78rem;
    color: #475569;
    margin-top: 4px;
    line-height: 1.4;
}

/* ---------- Responsive ---------- */
@media (max-width: 768px) {
    section[data-testid="stSidebar"] {
        min-width: 100% !important;
        max-width: 100% !important;
    }
    .main .block-container {
        padding-left: 1rem;
        padding-right: 1rem;
    }
}

/* ---------- Header ---------- */
.app-header {
    display: flex;
    align-items: center;
    gap: 12px;
    margin-bottom: 0.5rem;
}
.app-header-icon {
    font-size: 2rem;
}
.app-header-title {
    font-size: 1.6rem;
    font-weight: 700;
    background: linear-gradient(135deg, #3b82f6, #8b5cf6);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}
.app-header-sub {
    font-size: 0.85rem;
    color: #64748b;
}
</style>
""", unsafe_allow_html=True)

# ── Header ───────────────────────────────────────────────────────────────────
st.markdown("""
<div class="app-header">
    <span class="app-header-icon">🔍</span>
    <div>
        <div class="app-header-title">Agentic RAG Assistant</div>
        <div class="app-header-sub">Ask questions about your uploaded documents</div>
    </div>
</div>
""", unsafe_allow_html=True)

# ── Helper: file-type icon ──────────────────────────────────────────────────
_ICONS = {"pdf": "📕", "docx": "📘", "pptx": "📙", "xlsx": "📗", "txt": "📄"}


def _icon(file_type: str) -> str:
    return _ICONS.get(file_type.lower().strip("."), "📄")


def _human_size(size_bytes: int) -> str:
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    else:
        return f"{size_bytes / (1024 * 1024):.1f} MB"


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
        return f"Sheet: {sheet}, Row {row}" if row else f"Sheet: {sheet}"
    elif loc_type == "txt":
        return f"Lines {locator.get('line_start', '?')}–{locator.get('line_end', '?')}"
    return str(locator)


# ── Sidebar: Upload & Document List ─────────────────────────────────────────
with st.sidebar:
    st.markdown("### 📂 Documents")
    uploaded_files = st.file_uploader(
        "Upload documents",
        accept_multiple_files=True,
        type=["pdf", "docx", "pptx", "xlsx", "txt"],
        help="Drag and drop files here. Limit 50 MB per file.",
    )

    if st.button("⚡ Ingest", disabled=not uploaded_files, use_container_width=True):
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
    st.markdown("### 📚 Ingested Documents")
    try:
        resp = httpx.get(f"{BACKEND_URL}/documents", timeout=10)
        resp.raise_for_status()
        docs = resp.json()
        if docs:
            for doc in docs:
                icon = _icon(doc.get("file_type", ""))
                name = doc.get("file_name", "unknown")
                ftype = doc.get("file_type", "").upper()
                chunks = doc.get("chunk_count", 0)
                size = doc.get("file_size", 0)
                doc_id = doc.get("doc_id", "")
                size_str = _human_size(size) if size else ""
                meta_parts = [ftype, f"{chunks} chunks"]
                if size_str:
                    meta_parts.insert(1, size_str)
                meta = " · ".join(meta_parts)

                col_info, col_del = st.columns([5, 1])
                with col_info:
                    st.markdown(
                        f'<div class="doc-card">'
                        f'<span class="doc-icon">{icon}</span>'
                        f'<div class="doc-info">'
                        f'<div class="doc-name">{name}</div>'
                        f'<div class="doc-meta">{meta}</div>'
                        f'</div></div>',
                        unsafe_allow_html=True,
                    )
                with col_del:
                    if st.button("🗑️", key=f"del_{doc_id}", help=f"Remove {name}"):
                        try:
                            del_resp = httpx.delete(
                                f"{BACKEND_URL}/documents/{doc_id}", timeout=60
                            )
                            del_resp.raise_for_status()
                            st.toast(f"Removed {name}")
                            st.rerun()
                        except Exception as e:
                            st.error(f"Failed to remove {name}: {e}")
        else:
            st.caption("No documents ingested yet.")
    except Exception:
        st.caption("Backend not available.")

# ── Main: Chat Interface ────────────────────────────────────────────────────
show_trace = st.toggle("Show agent trace", value=False)

if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg.get("citations"):
            with st.expander(f"📎 Citations ({len(msg['citations'])})"):
                for c in msg["citations"]:
                    loc = c.get("locator", {})
                    loc_str = _format_locator(loc) if isinstance(loc, dict) else str(loc)
                    snippet = c.get("snippet", "")
                    st.markdown(
                        f'<div class="citation-chip">'
                        f'<div class="cite-file">{_icon(c.get("file_type", ""))} {c["file_name"]}</div>'
                        f'<div class="cite-loc">{loc_str}</div>'
                        f'<div class="cite-snippet">{snippet}</div>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )
        if msg.get("trace") and show_trace:
            with st.expander("🔗 Agent Trace"):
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
                    with st.expander(f"📎 Citations ({len(citations)})"):
                        for c in citations:
                            loc = c.get("locator", {})
                            loc_str = _format_locator(loc) if isinstance(loc, dict) else str(loc)
                            snippet = c.get("snippet", "")
                            st.markdown(
                                f'<div class="citation-chip">'
                                f'<div class="cite-file">{_icon(c.get("file_type", ""))} {c["file_name"]}</div>'
                                f'<div class="cite-loc">{loc_str}</div>'
                                f'<div class="cite-snippet">{snippet}</div>'
                                f'</div>',
                                unsafe_allow_html=True,
                            )
                if trace and show_trace:
                    with st.expander("🔗 Agent Trace"):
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
