"""Unified retriever combining traditional (FAISS + BM25) and Neo4j graph search."""

from app.config import RRF_K, TOP_K
from graph_db.retrieval import GraphRetriever
from rag.hybrid_retriever import HybridRetriever


class UnifiedRetriever:
    """Orchestrates traditional, graph, and combined RRF retrieval modes."""

    def __init__(self):
        self._traditional = None
        self._graph = None

    def get_traditional_retriever(self):
        if self._traditional is None:
            self._traditional = HybridRetriever()
        return self._traditional

    def get_graph_retriever(self):
        if self._graph is None:
            self._graph = GraphRetriever()
        return self._graph

    def traditional_search(self, query, top_k=TOP_K):
        retriever = self.get_traditional_retriever()
        results = retriever.search(query, top_k)

        return [
            {
                "id": result["id"],
                "type": "document",
                "text": result["text"],
                "score": result["rrf_score"],
                "retrieval_source": "FAISS + BM25",
            }
            for result in results
        ]

    def graph_search(self, query, top_k=TOP_K):
        retriever = self.get_graph_retriever()
        results = retriever.search(query, top_k)

        normalized_results = []
        for result in results:
            relationships = result.get("relationships", [])
            relationship_text = "\n".join(
                f"{item['relationship']}: {item['entity']}"
                for item in relationships
            )
            text = (
                f"Scheme: {result['scheme']}\n"
                f"Relationships:\n{relationship_text}"
            )
            normalized_results.append(
                {
                    "id": result["scheme"],
                    "type": "knowledge_graph",
                    "text": text,
                    "source_url": result.get("source_url"),
                    "relationships": relationships,
                    "retrieval_source": "Neo4j",
                }
            )

        return normalized_results[:top_k]

    def reciprocal_rank_fusion(
        self,
        traditional_results,
        graph_results,
        top_k=TOP_K,
        rrf_k=RRF_K,
    ):
        combined = {}

        for results in (traditional_results, graph_results):
            for rank, result in enumerate(results, start=1):
                # Keep document and graph identities distinct.
                key = f"{result['retrieval_source']}:{result['id']}"
                if key not in combined:
                    combined[key] = {**result, "rrf_score": 0}
                combined[key]["rrf_score"] += 1 / (rrf_k + rank)

        ranked_results = sorted(
            combined.values(),
            key=lambda item: item["rrf_score"],
            reverse=True,
        )
        return ranked_results[:top_k]

    def search(self, query, search_mode="combined", top_k=TOP_K):
        if not query or not query.strip():
            raise ValueError("Search query cannot be empty.")

        if search_mode == "traditional":
            return self.traditional_search(query, top_k)

        if search_mode == "graph":
            return self.graph_search(query, top_k)

        if search_mode == "combined":
            traditional_results = self.traditional_search(query, top_k)
            graph_results = self.graph_search(query, top_k)
            return self.reciprocal_rank_fusion(
                traditional_results,
                graph_results,
                top_k,
            )

        raise ValueError(
            "Invalid search mode. Use traditional, graph or combined."
        )

    def close(self):
        if self._graph is not None:
            self._graph.close()

        # Close traditional retriever if it provides a close method.
        if self._traditional is not None and hasattr(self._traditional, "close"):
            self._traditional.close()


if __name__ == "__main__":
    retriever = UnifiedRetriever()

    try:
        query = input("Enter your question: ")

        print("\nSelect search mode:")
        print("1. Traditional (FAISS + BM25)")
        print("2. Knowledge Graph (Neo4j)")
        print("3. Combined")

        choice = input("Enter choice (1/2/3): ").strip()
        modes = {"1": "traditional", "2": "graph", "3": "combined"}
        search_mode = modes.get(choice)

        if not search_mode:
            print("Invalid search mode.")
        else:
            results = retriever.search(
                query=query,
                search_mode=search_mode,
                top_k=5,
            )

            print(f"\nSearch mode: {search_mode}")
            print("\n========== RETRIEVAL RESULTS ==========")

            for index, result in enumerate(results, start=1):
                print(f"\n{index}. {result['id']}")
                print(f"Source: {result['retrieval_source']}")

                if "rrf_score" in result:
                    print(f"RRF Score: {result['rrf_score']:.5f}")
                elif "score" in result:
                    print(f"Score: {result['score']:.5f}")

                print(f"Content:\n{result['text']}")

                if result.get("source_url"):
                    print(f"URL: {result['source_url']}")
    finally:
        retriever.close()
