import json
import os
from pathlib import Path
from dotenv import find_dotenv, load_dotenv
import requests
from langchain.chat_models import init_chat_model

from step3_storage import GRAPHQL_TYPE_DEFS, _create_driver

# Load .env relative to this script first, with current working directory fallback
env_path = Path(__file__).resolve().parent / ".env"
if env_path.exists():
    load_dotenv(dotenv_path=env_path, override=True)
else:
    load_dotenv(find_dotenv(usecwd=True), override=True)

# Optional: set NEO4J_GRAPHQL_ENDPOINT in .env if you have a Neo4j GraphQL HTTP endpoint
# (for example, Neo4j Aura GraphQL API or a local GraphQL server using neo4j-graphql).
# If unset, query_graphql_or_neo4j() falls back to executing equivalent Cypher via your Neo4j driver.
GRAPHQL_ENDPOINT = os.getenv("NEO4J_GRAPHQL_ENDPOINT", "").strip()

SAMPLE_GRAPHQL_QUERY = """
query GraphRAGContext($name: String) {
  people(where: { name_CONTAINS: $name }) {
    name
    works_at {
      name
    }
    designed {
      name
      runs_on {
        name
      }
    }
    manages {
      name
    }
    reports_to {
      name
    }
    mentioned_in {
      chunk_id
    }
  }
}
"""


def execute_graphql_query(query: str, variables: dict | None = None) -> dict:
    """Send a GraphQL query to a Neo4j GraphQL HTTP endpoint, or fall back to Neo4j Cypher."""
    variables = variables or {}

    if GRAPHQL_ENDPOINT:
        headers = {"Content-Type": "application/json"}
        token = os.getenv("NEO4J_GRAPHQL_TOKEN", "").strip()
        if token:
            headers["Authorization"] = f"Bearer {token}"

        response = requests.post(
            GRAPHQL_ENDPOINT,
            json={"query": query, "variables": variables},
            headers=headers,
            timeout=20,
        )
        response.raise_for_status()
        payload = response.json()
        if "errors" in payload:
            raise RuntimeError(f"GraphQL errors: {payload['errors']}")
        return payload.get("data", {})

    # Fallback when no HTTP GraphQL endpoint URL is configured yet:
    # queries the exact Neo4j nodes and relationships modeled by GRAPHQL_TYPE_DEFS.
    uri = os.getenv("NEO4J_URI", "").strip()
    username = os.getenv("NEO4J_USERNAME", "").strip()
    password = os.getenv("NEO4J_PASSWORD", "").strip()
    name_filter = variables.get("name", "")

    cypher = """
    MATCH (p:Person)
    WHERE $name_filter = "" OR toLower(p.name) CONTAINS toLower($name_filter)
    OPTIONAL MATCH (p)-[:WORKS_AT]->(org:Organization)
    OPTIONAL MATCH (p)-[:DESIGNED]->(tech:Technology)
    OPTIONAL MATCH (tech)-[:RUNS_ON]->(runtime:Technology)
    OPTIONAL MATCH (p)-[:MANAGES]->(team:Team)
    OPTIONAL MATCH (p)-[:REPORTS_TO]->(mgr:Person)
    OPTIONAL MATCH (p)-[:MENTIONED_IN]->(c:DocumentChunk)
    RETURN
      p.name AS person,
      collect(DISTINCT org.name) AS works_at,
      collect(DISTINCT tech.name) AS designed,
      collect(DISTINCT runtime.name) AS designed_tech_runs_on,
      collect(DISTINCT team.name) AS manages,
      collect(DISTINCT mgr.name) AS reports_to,
      collect(DISTINCT c.chunk_id) AS chunks
    """

    rows = []
    with _create_driver(uri, username, password) as driver:
        records, _, _ = driver.execute_query(cypher, name_filter=name_filter)
        for rec in records:
            rows.append(
                {
                    "person": rec["person"],
                    "works_at": [x for x in rec["works_at"] if x],
                    "designed": [x for x in rec["designed"] if x],
                    "designed_tech_runs_on": [x for x in rec["designed_tech_runs_on"] if x],
                    "manages": [x for x in rec["manages"] if x],
                    "reports_to": [x for x in rec["reports_to"] if x],
                    "mentioned_in": [x for x in rec["chunks"] if x],
                }
            )

    return {"people": rows}


def answer_with_graph_rag(question: str, name_filter: str = "", model_name: str = "gpt-4o-mini") -> str:
    graph_context = execute_graphql_query(SAMPLE_GRAPHQL_QUERY, variables={"name": name_filter})

    llm = init_chat_model(model_name, model_provider="openai", temperature=0)
    prompt = (
        "Answer the user's question strictly using the Neo4j graph context below. "
        "Include chunk_id references when citing facts, and state clearly if something is not in the graph.\n\n"
        f"Graph Context (JSON):\n{json.dumps(graph_context, indent=2)}\n\n"
        f"Question: {question}"
    )
    response = llm.invoke(prompt)
    return response.content


if __name__ == "__main__":
    question = "Who designed Hyperion Engine and in which year it was designed?"
    print("GraphQL Type Schema loaded:", len(GRAPHQL_TYPE_DEFS.splitlines()), "lines\n")

    raw_data = execute_graphql_query(SAMPLE_GRAPHQL_QUERY, variables={"name": ""})
    print("Retrieved Graph Context:")
    print(json.dumps(raw_data, indent=2))
    print("\nRAG Answer:")
    print(answer_with_graph_rag(question))