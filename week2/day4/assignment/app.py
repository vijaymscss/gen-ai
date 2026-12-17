
import streamlit as st

from pathlib import Path

from ingest import (
    ingest_pdfs,
    get_existing_vector_store
)

from rag import ask_question


# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="DocuMind | Multi PDF RAG",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ==========================================
# CUSTOM CSS
# ==========================================

st.markdown("""
<style>

    .stApp {
        background-color: #f7f8fc;
    }

    header[data-testid="stHeader"] {
        background-color: transparent;
    }

    .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
        max-width: 1250px;
    }

    .main-header {
        font-size: 32px;
        font-weight: 750;
        color: #172033;
        letter-spacing: -1px;
        margin-bottom: 5px;
    }

    .sub-header {
        font-size: 15px;
        color: #687386;
        margin-bottom: 25px;
    }

    .section-title {
        font-size: 18px;
        font-weight: 650;
        color: #202b40;
        margin-bottom: 12px;
    }

    .info-card {
        background: white;
        padding: 20px;
        border: 1px solid #e7eaf1;
        border-radius: 12px;
        margin-bottom: 15px;
    }

    .metric-label {
        font-size: 12px;
        color: #758095;
        font-weight: 600;
    }

    .metric-value {
        font-size: 25px;
        font-weight: 750;
        color: #202b40;
        margin-top: 5px;
    }

    .document-item {
        background: white;
        border: 1px solid #e7eaf1;
        border-radius: 9px;
        padding: 11px;
        margin-bottom: 8px;
        color: #273449;
        font-size: 13px;
    }

    .source-label {
        color: #5365d8;
        font-weight: 650;
        font-size: 13px;
    }

    div[data-testid="stChatMessage"] {
        border: 1px solid #e9ecf3;
        border-radius: 12px;
        padding: 12px;
        background: white;
    }

    div[data-testid="stSidebar"] {
        background-color: #ffffff;
        border-right: 1px solid #e8eaf0;
    }

    div.stButton > button {
        border-radius: 8px;
        font-weight: 600;
        min-height: 42px;
    }

    div[data-testid="stFileUploader"] {
        border: 1px dashed #9ba8c5;
        border-radius: 12px;
        padding: 12px;
        background: #fafbff;
    }

    .empty-state {
        text-align: center;
        background: white;
        border: 1px dashed #d8deeb;
        padding: 45px 20px;
        border-radius: 14px;
        color: #748096;
    }

</style>
""", unsafe_allow_html=True)


# ==========================================
# SESSION STATE
# ==========================================

if "messages" not in st.session_state:
    st.session_state.messages = []

if "vector_store" not in st.session_state:
    st.session_state.vector_store = None

if "indexed_files" not in st.session_state:
    st.session_state.indexed_files = []


# ==========================================
# LOAD EXISTING VECTOR DATABASE
# ==========================================

if st.session_state.vector_store is None:

    try:
        st.session_state.vector_store = (
            get_existing_vector_store()
        )
    except Exception as error:
        st.error(f"Unable to load vector database: {error}")


# ==========================================
# HEADER
# ==========================================

st.markdown(
    '<div class="main-header">📚 DocuMind</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="sub-header">'
    'Your intelligent multi-document RAG assistant. '
    'Upload PDFs, search across documents and get answers with verified sources.'
    '</div>',
    unsafe_allow_html=True
)


# ==========================================
# SIDEBAR - DOCUMENT MANAGEMENT
# ==========================================

with st.sidebar:

    st.markdown("## 📁 Document Library")

    st.caption("Upload and manage your PDF knowledge base.")

    uploaded_files = st.file_uploader(
        "Choose PDF documents",
        type=["pdf"],
        accept_multiple_files=True,
        key="pdf_uploader",
        help="Select one or more PDF files."
    )

    # Display selected documents

    if uploaded_files:

        st.markdown("### Selected files")

        for file in uploaded_files:

            file_size = file.size / (1024 * 1024)

            st.markdown(
                f"""
                <div class="document-item">
                    📄 <b>{file.name}</b><br>
                    <span style="color:#8490a5">
                        {file_size:.2f} MB
                    </span>
                </div>
                """,
                unsafe_allow_html=True
            )

        st.caption(
            f"{len(uploaded_files)} PDF file(s) selected"
        )

    # Process documents

    if st.button(
        "⚡ Process Documents",
        type="primary",
        use_container_width=True
    ):

        if not uploaded_files:

            st.warning("Please select PDF files first.")

        else:

            try:

                # Basic PDF validation

                invalid_files = []

                for file in uploaded_files:

                    if not file.getvalue().startswith(b"%PDF-"):
                        invalid_files.append(file.name)

                if invalid_files:

                    st.error(
                        "Invalid PDF files: "
                        + ", ".join(invalid_files)
                    )

                else:

                    with st.spinner(
                        "Processing documents and generating embeddings..."
                    ):

                        result = ingest_pdfs(uploaded_files)

                        st.session_state.vector_store = (
                            result["vector_store"]
                        )

                        st.session_state.indexed_files = (
                            result["new_files"]
                        )

                    st.success("Documents processed successfully!")

                    st.metric(
                        "New chunks created",
                        result["total_chunks"]
                    )

                    st.write(
                        f"New documents: {len(result['new_files'])}"
                    )

                    st.write(
                        f"Skipped duplicates: {len(result['skipped_files'])}"
                    )

                    if result["skipped_files"]:

                        st.info(
                            "Already indexed: "
                            + ", ".join(result["skipped_files"])
                        )

            except Exception as error:

                st.error(f"Document processing failed: {error}")

    st.divider()

    # Database status

    st.markdown("### 🗄️ Vector Database")

    if st.session_state.vector_store is not None:

        st.success("FAISS database connected")

        st.caption("Persistent local storage")

    else:

        st.warning("No indexed documents found.")

    st.divider()

    if st.button(
        "🧹 Clear Chat History",
        use_container_width=True
    ):

        st.session_state.messages = []

        st.rerun()

    st.caption("DocuMind • LangChain + FAISS")


# ==========================================
# MAIN DASHBOARD
# ==========================================

col1, col2, col3 = st.columns(3)

with col1:

    st.markdown(
        """
        <div class="info-card">
            <div class="metric-label">VECTOR DATABASE</div>
            <div class="metric-value">FAISS</div>
        </div>
        """,
        unsafe_allow_html=True
    )

with col2:

    st.markdown(
        """
        <div class="info-card">
            <div class="metric-label">EMBEDDING MODEL</div>
            <div class="metric-value" style="font-size:19px">
                MiniLM-L6-v2
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

with col3:

    st.markdown(
        """
        <div class="info-card">
            <div class="metric-label">LANGUAGE MODEL</div>
            <div class="metric-value" style="font-size:19px">
                GPT-4o-mini
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )


st.divider()


# ==========================================
# CHAT SECTION
# ==========================================

st.markdown(
    '<div class="section-title">💬 Ask your documents</div>',
    unsafe_allow_html=True
)

st.caption(
    "Ask questions across all indexed PDF documents. "
    "Answers include source filenames and page numbers."
)


# ==========================================
# DISPLAY CHAT HISTORY
# ==========================================

for message in st.session_state.messages:

    with st.chat_message(message["role"]):

        st.markdown(message["content"])

        if message["role"] == "assistant":

            sources = message.get("sources", [])

            if sources:

                st.markdown("##### 📚 Source References")

                for source in sources:

                    filename = source["filename"]
                    page = source["page"]

                    with st.expander(
                        f"📄 {filename}  |  Page {page}"
                    ):

                        st.markdown(
                            '<span class="source-label">'
                            'Retrieved document content'
                            '</span>',
                            unsafe_allow_html=True
                        )

                        st.write(source["content"])


# ==========================================
# EMPTY STATE
# ==========================================

if not st.session_state.messages:

    st.markdown(
        """
        <div class="empty-state">
            <div style="font-size:40px">📖</div>
            <h3 style="color:#273449">
                Start exploring your documents
            </h3>
            <p>
                Upload your PDFs from the sidebar, process them,
                and ask questions across your entire document collection.
            </p>
        </div>
        """,
        unsafe_allow_html=True
    )


# ==========================================
# USER QUESTION
# ==========================================

question = st.chat_input(
    "Ask anything about your uploaded documents..."
)


if question:

    if st.session_state.vector_store is None:

        st.warning(
            "Please upload and process your PDF documents first."
        )

    else:

        # Add user message

        st.session_state.messages.append({

            "role": "user",

            "content": question

        })

        with st.chat_message("user"):

            st.markdown(question)

        # Generate answer

        with st.chat_message("assistant"):

            with st.spinner(
                "Searching across your PDF documents..."
            ):

                try:

                    result = ask_question(
                        st.session_state.vector_store,
                        question
                    )

                    answer = result["answer"]

                    sources = result["sources"]

                    st.markdown(answer)

                    if sources:

                        st.markdown("##### 📚 Source References")

                        for source in sources:

                            with st.expander(
                                f"📄 {source['filename']} "
                                f"| Page {source['page']}"
                            ):

                                st.write(source["content"])

                    else:

                        st.info(
                            "No supporting source documents were retrieved."
                        )

                    # Save assistant response

                    st.session_state.messages.append({

                        "role": "assistant",

                        "content": answer,

                        "sources": sources

                    })

                except Exception as error:

                    st.error(
                        f"Unable to generate response: {error}"
                    )
