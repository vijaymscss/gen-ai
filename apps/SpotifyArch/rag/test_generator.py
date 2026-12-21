
from app.retriever import (
    load_vectorstore,
    retrieve_documents
)

from app.generator import generate_answer


# 1. Load FAISS
vectorstore = load_vectorstore()


# 2. User question
question = "What technologies are used in the Spotify web application?"


# 3. Retrieve relevant documents
documents = retrieve_documents(
    vectorstore=vectorstore,
    query=question,
    k=5
)


# 4. Generate answer
result = generate_answer(
    question=question,
    documents=documents
)


# 5. Display answer
print("\n========== RAG RESPONSE ==========\n")

print(result["answer"])


# 6. Display source citations
print("\n========== SOURCES ==========\n")

for source in result["sources"]:

    print(
        f"File: {source['filename']} | "
        f"Page: {source['page']}"
    )
