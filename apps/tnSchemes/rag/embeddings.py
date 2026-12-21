
import json
import hashlib

from pathlib import Path
from collections import defaultdict

from fastembed import TextEmbedding
from langchain_text_splitters import RecursiveCharacterTextSplitter


PROJECT_ROOT = Path(__file__).resolve().parent.parent

PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"

GRAPH_FILE = PROCESSED_DIR / "graph_payload.json"
LLM_FILE = PROCESSED_DIR / "llm_extractions.json"

OUTPUT_FILE = PROCESSED_DIR / "scheme_chunks.json"

MODEL_NAME = "BAAI/bge-small-en-v1.5"
EMBEDDING_DIMENSION = 384

CHUNK_SIZE = 500
CHUNK_OVERLAP = 100


def load_json(path):

    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


def stable_id(*parts):

    value = "|".join(str(part) for part in parts)

    return hashlib.sha256(
        value.encode("utf-8")
    ).hexdigest()[:24]


def build_extraction_lookup(llm_data):

    lookup = {}

    for record in llm_data["results"]:
        lookup[record["scheme_id"]] = record

    return lookup


def build_documents(graph_data, llm_data):

    extraction_lookup = build_extraction_lookup(llm_data)

    documents = []

    for scheme in graph_data["schemes"]:

        scheme_id = scheme["scheme_id"]

        extracted = extraction_lookup.get(
            scheme_id,
            {}
        )

        sections = []

        def add_section(title, value):

            if value is None:
                return

            if isinstance(value, list):

                value = "\n".join(
                    str(item) for item in value if item
                )

            if isinstance(value, dict):

                value = "\n".join(
                    f"{key}: {val}"
                    for key, val in value.items()
                    if val is not None
                )

            value = str(value).strip()

            if value:
                sections.append(
                    f"{title}:\n{value}"
                )

        # Basic scheme information

        add_section("Scheme Name", scheme.get("scheme_name"))
        add_section("Department", next(
            (
                d["name"]
                for d in graph_data["departments"]
                if any(
                    r["scheme_id"] == scheme_id
                    and r["relationship_type"] == "BELONGS_TO"
                    and r["target_value"] == d["name"]
                    for r in graph_data["relationships"]
                )
            ),
            None
        ))

        add_section("Districts", [
            r["target_value"]
            for r in graph_data["relationships"]
            if r["scheme_id"] == scheme_id
            and r["relationship_type"] == "AVAILABLE_IN"
        ])

        add_section("Beneficiaries", [
            r["target_value"]
            for r in graph_data["relationships"]
            if r["scheme_id"] == scheme_id
            and r["relationship_type"] == "TARGETS"
        ])

        add_section("Benefits", [
            r["target_value"]
            for r in graph_data["relationships"]
            if r["scheme_id"] == scheme_id
            and r["relationship_type"] == "PROVIDES"
        ])

        add_section("Funding Pattern", scheme.get("funding_pattern"))
        add_section("Sponsored By", scheme.get("sponsored_by"))
        add_section("Organisation", scheme.get("organisation_name"))
        add_section("Scheme Type", scheme.get("scheme_type"))
        add_section("Description", scheme.get("description"))
        add_section("Application Process", scheme.get("application_process"))

        # LLM-extracted information

        for item in extracted.get("eligibility_conditions", []):
            add_section("Eligibility Condition", item.get("condition"))

        for item in extracted.get("preferences", []):
            add_section("Preference", item.get("preference"))

        for item in extracted.get("allocation_provisions", []):
            add_section("Allocation Provision", item.get("provision"))

        for item in extracted.get("application_authorities", []):
            add_section(
                "Application Authority",
                f"{item.get('official_title')} "
                f"({item.get('level')})"
            )

        content = "\n\n".join(sections)

        if not content.strip():
            continue

        documents.append({
            "scheme_id": scheme_id,
            "scheme_name": scheme["scheme_name"],
            "source_url": scheme.get("source_url"),
            "content": content
        })

    return documents


def split_documents(documents):

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        separators=[
            "\n\n",
            "\n",
            ". ",
            " ",
            ""
        ]
    )

    chunks = []

    for document in documents:

        text_chunks = splitter.split_text(
            document["content"]
        )

        for index, content in enumerate(text_chunks):

            chunk_id = stable_id(
                document["scheme_id"],
                index,
                content
            )

            chunks.append({
                "chunk_id": chunk_id,
                "scheme_id": document["scheme_id"],
                "scheme_name": document["scheme_name"],
                "chunk_index": index,
                "content": content,
                "source_url": document["source_url"]
            })

    return chunks


def generate_embeddings(chunks):

    print(f"\nLoading embedding model: {MODEL_NAME}")

    model = TextEmbedding(
        model_name=MODEL_NAME
    )

    texts = [
        chunk["content"]
        for chunk in chunks
    ]

    print(f"Generating embeddings for {len(texts)} chunks...")

    embeddings = model.embed(
        texts,
        batch_size=32
    )

    for chunk, embedding in zip(chunks, embeddings):

        vector = embedding.tolist()

        if len(vector) != EMBEDDING_DIMENSION:
            raise ValueError(
                f"Unexpected embedding dimension: {len(vector)}"
            )

        chunk["embedding"] = vector

    return chunks


def main():

    print("Loading scheme data...")

    graph_data = load_json(GRAPH_FILE)
    llm_data = load_json(LLM_FILE)

    print(f"Schemes available: {len(graph_data['schemes'])}")

    print("\nBuilding scheme documents...")

    documents = build_documents(
        graph_data,
        llm_data
    )

    print(f"Documents created: {len(documents)}")

    print("\nSplitting documents into chunks...")

    chunks = split_documents(documents)

    print(f"Total chunks created: {len(chunks)}")

    chunks = generate_embeddings(chunks)

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(
        OUTPUT_FILE,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            chunks,
            file,
            ensure_ascii=False
        )

    print("\nEmbedding pipeline completed!")

    print(f"Total documents: {len(documents)}")
    print(f"Total chunks: {len(chunks)}")
    print(f"Embedding dimensions: {EMBEDDING_DIMENSION}")
    print(f"Output file: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
