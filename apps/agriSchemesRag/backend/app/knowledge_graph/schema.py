import logging

from app.knowledge_graph.connection import Neo4jConnection

logger = logging.getLogger(__name__)


SCHEMA_STATEMENTS = [
    """
    CREATE CONSTRAINT tnau_scheme_id_unique IF NOT EXISTS
    FOR (n:TNAUScheme)
    REQUIRE n.scheme_id IS UNIQUE
    """,
    """
    CREATE CONSTRAINT tnau_chunk_id_unique IF NOT EXISTS
    FOR (n:TNAUChunk)
    REQUIRE n.chunk_id IS UNIQUE
    """,
    """
    CREATE CONSTRAINT tnau_entity_id_unique IF NOT EXISTS
    FOR (n:TNAUEntity)
    REQUIRE n.entity_id IS UNIQUE
    """,
    """
    CREATE INDEX tnau_scheme_name_index IF NOT EXISTS
    FOR (n:TNAUScheme)
    ON (n.name)
    """,
    """
    CREATE INDEX tnau_entity_name_index IF NOT EXISTS
    FOR (n:TNAUEntity)
    ON (n.name)
    """,
    """
    CREATE CONSTRAINT tnau_document_id_unique IF NOT EXISTS
    FOR (n:TNAUDocument) REQUIRE n.document_id IS UNIQUE
    """
]


class TNAUGraphSchema:

    def __init__(self, connection: Neo4jConnection):
        self.connection = connection

    def create_schema(self):

        with self.connection.driver.session(
            database=self.connection.database
        ) as session:

            for statement in SCHEMA_STATEMENTS:
                session.run(statement).consume()

        logger.info("TNAU graph schema created successfully")