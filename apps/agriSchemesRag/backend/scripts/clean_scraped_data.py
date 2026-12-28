
import logging

from pathlib import Path

from app.ingestion.normalizer import DataNormalizer


# --------------------------------------------------
# Configuration
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent

RAW_FILE = (
    PROJECT_ROOT
    / "data"
    / "raw"
    / "scrapedData.md"
)

PROCESSED_DIR = (
    PROJECT_ROOT
    / "data"
    / "processed"
)

CLEANED_FILE = (
    PROCESSED_DIR / "cleanedData.md"
)

NORMALIZED_FILE = (
    PROCESSED_DIR / "normalized_records.jsonl"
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
# Main Pipeline
# --------------------------------------------------

def main():

    logger.info(
        "Starting TNAU data cleaning pipeline"
    )

    normalizer = DataNormalizer()

    # Step 1: Clean and normalize the source.
    cleaned_markdown, records = normalizer.normalize(
        RAW_FILE
    )

    # Step 2: Save cleaned Markdown.
    normalizer.save_markdown(
        cleaned_markdown,
        CLEANED_FILE,
    )

    logger.info(
        "Cleaned Markdown saved: %s",
        CLEANED_FILE,
    )

    # Step 3: Save structured JSONL records.
    normalizer.save_records(
        records,
        NORMALIZED_FILE,
    )

    logger.info(
        "Normalized records saved: %s",
        NORMALIZED_FILE,
    )

    # Step 4: Print processing summary.
    logger.info(
        "Total sections processed: %d",
        len(records),
    )

    for record in records:

        logger.info(
            "Section: %s | Characters: %d | ID: %s",
            record["section_title"],
            len(record["content"]),
            record["document_id"],
        )

    logger.info(
        "TNAU data cleaning completed successfully"
    )


if __name__ == "__main__":

    try:
        main()

    except Exception:

        logger.exception(
            "Data cleaning pipeline failed"
        )

        raise
