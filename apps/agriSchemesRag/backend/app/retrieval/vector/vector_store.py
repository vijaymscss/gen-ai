
import logging

from pathlib import Path

from langchain_core.documents import Document
from langchain_community.vectorstores import FAISS

from app.retrieval.vector.embeddings import EmbeddingService


logger = logging.getLogger(__name__)


class FAISSVectorStore:
    """
    FAISS vector database manager.

    Responsible for:
    1. Creating vector indexes.
    2. Saving indexes locally.
    3. Loading persisted indexes.
    4. Performing semantic searches.
    """

    def __init__(
        self,
        embedding_service: EmbeddingService,
        index_path: Path,
    ):

        self.embedding_service = embedding_service

        self.embeddings = (
            embedding_service.get_embeddings()
        )

        self.index_path = Path(index_path)

        self.vector_store = None

    def create_documents(
        self,
        chunks: list[dict],
    ) -> list[Document]:

        documents = []

        for chunk in chunks:

            metadata = {
                key: value
                for key, value in chunk.items()
                if key != "content"
                and value is not None
            }

            document = Document(
                page_content=chunk["content"],
                metadata=metadata,
            )

            documents.append(document)

        return documents

    def build_index(
        self,
        chunks: list[dict],
    ):

        if not chunks:
            raise ValueError(
                "Cannot create FAISS index with no chunks"
            )

        chunk_ids = [
            chunk["chunk_id"]
            for chunk in chunks
        ]

        if len(chunk_ids) != len(set(chunk_ids)):
            raise ValueError(
                "Duplicate chunk IDs detected"
            )

        logger.info(
            "Converting %d chunks into documents",
            len(chunks),
        )

        documents = self.create_documents(chunks)

        logger.info(
            "Generating embeddings and building FAISS index"
        )

        self.vector_store = FAISS.from_documents(
            documents=documents,
            embedding=self.embeddings,
            ids=chunk_ids,
        )

        logger.info(
            "FAISS index created successfully"
        )

        return self.vector_store

    def save_index(self):

        if self.vector_store is None:
            raise RuntimeError(
                "FAISS index has not been initialized"
            )

        self.index_path.mkdir(
            parents=True,
            exist_ok=True,
        )

        self.vector_store.save_local(
            str(self.index_path)
        )

        logger.info(
            "FAISS index saved: %s",
            self.index_path,
        )

    def load_index(self):

        if not (
            self.index_path / "index.faiss"
        ).exists():

            raise FileNotFoundError(
                f"FAISS index not found: {self.index_path}"
            )

        logger.info(
            "Loading FAISS index: %s",
            self.index_path,
        )

        self.vector_store = FAISS.load_local(
            str(self.index_path),
            self.embeddings,
            allow_dangerous_deserialization=True,
        )

        logger.info(
            "FAISS index loaded successfully"
        )

        return self.vector_store

    def search(
        self,
        query: str,
        top_k: int = 5,
        section_id: str | None = None,
    ) -> list[dict]:

        if self.vector_store is None:
            raise RuntimeError(
                "FAISS index is not loaded"
            )

        if not query.strip():
            raise ValueError("Query cannot be empty")

        if top_k <= 0:
            raise ValueError("top_k must be positive")

        search_filter = None

        if section_id:

            if section_id not in ("sls", "cs"):
                raise ValueError(
                    "section_id must be 'sls' or 'cs'"
                )

            search_filter = {
                "section_id": section_id
            }

        results = (
            self.vector_store.similarity_search_with_score(
                query=query,
                k=top_k,
                filter=search_filter,
                fetch_k=max(top_k * 4, 20),
            )
        )

        formatted_results = []

        for document, distance in results:

            formatted_results.append({
                "chunk_id": document.metadata.get(
                    "chunk_id"
                ),
                "document_id": document.metadata.get(
                    "document_id"
                ),
                "section_id": document.metadata.get(
                    "section_id"
                ),
                "section_title": document.metadata.get(
                    "section_title"
                ),
                "heading_path": document.metadata.get(
                    "heading_path"
                ),
                "source_url": document.metadata.get(
                    "source_url"
                ),
                "content": document.page_content,
                "distance": float(distance),
            })

        return formatted_results
