from contextlib import asynccontextmanager
from fastapi import Depends, FastAPI, Header, HTTPException, status
from pydantic import BaseModel, Field

from app.config import REQUEST_API_KEY, ADMIN_API_KEY
from app.embeddings import get_embedding_model
from app.rag_service import RAGService
from app.vector_store import load_or_create_vector_store, rebuild_vector_store

state = {"embeddings": None, "vector_store": None, "rag_service": None}


@asynccontextmanager
async def lifespan(app: FastAPI):
    embeddings = get_embedding_model()
    vector_store = load_or_create_vector_store(embeddings)
    state["embeddings"] = embeddings
    state["vector_store"] = vector_store
    state["rag_service"] = RAGService(vector_store)
    yield
    state.clear()


app = FastAPI(
    title="Mobile Store RAG API",
    version="1.0.0",
    description="Retrieval-augmented API for mobile phone product information.",
    lifespan=lifespan,
)


class AskRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=1000)


class AskResponse(BaseModel):
    answer: str
    sources: list[dict]


def verify_request_key(x_api_key: str | None = Header(default=None)):
    if REQUEST_API_KEY and x_api_key != REQUEST_API_KEY:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API key.",
        )


def verify_admin_key(x_admin_api_key: str | None = Header(default=None)):
    if not ADMIN_API_KEY:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Admin API is disabled because ADMIN_API_KEY is not configured.",
        )
    if x_admin_api_key != ADMIN_API_KEY:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing admin API key.",
        )


@app.get("/health")
def health():
    ready = state.get("rag_service") is not None
    return {"status": "ok" if ready else "starting", "ready": ready}


@app.post("/api/v1/ask", response_model=AskResponse, dependencies=[Depends(verify_request_key)])
def ask(payload: AskRequest):
    service = state.get("rag_service")
    if service is None:
        raise HTTPException(status_code=503, detail="RAG service is not ready.")

    try:
        result = service.ask(payload.question)
        return result
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except Exception as error:
        # Do not return provider internals, secrets, or stack traces to clients.
        raise HTTPException(status_code=500, detail="Unable to process the question.") from error


@app.post("/api/v1/admin/reindex", dependencies=[Depends(verify_admin_key)])
def reindex():
    embeddings = state.get("embeddings")
    if embeddings is None:
        raise HTTPException(status_code=503, detail="Embedding model is not ready.")

    try:
        vector_store, count = rebuild_vector_store(embeddings)
        state["vector_store"] = vector_store
        state["rag_service"] = RAGService(vector_store)
        return {"status": "success", "indexed_records": count}
    except Exception as error:
        raise HTTPException(status_code=500, detail="Unable to rebuild the vector index.") from error
