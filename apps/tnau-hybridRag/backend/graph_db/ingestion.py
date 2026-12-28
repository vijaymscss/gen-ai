
import json

from openai import OpenAI

from app.config import OPENAI_MODEL, TNAU_SCHEMES_URL
from rag.ingestion import load_document

from graph_db.connection import (
    get_neo4j_driver,
    get_database
)


def extract_graph_data():

    print("Extracting graph entities...")

    client = OpenAI()

    document = load_document()

    response = client.chat.completions.create(
        model=OPENAI_MODEL,
        response_format={"type": "json_object"},
        messages=[
            {
                "role": "system",
                "content": """
Extract agricultural schemes from the document.

Return JSON:

{
  "schemes": [
    {
      "name": "Scheme name",
      "department": "Department",
      "crops": ["Paddy"],
      "benefits": ["Subsidy"],
      "eligibility": ["All farmers"],
      "districts": ["District"]
    }
  ]
}

Rules:
- Extract only explicitly available information.
- Never invent data.
- Exclude empty fields.
- Avoid duplicate schemes.
- Preserve scheme names.
"""
            },
            {
                "role": "user",
                "content": document
            }
        ]
    )

    return json.loads(response.choices[0].message.content)


def create_graph_schema(session):

    constraints = [
        ("Scheme", "name"),
        ("Crop", "name"),
        ("Benefit", "name"),
        ("Eligibility", "name"),
        ("District", "name"),
        ("Department", "name")
    ]

    for label, property_name in constraints:

        query = f"""
        CREATE CONSTRAINT {label.lower()}_name IF NOT EXISTS
        FOR (n:{label})
        REQUIRE n.{property_name} IS UNIQUE
        """

        session.run(query).consume()


def insert_scheme(session, scheme):

    name = scheme.get("name", "").strip()

    if not name:
        return

    session.run(
        """
        MERGE (s:Scheme {name: $name})
        SET s.source = 'TNAU',
            s.source_url = $source_url
        """,
        name=name,
        source_url=TNAU_SCHEMES_URL
    ).consume()

    relationships = {
        "crops": ("Crop", "SUPPORTS_CROP"),
        "benefits": ("Benefit", "PROVIDES"),
        "eligibility": ("Eligibility", "HAS_ELIGIBILITY"),
        "districts": ("District", "AVAILABLE_IN")
    }

    for field, (label, relation) in relationships.items():

        for value in scheme.get(field, []):

            if not value or not value.strip():
                continue

            query = f"""
            MATCH (s:Scheme {{name: $scheme}})
            MERGE (n:{label} {{name: $value}})
            MERGE (s)-[:{relation}]->(n)
            """

            session.run(
                query,
                scheme=name,
                value=value.strip()
            ).consume()

    department = scheme.get("department")

    if department:

        session.run(
            """
            MATCH (s:Scheme {name: $scheme})
            MERGE (d:Department {name: $department})
            MERGE (s)-[:MANAGED_BY]->(d)
            """,
            scheme=name,
            department=department.strip()
        ).consume()


def ingest_knowledge_graph():

    print("Starting Neo4j ingestion...")

    graph_data = extract_graph_data()

    schemes = graph_data.get("schemes", [])

    print(f"Extracted schemes: {len(schemes)}")

    driver = get_neo4j_driver()

    try:

        with driver.session(database=get_database()) as session:

            create_graph_schema(session)

            for scheme in schemes:
                insert_scheme(session, scheme)

        print("Knowledge Graph ingestion completed!")

    finally:
        driver.close()


if __name__ == "__main__":
    ingest_knowledge_graph()
