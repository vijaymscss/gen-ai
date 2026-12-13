# import logging
# from typing import List, Optional

# from langchain_community.vectorstores import Chroma
# from langchain_core.documents import Document
# from langchain_core.embeddings import Embeddings

# logger = logging.getLogger(__name__)


# def create_vector_store(
#     chunks: List[Document],
#     embedding_model: Embeddings,
#     collection_name: str = "employee_policies",
#     persist_directory: Optional[str] = None,
# ) -> Optional[Chroma]:
#     """
#     Create a Chroma vector store from document chunks and an embedding model.

#     Args:
#         chunks: List of Document objects to index.
#         embedding_model: LangChain Embeddings instance used to embed documents.
#         collection_name: Name of the Chroma collection.
#         persist_directory: Optional directory path to persist the Chroma store.

#     Returns:
#         Chroma vector store instance, or None if creation fails or chunks are empty.
#     """
#     if not chunks:
#         logger.warning("No chunks provided for vector store creation.")
#         return None

#     try:
#         logger.info("Creating Chroma vector store with collection: %s", collection_name)

#         vector_store = Chroma.from_documents(
#             documents=chunks,
#             embedding=embedding_model,
#             collection_name=collection_name,
#             persist_directory=persist_directory,
#         )

#         logger.info(
#             "Successfully created vector store with %d documents",
#             len(vector_store._collection.get()["ids"]),
#         )
#         return vector_store

#     except Exception:
#         logger.exception("Failed to create vector store")
#         return None





import logging
import hashlib
from pathlib import Path
from typing import List, Optional

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger(__name__)


def create_vector_store(
    chunks: List[Document],
    vectors: List[List[float]],
    embedding_model: Embeddings,
    collection_name: str = "employee_policies",
    persist_directory: Optional[str] = None,
) -> Optional[Chroma]:

    """
    Store document chunks and their pre-generated embeddings in ChromaDB.
    """

    logger.info("Starting vector store creation...")

    if not chunks:
        logger.warning("No chunks provided for vector store creation.")
        return None

    if len(chunks) != len(vectors):
        logger.error(
            "Mismatch between chunks (%d) and vectors (%d).",
            len(chunks),
            len(vectors)
        )
        return None

    if not embedding_model:
        logger.error("Embedding model is not provided.")
        return None

    if any(not vector for vector in vectors):
        logger.error("Empty embedding vectors detected.")
        return None

    try:

        logger.info("Total chunks: %d", len(chunks))
        logger.info("Total embedding vectors: %d", len(vectors))

        # Initialize persistent storage directory
        if persist_directory:
            Path(persist_directory).mkdir(
                parents=True,
                exist_ok=True
            )

        # Initialize ChromaDB
        logger.info("Initializing ChromaDB...")

        vector_store = Chroma(
            collection_name=collection_name,
            embedding_function=embedding_model,
            persist_directory=persist_directory,
        )

        # Prepare document texts
        texts = [
            chunk.page_content
            for chunk in chunks
        ]

        # Prepare metadata
        metadatas = [
            chunk.metadata
            for chunk in chunks
        ]

        # Generate stable IDs for each chunk
        ids = []

        for chunk in chunks:

            source = chunk.metadata.get("source", "unknown")
            chunk_index = chunk.metadata.get("chunk_index", 0)

            unique_key = f"{source}_{chunk_index}"

            chunk_id = hashlib.sha256(
                unique_key.encode("utf-8")
            ).hexdigest()

            ids.append(chunk_id)

        # Remove stale chunks for each source before upserting latest chunks
        sources = {m.get("source") for m in metadatas if m.get("source")}
        for source in sources:
            vector_store._collection.delete(where={"source": source})

        # Insert existing embeddings without regenerating them
        logger.info("Adding embeddings to ChromaDB...")

        vector_store._collection.upsert(
            ids=ids,
            embeddings=vectors,
            documents=texts,
            metadatas=metadatas,
        )

        logger.info(
            "Successfully stored %d chunks in ChromaDB.",
            len(ids)
        )

        # Verify stored records
        collection_count = vector_store._collection.count()

        logger.info(
            "Total records in ChromaDB collection: %d",
            collection_count
        )

        return vector_store

    except Exception:
        logger.exception("Failed to create Chroma vector store")
        return None


def load_vector_store(
    embedding_model: Embeddings,
    collection_name: str = "employee_policies",
    persist_directory: str = "./data/indexes/chroma",
) -> Optional[Chroma]:
    """
    Load an existing persisted ChromaDB vector store without re-ingesting documents.
    """
    persist_path = Path(persist_directory)
    if not persist_path.exists():
        logger.warning("Persist directory does not exist: %s", persist_directory)
        return None

    try:
        vector_store = Chroma(
            collection_name=collection_name,
            embedding_function=embedding_model,
            persist_directory=persist_directory,
        )
        count = vector_store._collection.count()
        logger.info(
            "Loaded existing ChromaDB collection '%s' with %d records.",
            collection_name,
            count,
        )
        return vector_store
    except Exception:
        logger.exception("Failed to load Chroma vector store")
        return None


def main():

    # Import your existing pipeline functions here
    # Replace this section with your actual chunks, vectors,
    # and embedding_model from your ingestion pipeline.

    logger.info("ChromaDB module loaded successfully.")
    logger.info("Call create_vector_store() from your main pipeline.")


if __name__ == "__main__":
    main()
