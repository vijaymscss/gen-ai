import logging

from app.knowledge_graph.connection import Neo4jConnection


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)


def main():

    connection = Neo4jConnection()

    try:
        is_connected = connection.verify_connection()

        if is_connected:
            print("\nNeo4j connection verified successfully!")

    finally:
        connection.close()


if __name__ == "__main__":
    main()