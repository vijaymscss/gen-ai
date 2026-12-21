
from rag.graph_retriever import GraphRetriever
from rag.generator import generate_answer


class TamilNaduSchemesRAG:

    def __init__(self):

        print("Initializing Tamil Nadu Schemes RAG...")

        self.retriever = GraphRetriever()

        print("RAG initialized successfully!")

    def ask_question(self, question, top_k=5):

        if not question or not question.strip():

            return {
                "question": question,
                "answer": "Please enter a valid question.",
                "sources": [],
                "retrieved_schemes": []
            }

        # print("\nRetrieving relevant schemes...")

        documents = self.retriever.retrieve(
            question=question,
            top_k=top_k
        )

        # print(f"Retrieved schemes: {len(documents)}")

        answer = generate_answer(
            question=question,
            documents=documents
        )

        sources = []

        seen_urls = set()

        for document in documents:

            url = document.get("source_url")

            if url and url not in seen_urls:

                seen_urls.add(url)

                sources.append({
                    "scheme_name": document.get("scheme_name"),
                    "source_url": url
                })

        return {
            "question": question,
            "answer": answer,
            "sources": sources,
            "retrieved_schemes": [
                document.get("scheme_name")
                for document in documents
            ]
        }

    def close(self):

        self.retriever.close()


def main():

    rag = TamilNaduSchemesRAG()

    try:

        print("\nTamil Nadu Government Schemes Assistant")
        print("Type 'exit' to quit.")

        while True:

            question = input("\nYou: ").strip()

            if question.lower() in ["exit", "quit"]:
                break

            result = rag.ask_question(question)

            print("\nAssistant:")
            print(result["answer"])

            # print("\nSources:")

            # for source in result["sources"]:

            #     print(
            #         f"- {source['scheme_name']}: "
            #         f"{source['source_url']}"
            #     )

    finally:

        rag.close()


if __name__ == "__main__":
    main()

