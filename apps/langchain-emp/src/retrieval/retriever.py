from typing import List

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_core.vectorstores import VectorStoreRetriever


def get_retriever(vector_store: Chroma, k: int = 4) -> VectorStoreRetriever:
    """Return a LangChain retriever configured for similarity search."""
    return vector_store.as_retriever(
        search_type="similarity",
        search_kwargs={"k": k},
    )


def retrieve_documents(
    vector_store: Chroma,
    query: str,
    k: int = 4,
) -> List[Document]:
    """Retrieve the top-k most relevant document chunks for a query."""
    retriever = get_retriever(vector_store, k=k)
    return retriever.invoke(query)
