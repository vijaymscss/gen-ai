
from pathlib import Path
import json
import os

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from openai import OpenAI
from langsmith.wrappers import wrap_openai
from dotenv import load_dotenv


load_dotenv()


def invokeAPI(context_, query_):

    API_KEY = os.getenv("OPENAPIKEY")

    if not API_KEY:
        raise RuntimeError("OPENAPIKEY not found in .env or environment")

    else:
        print("\nInvoking LLM \n")

        prompt = f"""
        You are an inventory assistant.

        Use ONLY the provided inventory data to answer the question.

        Rules:
        1. Do not use external knowledge.
        2. Do not invent product details.
        3. If the requested information is not available,
           respond with:
           Data not found in the provided documents.
        4. Display price in INR.

        Inventory Data:
        {context_}

        Question:
        {query_}
        """

        client = wrap_openai(OpenAI(api_key=API_KEY))

        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "user", "content": prompt}
            ],
            temperature=0
        )

        print(
            f"\n\n\nGenerated response: \n"
            f"{response.choices[0].message.content}"
        )


# --------------------------------------------------
# JSON loader
# --------------------------------------------------

json_path = Path(__file__).with_name("inventory.json")

with open(json_path, "r", encoding="utf-8") as file:
    inventory_data = json.load(file)

products = inventory_data["inventory"]

documents = []

for product in products:

    content = f"""
    Product ID: {product['id']}
    Category: {product['category']}
    Product Name: {product['name']}
    Price: Rs. {product['price']}
    Quantity: {product['quantity']}
    """

    documents.append(
        Document(
            page_content=content,
            metadata={
                "id": product["id"],
                "category": product["category"],
                "name": product["name"],
                "price": product["price"],
                "quantity": product["quantity"]
            }
        )
    )

print(f"Loaded {len(documents)} inventory products")


# --------------------------------------------------
# Document splitter
# --------------------------------------------------

text_splitter = RecursiveCharacterTextSplitter(
    separators=["\n\n", "\n", ".", " "],
    chunk_size=200,
    chunk_overlap=40
)

chunks = text_splitter.split_documents(documents)

print(f"Split into {len(chunks)} chunks")


# --------------------------------------------------
# Embeddings
# --------------------------------------------------

embeddings = HuggingFaceEmbeddings(
    model_name="sentence-transformers/all-MiniLM-L6-v2"
)

embeddings_chunks = embeddings.embed_documents(
    [chunk.page_content for chunk in chunks]
)


# --------------------------------------------------
# Vector store
# --------------------------------------------------

vectorstore = FAISS.from_documents(chunks, embeddings)

print("Vector store created")


# --------------------------------------------------
# User query
# --------------------------------------------------

query = "whats the price of samsung laptop?"


# --------------------------------------------------
# Search results
# --------------------------------------------------

search_result = vectorstore.similarity_search(query, k=5)

context = "\n\n".join(
    [chunk.page_content for chunk in search_result]
)

print(f"\n\n\nContext: {context}")


# --------------------------------------------------
# Generate response
# --------------------------------------------------

if search_result:
    invokeAPI(context, query)
else:
    print("Data not found in the provided documents.")
