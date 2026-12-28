import json
import logging

from app.knowledge_graph.entity_extractor import EntityExtractor


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)


def load_meaningful_chunk(file_path: str) -> dict:

    with open(file_path, "r", encoding="utf-8") as file:

        for line in file:

            if not line.strip():
                continue

            chunk = json.loads(line)
            content = chunk.get("content", "").strip()

            # Skip short or heading-only chunks
            if len(content) < 250:
                continue

            # Skip chunks without meaningful agricultural content
            if len(content.split()) < 35:
                continue

            return chunk

    raise ValueError("No meaningful chunks found")


def main():

    input_file = "data/processed/chunked_records.jsonl"

    chunk = load_meaningful_chunk(input_file)

    logging.info(
        "Testing extraction for chunk: %s",
        chunk["chunk_id"],
    )

    extractor = EntityExtractor()

    result = extractor.extract(chunk)

    print("\n========== ENTITY EXTRACTION RESULT ==========")

    print("\nChunk ID:", result["chunk_id"])

    print("\nEntities:")

    for entity in result["entities"]:
        print(f"- {entity['name']} ({entity['type']})")

    print("\nRelationships:")

    for relationship in result["relationships"]:
        print(
            f"- {relationship['source']} "
            f"--[{relationship['type']}]--> "
            f"{relationship['target']}"
        )

    print("\n==============================================")

    logging.info(
        "Extraction completed: %d entities, %d relationships",
        len(result["entities"]),
        len(result["relationships"]),
    )


if __name__ == "__main__":
    main()