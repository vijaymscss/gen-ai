"""Hybrid retriever combining FAISS semantic search and BM25 keyword search via RRF."""

import json
import re

import faiss
import numpy as np
from fastembed import TextEmbedding
from rank_bm25 import BM25Okapi

from app.config import (
    CHUNKS_FILE,
    EMBEDDING_MODEL_NAME,
    FAISS_FILE,
    RRF_K,
    TOP_K,
)


class HybridRetriever:
    """FAISS + BM25 hybrid retriever with Reciprocal Rank Fusion."""

    def __init__(self):
        print("Loading FAISS index...")
        self.index = faiss.read_index(str(FAISS_FILE))

        print("Loading chunks...")
        with open(CHUNKS_FILE, "r", encoding="utf-8") as file:
            self.chunks = json.load(file)

        print("Initializing BM25...")
        self.tokenized_corpus = [
            self.tokenize(chunk["text"]) for chunk in self.chunks
        ]
        self.bm25 = BM25Okapi(self.tokenized_corpus)

        print("Loading embedding model...")
        self.model = TextEmbedding(model_name=EMBEDDING_MODEL_NAME)

        print("Hybrid retriever initialized!")

    @staticmethod
    def tokenize(text):
        return re.findall(r"\b\w+\b", text.lower())

    def semantic_search(self, query, top_k=TOP_K):
        query_embedding = np.array(
            list(self.model.query_embed(query)),
            dtype="float32",
        )
        faiss.normalize_L2(query_embedding)

        scores, indices = self.index.search(query_embedding, top_k)

        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx < 0:
                continue
            results.append(
                {
                    "id": self.chunks[idx]["id"],
                    "text": self.chunks[idx]["text"],
                    "score": float(score),
                }
            )
        return results

    def keyword_search(self, query, top_k=TOP_K):
        tokens = self.tokenize(query)
        scores = self.bm25.get_scores(tokens)
        ranked_indices = np.argsort(scores)[::-1][:top_k]

        results = []
        for idx in ranked_indices:
            if scores[idx] <= 0:
                continue
            results.append(
                {
                    "id": self.chunks[idx]["id"],
                    "text": self.chunks[idx]["text"],
                    "score": float(scores[idx]),
                }
            )
        return results

    def reciprocal_rank_fusion(self, semantic_results, keyword_results):
        fused = {}

        for results in (semantic_results, keyword_results):
            for rank, result in enumerate(results, start=1):
                chunk_id = result["id"]
                if chunk_id not in fused:
                    fused[chunk_id] = {
                        "id": chunk_id,
                        "text": result["text"],
                        "rrf_score": 0.0,
                    }
                fused[chunk_id]["rrf_score"] += 1 / (RRF_K + rank)

        return sorted(
            fused.values(),
            key=lambda x: x["rrf_score"],
            reverse=True,
        )

    def search(self, query, top_k=TOP_K):
        semantic_results = self.semantic_search(query)
        keyword_results = self.keyword_search(query)
        fused_results = self.reciprocal_rank_fusion(
            semantic_results,
            keyword_results,
        )
        return fused_results[:top_k]


if __name__ == "__main__":
    retriever = HybridRetriever()
    query = input("\nEnter your question: ")
    results = retriever.search(query)

    print("\n========== HYBRID SEARCH RESULTS ==========\n")
    for i, result in enumerate(results, start=1):
        print(f"\nResult {i}")
        print(f"Chunk ID: {result['id']}")
        print(f"RRF Score: {result['rrf_score']:.5f}")
        print(f"Content:\n{result['text'][:500]}")
        print("-" * 60)
