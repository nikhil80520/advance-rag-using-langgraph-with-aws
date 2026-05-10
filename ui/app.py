import os
import streamlit as st
import requests
import time
import uuid
from dotenv import load_dotenv

# Load .env from project root
env_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".env"))
load_dotenv(dotenv_path=env_path)

BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")

# ── Page Config ───────────────────────────────────────────────
st.set_page_config(
    page_title="Enterprise RAG Assistant",
    page_icon="robot",
    layout="wide",
)

AI_AVATAR   = "assistant"
USER_AVATAR = "user"

# ── Session State ─────────────────────────────────────────────
if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())

if "messages" not in st.session_state:
    st.session_state.messages = []

# ── Sidebar ───────────────────────────────────────────────────
with st.sidebar:
    st.title("Agent OS")
    st.markdown("---")
    st.info(f"Session: {st.session_state.session_id[:8]}...")
    st.caption(f"Backend: {BACKEND_URL}")

    if st.button("Clear History & Memory", type="primary", use_container_width=True):
        st.session_state.messages = []
        st.session_state.session_id = str(uuid.uuid4())
        st.rerun()

    st.markdown("---")
    st.subheader("Ingested Documents")
    try:
        resp = requests.get(f"{BACKEND_URL}/files", timeout=5)
        data = resp.json()
        total = data.get("total", 0)
        st.metric("Total Files", total)
        for f in data.get("files", [])[:10]:
            st.caption(f"• {f['filename']} ({f['chunk_count']} chunks)")
    except Exception:
        st.warning("Backend offline or no files yet.")

    st.markdown("---")
    st.subheader("Upload Document")
    uploaded_file = st.file_uploader("Upload a new document", type=["pdf", "txt", "html", "docx", "pptx"], label_visibility="collapsed")
    if uploaded_file is not None:
        if st.button("Upload and Process", type="primary", use_container_width=True):
            with st.spinner(f"Uploading {uploaded_file.name}..."):
                try:
                    files = {"file": (uploaded_file.name, uploaded_file.getvalue(), uploaded_file.type)}
                    resp = requests.post(f"{BACKEND_URL}/upload", files=files, timeout=30)
                    if resp.status_code == 200:
                        st.success("File uploaded! Processing in background.")
                    else:
                        st.error(f"Upload failed: {resp.text}")
                except Exception as e:
                    st.error(f"Error connecting to backend: {e}")

# ── Main Chat ─────────────────────────────────────────────────
st.title("Enterprise Agentic RAG")
st.caption("Powered by Amazon Bedrock Qwen3 32B + pgvector")

# Display chat history
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Chat input
if prompt := st.chat_input("Ask about your documentation..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.status("Agent is thinking...", expanded=True) as status:
            try:
                payload  = {"q": prompt, "thread_id": st.session_state.session_id}
                response = requests.post(
                    f"{BACKEND_URL}/query",
                    json=payload,
                    timeout=120,
                )
                data = response.json()

                # Show reasoning steps
                for step in data.get("thought_process", []):
                    st.write(f"  {step}")

                status.update(label="Answer ready", state="complete", expanded=False)

                # Show sources
                sources = data.get("sources", [])
                if sources:
                    with st.expander(f"View Sources ({len(sources)} chunks)"):
                        for i, source in enumerate(sources):
                            preview = source[:100].replace("\n", " ") + "..."
                            with st.expander(f"Chunk {i+1}: {preview}"):
                                st.info(source)

            except requests.exceptions.ConnectionError:
                status.update(label="Connection Failed", state="error")
                st.error(f"Cannot reach backend at {BACKEND_URL}. Is uvicorn running?")
                st.stop()
            except Exception as e:
                status.update(label="Error", state="error")
                st.error(f"Error: {e}")
                st.stop()

        # Stream the answer character by character
        answer      = data.get("answer", "No response received.")
        placeholder = st.empty()
        curr        = ""
        for char in answer:
            curr += char
            placeholder.markdown(curr + "▌")
            time.sleep(0.005)
        placeholder.markdown(answer)

        st.session_state.messages.append({"role": "assistant", "content": answer})