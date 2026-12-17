
from dotenv import load_dotenv

from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate

load_dotenv()


# ==========================================
# LLM CONFIGURATION
# ==========================================

llm = ChatOpenAI(
    model="gpt-4o-mini",
    temperature=0
)


# ==========================================
# RAG PROMPT
# ==========================================

prompt = ChatPromptTemplate.from_messages([

    (
        "system",
        """
        You are an intelligent document question-answering assistant.

        Your task is to answer user questions using the
        provided document context.

        INSTRUCTIONS:

        1. Read and understand all retrieved document chunks.
        2. Combine relevant information from multiple chunks.
        3. Generate a clear, concise and meaningful answer.
        4. Do not simply copy and return the retrieved chunks.
        5. Do not expose internal document metadata as your answer.
        6. Never invent facts that are not present in the context.
        7. If the context does not contain the answer,
           say that the uploaded documents do not contain
           sufficient information.
        8. Include source references for factual claims.

        Source citation format:

        [Source: filename.pdf, Page: 5]

        DOCUMENT CONTEXT:

        {context}
        """
    ),

    (
        "human",
        """
        Question: {question}

        Provide a direct answer in natural language.
        """
    )

])


# ==========================================
# RAG QUESTION ANSWERING
# ==========================================

def ask_question(vector_store, question):

    # Retrieve relevant chunks
    retriever = vector_store.as_retriever(
        search_type="similarity",
        search_kwargs={
            "k": 5
        }
    )

    retrieved_docs = retriever.invoke(question)

    if not retrieved_docs:

        return {
            "answer": (
                "I couldn't find relevant information "
                "in the uploaded documents."
            ),
            "sources": []
        }

    # Prepare context
    context_parts = []

    sources = []

    seen = set()

    for doc in retrieved_docs:

        filename = doc.metadata.get(
            "source",
            "Unknown"
        )

        page = doc.metadata.get(
            "page",
            "Unknown"
        )

        context_parts.append(
            f"""
            Document: {filename}
            Page: {page}

            Content:
            {doc.page_content}
            """
        )

        # Deduplicate sources
        source_key = (filename, page)

        if source_key not in seen:

            seen.add(source_key)

            sources.append({

                "filename": filename,

                "page": page,

                "content": doc.page_content

            })

    context = "\n\n".join(context_parts)

    # Generate natural-language answer
    chain = prompt | llm

    response = chain.invoke({

        "context": context,

        "question": question

    })

    return {

        "answer": response.content,

        "sources": sources

    }
