from typing import List
from fastembed import TextEmbedding
from langchain_core.embeddings import Embeddings

from app.config import EMBEDDING_MODEL, EMBEDDING_THREADS, FASTEMBED_CACHE_DIR


class FastEmbedEmbeddings(Embeddings):
    """Small LangChain-compatible adapter around the native FastEmbed library."""

    def __init__(self, model_name: str = EMBEDDING_MODEL, threads: int = EMBEDDING_THREADS):
        FASTEMBED_CACHE_DIR.mkdir(parents=True, exist_ok=True)
        self.model = TextEmbedding(
            model_name=model_name,
            threads=threads,
            cache_dir=str(FASTEMBED_CACHE_DIR),
        )

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        return [vector.tolist() for vector in self.model.embed(texts)]

    def embed_query(self, text: str) -> List[float]:
        return next(self.model.query_embed(text)).tolist()


def get_embedding_model() -> FastEmbedEmbeddings:
    embeddings = FastEmbedEmbeddings()
    print("FastEmbed embedding model loaded successfully!")
    return embeddings
