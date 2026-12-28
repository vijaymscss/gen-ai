
import logging

from pathlib import Path

import joblib

from rank_bm25 import BM25Okapi

from app.retrieval.keyword.tokenizer import BM25Tokenizer


logger = logging.getLogger(__name__)


class BM25Store:
    """
    BM25 keyword retrieval manager.

    Uses canonical chunk records shared with FAISS.
    """

    def __init__(self, index_path: Path):

        self.index_path = Path(index_path)

        self.tokenizer = BM25Tokenizer()

        self.bm25 = None

        self.chunks = []

        self.corpus = []

    # --------------------------------------------------
    # Index Building
    # --------------------------------------------------

    def build_index(self, chunks: list[dict]):

        if not chunks:
            raise ValueError(
                "Cannot build BM25 index without chunks"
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
            "Building BM25 index for %d chunks",
            len(chunks),
        )

        self.chunks = chunks

        # Tokenize all chunk contents.
        self.corpus = [
            self.tokenizer.tokenize(
                chunk["content"]
            )
            for chunk in chunks
        ]

        empty_documents = [
            index
            for index, tokens in enumerate(self.corpus)
            if not tokens
        ]

        if empty_documents:

            logger.warning(
                "%d chunks contain no searchable tokens: %s",
                len(empty_documents),
                empty_documents,
            )
            
        
        if not any(self.corpus):
            raise ValueError(
                "All chunks are empty after tokenization. "
                "Check the source content and tokenizer."
            )

        # Create BM25 index.
        self.bm25 = BM25Okapi(
            self.corpus,
            k1=1.5,
            b=0.75,
            epsilon=0.25,
        )

        logger.info(
            "BM25 index built successfully"
        )

        return self.bm25

    # --------------------------------------------------
    # Persistence
    # --------------------------------------------------

    def save_index(self):

        if self.bm25 is None:
            raise RuntimeError(
                "BM25 index has not been initialized"
            )

        self.index_path.mkdir(
            parents=True,
            exist_ok=True,
        )

        index_data = {
            "bm25": self.bm25,
            "chunks": self.chunks,
            "corpus": self.corpus,
            "config": {
                "k1": 1.5,
                "b": 0.75,
                "epsilon": 0.25,
                "tokenizer": "BM25Tokenizer-v1",
            },
        }

        output_file = (
            self.index_path / "bm25_index.joblib"
        )

        joblib.dump(
            index_data,
            output_file,
            compress=3,
        )

        logger.info(
            "BM25 index saved: %s",
            output_file,
        )

    def load_index(self):

        index_file = (
            self.index_path / "bm25_index.joblib"
        )

        if not index_file.exists():
            raise FileNotFoundError(
                f"BM25 index not found: {index_file}"
            )

        logger.info(
            "Loading BM25 index: %s",
            index_file,
        )

        # Only load application-generated trusted files.
        index_data = joblib.load(index_file)

        if index_data["config"]["tokenizer"] != "BM25Tokenizer-v1":
            raise ValueError(
                "Incompatible BM25 tokenizer version"
            )

        self.bm25 = index_data["bm25"]

        self.chunks = index_data["chunks"]

        self.corpus = index_data["corpus"]

        logger.info(
            "BM25 index loaded successfully"
        )

        return self.bm25

    # --------------------------------------------------
    # Search
    # --------------------------------------------------

    def search(
        self,
        query: str,
        top_k: int = 5,
        section_id: str | None = None,
    ) -> list[dict]:

        if self.bm25 is None:
            raise RuntimeError(
                "BM25 index is not loaded"
            )

        if not query or not query.strip():
            raise ValueError(
                "Query cannot be empty"
            )

        if top_k <= 0:
            raise ValueError(
                "top_k must be positive"
            )

        if section_id and section_id not in ("sls", "cs"):
            raise ValueError(
                "section_id must be 'sls' or 'cs'"
            )

        query_tokens = self.tokenizer.tokenize(query)

        if not query_tokens:
            return []

        # Calculate scores for every indexed chunk.
        scores = self.bm25.get_scores(query_tokens)

        results = []

        for index, score in enumerate(scores):

            chunk = self.chunks[index]

            # Apply metadata filtering before ranking.
            if (
                section_id
                and chunk["section_id"] != section_id
            ):
                continue

            if score <= 0:
                continue

            results.append({
                "chunk_id": chunk["chunk_id"],
                "document_id": chunk["document_id"],
                "section_id": chunk["section_id"],
                "section_title": chunk["section_title"],
                "heading_path": chunk["heading_path"],
                "source_url": chunk["source_url"],
                "content": chunk["content"],
                "bm25_score": float(score),
            })

        # Sort by descending BM25 score.
        results.sort(
            key=lambda item: item["bm25_score"],
            reverse=True,
        )

        return results[:top_k]
