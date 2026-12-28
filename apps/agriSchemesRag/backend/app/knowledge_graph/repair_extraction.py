
import json
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

INPUT_PATH = Path(
    "data/processed/knowledge_graph/extracted_graph.jsonl"
)

OUTPUT_PATH = Path(
    "data/processed/knowledge_graph/repaired_graph.jsonl"
)


def repair_extraction():
    repairs = {
        "chunk-a2c3949211cbf7c3d66f": {
            "name": "All farmers through Water Users’ Association",
            "type": "ELIGIBILITY",
            "description": (
                "Farmers benefiting through the Water Users’ Association"
            ),
        },
        "chunk-3be62d2fc5602f390166": {
            "name": "All Districts",
            "type": "LOCATION",
            "description": "All districts in the scheme's area of operation",
        },
    }

    total_records = 0
    repaired_records = 0

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    with INPUT_PATH.open("r", encoding="utf-8") as source, \
         OUTPUT_PATH.open("w", encoding="utf-8") as destination:

        for line in source:
            record = json.loads(line)
            total_records += 1

            chunk_id = record.get("chunk_id")

            if chunk_id in repairs:
                entity = repairs[chunk_id]

                existing_names = {
                    item.get("name", "").strip().casefold()
                    for item in record.get("entities", [])
                }

                if entity["name"].casefold() not in existing_names:
                    record.setdefault("entities", []).append(entity)
                    repaired_records += 1

            destination.write(
                json.dumps(record, ensure_ascii=False) + "\n"
            )

    print("\n========== EXTRACTION REPAIR ==========")
    print("Total records:", total_records)
    print("Records repaired:", repaired_records)
    print("Output:", OUTPUT_PATH)


if __name__ == "__main__":
    repair_extraction()
