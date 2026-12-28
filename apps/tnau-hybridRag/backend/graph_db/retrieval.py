
from graph_db.connection import (
    get_neo4j_driver,
    get_database
)


class GraphRetriever:

    def __init__(self):
        self.driver = get_neo4j_driver()

    def search(self, query, top_k=5):

        # Normalize query terms
        stop_words = {
            "which", "what", "are", "is", "the",
            "for", "and", "with", "does", "do",
            "provide", "support", "have",
            "scheme", "schemes"
        }

        terms = []

        for word in query.lower().split():
            word = word.strip(".,?!")

            if len(word) <= 2 or word in stop_words:
                continue

            # Basic plural normalization
            if word.endswith("ies"):
                word = word[:-3] + "y"
            elif word.endswith("s") and not word.endswith("ss"):
                word = word[:-1]

            terms.append(word)

        if not terms:
            return []

        # Search scheme names and connected graph entities
        cypher = """
        MATCH (s:Scheme)
        OPTIONAL MATCH (s)-[r]->(n)

        WITH s, collect({
            relationship: type(r),
            entity: n.name
        }) AS connections

        WITH s, connections,
             [item IN connections
              WHERE item.entity IS NOT NULL
              | toLower(item.entity)] AS entity_names

        WITH s, connections, entity_names,
             toLower(s.name) AS scheme_name

        WITH s, connections,
             reduce(
                score = 0,
                term IN $terms |
                score +
                CASE
                    WHEN scheme_name CONTAINS term THEN 2
                    ELSE 0
                END +
                CASE
                    WHEN any(name IN entity_names
                             WHERE name CONTAINS term)
                    THEN 1
                    ELSE 0
                END
             ) AS relevance_score

        WHERE relevance_score > 0

        RETURN
            s.name AS scheme,
            s.source_url AS source_url,
            connections,
            relevance_score

        ORDER BY relevance_score DESC

        LIMIT $top_k
        """

        with self.driver.session(
            database=get_database()
        ) as session:

            records = session.run(
                cypher,
                terms=terms,
                top_k=top_k
            )

            results = []

            for record in records:

                results.append({
                    "scheme": record["scheme"],
                    "source_url": record["source_url"],
                    "relevance_score": record["relevance_score"],
                    "relationships": [
                        item
                        for item in record["connections"]
                        if item["entity"] is not None
                    ]
                })

            return results

    def close(self):
        self.driver.close()


# Standalone testing
if __name__ == "__main__":

    retriever = GraphRetriever()

    try:

        while True:

            query = input(
                "\nEnter graph search query (or 'exit'): "
            )

            if query.lower().strip() == "exit":
                break

            results = retriever.search(query, top_k=5)

            if not results:
                print("\nNo matching schemes found.")
                continue

            print("\n========== GRAPH SEARCH RESULTS ==========")

            for index, result in enumerate(results, start=1):

                print(f"\n{index}. {result['scheme']}")

                print(
                    f"Relevance Score: "
                    f"{result['relevance_score']}"
                )

                print(f"Source: {result['source_url']}")

                print("Relationships:")

                for relationship in result["relationships"]:

                    print(
                        f"  - {relationship['relationship']}: "
                        f"{relationship['entity']}"
                    )

    except KeyboardInterrupt:
        print("\nSearch stopped.")

    finally:
        retriever.close()
