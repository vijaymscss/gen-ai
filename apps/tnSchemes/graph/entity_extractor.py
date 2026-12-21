
import json
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent

INPUT_FILE = PROJECT_ROOT / "data" / "processed" / "schemes.json"

OUTPUT_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "graph_entities.json"
)


def normalize_name(value):
    """Normalize entity names for duplicate detection."""

    if not isinstance(value, str):
        return None

    value = " ".join(value.split())

    return value if value else None


def entity_key(value):
    return value.casefold()


def add_entity(collection, value):
    """Add an entity only if it does not already exist."""

    value = normalize_name(value)

    if not value:
        return None

    key = entity_key(value)

    if key not in collection:
        collection[key] = {
            "name": value
        }

    return value


def add_relationship(collection, relationship):
    """Avoid duplicate relationships."""

    key = tuple(relationship.items())

    if key not in collection:
        collection[key] = relationship


def extract_entities(schemes):

    departments = {}
    districts = {}
    beneficiaries = {}
    benefits = {}

    eligibility = {}

    relationships = {}

    extracted_schemes = []

    for scheme in schemes:

        scheme_id = scheme.get("scheme_id")
        scheme_name = normalize_name(
            scheme.get("scheme_name")
        )

        if not scheme_id or not scheme_name:
            continue

        # --------------------------------
        # Scheme entity
        # --------------------------------

        extracted_schemes.append({
            "scheme_id": scheme_id,
            "scheme_name": scheme_name,
            "description": scheme.get("description"),
            "funding_pattern": scheme.get("funding_pattern"),
            "sponsored_by": scheme.get("sponsored_by"),
            "organisation_name": scheme.get("organisation_name"),
            "associated_scheme": scheme.get("associated_scheme"),
            "scheme_type": scheme.get("scheme_type"),
            "application_process": scheme.get("application_process"),
            "source_url": scheme.get("source_url")
        })

        # --------------------------------
        # Department entity
        # --------------------------------

        department = add_entity(
            departments,
            scheme.get("department")
        )

        if department:

            add_relationship(
                relationships,
                {
                    "scheme_id": scheme_id,
                    "type": "BELONGS_TO",
                    "entity_name": department
                }
            )

        # --------------------------------
        # District entities
        # --------------------------------

        for district_value in scheme.get("districts") or []:

            district = add_entity(
                districts,
                district_value
            )

            if district:

                add_relationship(
                    relationships,
                    {
                        "scheme_id": scheme_id,
                        "type": "AVAILABLE_IN",
                        "entity_name": district
                    }
                )

        # --------------------------------
        # Beneficiary entities
        # --------------------------------

        for beneficiary_value in scheme.get("beneficiaries") or []:

            beneficiary = add_entity(
                beneficiaries,
                beneficiary_value
            )

            if beneficiary:

                add_relationship(
                    relationships,
                    {
                        "scheme_id": scheme_id,
                        "type": "TARGETS",
                        "entity_name": beneficiary
                    }
                )

        # --------------------------------
        # Benefit entities
        # --------------------------------

        for benefit_value in scheme.get("types_of_benefits") or []:

            benefit = add_entity(
                benefits,
                benefit_value
            )

            if benefit:

                add_relationship(
                    relationships,
                    {
                        "scheme_id": scheme_id,
                        "type": "PROVIDES",
                        "entity_name": benefit
                    }
                )

        # --------------------------------
        # Explicit eligibility fields
        # --------------------------------

        eligibility_data = scheme.get("eligibility") or {}

        for field, value in eligibility_data.items():

            if value is None:
                continue

            if isinstance(value, str) and not value.strip():
                continue

            eligibility_id = f"{scheme_id}:{field}"

            eligibility[eligibility_id] = {
                "eligibility_id": eligibility_id,
                "field": field,
                "value": value
            }

            add_relationship(
                relationships,
                {
                    "scheme_id": scheme_id,
                    "type": "HAS_ELIGIBILITY",
                    "entity_name": eligibility_id
                }
            )

    result = {
        "schemes": extracted_schemes,
        "departments": list(departments.values()),
        "districts": list(districts.values()),
        "beneficiaries": list(beneficiaries.values()),
        "benefits": list(benefits.values()),
        "eligibility": list(eligibility.values()),
        "application_authorities": [],
        "relationships": list(relationships.values())
    }

    return result


def main():

    print("Loading scheme records...")

    with open(INPUT_FILE, "r", encoding="utf-8") as file:
        schemes = json.load(file)

    print(f"Total schemes loaded: {len(schemes)}")

    print("\nExtracting structured entities...")

    result = extract_entities(schemes)

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        json.dump(
            result,
            file,
            indent=2,
            ensure_ascii=False
        )

    print("\nEntity extraction completed!")

    print("\nExtraction summary:")
    print(f"Schemes: {len(result['schemes'])}")
    print(f"Departments: {len(result['departments'])}")
    print(f"Districts: {len(result['districts'])}")
    print(f"Beneficiaries: {len(result['beneficiaries'])}")
    print(f"Benefits: {len(result['benefits'])}")
    print(f"Eligibility records: {len(result['eligibility'])}")
    print(f"Relationships: {len(result['relationships'])}")

    print(f"\nOutput saved to: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
