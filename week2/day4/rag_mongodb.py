import json
import os
from pathlib import Path
from typing import List

from dotenv import load_dotenv
from langchain_community.document_loaders import CSVLoader, PyPDFLoader, TextLoader
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langsmith.wrappers import wrap_openai
from openai import OpenAI
from pymongo import MongoClient

load_dotenv()


def load_documents_from_mongodb() -> List[Document]:
    """Load documents from a MongoDB collection configured in .env."""
    mongo_uri = os.getenv("MONGODB_URI") or os.getenv("MONGO_URI")
    db_name = os.getenv("MONGODB_DB")
    collection_name = os.getenv("MONGODB_COLLECTION")

    if not mongo_uri or not db_name or not collection_name:
        raise RuntimeError(
            "MONGODB_URI, MONGODB_DB, and MONGODB_COLLECTION must be set in .env"
        )

    client = MongoClient(mongo_uri)
    try:
        collection = client[db_name][collection_name]
        records = list(collection.find())
    finally:
        client.close()

    documents = [
        Document(
            page_content=json.dumps(record, default=str, indent=2),
            metadata={
                "source": f"{db_name}.{collection_name}",
                "id": str(record.get("_id", "")),
            },
        )
        for record in records
    ]
    print(f"Loaded {len(documents)} documents from {db_name}.{collection_name}")
    return documents


def split_documents(
    documents: List[Document],
    chunk_size: int = 200,
    chunk_overlap: int = 40,
) -> List[Document]:
    """Split documents into overlapping chunks."""
    text_splitter = RecursiveCharacterTextSplitter(
        separators=["\n\n", "\n", ".", " "],
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )
    return text_splitter.split_documents(documents)


def get_embeddings(
    model_name: str = "sentence-transformers/all-MiniLM-L6-v2",
) -> HuggingFaceEmbeddings:
    """Initialize and return the HuggingFace embedding model."""
    return HuggingFaceEmbeddings(model_name=model_name)


def create_vector_store(
    chunks: List[Document],
    embeddings: HuggingFaceEmbeddings,
) -> FAISS:
    """Create a FAISS vector store from document chunks."""
    vectorstore = FAISS.from_documents(chunks, embeddings)
    print("Vector store created")
    return vectorstore


def retrieve_context(vectorstore: FAISS, query: str, k: int = 2) -> str:
    """Retrieve top-k matching chunks and join them into a context string."""
    search_result = vectorstore.similarity_search(query, k=k)
    return "\n\n".join(chunk.page_content for chunk in search_result)


def invoke_llm(context: str, query: str, model: str = "gpt-4o-mini") -> str:
    """Send the retrieved context and query to OpenAI and return the response."""
    api_key = os.getenv("OPENAPIKEY")
    if not api_key:
        raise RuntimeError("OPENAPIKEY not found in .env or environment")

    print("\nInvoking LLM...\n")
    prompt = f"Use ONLY this text:\n\n{context}\n\nFor the query: {query}"

    client = wrap_openai(OpenAI(api_key=api_key))
    response = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
    )
    return response.choices[0].message.content or ""




def main() -> None:
    documents = load_documents_from_mongodb()
    chunks = split_documents(documents)
    embeddings = get_embeddings()
    vectorstore = create_vector_store(chunks, embeddings)

    while True:
        query = input("\nEnter your question (or 'exit' to quit): ").strip()
        if not query or query.lower() in {"exit", "quit"}:
            break

        context = retrieve_context(vectorstore, query, k=2)
        print(f"\nContext:\n{context}")

        answer = invoke_llm(context, query)
        print(f"\nGenerated response:\n{answer}")


if __name__ == "__main__":
    main()
