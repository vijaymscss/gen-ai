
from app.ingestion import load_pdf_documents
from app.embeddings import split_documents
from app.retriever import create_vectorstore, load_vectorstore


# Step 1: Load PDF
documents = load_pdf_documents()


# Step 2: Split documents
chunks = split_documents(documents)


# Step 3: Create FAISS database
vectorstore = create_vectorstore(chunks)


# Step 4: Test similarity search
print("\n========== SIMILARITY SEARCH ==========\n")

query = "What technologies are used in the Spotify web application?"

results = vectorstore.similarity_search(
    query,
    k=3
)

for index, document in enumerate(results):

    print(f"\nResult {index + 1}")

    print("Source:", document.metadata.get("source"))

    print("Page:", document.metadata.get("page"))

    print("Content:", document.page_content[:500])

    print("-" * 60)


# Step 5: Test loading persisted database
print("\n========== RELOADING FAISS ==========\n")

loaded_vectorstore = load_vectorstore()

print("FAISS persistence test successful!")
