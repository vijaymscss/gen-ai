
import logging

from pathlib import Path

from app.retrieval.vector.embeddings import EmbeddingService
from app.retrieval.vector.vector_store import FAISSVectorStore


# --------------------------------------------------
# Configuration
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent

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
# Main
# --------------------------------------------------

def main():

    logger.info("Starting vector search")

    # Step 1: Initialize embedding service.
    embedding_service = EmbeddingService(
        model_name=MODEL_NAME,
    )

    # Step 2: Initialize FAISS manager.
    vector_store = FAISSVectorStore(
        embedding_service=embedding_service,
        index_path=INDEX_PATH,
    )

    # Step 3: Load persisted index.
    vector_store.load_index()

    # Step 4: Execute semantic search.
    query = input(
        "\nEnter your agricultural scheme question: "
    ).strip()

    if not query:
        raise ValueError("Query cannot be empty")

    results = vector_store.search(
        query=query,
        top_k=5,
    )

    # Step 5: Display results.
    print("\n========== VECTOR SEARCH RESULTS ==========\n")

    if not results:
        print("No matching documents found.")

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
            "Distance:",
            round(result["distance"], 4),
        )

        print(
            "Source:",
            result["source_url"],
        )

        print("\nContent:\n")

        print(result["content"])

    print("\n===========================================")


if __name__ == "__main__":

    try:
        main()

    except Exception:

        logger.exception(
            "Vector search failed"
        )

        raise
