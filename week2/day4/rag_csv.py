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

load_dotenv()


def load_documents(file_path: Path) -> List[Document]:
    """Load documents from a .txt, .pdf, .csv, or .json file."""
    suffix = file_path.suffix.lower()
    if suffix == ".pdf":
        documents = PyPDFLoader(str(file_path)).load()
    elif suffix == ".csv":
        documents = CSVLoader(str(file_path)).load()
    elif suffix == ".json":
        data = json.loads(file_path.read_text(encoding="utf-8"))
        items = data if isinstance(data, list) else [data]
        documents = [
            Document(
                page_content=json.dumps(item, indent=2),
                metadata={"source": str(file_path), "row": idx},
            )
            for idx, item in enumerate(items)
        ]
    else:
        documents = TextLoader(str(file_path)).load()

    print(f"Loaded {len(documents)} documents from {file_path.name}")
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
    file_path = Path(__file__).resolve().parent.joinpath(
        "data", "inventory.json"
    )
    documents = load_documents(file_path)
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
