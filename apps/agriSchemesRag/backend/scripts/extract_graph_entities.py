import logging
from pathlib import Path

from app.knowledge_graph.batch_extractor import BatchEntityExtractor


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)


def main():

    input_path = Path(
        "data/processed/chunked_records.jsonl"
    )

    output_path = Path(
        "data/processed/knowledge_graph/extracted_graph.jsonl"
    )

    summary_path = Path(
        "data/processed/knowledge_graph/extraction_summary.json"
    )

    extractor = BatchEntityExtractor()

    summary = extractor.process(
        input_path=input_path,
        output_path=output_path,
        summary_path=summary_path,
    )

    print("\n========== EXTRACTION SUMMARY ==========")

    for key, value in summary.items():
        print(f"{key}: {value}")

    print("========================================")


if __name__ == "__main__":
    main()