import logging

from app.knowledge_graph.connection import Neo4jConnection
from app.knowledge_graph.schema import TNAUGraphSchema


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)


def main():

    connection = Neo4jConnection()

    try:
        connection.verify_connection()

        schema = TNAUGraphSchema(connection)
        schema.create_schema()

        print("\nTNAU graph schema created successfully!")

    finally:
        connection.close()


if __name__ == "__main__":
    main()