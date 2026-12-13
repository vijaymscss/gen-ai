import argparse
from pathlib import Path

from src.chains.rag_chain import build_rag_chain
from src.embeddings.embedding_generator import (
    get_embedding_model,
    load_and_process_directory,
)
from src.guardrails.nemo_guardrails import load_runnable_rails
from src.llm.llm_client import get_llm
from src.retrieval.retriever import get_retriever, retrieve_documents
from src.vectorstore.vector_store import create_vector_store, load_vector_store


def get_or_create_vector_store(
    extracted_dir: Path,
    persist_dir: Path,
    collection_name: str = "employee_policies",
    reindex: bool = False,
):
    embedding_model = get_embedding_model()

    if not reindex and persist_dir.exists():
        vector_store = load_vector_store(
            embedding_model=embedding_model,
            collection_name=collection_name,
            persist_directory=str(persist_dir),
        )
        if vector_store and vector_store._collection.count() > 0:
            return vector_store

    chunks, vectors = load_and_process_directory(
        extracted_dir,
        embeddings_model=embedding_model,
    )
    return create_vector_store(
        chunks=chunks,
        vectors=vectors,
        embedding_model=embedding_model,
        collection_name=collection_name,
        persist_directory=str(persist_dir),
    )


def answer_query(vector_store, llm, query: str, k: int = 2, rails=None) -> None:
    if llm is not None:
        retriever = get_retriever(vector_store, k=k)
        rag_chain = build_rag_chain(retriever, llm)
        if rails is not None:
            rag_chain = rails | rag_chain
        response = rag_chain.invoke(query)
        print(f"\nAnswer:\n{response}\n")
    else:
        docs = retrieve_documents(vector_store, query, k=k)
        print(f"\nNo LLM API key configured — showing top {len(docs)} matching policy excerpts:")
        for i, doc in enumerate(docs, 1):
            source = doc.metadata.get("filename") or doc.metadata.get("source", "unknown")
            print(f"\n--- [{i}] {source} ---")
            print(doc.page_content)


def main() -> None:
    parser = argparse.ArgumentParser(description="Employee Policy RAG Assistant")
    parser.add_argument("--query", type=str, help="Ask a single question and exit")
    parser.add_argument("--reindex", action="store_true", help="Rebuild the ChromaDB index")
    parser.add_argument("--k", type=int, default=4, help="Number of chunks to retrieve")
    args = parser.parse_args()

    base_dir = Path(__file__).resolve().parent
    extracted_dir = base_dir / "src" / "data" / "extractedData"
    persist_dir = base_dir / "data" / "indexes" / "chroma"

    vector_store = get_or_create_vector_store(
        extracted_dir=extracted_dir,
        persist_dir=persist_dir,
        reindex=args.reindex,
    )
    if not vector_store:
        print("Failed to initialize vector store!")
        return

    llm = get_llm()
    rails = load_runnable_rails() if llm is not None else None

    if args.query:
        answer_query(vector_store, llm, args.query, k=args.k, rails=rails)
        return

    print("RAG pipeline ready. Type your question (or 'exit' to quit).")
    while True:
        try:
            query = input("\nQuestion: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not query or query.lower() in {"exit", "quit"}:
            break
        answer_query(vector_store, llm, query, k=args.k, rails=rails)


if __name__ == "__main__":
    main()
