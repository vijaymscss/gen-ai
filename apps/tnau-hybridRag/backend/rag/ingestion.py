"""Document chunking and FAISS + BM25 index ingestion."""

import json

import faiss
import numpy as np
from fastembed import TextEmbedding

from app.config import (
    CHUNKS_FILE,
    CHUNK_OVERLAP,
    CHUNK_SIZE,
    DATA_FILE,
    EMBEDDING_MODEL_NAME,
    FAISS_FILE,
    VECTOR_DIR,
)


def load_document():
    """Read the scraped Markdown document from disk."""
    if not DATA_FILE.exists():
        raise FileNotFoundError(DATA_FILE)

    return DATA_FILE.read_text(encoding="utf-8")


def create_chunks(text):
    """Split Markdown content into overlapping chunks."""
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]

    chunks = []
    current = ""

    for paragraph in paragraphs:
        if len(paragraph) > CHUNK_SIZE:
            if current:
                chunks.append(current)
                current = ""

            start = 0
            while start < len(paragraph):
                end = start + CHUNK_SIZE
                chunks.append(paragraph[start:end])

                if end >= len(paragraph):
                    break

                start = end - CHUNK_OVERLAP

            continue

        if len(current) + len(paragraph) + 2 <= CHUNK_SIZE:
            current = f"{current}\n\n{paragraph}" if current else paragraph
        else:
            if current:
                chunks.append(current)

            overlap = current[-CHUNK_OVERLAP:] if current else ""
            current = f"{overlap}\n\n{paragraph}".strip()

    if current:
        chunks.append(current)

    return [{"id": f"chunk_{i}", "text": chunk} for i, chunk in enumerate(chunks)]


def build_faiss_index(chunks, model):
    """Generate normalized embeddings and build FAISS index."""
    texts = [chunk["text"] for chunk in chunks]

    embeddings = np.array(list(model.embed(texts)), dtype="float32")
    faiss.normalize_L2(embeddings)

    index = faiss.IndexFlatIP(embeddings.shape[1])
    index.add(embeddings)

    faiss.write_index(index, str(FAISS_FILE))
    print(f"FAISS index created: {index.ntotal} vectors")


def build_bm25_index(chunks):
    """Save chunks for BM25 initialization during retrieval."""
    with open(CHUNKS_FILE, "w", encoding="utf-8") as file:
        json.dump(chunks, file, ensure_ascii=False, indent=2)

    print(f"BM25 corpus saved: {len(chunks)} chunks")


def ingest():
    """Run the full document chunking, FAISS, and BM25 ingestion pipeline."""
    VECTOR_DIR.mkdir(parents=True, exist_ok=True)

    print("Loading scraped document...")
    document = load_document()

    print("Creating chunks...")
    chunks = create_chunks(document)
    print(f"Total chunks: {len(chunks)}")

    print("Loading embedding model...")
    model = TextEmbedding(model_name=EMBEDDING_MODEL_NAME)

    print("Building FAISS index...")
    build_faiss_index(chunks, model)

    print("Preparing BM25 corpus...")
    build_bm25_index(chunks)

    print("\nIngestion completed successfully!")


if __name__ == "__main__":
    ingest()
