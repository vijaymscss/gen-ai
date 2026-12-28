
import json
import logging

from pathlib import Path

from app.retrieval.keyword.bm25_store import BM25Store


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
    / "bm25"
    / "tnau_bm25"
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
# Load Chunks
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
        "Starting BM25 index building pipeline"
    )

    # Step 1: Load canonical chunks.
    chunks = load_chunks()

    logger.info(
        "Loaded %d canonical chunks",
        len(chunks),
    )

    # Step 2: Initialize BM25 store.
    bm25_store = BM25Store(
        index_path=INDEX_PATH,
    )

    # Step 3: Build BM25 index.
    bm25_store.build_index(chunks)

    # Step 4: Persist index.
    bm25_store.save_index()

    # Step 5: Log summary.
    logger.info(
        "Total indexed chunks: %d",
        len(chunks),
    )

    logger.info(
        "BM25 index saved to: %s",
        INDEX_PATH,
    )

    logger.info(
        "BM25 index building completed successfully"
    )


if __name__ == "__main__":

    try:
        main()

    except Exception:

        logger.exception(
            "BM25 index building failed"
        )

        raise
