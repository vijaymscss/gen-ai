
import hashlib
import json
import unicodedata
import re
from pathlib import Path


BASE_DIR = Path("data/processed/knowledge_graph/canonical")

ENTITIES_PATH = BASE_DIR / "entities.jsonl"
RELATIONSHIPS_PATH = BASE_DIR / "relationships.jsonl"


def normalize_name(name):
    name = unicodedata.normalize("NFKC", name)
    name = name.casefold().strip()
    name = re.sub(r"\s+", " ", name)
    name = re.sub(r"[^\w\s/-]", "", name)
    return name


def generate_entity_id(entity_type, normalized_name):
    value = f"{entity_type.casefold()}::{normalized_name}"
    digest = hashlib.sha256(value.encode("utf-8")).hexdigest()[:24]
    return f"entity-{digest}"


def generate_relationship_id(source_id, relationship_type, target_id, evidence):
    value = "::".join([
        source_id,
        relationship_type,
        target_id,
        normalize_name(evidence),
    ])
    digest = hashlib.sha256(value.encode("utf-8")).hexdigest()[:24]
    return f"relationship-{digest}"


def load_jsonl(path):
    with path.open("r", encoding="utf-8") as file:
        return [json.loads(line) for line in file if line.strip()]


def validate():
    entities = load_jsonl(ENTITIES_PATH)
    relationships = load_jsonl(RELATIONSHIPS_PATH)

    entity_ids = {entity["entity_id"] for entity in entities}
    entity_id_duplicates = len(entities) - len(entity_ids)

    relationship_ids = [
        relationship["relationship_id"]
        for relationship in relationships
    ]

    relationship_id_duplicates = (
        len(relationship_ids) - len(set(relationship_ids))
    )

    invalid_entity_ids = []
    for entity in entities:
        expected_id = generate_entity_id(
            entity["type"],
            entity["normalized_name"],
        )

        if entity["entity_id"] != expected_id:
            invalid_entity_ids.append(entity["entity_id"])

    invalid_relationship_ids = []
    missing_source = []
    missing_target = []
    missing_chunk_references = []

    entity_chunk_lookup = {
        entity["entity_id"]: set(entity.get("chunk_ids", []))
        for entity in entities
    }

    for relationship in relationships:
        source_id = relationship["source_entity_id"]
        target_id = relationship["target_entity_id"]

        if source_id not in entity_ids:
            missing_source.append(relationship["relationship_id"])

        if target_id not in entity_ids:
            missing_target.append(relationship["relationship_id"])

        expected_id = generate_relationship_id(
            source_id,
            relationship["type"],
            target_id,
            relationship.get("evidence", ""),
        )

        if relationship["relationship_id"] != expected_id:
            invalid_relationship_ids.append(
                relationship["relationship_id"]
            )

        relationship_chunks = set(relationship.get("chunk_ids", []))

        if not relationship_chunks:
            missing_chunk_references.append(
                relationship["relationship_id"]
            )
        elif source_id in entity_chunk_lookup and target_id in entity_chunk_lookup:
            if not relationship_chunks.issubset(
                entity_chunk_lookup[source_id]
                & entity_chunk_lookup[target_id]
            ):
                missing_chunk_references.append(
                    relationship["relationship_id"]
                )

    print("\n========== CANONICAL GRAPH VALIDATION ==========")
    print("Total entities:", len(entities))
    print("Total relationships:", len(relationships))
    print("Duplicate entity IDs:", entity_id_duplicates)
    print("Duplicate relationship IDs:", relationship_id_duplicates)
    print("Invalid entity IDs:", len(invalid_entity_ids))
    print("Invalid relationship IDs:", len(invalid_relationship_ids))
    print("Missing source entities:", len(missing_source))
    print("Missing target entities:", len(missing_target))
    print("Invalid chunk references:", len(missing_chunk_references))

    passed = all([
        entity_id_duplicates == 0,
        relationship_id_duplicates == 0,
        len(invalid_entity_ids) == 0,
        len(invalid_relationship_ids) == 0,
        len(missing_source) == 0,
        len(missing_target) == 0,
        len(missing_chunk_references) == 0,
    ])

    print("\nVALIDATION STATUS:", "PASSED" if passed else "FAILED")

    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    validate()
