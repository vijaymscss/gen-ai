
import logging

from app.knowledge_graph.connection import Neo4jConnection
from app.knowledge_graph.graph_ingestor import GraphIngestor


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)


def main():
    connection = Neo4jConnection()

    try:
        connection.verify_connection()

        ingestor = GraphIngestor(connection)
        ingestor.ingest_all()

        print("\n====================================")
        print("TNAU KNOWLEDGE GRAPH INGESTION DONE")
        print("====================================")

    except Exception:
        logging.exception("Knowledge graph ingestion failed")
        raise

    finally:
        connection.close()


if __name__ == "__main__":
    main()
