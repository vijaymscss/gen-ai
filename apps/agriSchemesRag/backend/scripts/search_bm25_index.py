
import logging

from pathlib import Path

from app.retrieval.keyword.bm25_store import BM25Store


# --------------------------------------------------
# Configuration
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent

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
# Main
# --------------------------------------------------

def main():

    logger.info("Starting BM25 keyword search")

    # Step 1: Initialize BM25.
    bm25_store = BM25Store(
        index_path=INDEX_PATH,
    )

    # Step 2: Load persisted index.
    bm25_store.load_index()

    # Step 3: Accept query.
    query = input(
        "\nEnter your agricultural scheme question: "
    ).strip()

    if not query:
        raise ValueError(
            "Query cannot be empty"
        )

    # Step 4: Execute BM25 search.
    results = bm25_store.search(
        query=query,
        top_k=5,
    )

    # Step 5: Display results.
    print("\n========== BM25 SEARCH RESULTS ==========\n")

    if not results:
        print("No keyword matches found.")

    for index, result in enumerate(results, start=1):

        print(f"\nResult {index}")
        print("-" * 60)

        print(
            "Chunk ID:",
            result["chunk_id"],
        )

        print(
            "Section:",
            result["section_title"],
        )

        print(
            "Heading:",
            result["heading_path"],
        )

        print(
            "BM25 Score:",
            round(result["bm25_score"], 4),
        )

        print(
            "Source:",
            result["source_url"],
        )

        print("\nContent:\n")

        print(result["content"])

    print("\n=========================================")


if __name__ == "__main__":

    try:
        main()

    except Exception:

        logger.exception(
            "BM25 search failed"
        )

        raise
