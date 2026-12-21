
import json

from pathlib import Path
from database.neo4j_connection import Neo4jConnection


PROJECT_ROOT = Path(__file__).resolve().parent.parent

PAYLOAD_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "graph_payload.json"
)

BATCH_SIZE = 500


def load_payload():

    with open(
        PAYLOAD_FILE,
        "r",
        encoding="utf-8"
    ) as file:

        return json.load(file)


def execute_batch(session, query, records):

    if not records:
        return 0

    total = 0

    for start in range(0, len(records), BATCH_SIZE):

        batch = records[start:start + BATCH_SIZE]

        result = session.run(
            query,
            rows=batch
        )

        summary = result.consume()

        total += summary.counters.nodes_created
        total += summary.counters.relationships_created

    return total


def create_nodes(session, payload):

    node_queries = {

        "schemes": """
            UNWIND $rows AS row
            MERGE (s:Scheme {scheme_id: row.scheme_id})
            SET s += row
        """,

        "departments": """
            UNWIND $rows AS row
            MERGE (n:Department {name: row.name})
            SET n += row
        """,

        "districts": """
            UNWIND $rows AS row
            MERGE (n:District {name: row.name})
            SET n += row
        """,

        "beneficiaries": """
            UNWIND $rows AS row
            MERGE (n:Beneficiary {name: row.name})
            SET n += row
        """,

        "benefits": """
            UNWIND $rows AS row
            MERGE (n:Benefit {name: row.name})
            SET n += row
        """,

        "eligibility": """
            UNWIND $rows AS row
            MERGE (n:Eligibility {
                eligibility_id: row.eligibility_id
            })
            SET n += row
        """,

        "preferences": """
            UNWIND $rows AS row
            MERGE (n:SchemePreference {
                preference_id: row.preference_id
            })
            SET n += row
        """,

        "allocations": """
            UNWIND $rows AS row
            MERGE (n:AllocationProvision {
                allocation_id: row.allocation_id
            })
            SET n += row
        """,

        "application_authorities": """
            UNWIND $rows AS row
            MERGE (n:ApplicationAuthority {
                authority_id: row.authority_id
            })
            SET n += row
        """
    }

    print("\nCreating graph nodes...")

    for entity_type, query in node_queries.items():

        records = payload.get(entity_type, [])

        execute_batch(session, query, records)

        print(
            f"{entity_type}: {len(records)} processed"
        )


def create_relationships(session, payload):


    relationship_queries = {

        "BELONGS_TO": """
            UNWIND $rows AS row
            MATCH (s:Scheme {scheme_id: row.scheme_id})
            MATCH (n:Department {name: row.target_value})
            MERGE (s)-[:BELONGS_TO]->(n)
        """,

        "AVAILABLE_IN": """
            UNWIND $rows AS row
            MATCH (s:Scheme {scheme_id: row.scheme_id})
            MATCH (n:District {name: row.target_value})
            MERGE (s)-[:AVAILABLE_IN]->(n)
        """,

        "TARGETS": """
            UNWIND $rows AS row
            MATCH (s:Scheme {scheme_id: row.scheme_id})
            MATCH (n:Beneficiary {name: row.target_value})
            MERGE (s)-[:TARGETS]->(n)
        """,

        "PROVIDES": """
            UNWIND $rows AS row
            MATCH (s:Scheme {scheme_id: row.scheme_id})
            MATCH (n:Benefit {name: row.target_value})
            MERGE (s)-[:PROVIDES]->(n)
        """,

        "HAS_ELIGIBILITY": """
            UNWIND $rows AS row
            MATCH (s:Scheme {scheme_id: row.scheme_id})
            MATCH (n:Eligibility {
                eligibility_id: row.target_value
            })
            MERGE (s)-[:HAS_ELIGIBILITY]->(n)
        """,

        "HAS_PREFERENCE": """
            UNWIND $rows AS row
            MATCH (s:Scheme {scheme_id: row.scheme_id})
            MATCH (n:SchemePreference {
                preference_id: row.target_value
            })
            MERGE (s)-[:HAS_PREFERENCE]->(n)
        """,

        "HAS_ALLOCATION": """
            UNWIND $rows AS row
            MATCH (s:Scheme {scheme_id: row.scheme_id})
            MATCH (n:AllocationProvision {
                allocation_id: row.target_value
            })
            MERGE (s)-[:HAS_ALLOCATION]->(n)
        """,

        "HAS_APPLICATION_AUTHORITY": """
            UNWIND $rows AS row
            MATCH (s:Scheme {scheme_id: row.scheme_id})
            MATCH (n:ApplicationAuthority {
                authority_id: row.target_value
            })
            MERGE (s)-[:HAS_APPLICATION_AUTHORITY]->(n)
        """
    }

    print("\nCreating graph relationships...")

    relationships = payload.get("relationships", [])

    total = 0

    for relationship_type, query in relationship_queries.items():

        records = [
            relationship
            for relationship in relationships
            if relationship["relationship_type"] == relationship_type
        ]

        execute_batch(session, query, records)

        total += len(records)

        print(
            f"{relationship_type}: {len(records)} processed"
        )

    return total


def verify_graph(session):

    print("\nVerifying graph database...")

    result = session.run("""
        MATCH (n)
        RETURN labels(n) AS node_labels, count(n) AS total
        ORDER BY node_labels
    """)

    print("\nNode counts:")

    for record in result:
        print(
            f"{record['node_labels']}: {record['total']}"
        )

    result = session.run("""
        MATCH ()-[r]->()
        RETURN type(r) AS relationship_type,
               count(r) AS total
        ORDER BY relationship_type
    """)

    print("\nRelationship counts:")

    for record in result:
        print(
            f"{record['relationship_type']}: {record['total']}"
        )


def main():

    print("Loading graph payload...")

    payload = load_payload()

    db = Neo4jConnection()

    try:

        db.verify_connection()

        with db.driver.session(
            database=db.database
        ) as session:

            create_nodes(session, payload)

            create_relationships(session, payload)

            verify_graph(session)

        print("\nNeo4j graph ingestion completed!")

    finally:

        db.close()


if __name__ == "__main__":
    main()
