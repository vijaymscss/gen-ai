
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from app.ingestion import load_pdf_documents
from app.embeddings import split_documents
from app.retriever import (
    create_vectorstore,
    load_vectorstore,
    retrieve_documents
)
from app.generator import generate_answer


@asynccontextmanager
async def lifespan(app: FastAPI):

    print("Starting RAG backend...")

    try:
        app.state.vectorstore = load_vectorstore()
        print("FAISS database loaded.")
    except FileNotFoundError:
        app.state.vectorstore = None
        print("FAISS database not found. Run ingestion.")

    yield

    print("Shutting down RAG backend...")


app = FastAPI(
    title="Spotify Architecture RAG API",
    description="Document-based question answering API",
    version="1.0.0",
    lifespan=lifespan
)


# Request schemas

class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class ChatRequest(BaseModel):
    question: str = Field(min_length=1)
    conversation_history: list[ChatMessage] = Field(
        default_factory=list
    )


class ChatResponse(BaseModel):
    answer: str
    sources: list[dict]


# Health check

@app.get("/health")
def health_check():

    return {
        "status": "healthy",
        "vectorstore_loaded": (
            app.state.vectorstore is not None
        )
    }


# PDF ingestion

@app.post("/ingest")
def ingest_documents():

    try:

        documents = load_pdf_documents()

        chunks = split_documents(documents)

        vectorstore = create_vectorstore(chunks)

        app.state.vectorstore = vectorstore

        return {
            "status": "success",
            "documents": len(documents),
            "chunks": len(chunks),
            "message": "Documents indexed successfully."
        }

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


# Chat endpoint

@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):

    vectorstore = app.state.vectorstore

    if vectorstore is None:

        raise HTTPException(
            status_code=503,
            detail="Vector database is not initialized."
        )

    question = request.question.strip()

    if not question:

        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty."
        )

    try:

        # Retrieve relevant chunks
        documents = retrieve_documents(
            vectorstore=vectorstore,
            query=question,
            k=5
        )

        # Generate answer with conversation context
        history = [
            message.model_dump()
            for message in request.conversation_history[-10:]
        ]

        result = generate_answer(
            question=question,
            documents=documents,
            conversation_history=history
        )

        return ChatResponse(
            answer=result["answer"],
            sources=result["sources"]
        )

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=str(error)
        )
