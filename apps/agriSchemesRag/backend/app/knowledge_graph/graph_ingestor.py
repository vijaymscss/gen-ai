
import json
import logging
from pathlib import Path

from app.knowledge_graph.connection import Neo4jConnection

logger = logging.getLogger(__name__)

DATA_DIR = Path("data/processed")
GRAPH_DIR = DATA_DIR / "knowledge_graph"
CANONICAL_DIR = GRAPH_DIR / "canonical"


class GraphIngestor:

    def __init__(self, connection: Neo4jConnection):
        self.connection = connection

    @staticmethod
    def load_jsonl(path: Path):
        with path.open("r", encoding="utf-8") as file:
            return [
                json.loads(line)
                for line in file
                if line.strip()
            ]

    def ingest_documents(self):
        records = self.load_jsonl(
            DATA_DIR / "normalized_records.jsonl"
        )

        query = """
            UNWIND $documents AS doc

            MERGE (d:TNAUDocument {document_id: doc.document_id})

            SET d.section_id = doc.section_id,
                d.section_title = doc.section_title,
                d.source_url = doc.source_url,
                d.scraped_at = doc.scraped_at,
                d.content_hash = doc.content_hash,
                d.content = doc.content

            RETURN count(d) AS total
            """

        with self.connection.driver.session(
            database=self.connection.database
        ) as session:
            result = session.run(query, documents=records)
            total = result.single()["total"]

        logger.info("Documents ingested: %s", total)

    def ingest_chunks(self):
        records = self.load_jsonl(
            DATA_DIR / "chunked_records.jsonl"
        )

        query = """
        UNWIND $chunks AS chunk

        MATCH (d:TNAUDocument {
            document_id: chunk.document_id
        })

        MERGE (c:TNAUChunk {chunk_id: chunk.chunk_id})

        SET c.document_id = chunk.document_id,
            c.section_id = chunk.section_id,
            c.section_title = chunk.section_title,
            c.heading_path = chunk.heading_path,
            c.source_url = chunk.source_url,
            c.scraped_at = chunk.scraped_at,
            c.content_hash = chunk.content_hash,
            c.chunk_index = chunk.chunk_index,
            c.start_index = chunk.start_index,
            c.chunk_size = chunk.chunk_size,
            c.content = chunk.content

        MERGE (d)-[:CONTAINS_CHUNK]->(c)

        RETURN count(c) AS total
        """

        with self.connection.driver.session(
            database=self.connection.database
        ) as session:
            result = session.run(query, chunks=records)
            total = result.single()["total"]

        logger.info("Chunks ingested: %s", total)

    def ingest_entities(self):
        records = self.load_jsonl(
            CANONICAL_DIR / "entities.jsonl"
        )

        scheme_records = [
            entity for entity in records
            if entity["type"] == "SCHEME"
        ]

        other_records = [
            entity for entity in records
            if entity["type"] != "SCHEME"
        ]

        scheme_query = """
        UNWIND $entities AS entity

        MERGE (s:TNAUScheme {scheme_id: entity.entity_id})

        SET s.name = entity.name,
            s.normalized_name = entity.normalized_name,
            s.aliases = entity.aliases,
            s.chunk_ids = entity.chunk_ids

        RETURN count(s) AS total
        """

        entity_query = """
        UNWIND $entities AS entity

        MERGE (e:TNAUEntity {entity_id: entity.entity_id})

        SET e.name = entity.name,
            e.normalized_name = entity.normalized_name,
            e.entity_type = entity.type,
            e.aliases = entity.aliases,
            e.chunk_ids = entity.chunk_ids

        RETURN count(e) AS total
        """

        with self.connection.driver.session(
            database=self.connection.database
        ) as session:

            if scheme_records:
                session.run(
                    scheme_query,
                    entities=scheme_records,
                ).consume()

            if other_records:
                session.run(
                    entity_query,
                    entities=other_records,
                ).consume()

        logger.info(
            "Entities ingested: %s (schemes: %s, others: %s)",
            len(records),
            len(scheme_records),
            len(other_records),
        )

    def ingest_chunk_entity_links(self):
        records = self.load_jsonl(
            CANONICAL_DIR / "entities.jsonl"
        )

        query = """
        UNWIND $entities AS entity

        MATCH (c:TNAUChunk {chunk_id: entity_chunk_id})
        MATCH (e {entity_id: entity.entity_id})

        MERGE (c)-[:MENTIONS]->(e)

        """

        # Build one link record for every entity/chunk pair.
        links = [
            {
                "entity_id": entity["entity_id"],
                "chunk_id": chunk_id,
            }
            for entity in records
            for chunk_id in entity.get("chunk_ids", [])
        ]

        query = """
        UNWIND $links AS link

        MATCH (c:TNAUChunk {chunk_id: link.chunk_id})

        OPTIONAL MATCH (s:TNAUScheme {
            scheme_id: link.entity_id
        })

        OPTIONAL MATCH (e:TNAUEntity {
            entity_id: link.entity_id
        })

        WITH c, coalesce(s, e) AS entity
        WHERE entity IS NOT NULL

        MERGE (c)-[:MENTIONS]->(entity)
        """

        with self.connection.driver.session(
            database=self.connection.database
        ) as session:
            session.run(query, links=links).consume()

        logger.info("Chunk-to-entity links ingested: %s", len(links))

    def ingest_relationships(self):
        records = self.load_jsonl(
            CANONICAL_DIR / "relationships.jsonl"
        )

        query = """
        UNWIND $relationships AS rel

        OPTIONAL MATCH (source:TNAUScheme {
            scheme_id: rel.source_entity_id
        })

        OPTIONAL MATCH (source_entity:TNAUEntity {
            entity_id: rel.source_entity_id
        })

        OPTIONAL MATCH (target:TNAUScheme {
            scheme_id: rel.target_entity_id
        })

        OPTIONAL MATCH (target_entity:TNAUEntity {
            entity_id: rel.target_entity_id
        })

        WITH rel,
             coalesce(source, source_entity) AS src,
             coalesce(target, target_entity) AS tgt

        WHERE src IS NOT NULL AND tgt IS NOT NULL

        MERGE (src)-[r:GRAPH_RELATIONSHIP {
            relationship_id: rel.relationship_id
        }]->(tgt)

        SET r.type = rel.type,
            r.evidence = rel.evidence,
            r.chunk_ids = rel.chunk_ids

        RETURN count(r) AS total
        """

        with self.connection.driver.session(
            database=self.connection.database
        ) as session:
            result = session.run(
                query,
                relationships=records,
            )
            total = result.single()["total"]

        logger.info("Relationships ingested: %s", total)

    def ingest_all(self):
        logger.info("Starting TNAU graph ingestion")

        self.ingest_documents()
        self.ingest_chunks()
        self.ingest_entities()
        self.ingest_chunk_entity_links()
        self.ingest_relationships()

        logger.info("TNAU graph ingestion completed")
