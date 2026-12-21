
import json
import hashlib

from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent

PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"

STRUCTURED_FILE = PROCESSED_DIR / "graph_entities.json"
LLM_FILE = PROCESSED_DIR / "llm_extractions.json"
OUTPUT_FILE = PROCESSED_DIR / "graph_payload.json"


def load_json(path):

    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


def save_json(path, data):

    with open(path, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=2, ensure_ascii=False)


def stable_id(*parts):

    raw = "|".join(str(part).strip().casefold() for part in parts)

    return hashlib.sha256(
        raw.encode("utf-8")
    ).hexdigest()[:24]



def is_allocation(item):

    text = (
        str(item.get("preference", ""))
        + " "
        + str(item.get("evidence", ""))
    ).casefold()

    has_percentage = (
        "%" in text
        or "percent" in text
        or "percentage" in text
    )

    allocation_keywords = [
        "flow",
        "allocation",
        "allocated",
        "earmarked",
        "quota",
        "share"
    ]

    preference_keywords = [
        "preference will be given",
        "priority will be given",
        "preferential treatment",
        "preferred"
    ]

    has_allocation_context = any(
        word in text for word in allocation_keywords
    )

    has_explicit_preference = any(
        word in text for word in preference_keywords
    )

    if not has_percentage:
        return False

    if has_allocation_context:
        return True

    if not has_explicit_preference:
        return True

    return False


def build_payload(structured, llm_data):

    payload = {
        "schemes": structured["schemes"],
        "departments": structured["departments"],
        "districts": structured["districts"],
        "beneficiaries": structured["beneficiaries"],
        "benefits": structured["benefits"],
        "eligibility": [],
        "preferences": [],
        "allocations": [],
        "application_authorities": [],
        "relationships": []
    }

    # -----------------------------------
    # Structured relationships
    # -----------------------------------

    label_mapping = {
        "BELONGS_TO": "Department",
        "AVAILABLE_IN": "District",
        "TARGETS": "Beneficiary",
        "PROVIDES": "Benefit"
    }

    for relation in structured["relationships"]:

        relation_type = relation["type"]

        if relation_type not in label_mapping:
            continue

        payload["relationships"].append({
            "scheme_id": relation["scheme_id"],
            "relationship_type": relation_type,
            "target_label": label_mapping[relation_type],
            "target_property": "name",
            "target_value": relation["entity_name"]
        })

    # -----------------------------------
    # LLM-derived entities
    # -----------------------------------

    authority_registry = {}

    for scheme in llm_data["results"]:

        scheme_id = scheme["scheme_id"]

        # Eligibility conditions

        for index, item in enumerate(
            scheme.get("eligibility_conditions", [])
        ):

            condition_id = stable_id(
                scheme_id,
                "eligibility",
                index,
                item.get("condition", "")
            )

            payload["eligibility"].append({
                "eligibility_id": condition_id,
                "condition": item.get("condition"),
                "evidence": item.get("evidence"),
                "scheme_id": scheme_id
            })

            payload["relationships"].append({
                "scheme_id": scheme_id,
                "relationship_type": "HAS_ELIGIBILITY",
                "target_label": "Eligibility",
                "target_property": "eligibility_id",
                "target_value": condition_id
            })

        # Preferences and allocation provisions

        preferences = scheme.get("preferences", [])
        allocations = scheme.get("allocation_provisions", [])

        for index, item in enumerate(preferences):

            if is_allocation(item):

                allocations.append({
                    "provision": item.get("preference"),
                    "evidence": item.get("evidence")
                })

            else:

                preference_id = stable_id(
                    scheme_id,
                    "preference",
                    index,
                    item.get("preference", "")
                )

                payload["preferences"].append({
                    "preference_id": preference_id,
                    "preference": item.get("preference"),
                    "evidence": item.get("evidence"),
                    "scheme_id": scheme_id
                })

                payload["relationships"].append({
                    "scheme_id": scheme_id,
                    "relationship_type": "HAS_PREFERENCE",
                    "target_label": "SchemePreference",
                    "target_property": "preference_id",
                    "target_value": preference_id
                })

        # Explicit allocation provisions

        for index, item in enumerate(allocations):

            allocation_id = stable_id(
                scheme_id,
                "allocation",
                index,
                item.get("provision", "")
            )

            payload["allocations"].append({
                "allocation_id": allocation_id,
                "provision": item.get("provision"),
                "evidence": item.get("evidence"),
                "scheme_id": scheme_id
            })

            payload["relationships"].append({
                "scheme_id": scheme_id,
                "relationship_type": "HAS_ALLOCATION",
                "target_label": "AllocationProvision",
                "target_property": "allocation_id",
                "target_value": allocation_id
            })

        # Application authorities

        for item in scheme.get("application_authorities", []):

            title = item.get("official_title")
            level = item.get("level", "Unknown")

            if not title:
                continue

            authority_id = stable_id(
                title,
                level
            )

            if authority_id not in authority_registry:

                authority_registry[authority_id] = {
                    "authority_id": authority_id,
                    "name": title,
                    "level": level,
                    "evidence": []
                }

            evidence = item.get("evidence")

            if evidence and evidence not in authority_registry[authority_id]["evidence"]:
                authority_registry[authority_id]["evidence"].append(evidence)

            payload["relationships"].append({
                "scheme_id": scheme_id,
                "relationship_type": "HAS_APPLICATION_AUTHORITY",
                "target_label": "ApplicationAuthority",
                "target_property": "authority_id",
                "target_value": authority_id
            })

    payload["application_authorities"] = list(
        authority_registry.values()
    )

    return payload


def main():

    print("Loading extraction files...")

    structured = load_json(STRUCTURED_FILE)
    llm_data = load_json(LLM_FILE)

    print("Building consolidated graph payload...")

    payload = build_payload(structured, llm_data)

    save_json(OUTPUT_FILE, payload)

    print("\nGraph payload generated successfully!")

    for key, value in payload.items():

        if isinstance(value, list):
            print(f"{key}: {len(value)}")

    print(f"\nOutput: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
