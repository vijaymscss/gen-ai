import logging

from app.knowledge_graph.connection import Neo4jConnection

logging.basicConfig(level=logging.INFO)


QUERIES = {
    "Documents": """
        MATCH (n:TNAUDocument)
        RETURN count(n) AS total
    """,
    "Chunks": """
        MATCH (n:TNAUChunk)
        RETURN count(n) AS total
    """,
    "Schemes": """
        MATCH (n:TNAUScheme)
        RETURN count(n) AS total
    """,
    "Other entities": """
        MATCH (n:TNAUEntity)
        RETURN count(n) AS total
    """,
    "Document-to-chunk links": """
        MATCH (:TNAUDocument)-[r:CONTAINS_CHUNK]->(:TNAUChunk)
        RETURN count(r) AS total
    """,
    "Chunk-to-entity links": """
        MATCH (:TNAUChunk)-[r:MENTIONS]->()
        RETURN count(r) AS total
    """,
    "Semantic relationships": """
        MATCH ()-[r:GRAPH_RELATIONSHIP]->()
        RETURN count(r) AS total
    """,
    "Orphan chunks": """
        MATCH (c:TNAUChunk)
        WHERE NOT ( (:TNAUDocument)-[:CONTAINS_CHUNK]->(c) )
        RETURN count(c) AS total
    """,
}


def main():
    connection = Neo4jConnection()

    try:
        connection.verify_connection()

        with connection.driver.session(
            database=connection.database
        ) as session:

            print("\n========== NEO4J GRAPH VERIFICATION ==========")

            for label, query in QUERIES.items():
                result = session.run(query)
                total = result.single()["total"]
                print(f"{label}: {total}")

            print("\n========== RELATIONSHIP TYPE DISTRIBUTION ==========")

            result = session.run("""
                MATCH ()-[r:GRAPH_RELATIONSHIP]->()
                RETURN r.type AS relationship_type,
                       count(r) AS total
                ORDER BY total DESC
            """)

            for record in result:
                print(
                    f"{record['relationship_type']}: "
                    f"{record['total']}"
                )

            print("\nNeo4j verification completed.")

    finally:
        connection.close()


if __name__ == "__main__":
    main()