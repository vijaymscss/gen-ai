
from pathlib import Path

from fastembed import TextEmbedding
from database.neo4j_connection import Neo4jConnection


MODEL_NAME = "BAAI/bge-small-en-v1.5"
VECTOR_INDEX = "scheme_chunk_vector_index"

TOP_K = 5


class SchemeRetriever:

    def __init__(self):

        print("Initializing scheme retriever...")

        self.embedding_model = TextEmbedding(
            model_name=MODEL_NAME
        )

        self.db = Neo4jConnection()

        self.db.verify_connection()

        print("Scheme retriever initialized!")

    def generate_query_embedding(self, question):

        embeddings = list(
            self.embedding_model.query_embed(
                question
            )
        )

        return embeddings[0].tolist()

    def retrieve(self, question, top_k=TOP_K):

        query_embedding = self.generate_query_embedding(
            question
        )

        query = """
        CALL db.index.vector.queryNodes(
            $index_name,
            $top_k,
            $embedding
        )
        YIELD node, score

        MATCH (s:Scheme)-[:HAS_CHUNK]->(node)

        OPTIONAL MATCH (s)-[:BELONGS_TO]->(d:Department)

        RETURN
            s.scheme_id AS scheme_id,
            s.scheme_name AS scheme_name,
            d.name AS department,
            node.content AS content,
            node.source_url AS source_url,
            score

        ORDER BY score DESC
        """

        with self.db.driver.session(
            database=self.db.database
        ) as session:

            results = session.run(
                query,
                index_name=VECTOR_INDEX,
                top_k=top_k,
                embedding=query_embedding
            )

            return [
                record.data()
                for record in results
            ]

    def close(self):

        self.db.close()


if __name__ == "__main__":

    retriever = SchemeRetriever()

    try:

        question = (
            "Which government schemes provide subsidies "
            "or financial assistance to farmers?"
        )

        print("\nQuestion:", question)

        results = retriever.retrieve(
            question,
            top_k=5
        )

        print("\nRetrieved results:")

        for index, result in enumerate(results, start=1):

            print(f"\nResult {index}")
            print("Scheme:", result["scheme_name"])
            print("Department:", result["department"])
            print("Similarity:", result["score"])
            print("Source:", result["source_url"])
            print("Content:", result["content"][:500])

    finally:

        retriever.close()
