import json
import os
from pathlib import Path
from dotenv import load_dotenv
from neo4j import GraphDatabase
from openai import OpenAI

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(dotenv_path=BASE_DIR / ".env")

for var in ("OPENAI_API_KEY", "NEO4J_URI", "NEO4J_USERNAME", "NEO4J_PASSWORD"):
    if not os.getenv(var):
        raise EnvironmentError(f"Missing required environment variable: {var}")

llm = OpenAI()
driver = GraphDatabase.driver(
    os.environ["NEO4J_URI"],
    auth=(os.environ["NEO4J_USERNAME"], os.environ["NEO4J_PASSWORD"]),
)

SYSTEM_PROMPT = """
Extract knowledge graph triples from the text.
Return ONLY valid JSON with this structure:
{
  "triples": [
    {
      "head": "Entity name",
      "head_type": "Person|Organization|Product|Team|City|Cloud|Concept",
      "relation": "UPPER_SNAKE_CASE_VERB",
      "tail": "Target entity name",
      "tail_type": "Person|Organization|Product|Team|City|Cloud|Concept"
    }
  ]
}
"""


def load_chunks(file_name: str) -> list[str]:
    path = BASE_DIR / file_name
    if not path.exists():
        raise FileNotFoundError(f"Missing input file: {path}")
    text = path.read_text(encoding="utf-8")
    return [line.strip() for line in text.splitlines() if line.strip()]


def extract_triples(chunk_text: str) -> list[dict]:
    response = llm.chat.completions.create(
        model="gpt-4o-mini",
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": chunk_text},
        ],
        temperature=0,
    )
    data = json.loads(response.choices[0].message.content)
    return data.get("triples", [])


def init_schema(tx):
    tx.run(
        "CREATE CONSTRAINT entity_name_unique IF NOT EXISTS "
        "FOR (e:Entity) REQUIRE e.name IS UNIQUE"
    )


def write_triples(tx, triples: list[dict], source_file: str):
    if not triples:
        return
    query = """
    UNWIND $triples AS t
    MERGE (h:Entity {name: trim(t.head)})
    SET h.type = t.head_type, h.source = $source_file
    MERGE (tail:Entity {name: trim(t.tail)})
    SET tail.type = t.tail_type, tail.source = $source_file
    MERGE (h)-[r:RELATES_TO {type: toUpper(trim(t.relation))}]->(tail)
    SET r.source = $source_file
    """
    tx.run(query, triples=triples, source_file=source_file)


def main():
    file_name = "sample_doc.txt"
    chunks = load_chunks(file_name)

    all_triples = []
    for index, chunk in enumerate(chunks, start=1):
        extracted = extract_triples(chunk)
        print(f"Chunk {index}: extracted {len(extracted)} triples")
        all_triples.extend(extracted)

    try:
        driver.verify_connectivity()
        with driver.session() as session:
            session.execute_write(init_schema)
            session.execute_write(write_triples, all_triples, file_name)
    finally:
        driver.close()

    print(f"Done. Wrote {len(all_triples)} triples from {file_name} to Neo4j AuraDB.")


if __name__ == "__main__":
    main()