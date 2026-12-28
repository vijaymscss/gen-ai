import logging

from app.knowledge_graph.connection import Neo4jConnection
from app.retrieval.graph.graph_retriever import GraphRetriever


logging.basicConfig(level=logging.INFO)


def main():

    connection = Neo4jConnection()

    try:
        connection.verify_connection()

        retriever = GraphRetriever(connection)

        # Crop-based retrieval
        print("\n========== SCHEMES SUPPORTING PADDY ==========")

        crop_schemes = retriever.find_schemes_by_crop(
            crop_name="Paddy",
            limit=10,
        )

        for scheme in crop_schemes:
            print(scheme)

        # Location-based retrieval
        print("\n========== SCHEMES BY LOCATION: TAMIL NADU ==========")

        location_schemes = retriever.find_schemes_by_location(
            location_name="Tamil Nadu",
            limit=10,
        )

        for scheme in location_schemes:
            print(scheme)

        print("\nCrop and location retrieval tests completed.")
        
        
        print("\n========== SCHEMES AVAILABLE IN SALEM ==========")

        location_schemes = retriever.find_schemes_by_location(
                location_name="Salem",
                limit=10,
            )

        for scheme in location_schemes:
                print(scheme)
    

    finally:
        connection.close()


if __name__ == "__main__":
    main()