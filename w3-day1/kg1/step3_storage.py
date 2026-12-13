import os
import re
from pathlib import Path
from dotenv import find_dotenv, load_dotenv
from neo4j import GraphDatabase

from step1_loader import load_and_chunk_pdf
from step2_mapper import extract_graph_from_chunks

# Load .env relative to this script first, with current working directory fallback
env_path = Path(__file__).resolve().parent / ".env"
if env_path.exists():
    load_dotenv(dotenv_path=env_path, override=True)
else:
    load_dotenv(find_dotenv(usecwd=True), override=True)

ALLOWED_LABELS = {"Person", "Organization", "System", "Team", "Technology", "Event", "Concept"}


def _safe_label(label: str) -> str:
    return label if label in ALLOWED_LABELS else "Entity"


def _safe_rel_type(rel: str) -> str:
    cleaned = re.sub(r"[^A-Z0-9_]", "_", rel.upper()).strip("_")
    return cleaned or "RELATED_TO"


def _create_driver(uri: str, username: str, password: str):
    """Create a Neo4j driver, switching neo4j+s:// to neo4j+ssc:// for self-signed cert chains."""
    allow_self_signed = os.getenv("NEO4J_ALLOW_SELF_SIGNED", "").strip().lower() in {"1", "true", "yes"}
    if (allow_self_signed or "databases.neo4j.io" in uri) and uri.startswith("neo4j+s://"):
        uri = "neo4j+ssc://" + uri[len("neo4j+s://") :]
    return GraphDatabase.driver(uri, auth=(username, password))


def store_graph_in_neo4j(mapped_results: list[dict]) -> dict:
    uri = os.getenv("NEO4J_URI", "").strip()
    username = os.getenv("NEO4J_USERNAME", "").strip()
    password = os.getenv("NEO4J_PASSWORD", "").strip()

    if not all([uri, username, password]):
        raise ValueError("NEO4J_URI, NEO4J_USERNAME, and NEO4J_PASSWORD must be set in .env.")

    node_ops = 0
    edge_ops = 0

    with _create_driver(uri, username, password) as driver:
        driver.verify_connectivity()

        # Keep entity names unique across chunks
        driver.execute_query(
            "CREATE CONSTRAINT entity_name_unique IF NOT EXISTS FOR (e:Entity) REQUIRE e.name IS UNIQUE"
        )

        for item in mapped_results:
            chunk_id = item["chunk_id"]

            driver.execute_query(
                "MERGE (c:DocumentChunk {chunk_id: $chunk_id})",
                chunk_id=chunk_id,
            )

            for node in item["nodes"]:
                label = _safe_label(node["type"])
                query = f"""
                MERGE (e:Entity:{label} {{name: $name}})
                WITH e
                MATCH (c:DocumentChunk {{chunk_id: $chunk_id}})
                MERGE (e)-[:MENTIONED_IN]->(c)
                """
                driver.execute_query(query, name=node["name"], chunk_id=chunk_id)
                node_ops += 1

            for edge in item["edges"]:
                src_label = _safe_label(edge["source_type"])
                tgt_label = _safe_label(edge["target_type"])
                rel_type = _safe_rel_type(edge["relation"])

                query = f"""
                MERGE (src:Entity:{src_label} {{name: $source}})
                MERGE (tgt:Entity:{tgt_label} {{name: $target}})
                MERGE (src)-[r:{rel_type}]->(tgt)
                SET r.chunk_id = $chunk_id
                """
                driver.execute_query(
                    query,
                    source=edge["source"],
                    target=edge["target"],
                    chunk_id=chunk_id,
                )
                edge_ops += 1

    return {"chunks": len(mapped_results), "node_ops": node_ops, "edge_ops": edge_ops}


GRAPHQL_TYPE_DEFS = """
type DocumentChunk @node {
  chunk_id: String!
}

type Person @node {
  name: String!
  works_at: [Organization!]! @relationship(type: "WORKS_AT", direction: OUT)
  designed: [Technology!]! @relationship(type: "DESIGNED", direction: OUT)
  manages: [Team!]! @relationship(type: "MANAGES", direction: OUT)
  reports_to: [Person!]! @relationship(type: "REPORTS_TO", direction: OUT)
  mentioned_in: [DocumentChunk!]! @relationship(type: "MENTIONED_IN", direction: OUT)
}

type Organization @node {
  name: String!
  employees: [Person!]! @relationship(type: "WORKS_AT", direction: IN)
}

type Team @node {
  name: String!
  managed_by: [Person!]! @relationship(type: "MANAGES", direction: IN)
}

type Technology @node {
  name: String!
  designed_by: [Person!]! @relationship(type: "DESIGNED", direction: IN)
  runs_on: [Technology!]! @relationship(type: "RUNS_ON", direction: OUT)
  hosts: [Technology!]! @relationship(type: "RUNS_ON", direction: IN)
}
"""


if __name__ == "__main__":
    pdf_path = Path(__file__).resolve().parent / "data" / "samplePdf.pdf"
    chunks = load_and_chunk_pdf(str(pdf_path))
    mapped = extract_graph_from_chunks(chunks, model_name="gpt-4o-mini")
    summary = store_graph_in_neo4j(mapped)
    print("Stored in Neo4j:", summary)