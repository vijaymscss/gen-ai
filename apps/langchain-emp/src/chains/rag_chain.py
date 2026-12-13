from typing import List

from langchain_core.documents import Document
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnablePassthrough
from langchain_core.vectorstores import VectorStoreRetriever

RAG_PROMPT_TEMPLATE = """You are an HR policy assistant. Answer the user's question using ONLY the provided context.
If the answer is not in the context, say "I don't have enough information in the policy documents to answer that."

Context:
{context}

Question: {question}

Answer:"""


def format_docs(docs: List[Document]) -> str:
    """Format retrieved documents with their source filenames."""
    formatted = []
    for doc in docs:
        source = doc.metadata.get("filename") or doc.metadata.get("source", "unknown")
        formatted.append(f"[Source: {source}]\n{doc.page_content}")
    return "\n\n---\n\n".join(formatted)


def build_rag_chain(retriever: VectorStoreRetriever, llm: BaseChatModel):
    """Build an LCEL RAG chain combining the retriever, prompt, LLM, and output parser."""
    prompt = ChatPromptTemplate.from_template(RAG_PROMPT_TEMPLATE)

    return (
        {
            "context": retriever | format_docs,
            "question": RunnablePassthrough(),
        }
        | prompt
        | llm
        | StrOutputParser()
    )
