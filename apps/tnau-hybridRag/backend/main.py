"""FastAPI application entrypoint for the TNAU Hybrid RAG API."""

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException

from app.guardrails import (
    validate_context,
    validate_query,
    validate_response,
    validate_search_mode,
    validate_top_k,
)
from app.llm import generate_grounded_answer
from app.schemas import ChatRequest, ChatResponse
from rag.unified_retriever import UnifiedRetriever

_retriever: UnifiedRetriever | None = None


def get_retriever() -> UnifiedRetriever:
    """Return the shared UnifiedRetriever instance."""
    global _retriever
    if _retriever is None:
        _retriever = UnifiedRetriever()
    return _retriever


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Ensure retriever resources are closed on application shutdown."""
    yield
    if _retriever is not None:
        _retriever.close()


app = FastAPI(
    title="TNAU Hybrid RAG API",
    description="Agricultural schemes chatbot using Hybrid RAG and Neo4j",
    version="1.0.0",
    lifespan=lifespan,
)


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "application": "TNAU Hybrid RAG API",
    }


@app.get("/search-modes")
def get_search_modes():
    return {
        "search_modes": [
            {"value": "traditional", "label": "FAISS + BM25"},
            {"value": "graph", "label": "Neo4j Knowledge Graph"},
            {"value": "combined", "label": "Combined Hybrid RAG"},
        ]
    }


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    for validator, value in (
        (validate_query, request.question),
        (validate_search_mode, request.search_mode),
        (validate_top_k, request.top_k),
    ):
        valid, message = validator(value)
        if not valid:
            raise HTTPException(status_code=400, detail=message)

    try:
        results = get_retriever().search(
            query=request.question,
            search_mode=request.search_mode,
            top_k=request.top_k,
        )

        context = "\n\n".join(
            f"Source: {item.get('source_url', item.get('retrieval_source', 'Unknown'))}\n"
            f"Content: {item['text']}"
            for item in results
        )

        valid, _ = validate_context(context)
        if not valid:
            return {
                "question": request.question,
                "search_mode": request.search_mode,
                "answer": "I couldn't find relevant information in the TNAU knowledge base.",
                "sources": [],
            }

        answer = generate_grounded_answer(request.question, context)

        valid, message = validate_response(answer)
        if not valid:
            raise HTTPException(status_code=500, detail=message)

        sources = []
        for item in results:
            source = item.get("source_url") or item.get("retrieval_source")
            if source and source not in sources:
                sources.append(source)

        return {
            "question": request.question,
            "search_mode": request.search_mode,
            "answer": answer,
            "sources": sources,
        }

    except HTTPException:
        raise
    except Exception as error:
        print(f"Chat API error: {error}")
        raise HTTPException(
            status_code=500,
            detail="Unable to process your question. Please try again.",
        )
