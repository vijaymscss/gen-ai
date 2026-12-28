
import json
import logging

from pathlib import Path

from app.ingestion.chunker import DocumentChunker


# --------------------------------------------------
# Configuration
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent

INPUT_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "normalized_records.jsonl"
)

OUTPUT_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "chunked_records.jsonl"
)

CHUNK_SIZE = 1000
CHUNK_OVERLAP = 150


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
# JSONL Utilities
# --------------------------------------------------

def load_records(file_path: Path) -> list[dict]:

    if not file_path.exists():
        raise FileNotFoundError(
            f"Input file not found: {file_path}"
        )

    records = []

    with file_path.open(
        "r",
        encoding="utf-8",
    ) as file:

        for line_number, line in enumerate(file, start=1):

            if not line.strip():
                continue

            try:
                records.append(json.loads(line))

            except json.JSONDecodeError as exc:
                raise ValueError(
                    f"Invalid JSON at line {line_number}"
                ) from exc

    if not records:
        raise ValueError("No normalized records found")

    return records


def save_chunks(
    chunks: list[dict],
    file_path: Path,
):

    file_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with file_path.open(
        "w",
        encoding="utf-8",
    ) as file:

        for chunk in chunks:

            file.write(
                json.dumps(
                    chunk,
                    ensure_ascii=False,
                )
                + "\n"
            )


# --------------------------------------------------
# Main Pipeline
# --------------------------------------------------

def main():

    logger.info(
        "Starting document chunking pipeline"
    )

    # Step 1: Load normalized records.
    records = load_records(INPUT_FILE)

    logger.info(
        "Loaded %d normalized documents",
        len(records),
    )

    # Step 2: Initialize chunker.
    chunker = DocumentChunker(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
    )

    # Step 3: Generate canonical chunks.
    chunks = chunker.chunk_records(records)

    if not chunks:
        raise ValueError(
            "Chunking produced no output"
        )

    # Step 4: Validate chunk IDs.
    chunk_ids = [
        chunk["chunk_id"]
        for chunk in chunks
    ]

    if len(chunk_ids) != len(set(chunk_ids)):
        raise ValueError(
            "Duplicate chunk IDs detected"
        )

    # Step 5: Save chunks.
    save_chunks(
        chunks,
        OUTPUT_FILE,
    )

    # Step 6: Generate summary.
    logger.info(
        "Total chunks generated: %d",
        len(chunks),
    )

    logger.info(
        "Unique chunk IDs verified: %d",
        len(set(chunk_ids)),
    )

    logger.info(
        "Average chunk size: %.2f characters",
        sum(c["chunk_size"] for c in chunks)
        / len(chunks),
    )

    for section_id in ("sls", "cs"):

        section_chunks = [
            c for c in chunks
            if c["section_id"] == section_id
        ]

        logger.info(
            "Section %s: %d chunks",
            section_id,
            len(section_chunks),
        )

    logger.info(
        "Chunk output saved: %s",
        OUTPUT_FILE,
    )

    logger.info(
        "Document chunking completed successfully"
    )


if __name__ == "__main__":

    try:
        main()

    except Exception:

        logger.exception(
            "Document chunking pipeline failed"
        )

        raise
