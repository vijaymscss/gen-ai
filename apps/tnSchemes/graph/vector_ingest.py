
import json

from pathlib import Path
from database.neo4j_connection import Neo4jConnection


PROJECT_ROOT = Path(__file__).resolve().parent.parent

CHUNKS_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "scheme_chunks.json"
)

BATCH_SIZE = 100


def load_chunks():

    with open(CHUNKS_FILE, "r", encoding="utf-8") as file:
        return json.load(file)


def ingest_chunks(session, chunks):

    query = """
    UNWIND $rows AS row

    MATCH (s:Scheme {scheme_id: row.scheme_id})

    MERGE (c:SchemeChunk {chunk_id: row.chunk_id})

    SET c.content = row.content,
        c.scheme_id = row.scheme_id,
        c.scheme_name = row.scheme_name,
        c.chunk_index = row.chunk_index,
        c.source_url = row.source_url,
        c.embedding = row.embedding

    MERGE (s)-[:HAS_CHUNK]->(c)

    """

    for start in range(0, len(chunks), BATCH_SIZE):

        batch = chunks[start:start + BATCH_SIZE]

        result = session.run(
            query,
            rows=batch
        )

        result.consume()

        print(
            f"Processed chunks: "
            f"{min(start + BATCH_SIZE, len(chunks))}/{len(chunks)}"
        )


def verify_chunks(session):

    result = session.run("""
        MATCH (c:SchemeChunk)
        RETURN count(c) AS total_chunks,
               count(c.embedding) AS embedded_chunks
    """)

    record = result.single()

    print("\nNeo4j vector data verification:")
    print("Total chunks:", record["total_chunks"])
    print("Embedded chunks:", record["embedded_chunks"])

    result = session.run("""
        MATCH (s:Scheme)-[:HAS_CHUNK]->(c:SchemeChunk)
        RETURN s.scheme_name AS scheme,
               count(c) AS chunks
        ORDER BY scheme
        LIMIT 5
    """)

    print("\nSample scheme chunks:")

    for record in result:
        print(record["scheme"], ":", record["chunks"])


def main():

    print("Loading scheme chunks...")

    chunks = load_chunks()

    print("Total chunks:", len(chunks))

    db = Neo4jConnection()

    try:

        db.verify_connection()

        with db.driver.session(
            database=db.database
        ) as session:

            print("\nIngesting chunks into Neo4j...")

            ingest_chunks(session, chunks)

            verify_chunks(session)

        print("\nVector data ingestion completed!")

    finally:

        db.close()


if __name__ == "__main__":
    main()
