
import hashlib
import json
import re
import unicodedata
from collections import defaultdict
from pathlib import Path


INPUT_PATH = Path(
    "data/processed/knowledge_graph/repaired_graph.jsonl"
)

OUTPUT_DIR = Path(
    "data/processed/knowledge_graph/canonical"
)


def normalize_name(name: str) -> str:
    """Normalize an entity name for consistent deduplication."""

    name = unicodedata.normalize("NFKC", name)
    name = name.casefold().strip()
    name = re.sub(r"\s+", " ", name)
    name = re.sub(r"[^\w\s/-]", "", name)

    return name


def generate_entity_id(entity_type: str, normalized_name: str) -> str:
    """Generate a deterministic ID for an entity."""

    value = f"{entity_type.casefold()}::{normalized_name}"

    digest = hashlib.sha256(
        value.encode("utf-8")
    ).hexdigest()[:24]

    return f"entity-{digest}"


def generate_relationship_id(
    source_id: str,
    relationship_type: str,
    target_id: str,
    evidence: str,
) -> str:
    """Generate a deterministic ID for a relationship evidence record."""

    value = "::".join([
        source_id,
        relationship_type,
        target_id,
        normalize_name(evidence),
    ])

    digest = hashlib.sha256(
        value.encode("utf-8")
    ).hexdigest()[:24]

    return f"relationship-{digest}"


def build_canonical_graph():
    entities = {}
    relationships = {}

    with INPUT_PATH.open("r", encoding="utf-8") as file:
        records = [json.loads(line) for line in file if line.strip()]

    for record in records:
        chunk_id = record["chunk_id"]

        # Build canonical entities.
        entity_lookup = {}

        for entity in record.get("entities", []):
            name = entity["name"].strip()
            entity_type = entity["type"].upper()
            normalized_name = normalize_name(name)

            if not normalized_name:
                continue

            entity_id = generate_entity_id(
                entity_type,
                normalized_name,
            )

            if entity_id not in entities:
                entities[entity_id] = {
                    "entity_id": entity_id,
                    "name": name,
                    "normalized_name": normalized_name,
                    "type": entity_type,
                    "aliases": [],
                    "chunk_ids": [],
                }

            canonical = entities[entity_id]

            if name != canonical["name"] and name not in canonical["aliases"]:
                canonical["aliases"].append(name)

            if chunk_id not in canonical["chunk_ids"]:
                canonical["chunk_ids"].append(chunk_id)

            entity_lookup[(entity_type, normalized_name)] = entity_id

        # Build canonical relationships.
        for relationship in record.get("relationships", []):
            source_name = relationship["source"]
            target_name = relationship["target"]
            relationship_type = relationship["type"].upper()
            evidence = relationship.get("evidence", "").strip()

            source_key = normalize_name(source_name)
            target_key = normalize_name(target_name)

            source_id = entity_lookup.get(
                (None, source_key)
            )

            target_id = entity_lookup.get(
                (None, target_key)
            )

            # Resolve entity IDs by normalized name.
            if source_id is None:
                matches = [
                    value for (kind, name), value in entity_lookup.items()
                    if name == source_key
                ]
                source_id = matches[0] if matches else None

            if target_id is None:
                matches = [
                    value for (kind, name), value in entity_lookup.items()
                    if name == target_key
                ]
                target_id = matches[0] if matches else None

            if not source_id or not target_id:
                raise ValueError(
                    f"Unresolved relationship in {chunk_id}: "
                    f"{source_name} -> {target_name}"
                )

            relationship_id = generate_relationship_id(
                source_id,
                relationship_type,
                target_id,
                evidence,
            )

            relationships.setdefault(
                relationship_id,
                {
                    "relationship_id": relationship_id,
                    "source_entity_id": source_id,
                    "target_entity_id": target_id,
                    "type": relationship_type,
                    "evidence": evidence,
                    "chunk_ids": [],
                },
            )

            if chunk_id not in relationships[relationship_id]["chunk_ids"]:
                relationships[relationship_id]["chunk_ids"].append(chunk_id)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    entities_path = OUTPUT_DIR / "entities.jsonl"
    relationships_path = OUTPUT_DIR / "relationships.jsonl"

    with entities_path.open("w", encoding="utf-8") as file:
        for entity in entities.values():
            file.write(json.dumps(entity, ensure_ascii=False) + "\n")

    with relationships_path.open("w", encoding="utf-8") as file:
        for relationship in relationships.values():
            file.write(json.dumps(relationship, ensure_ascii=False) + "\n")

    print("\n========== CANONICAL GRAPH ==========")
    print("Source records:", len(records))
    print("Unique entities:", len(entities))
    print("Unique relationships:", len(relationships))
    print("Entities saved:", entities_path)
    print("Relationships saved:", relationships_path)


if __name__ == "__main__":
    build_canonical_graph()
