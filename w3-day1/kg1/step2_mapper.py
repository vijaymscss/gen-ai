import os
from pathlib import Path
from typing import Literal
from dotenv import find_dotenv, load_dotenv
from pydantic import BaseModel, Field
from langchain.chat_models import init_chat_model
from step1_loader import load_and_chunk_pdf


env_path = Path(__file__).resolve().parent / ".env"
if env_path.exists():
    load_dotenv(dotenv_path=env_path, override=True)
else:
    load_dotenv(find_dotenv(usecwd=True), override=True)


class Entity(BaseModel):
    name: str = Field(description="Canonical name of the entity, e.g. Alice Chen, AstraTech")
    type: Literal["Person", "Organization", "System", "Team", "Technology", "Event", "Concept"] = Field(
        description="Category label for the Neo4j node"
    )


class Relationship(BaseModel):
    source: str = Field(description="Name of the source entity")
    source_type: Literal["Person", "Organization", "System", "Team", "Technology", "Event", "Concept"]
    relation: str = Field(
        description="UPPER_SNAKE_CASE relationship verb, e.g. WORKS_AT, DESIGNED, RUNS_ON, MANAGES, REPORTS_TO"
    )
    target: str = Field(description="Name of the target entity")
    target_type: Literal["Person", "Organization", "System", "Team", "Technology", "Event", "Concept"]


class GraphExtraction(BaseModel):
    entities: list[Entity] = Field(default_factory=list)
    relationships: list[Relationship] = Field(default_factory=list)


def extract_graph_from_chunks(chunks, model_name: str = "gpt-4o-mini"):
    if not os.getenv("OPENAI_API_KEY"):
        raise ValueError("OPENAI_API_KEY was not found in the environment or .env file.")

    llm = init_chat_model(model_name, model_provider="openai", temperature=0)
    structured_llm = llm.with_structured_output(GraphExtraction)

    system_prompt = (
        "You are a knowledge graph extraction engine. "
        "Extract clear entities and directed relationships from the text chunk. "
        "Normalize entity names cleanly (do not use pronouns like 'She' as entity names; "
        "resolve pronouns to the actual entity name from context). "
        "Format relationship labels in UPPER_SNAKE_CASE."
    )

    mapped_results = []

    for chunk in chunks:
        chunk_id = chunk.metadata.get("chunk_id", "unknown_chunk")
        extraction: GraphExtraction = structured_llm.invoke(
            [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"Chunk ID: {chunk_id}\nText:\n{chunk.page_content}"},
            ]
        )

        edges = [
            {
                "chunk_id": chunk_id,
                "source": rel.source,
                "source_type": rel.source_type,
                "relation": rel.relation.upper().replace(" ", "_"),
                "target": rel.target,
                "target_type": rel.target_type,
            }
            for rel in extraction.relationships
        ]

        nodes = [
            {
                "chunk_id": chunk_id,
                "name": ent.name,
                "type": ent.type,
            }
            for ent in extraction.entities
        ]

        mapped_results.append(
            {
                "chunk_id": chunk_id,
                "nodes": nodes,
                "edges": edges,
            }
        )

    return mapped_results


if __name__ == "__main__":
    pdf_path = Path(__file__).resolve().parent / "data" / "samplePdf.pdf"
    chunks = load_and_chunk_pdf(str(pdf_path))
    results = extract_graph_from_chunks(chunks, model_name="gpt-4o-mini")

    for item in results:
        print(f"=== {item['chunk_id']} ===")
        print("Nodes:")
        for n in item["nodes"]:
            print(f"  - ({n['name']} :{n['type']})")
        print("Edges:")
        for e in item["edges"]:
            print(f"  - ({e['source']} :{e['source_type']}) -[:{e['relation']}]-> ({e['target']} :{e['target_type']})")