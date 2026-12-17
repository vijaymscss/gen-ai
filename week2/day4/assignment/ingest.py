
import json
import hashlib
from pathlib import Path

from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS


# -----------------------------
# Configuration
# -----------------------------

BASE_DIR = Path(__file__).parent

VECTOR_DB_DIR = BASE_DIR / "vector_db"
MANIFEST_PATH = VECTOR_DB_DIR / "manifest.json"

EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"

CHUNK_SIZE = 500
CHUNK_OVERLAP = 100


# -----------------------------
# Embedding model
# -----------------------------

def get_embeddings():

    return HuggingFaceEmbeddings(
        model_name=EMBEDDING_MODEL,
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True}
    )


# -----------------------------
# File hash
# -----------------------------

def get_file_hash(file_bytes):

    return hashlib.sha256(file_bytes).hexdigest()


# -----------------------------
# Load manifest
# -----------------------------

def load_manifest():

    if MANIFEST_PATH.exists():

        with open(MANIFEST_PATH, "r") as file:
            return json.load(file)

    return {}


def save_manifest(manifest):

    VECTOR_DB_DIR.mkdir(parents=True, exist_ok=True)

    with open(MANIFEST_PATH, "w") as file:
        json.dump(manifest, file, indent=4)


# -----------------------------
# Load existing FAISS
# -----------------------------

def load_vector_store(embeddings):

    index_file = VECTOR_DB_DIR / "index.faiss"

    if index_file.exists():

        return FAISS.load_local(
            str(VECTOR_DB_DIR),
            embeddings,
            allow_dangerous_deserialization=True
        )

    return None


# -----------------------------
# PDF processing
# -----------------------------

def process_pdf(pdf_path, original_filename):

    loader = PyPDFLoader(str(pdf_path))

    documents = loader.load()

    for document in documents:

        # PyPDFLoader page metadata is zero-based.
        document.metadata["page"] = (
            int(document.metadata.get("page", 0)) + 1
        )

        document.metadata["source"] = original_filename

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP
    )

    chunks = splitter.split_documents(documents)

    return chunks, len(documents)


# -----------------------------
# Main ingestion function
# -----------------------------

def ingest_pdfs(uploaded_files):

    VECTOR_DB_DIR.mkdir(parents=True, exist_ok=True)

    embeddings = get_embeddings()

    manifest = load_manifest()

    vector_store = load_vector_store(embeddings)

    new_chunks = []

    new_files = []
    skipped_files = []

    import tempfile

    for uploaded_file in uploaded_files:

        file_bytes = uploaded_file.getvalue()

        file_hash = get_file_hash(file_bytes)

        filename = Path(uploaded_file.name).name

        # Skip already indexed identical documents.
        if manifest.get(filename) == file_hash:

            skipped_files.append(filename)
            continue

        with tempfile.NamedTemporaryFile(
            suffix=".pdf",
            delete=False
        ) as temp_file:

            temp_file.write(file_bytes)
            temp_path = Path(temp_file.name)

        try:

            chunks, page_count = process_pdf(
                temp_path,
                filename
            )

            new_chunks.extend(chunks)

            new_files.append({
                "filename": filename,
                "hash": file_hash,
                "pages": page_count
            })

        finally:

            temp_path.unlink(missing_ok=True)

    # Add new chunks to the existing database.
    if new_chunks:

        if vector_store is None:

            vector_store = FAISS.from_documents(
                new_chunks,
                embeddings
            )

        else:

            vector_store.add_documents(new_chunks)

        vector_store.save_local(str(VECTOR_DB_DIR))

        # Update manifest only after successful index persistence.
        for file_info in new_files:

            manifest[file_info["filename"]] = file_info["hash"]

        save_manifest(manifest)

    return {
        "new_files": new_files,
        "skipped_files": skipped_files,
        "total_chunks": len(new_chunks),
        "vector_store": vector_store
    }


# -----------------------------
# Get existing vector database
# -----------------------------

def get_existing_vector_store():

    embeddings = get_embeddings()

    return load_vector_store(embeddings)
