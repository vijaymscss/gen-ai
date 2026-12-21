
from database.neo4j_connection import Neo4jConnection


SCHEMA_CONSTRAINTS = [

    """
    CREATE CONSTRAINT scheme_id_unique IF NOT EXISTS
    FOR (s:Scheme)
    REQUIRE s.scheme_id IS UNIQUE
    """,

    """
    CREATE CONSTRAINT department_name_unique IF NOT EXISTS
    FOR (d:Department)
    REQUIRE d.name IS UNIQUE
    """,

    """
    CREATE CONSTRAINT district_name_unique IF NOT EXISTS
    FOR (d:District)
    REQUIRE d.name IS UNIQUE
    """,

    """
    CREATE CONSTRAINT beneficiary_name_unique IF NOT EXISTS
    FOR (b:Beneficiary)
    REQUIRE b.name IS UNIQUE
    """,

    """
    CREATE CONSTRAINT benefit_name_unique IF NOT EXISTS
    FOR (b:Benefit)
    REQUIRE b.name IS UNIQUE
    """,

    """
    CREATE CONSTRAINT eligibility_id_unique IF NOT EXISTS
    FOR (e:Eligibility)
    REQUIRE e.eligibility_id IS UNIQUE
    """,

    """
    CREATE CONSTRAINT authority_id_unique IF NOT EXISTS
    FOR (a:ApplicationAuthority)
    REQUIRE a.authority_id IS UNIQUE
    """,

    """
    CREATE CONSTRAINT document_id_unique IF NOT EXISTS
    FOR (d:Document)
    REQUIRE d.document_id IS UNIQUE
    """,

    """
    CREATE CONSTRAINT chunk_id_unique IF NOT EXISTS
    FOR (c:SchemeChunk)
    REQUIRE c.chunk_id IS UNIQUE
    """,
    
    """
CREATE CONSTRAINT preference_id_unique IF NOT EXISTS
FOR (p:SchemePreference)
REQUIRE p.preference_id IS UNIQUE
""",

"""
CREATE CONSTRAINT allocation_id_unique IF NOT EXISTS
FOR (a:AllocationProvision)
REQUIRE a.allocation_id IS UNIQUE
""",
"""
CREATE VECTOR INDEX scheme_chunk_vector_index IF NOT EXISTS
FOR (c:SchemeChunk)
ON c.embedding
OPTIONS {
    indexConfig: {
        `vector.dimensions`: 384,
        `vector.similarity_function`: 'cosine'
    }
}
"""
]


SCHEMA_INDEXES = [

    """
    CREATE INDEX scheme_name_index IF NOT EXISTS
    FOR (s:Scheme)
    ON (s.scheme_name)
    """,

    """
    CREATE INDEX scheme_source_url_index IF NOT EXISTS
    FOR (s:Scheme)
    ON (s.source_url)
    """
]


def create_graph_schema():

    db = Neo4jConnection()

    try:

        db.verify_connection()

        with db.driver.session(
            database=db.database
        ) as session:

            print("\nCreating Neo4j constraints...")

            for query in SCHEMA_CONSTRAINTS:

                session.run(query).consume()

            print("All constraints created successfully.")

            print("\nCreating Neo4j indexes...")

            for query in SCHEMA_INDEXES:

                session.run(query).consume()

            print("All indexes created successfully.")

            print("\nKnowledge graph schema setup completed!")

    finally:

        db.close()


if __name__ == "__main__":

    create_graph_schema()
