import os
import logging

from neo4j import GraphDatabase
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)


class Neo4jConnection:

    def __init__(self):
        self.uri = os.getenv("NEO4J_URI")
        self.username = (
            os.getenv("NEO4J_USERNAME")
            or os.getenv("NEO4J_USER")
        )
        self.password = os.getenv("NEO4J_PASSWORD")
        self.database = os.getenv("NEO4J_DATABASE", "neo4j")

        if not all([self.uri, self.username, self.password]):
            raise ValueError(
                "Neo4j configuration is missing. "
                "Check NEO4J_URI, username and NEO4J_PASSWORD."
            )

        self.driver = GraphDatabase.driver(
            self.uri,
            auth=(self.username, self.password),
        )

    def verify_connection(self):
        try:
            self.driver.verify_connectivity()

            with self.driver.session(
                database=self.database
            ) as session:
                result = session.run(
                    "RETURN 1 AS connection_status"
                )
                record = result.single()

            logger.info(
                "Neo4j connection successful. Database: %s",
                self.database,
            )

            return record["connection_status"] == 1

        except Exception:
            logger.exception("Neo4j connection failed")
            raise

    def close(self):
        if self.driver:
            self.driver.close()