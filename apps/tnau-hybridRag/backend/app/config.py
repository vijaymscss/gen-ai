"""Centralized configuration and filesystem paths for TNAU Hybrid RAG."""

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_DIR = BASE_DIR / "data"
DATA_FILE = DATA_DIR / "scrapedData.md"

VECTOR_DIR = BASE_DIR / "vectorstore"
FAISS_FILE = VECTOR_DIR / "faiss.index"
CHUNKS_FILE = VECTOR_DIR / "chunks.json"

TNAU_SCHEMES_URL = "https://agritech.tnau.ac.in/expert_system/paddy/Schemes.html"

EMBEDDING_MODEL_NAME = "BAAI/bge-small-en-v1.5"
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
DEEPEVAL_MODEL = os.getenv("DEEPEVAL_MODEL", "gpt-4o-mini")

CHUNK_SIZE = 1000
CHUNK_OVERLAP = 150

TOP_K = 5
RRF_K = 60
