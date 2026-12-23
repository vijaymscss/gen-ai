from pathlib import Path
from langchain_community.vectorstores import FAISS

from app.config import VECTOR_STORE_PATH
from app.documents import convert_to_documents
from app.mongodb import fetch_mobile_data


def create_vector_store(documents, embeddings) -> FAISS:
    if not documents:
        raise ValueError("Cannot create a vector store from an empty document list.")

    store = FAISS.from_documents(documents, embeddings)
    print("FAISS vector store created successfully!")
    return store


def save_vector_store(store: FAISS) -> None:
    VECTOR_STORE_PATH.mkdir(parents=True, exist_ok=True)
    store.save_local(str(VECTOR_STORE_PATH))
    print(f"FAISS vector store saved at {VECTOR_STORE_PATH}")


def load_vector_store(embeddings) -> FAISS | None:
    faiss_file = VECTOR_STORE_PATH / "index.faiss"
    pickle_file = VECTOR_STORE_PATH / "index.pkl"

    if not (faiss_file.exists() and pickle_file.exists()):
        return None

    # Only load indexes created and controlled by this application.
    return FAISS.load_local(
        str(VECTOR_STORE_PATH),
        embeddings,
        allow_dangerous_deserialization=True,
    )


def rebuild_vector_store(embeddings) -> tuple[FAISS, int]:
    mobiles = fetch_mobile_data()
    if not mobiles:
        raise ValueError("No mobile records found in MongoDB.")

    documents = convert_to_documents(mobiles)
    store = create_vector_store(documents, embeddings)
    save_vector_store(store)
    return store, len(documents)


def load_or_create_vector_store(embeddings) -> FAISS:
    store = load_vector_store(embeddings)
    if store is not None:
        print("Existing FAISS vector store loaded successfully!")
        return store

    print("No existing vector store found. Building from MongoDB...")
    store, _ = rebuild_vector_store(embeddings)
    return store
