import json
import logging
import time
from pathlib import Path

from app.knowledge_graph.entity_extractor import EntityExtractor

logger = logging.getLogger(__name__)


class BatchEntityExtractor:

    def __init__(self):
        self.extractor = EntityExtractor()

    @staticmethod
    def is_meaningful(chunk: dict) -> bool:

        content = chunk.get("content", "").strip()

        return (
            len(content) >= 250
            and len(content.split()) >= 35
        )

    def process(
        self,
        input_path: Path,
        output_path: Path,
        summary_path: Path,
    ):

        chunks = []

        with input_path.open("r", encoding="utf-8") as file:
            for line in file:
                if line.strip():
                    chunks.append(json.loads(line))

        logger.info("Total chunks loaded: %d", len(chunks))

        successful = 0
        skipped = 0
        failed = 0
        total_entities = 0
        total_relationships = 0

        output_path.parent.mkdir(parents=True, exist_ok=True)

        with output_path.open("w", encoding="utf-8") as output:

            for index, chunk in enumerate(chunks, start=1):

                chunk_id = chunk["chunk_id"]

                if not self.is_meaningful(chunk):
                    skipped += 1
                    logger.info(
                        "Skipping chunk %s: insufficient content",
                        chunk_id,
                    )
                    continue

                logger.info(
                    "Processing chunk %d/%d: %s",
                    index,
                    len(chunks),
                    chunk_id,
                )

                try:
                    result = self.extractor.extract(chunk)

                    entities = result.get("entities", [])
                    relationships = result.get("relationships", [])

                    record = {
                        "chunk_id": chunk_id,
                        "entities": entities,
                        "relationships": relationships,
                    }

                    output.write(
                        json.dumps(
                            record,
                            ensure_ascii=False,
                        ) + "\n"
                    )

                    output.flush()

                    successful += 1
                    total_entities += len(entities)
                    total_relationships += len(relationships)

                    logger.info(
                        "Extracted %d entities and %d relationships",
                        len(entities),
                        len(relationships),
                    )

                except Exception:
                    failed += 1

                    logger.exception(
                        "Extraction failed for chunk: %s",
                        chunk_id,
                    )

                # Small delay between API requests
                time.sleep(0.5)

        summary = {
            "total_chunks": len(chunks),
            "successful_chunks": successful,
            "skipped_chunks": skipped,
            "failed_chunks": failed,
            "total_entities": total_entities,
            "total_relationships": total_relationships,
        }

        with summary_path.open("w", encoding="utf-8") as file:
            json.dump(summary, file, indent=4)

        logger.info("Batch extraction completed")
        logger.info("Summary: %s", summary)

        return summary