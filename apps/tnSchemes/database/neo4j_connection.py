
import os

from pathlib import Path
from dotenv import load_dotenv
from neo4j import GraphDatabase


# Explicitly locate .env in project root
PROJECT_ROOT = Path(__file__).resolve().parent.parent
ENV_FILE = PROJECT_ROOT / ".env"

load_dotenv(
    dotenv_path=ENV_FILE,
    override=True
)


class Neo4jConnection:

    def __init__(self):

        self.uri = os.getenv("NEO4J_URI")
        self.username = os.getenv("NEO4J_USERNAME")
        self.password = os.getenv("NEO4J_PASSWORD")
        self.database = os.getenv(
            "NEO4J_DATABASE",
            "neo4j"
        )

        # Validate environment variables
        if not self.uri:
            raise ValueError("NEO4J_URI is missing from .env")

        if not self.username:
            raise ValueError("NEO4J_USERNAME is missing from .env")

        if not self.password:
            raise ValueError("NEO4J_PASSWORD is missing from .env")

        if not self.uri.startswith("neo4j+s://"):
            raise ValueError(
                "Invalid Neo4j URI. Expected neo4j+s://"
            )

        print("Environment file:", ENV_FILE)
        print("Environment loaded:", ENV_FILE.exists())
        print("Neo4j URI:", self.uri)
        print("Neo4j username:", self.username)
        print("Neo4j password loaded:", bool(self.password))

        self.driver = GraphDatabase.driver(
            self.uri,
            auth=(
                self.username,
                self.password
            )
        )

    def verify_connection(self):

        self.driver.verify_connectivity()

        print("\nNeo4j connection successful!")

        with self.driver.session(
            database=self.database
        ) as session:

            result = session.run(
                "RETURN 'Neo4j is connected!' AS message"
            )

            print(result.single()["message"])

    def close(self):

        if self.driver:
            self.driver.close()


if __name__ == "__main__":

    db = Neo4jConnection()

    try:
        db.verify_connection()

    finally:
        db.close()
