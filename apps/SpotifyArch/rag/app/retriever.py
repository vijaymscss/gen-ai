import os
from pathlib import Path

from langchain_community.vectorstores import FAISS
from app.embeddings import get_embedding_model

# Project root directory
BASE_DIR = Path(__file__).resolve().parents[2]

# Vector database directory
VECTORSTORE_DIR = Path(
    os.getenv(
        "VECTORSTORE_DIR",
        str(BASE_DIR / "vectorstore")
    )
)


def create_vectorstore(chunks):
    """
    Generate embeddings and create FAISS vector database.
    """

    if not chunks:
        raise ValueError("No document chunks provided.")

    embedding_model = get_embedding_model()

    print("Creating FAISS vector database...")

    vectorstore = FAISS.from_documents(
        documents=chunks,
        embedding=embedding_model
    )

    # Persist FAISS index
    VECTORSTORE_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    vectorstore.save_local(str(VECTORSTORE_DIR))

    print(f"FAISS database saved at: {VECTORSTORE_DIR}")

    return vectorstore



def load_vectorstore():
    index_file = VECTORSTORE_DIR / "index.faiss"
    metadata_file = VECTORSTORE_DIR / "index.pkl"

    if not index_file.exists() or not metadata_file.exists():
        raise FileNotFoundError(
            f"FAISS database not found or incomplete at {VECTORSTORE_DIR}. "
            "Run document ingestion first."
        )

    embedding_model = get_embedding_model()

    vectorstore = FAISS.load_local(
        str(VECTORSTORE_DIR),
        embedding_model,
        allow_dangerous_deserialization=True
    )

    print("FAISS database loaded successfully.")

    return vectorstore





def retrieve_documents(
    vectorstore,
    query: str,
    k: int = 5
):
    """
    Retrieve relevant document chunks using FAISS.

    Args:
        vectorstore: Loaded FAISS database.
        query: User's question.
        k: Number of relevant chunks.

    Returns:
        List of documents with similarity distances.
    """

    if not query or not query.strip():
        raise ValueError("Query cannot be empty.")

    if k < 1:
        raise ValueError("k must be greater than zero.")

    results = vectorstore.similarity_search_with_score(
        query=query,
        k=k
    )

    retrieved_documents = []

    for document, distance in results:

        retrieved_documents.append({
            "content": document.page_content,
            "metadata": document.metadata,
            "distance": float(distance)
        })

    return retrieved_documents
