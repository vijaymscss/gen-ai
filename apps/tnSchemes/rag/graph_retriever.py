
from rag.retriever import SchemeRetriever


class GraphRetriever:

    def __init__(self):

        self.retriever = SchemeRetriever()

    def retrieve(self, question, top_k=5):

        # Step 1: Semantic retrieval
        vector_results = self.retriever.retrieve(
            question,
            top_k=top_k
        )

        if not vector_results:
            return []

        # Step 2: Extract unique scheme IDs
        scheme_ids = list({
            item["scheme_id"]
            for item in vector_results
        })

        # Step 3: Graph traversal
        query = """
        MATCH (s:Scheme)
        WHERE s.scheme_id IN $scheme_ids

        OPTIONAL MATCH (s)-[:BELONGS_TO]->(d:Department)
        OPTIONAL MATCH (s)-[:AVAILABLE_IN]->(district:District)
        OPTIONAL MATCH (s)-[:TARGETS]->(b:Beneficiary)
        OPTIONAL MATCH (s)-[:PROVIDES]->(benefit:Benefit)

        OPTIONAL MATCH (s)-[:HAS_ELIGIBILITY]->(e:Eligibility)
        OPTIONAL MATCH (s)-[:HAS_PREFERENCE]->(p:SchemePreference)
        OPTIONAL MATCH (s)-[:HAS_ALLOCATION]->(a:AllocationProvision)

        OPTIONAL MATCH
            (s)-[:HAS_APPLICATION_AUTHORITY]->(authority:ApplicationAuthority)

        RETURN
            s.scheme_id AS scheme_id,
            s.scheme_name AS scheme_name,
            s.description AS description,
            s.funding_pattern AS funding_pattern,
            s.application_process AS application_process,
            s.source_url AS source_url,

            collect(DISTINCT d.name) AS departments,
            collect(DISTINCT district.name) AS districts,
            collect(DISTINCT b.name) AS beneficiaries,
            collect(DISTINCT benefit.name) AS benefits,

            collect(DISTINCT e.condition) AS eligibility,
            collect(DISTINCT p.preference) AS preferences,
            collect(DISTINCT a.provision) AS allocations,

            collect(DISTINCT {
                name: authority.name,
                level: authority.level
            }) AS application_authorities
        """

        with self.retriever.db.driver.session(
            database=self.retriever.db.database
        ) as session:

            result = session.run(
                query,
                scheme_ids=scheme_ids
            )

            graph_results = [
                record.data()
                for record in result
            ]

        # Step 4: Attach vector similarity scores
        score_lookup = {
            item["scheme_id"]: item["score"]
            for item in vector_results
        }

        for item in graph_results:
            item["similarity_score"] = score_lookup.get(
                item["scheme_id"],
                0
            )

        graph_results.sort(
            key=lambda item: item["similarity_score"],
            reverse=True
        )

        return graph_results

    def close(self):

        self.retriever.close()


if __name__ == "__main__":

    graph_retriever = GraphRetriever()

    try:

        question = (
            "Which agricultural schemes support farmers "
            "in Coimbatore and what are the eligibility criteria?"
        )

        print("Question:", question)

        results = graph_retriever.retrieve(
            question,
            top_k=5
        )

        for index, item in enumerate(results, start=1):

            print(f"\n{'=' * 50}")
            print(f"Result {index}")
            print(f"Scheme: {item['scheme_name']}")
            print(f"Similarity: {item['similarity_score']}")
            print(f"Departments: {item['departments']}")
            print(f"Districts: {item['districts']}")
            print(f"Beneficiaries: {item['beneficiaries']}")
            print(f"Benefits: {item['benefits']}")
            print(f"Eligibility: {item['eligibility']}")
            print(f"Preferences: {item['preferences']}")
            print(f"Allocations: {item['allocations']}")
            print(
                f"Authorities: {item['application_authorities']}"
            )
            print(f"Source: {item['source_url']}")

    finally:

        graph_retriever.close()
