
from app.ingestion import load_pdf_documents
from app.embeddings import (
    split_documents,
    get_embedding_model
)


# Step 1: Load PDF documents
documents = load_pdf_documents()


# Step 2: Split documents
chunks = split_documents(documents)


# Step 3: Display sample chunks
print("\n========== CHUNK DETAILS ==========\n")

for index, chunk in enumerate(chunks[:3]):

    print(f"Chunk: {index + 1}")
    print("Metadata:", chunk.metadata)
    print("Content:", chunk.page_content[:300])
    print("-" * 60)


# Step 4: Initialize embedding model
print("\nInitializing embedding model...")

embedding_model = get_embedding_model()


# Step 5: Generate embedding for sample chunk
sample_embedding = embedding_model.embed_query(
    chunks[0].page_content
)

print("\n========== EMBEDDING DETAILS ==========")

print("Embedding dimensions:", len(sample_embedding))
print("First 10 values:", sample_embedding[:10])

print("\nText splitting and embedding successful!")
