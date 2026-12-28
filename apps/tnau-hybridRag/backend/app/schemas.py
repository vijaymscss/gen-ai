"""Pydantic request and response schemas for the API."""

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=1)
    search_mode: str = Field(default="combined")
    top_k: int = Field(default=5)


class ChatResponse(BaseModel):
    question: str
    search_mode: str
    answer: str
    sources: list
