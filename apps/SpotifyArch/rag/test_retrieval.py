
from app.retriever import (
    load_vectorstore,
    retrieve_documents
)


# Step 1: Load existing FAISS database
vectorstore = load_vectorstore()


# Step 2: Define user question
query =  "What technologies are used in the Spotify web application?"


# Step 3: Retrieve relevant documents
results = retrieve_documents(
    vectorstore=vectorstore,
    query=query,
    k=5
)


# Step 4: Display retrieved results
print("\n========== RETRIEVAL RESULTS ==========\n")

print("User Question:", query)

print("Retrieved Chunks:", len(results))


for index, result in enumerate(results):

    print(f"\nResult {index + 1}")

    print("Distance:", round(result["distance"], 4))

    print("Source:", result["metadata"].get("source"))

    print("Page:", result["metadata"].get("page"))

    print("\nContent:")

    print(result["content"])

    print("-" * 70)
