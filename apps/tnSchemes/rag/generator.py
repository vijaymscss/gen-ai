
import os

from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI


PROJECT_ROOT = Path(__file__).resolve().parent.parent

load_dotenv(PROJECT_ROOT / ".env")

API_KEY = os.getenv("OPENAI_API_KEY")
MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

if not API_KEY:
    raise ValueError("OPENAI_API_KEY is missing from .env")


client = OpenAI(api_key=API_KEY)


SYSTEM_PROMPT = """
You are a Tamil Nadu Government Schemes Assistant.

Your responsibility is to answer questions about government
schemes using ONLY the retrieved scheme information.

STRICT RULES:

1. Use only the supplied context.
2. Never invent scheme details.
3. Do not assume eligibility conditions.
4. Clearly distinguish eligibility from preferences.
5. Clearly distinguish subsidies, grants and allocations.
6. Do not invent application authorities.
7. If information is unavailable, explicitly say so.
8. Include relevant scheme names.
9. Include source URLs for the schemes discussed.
10. If no relevant information is retrieved, explain that
    you could not find sufficient information.

Answer in clear, structured language.

Use headings and bullet points when appropriate.
"""


def build_context(documents):

    context_parts = []

    for index, document in enumerate(documents, start=1):

        context = f"""
SCHEME {index}

Scheme Name:
{document.get('scheme_name')}

Department:
{document.get('departments')}

Districts:
{document.get('districts')}

Beneficiaries:
{document.get('beneficiaries')}

Benefits:
{document.get('benefits')}

Eligibility:
{document.get('eligibility')}

Preferences:
{document.get('preferences')}

Allocation Provisions:
{document.get('allocations')}

Application Authorities:
{document.get('application_authorities')}

Funding Pattern:
{document.get('funding_pattern')}

Application Process:
{document.get('application_process')}

Description:
{document.get('description')}

Source URL:
{document.get('source_url')}
"""

        context_parts.append(context)

    return "\n\n".join(context_parts)


def generate_answer(question, documents):

    if not documents:

        return (
            "I couldn't find sufficient information "
            "in the Tamil Nadu government schemes database "
            "to answer your question."
        )

    context = build_context(documents)

    user_prompt = f"""
USER QUESTION:

{question}


RETRIEVED SCHEME INFORMATION:

{context}


INSTRUCTIONS:

Answer the user's question using the retrieved information.

Mention relevant scheme names and their eligibility,
benefits and application procedures where available.

Include source URLs.

Do not add information that is not supported by the context.
"""

    response = client.chat.completions.create(

        model=MODEL,

        temperature=0,

        messages=[
            {
                "role": "system",
                "content": SYSTEM_PROMPT
            },
            {
                "role": "user",
                "content": user_prompt
            }
        ]
    )

    return response.choices[0].message.content


if __name__ == "__main__":

    from rag.graph_retriever import GraphRetriever

    retriever = GraphRetriever()

    try:

        question = (
            "Which agricultural schemes support farmers "
            "in Coimbatore and what are the eligibility criteria?"
        )

        print("Question:", question)

        documents = retriever.retrieve(
            question,
            top_k=5
        )

        print("\nGenerating answer...\n")

        answer = generate_answer(
            question,
            documents
        )

        print("=" * 60)
        print("AI GENERATED ANSWER")
        print("=" * 60)

        print(answer)

    finally:

        retriever.close()
