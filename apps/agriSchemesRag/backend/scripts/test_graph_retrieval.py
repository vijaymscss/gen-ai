import logging

from app.knowledge_graph.connection import Neo4jConnection
from app.retrieval.graph.graph_retriever import GraphRetriever


logging.basicConfig(level=logging.INFO)


def main():

    connection = Neo4jConnection()

    try:
        connection.verify_connection()

        retriever = GraphRetriever(connection)

        # Test 1: Entity search
        print("\n========== ENTITY SEARCH ==========")

        entities = retriever.search_entities(
            "Paddy",
            limit=10,
        )

        for entity in entities:
            print(entity)

        # Test 2: Scheme details
        print("\n========== SCHEME DETAILS ==========")

        details = retriever.get_scheme_details(
            "Seed Village Scheme"
        )

        for item in details:
            print(item)

        # Test 3: Find schemes providing benefits
        print("\n========== SCHEMES PROVIDING BENEFITS ==========")

        schemes = retriever.find_schemes_by_relation(
            relationship_type="PROVIDES_BENEFIT",
            entity_name="subsidy",
        )

        for scheme in schemes:
            print(scheme)

        # Test 4: Retrieve evidence chunks
        print("\n========== EVIDENCE CHUNKS ==========")

        if details:
            chunk_ids = sorted({
                chunk_id
                for item in details
                for chunk_id in (item.get("chunk_ids") or [])
            })

            chunks = retriever.get_evidence_chunks(chunk_ids)

            for chunk in chunks:
                print(
                    "Chunk ID:", chunk["chunk_id"],
                    "\nSection:", chunk["section_title"],
                    "\nContent:", chunk["content"][:500],
                    "\nSource:", chunk["source_url"],
                    "\n"
                )

        print("\nGraph retrieval tests completed.")

    finally:
        connection.close()


if __name__ == "__main__":
    main()