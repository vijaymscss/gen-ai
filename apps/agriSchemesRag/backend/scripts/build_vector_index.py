
import json
import logging

from datetime import datetime, timezone
from pathlib import Path

from app.retrieval.vector.embeddings import EmbeddingService
from app.retrieval.vector.vector_store import FAISSVectorStore


# --------------------------------------------------
# Configuration
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent

INPUT_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "chunked_records.jsonl"
)

INDEX_PATH = (
    PROJECT_ROOT
    / "storage"
    / "faiss"
    / "tnau_index"
)

MODEL_NAME = (
    "sentence-transformers/all-MiniLM-L6-v2"
)


# --------------------------------------------------
# Logging
# --------------------------------------------------

logging.basicConfig(
    level=logging.INFO,
    format=(
        "%(asctime)s | %(levelname)s | %(message)s"
    ),
)

logger = logging.getLogger(__name__)


# --------------------------------------------------
# Load Chunk Records
# --------------------------------------------------

def load_chunks() -> list[dict]:

    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Chunk file not found: {INPUT_FILE}"
        )

    chunks = []

    with INPUT_FILE.open(
        "r",
        encoding="utf-8",
    ) as file:

        for line_number, line in enumerate(file, start=1):

            if not line.strip():
                continue

            try:
                chunks.append(json.loads(line))

            except json.JSONDecodeError as exc:
                raise ValueError(
                    f"Invalid JSON at line {line_number}"
                ) from exc

    if not chunks:
        raise ValueError("No chunks found")

    return chunks


# --------------------------------------------------
# Main
# --------------------------------------------------

def main():

    logger.info(
        "Starting FAISS index building pipeline"
    )

    # Step 1: Load canonical chunks.
    chunks = load_chunks()

    logger.info(
        "Loaded %d chunks",
        len(chunks),
    )

    # Step 2: Initialize embeddings.
    embedding_service = EmbeddingService(
        model_name=MODEL_NAME,
    )

    dimension = (
        embedding_service.get_embedding_dimension()
    )

    logger.info(
        "Embedding dimension: %d",
        dimension,
    )

    # Step 3: Initialize vector store.
    vector_store = FAISSVectorStore(
        embedding_service=embedding_service,
        index_path=INDEX_PATH,
    )

    # Step 4: Build FAISS index.
    vector_store.build_index(chunks)

    # Step 5: Persist index.
    vector_store.save_index()

    # Step 6: Save index manifest.
    manifest = {
        "index_name": "tnau_index",
        "embedding_model": MODEL_NAME,
        "embedding_dimension": dimension,
        "total_chunks": len(chunks),
        "chunk_ids": [
            chunk["chunk_id"]
            for chunk in chunks
        ],
        "created_at": datetime.now(
            timezone.utc
        ).isoformat(),
    }

    manifest_path = INDEX_PATH / "manifest.json"

    manifest_path.write_text(
        json.dumps(
            manifest,
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    logger.info(
        "Index manifest saved: %s",
        manifest_path,
    )

    logger.info(
        "FAISS index building completed successfully"
    )


if __name__ == "__main__":

    try:
        main()

    except Exception:

        logger.exception(
            "FAISS index building failed"
        )

        raise
