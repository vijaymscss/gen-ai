
import logging
from typing import Any

from app.knowledge_graph.connection import Neo4jConnection

logger = logging.getLogger(__name__)


class GraphRetriever:

    def __init__(self, connection: Neo4jConnection):
        self.connection = connection


    def find_schemes_by_crop(
        self,
        crop_name: str,
        limit: int = 20,
    ) -> list[dict[str, Any]]:
        """
        Find schemes that support a particular crop.
        """

        return self.find_schemes_by_relation(
            relationship_type="SUPPORTS_CROP",
            entity_name=crop_name,
            limit=limit,
        )
        

    def find_schemes_by_location(
        self,
        location_name: str,
        limit: int = 20,
    ) -> list[dict[str, Any]]:
        """
        Find schemes associated with a particular location.
        """

        return self.find_schemes_by_relation(
            relationship_type="LOCATED_IN",
            entity_name=location_name,
            limit=limit,
        )
             
    def search_entities(
        self,
        search_text: str,
        limit: int = 10,
    ) -> list[dict[str, Any]]:
        """
        Search scheme and other entity nodes by name.
        """

        query = """
            MATCH (n)
            WHERE
                (n:TNAUScheme OR n:TNAUEntity)
                AND toLower(n.name) CONTAINS toLower($search_text)

            RETURN
                labels(n) AS labels,
                coalesce(n.scheme_id, n.entity_id) AS entity_id,
                n.name AS name,
                n.normalized_name AS normalized_name,
                coalesce(n.entity_type, 'SCHEME') AS entity_type

            ORDER BY
                CASE
                    WHEN toLower(n.name) = toLower($search_text) THEN 0
                    WHEN toLower(n.name) STARTS WITH toLower($search_text) THEN 1
                    ELSE 2
                END,
                n.name

            LIMIT $limit
            """

        with self.connection.driver.session(
            database=self.connection.database
        ) as session:

            result = session.run(
                query,
                search_text=search_text,
                limit=limit,
            )

            return [dict(record) for record in result]

    def get_scheme_details(
        self,
        scheme_name: str,
    ) -> list[dict[str, Any]]:
        """
        Retrieve relationships and evidence for a scheme.
        """

        query = """
        MATCH (s:TNAUScheme)

        WHERE toLower(s.name) CONTAINS toLower($scheme_name)

        MATCH (s)-[r:GRAPH_RELATIONSHIP]->(target)

        RETURN
            s.scheme_id AS scheme_id,
            s.name AS scheme_name,
            r.type AS relationship_type,
            target.name AS target_name,
            target.entity_type AS target_type,
            r.evidence AS evidence,
            r.chunk_ids AS chunk_ids

        ORDER BY r.type, target.name
        """

        with self.connection.driver.session(
            database=self.connection.database
        ) as session:

            result = session.run(
                query,
                scheme_name=scheme_name,
            )

            return [dict(record) for record in result]

    def find_schemes_by_relation(
        self,
        relationship_type: str,
        entity_name: str,
        limit: int = 20,
    ) -> list[dict[str, Any]]:
        """
        Find schemes connected to an entity by a relationship.
        """

        allowed_types = {
            "SUPPORTS_CROP",
            "PROVIDES_BENEFIT",
            "HAS_ELIGIBILITY",
            "IMPLEMENTED_BY",
            "ADMINISTERED_BY",
            "APPLICABLE_TO",
            "LOCATED_IN",
            "CONTACTED_AT",
            "REQUIRES_DOCUMENT",
            "MANAGED_BY",
            "INCLUDES",
        }

        if relationship_type not in allowed_types:
            raise ValueError(
                f"Unsupported relationship type: {relationship_type}"
            )

        query = """
            MATCH (s:TNAUScheme)-[r:GRAPH_RELATIONSHIP]->(target)

            WHERE r.type = $relationship_type
            AND toLower(target.name) CONTAINS toLower($entity_name)
            AND NOT (trim(toLower(s.name)) IN ['scheme', 'the scheme'])

            RETURN
                s.scheme_id AS entity_id,
                s.name AS scheme_name,
                r.type AS relationship_type,
                target.name AS entity_name,
                target.entity_type AS entity_type,
                r.evidence AS evidence,
                r.chunk_ids AS chunk_ids

            ORDER BY
                CASE
                    WHEN toLower(target.name) = toLower($entity_name) THEN 0
                    ELSE 1
                END,
                s.name

            LIMIT $limit
            """

        with self.connection.driver.session(
            database=self.connection.database
        ) as session:

            result = session.run(
                query,
                relationship_type=relationship_type,
                entity_name=entity_name,
                limit=limit,
            )

            return [dict(record) for record in result]

    def get_evidence_chunks(
        self,
        chunk_ids: list[str],
    ) -> list[dict[str, Any]]:
        """
        Retrieve original chunks for graph evidence.
        """

        if not chunk_ids:
            return []

        query = """
        MATCH (c:TNAUChunk)
        WHERE c.chunk_id IN $chunk_ids

        RETURN
            c.chunk_id AS chunk_id,
            c.document_id AS document_id,
            c.section_title AS section_title,
            c.heading_path AS heading_path,
            c.source_url AS source_url,
            c.content AS content

        ORDER BY c.chunk_index
        """

        with self.connection.driver.session(
            database=self.connection.database
        ) as session:

            result = session.run(
                query,
                chunk_ids=chunk_ids,
            )

            return [dict(record) for record in result]
