
import json
import re
from collections import Counter
from pathlib import Path


INPUT_FILE = Path(
    "data/processed/knowledge_graph/repaired_graph.jsonl"
)

ALLOWED_ENTITY_TYPES = {
    "SCHEME",
    "CROP",
    "BENEFIT",
    "DEPARTMENT",
    "LOCATION",
    "ELIGIBILITY",
    "AUTHORITY",
    "DOCUMENT",
}

ALLOWED_RELATIONSHIP_TYPES = {
    "INCLUDES",
    "APPLICABLE_TO",
    "SUPPORTS_CROP",
    "PROVIDES_BENEFIT",
    "HAS_ELIGIBILITY",
    "IMPLEMENTED_BY",
    "ADMINISTERED_BY",
    "LOCATED_IN",
    "REQUIRES_DOCUMENT",
    "CONTACTED_AT",
    "MANAGED_BY",
}


def normalize_name(name):
    return re.sub(r"\s+", " ", name.strip()).casefold()


def main():

    records = []

    with INPUT_FILE.open(encoding="utf-8") as file:
        for line in file:
            if line.strip():
                records.append(json.loads(line))

    entity_types = Counter()
    relationship_types = Counter()

    all_entities = set()

    invalid_entities = []
    invalid_relationships = []
    dangling_relationships = []
    missing_evidence = []

    for record in records:

        entities = record.get("entities", [])
        relationships = record.get("relationships", [])

        chunk_entities = set()

        for entity in entities:

            name = entity.get("name", "").strip()
            entity_type = entity.get("type", "")

            if not name or entity_type not in ALLOWED_ENTITY_TYPES:
                invalid_entities.append({
                    "chunk_id": record["chunk_id"],
                    "entity": entity,
                })
                continue

            entity_types[entity_type] += 1

            normalized = normalize_name(name)
            all_entities.add((entity_type, normalized))
            chunk_entities.add(normalized)

        for relationship in relationships:

            source = normalize_name(
                relationship.get("source", "")
            )
            target = normalize_name(
                relationship.get("target", "")
            )
            rel_type = relationship.get("type", "")

            if (
                not source
                or not target
                or rel_type not in ALLOWED_RELATIONSHIP_TYPES
            ):
                invalid_relationships.append({
                    "chunk_id": record["chunk_id"],
                    "relationship": relationship,
                })
                continue

            relationship_types[rel_type] += 1

            if source not in chunk_entities or target not in chunk_entities:
                dangling_relationships.append({
                    "chunk_id": record["chunk_id"],
                    "relationship": relationship,
                })

            if not relationship.get("evidence", "").strip():
                missing_evidence.append({
                    "chunk_id": record["chunk_id"],
                    "relationship": relationship,
                })

    print("\n========== GRAPH VALIDATION ==========")

    print("Total records:", len(records))
    print("Unique entities:", len(all_entities))

    print("\nEntity counts by type:")
    for key, count in entity_types.most_common():
        print(f"{key}: {count}")

    print("\nRelationship counts by type:")
    for key, count in relationship_types.most_common():
        print(f"{key}: {count}")

    print("\nValidation issues:")
    print("Invalid entities:", len(invalid_entities))
    print("Invalid relationships:", len(invalid_relationships))
    print("Dangling relationships:", len(dangling_relationships))
    print("Relationships without evidence:", len(missing_evidence))

    print("\n======================================")

    report = {
        "total_records": len(records),
        "unique_entities": len(all_entities),
        "entity_types": dict(entity_types),
        "relationship_types": dict(relationship_types),
        "invalid_entities": invalid_entities,
        "invalid_relationships": invalid_relationships,
        "dangling_relationships": dangling_relationships,
        "missing_evidence": missing_evidence,
    }

    output_file = Path(
        "data/processed/knowledge_graph/repaired_validation_report.json"
    )

    with output_file.open("w", encoding="utf-8") as file:
        json.dump(report, file, indent=4, ensure_ascii=False)

    print("\nValidation report saved:", output_file)


if __name__ == "__main__":
    main()
