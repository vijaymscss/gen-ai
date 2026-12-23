
import os
from pathlib import Path

from dotenv import load_dotenv
from pymongo import MongoClient

from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from langchain_community.vectorstores import FAISS

from fastembed import TextEmbedding
from openai import OpenAI

import certifi
from pymongo import MongoClient


# --------------------------------------------------
# Configuration
# --------------------------------------------------

load_dotenv()

MONGODB_URI = os.getenv("MONGODB_URI")
DATABASE_NAME = os.getenv("DATABASE_NAME", "mobile_store")
COLLECTION_NAME = os.getenv("COLLECTION_NAME", "mobiles")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

VECTOR_STORE_PATH = Path("vectorstore/mobile_index")

EMBEDDING_MODEL = "BAAI/bge-small-en-v1.5"
OPENAI_MODEL = "gpt-4o-mini"

if not OPENAI_API_KEY:
    raise ValueError("OPENAI_API_KEY is missing in your .env file")


# --------------------------------------------------
# Custom FastEmbed Integration
# --------------------------------------------------

class FastEmbedEmbeddings(Embeddings):

    def __init__(
        self,
        model_name=EMBEDDING_MODEL,
        threads=4
    ):

        self.model = TextEmbedding(
            model_name=model_name,
            threads=threads
        )

    def embed_documents(self, texts):

        embeddings = self.model.embed(texts)

        return [
            embedding.tolist()
            for embedding in embeddings
        ]

    def embed_query(self, text):

        embedding = next(
            self.model.query_embed(text)
        )

        return embedding.tolist()


# --------------------------------------------------
# Load Embedding Model
# --------------------------------------------------

def get_embedding_model():

    embeddings = FastEmbedEmbeddings(
        model_name=EMBEDDING_MODEL,
        threads=4
    )

    print("FastEmbed embedding model loaded successfully!")

    return embeddings


# --------------------------------------------------
# MongoDB Connection
# --------------------------------------------------

def get_mongodb_collection():

    if not MONGODB_URI:
        raise ValueError(
            "MONGODB_URI is missing in your .env file"
        )

    try:

        client = MongoClient(
            MONGODB_URI,
            tls=True,
            tlsCAFile=certifi.where(),
            serverSelectionTimeoutMS=15000,
            connectTimeoutMS=15000
        )

        # Verify MongoDB connection
        client.admin.command("ping")

        print("MongoDB connected successfully!")

        db = client[DATABASE_NAME]

        return client, db[COLLECTION_NAME]

    except Exception as error:

        print("MongoDB connection failed:", error)

        raise



# --------------------------------------------------
# Fetch Data from MongoDB
# --------------------------------------------------

def fetch_mobile_data():

    client, collection = get_mongodb_collection()

    try:

        mobiles = list(
            collection.find({}, {"_id": 0})
        )

        print(f"Fetched {len(mobiles)} mobile records from MongoDB")

        return mobiles

    finally:

        client.close()


# --------------------------------------------------
# Convert MongoDB Records into Documents
# --------------------------------------------------

def convert_to_documents(mobiles):

    documents = []

    for mobile in mobiles:

        processor = mobile.get("processor") or {}
        storage = mobile.get("storageDetails") or {}

        content = f"""
Brand: {mobile.get('brand')}
Model: {mobile.get('model')}
Price: ₹{mobile.get('price')}
Released Year: {mobile.get('releasedYear')}

Processor: {processor.get('name')}
Processor Cores: {processor.get('cores')}

RAM: {mobile.get('ram')}
Storage: {storage.get('capacity')}
Storage Type: {storage.get('type')}

Camera: {mobile.get('camera')}
Display: {mobile.get('display')}
Battery: {mobile.get('battery')}

Operating System: {mobile.get('operatingSystem')}
Connectivity: {mobile.get('connectivity')}
Water Resistance: {mobile.get('waterResistance')}
"""

        metadata = {
            "brand": mobile.get("brand"),
            "model": mobile.get("model"),
            "price": mobile.get("price"),
            "releasedYear": mobile.get("releasedYear"),
            "ram": mobile.get("ram"),
            "storage": storage.get("capacity"),
            "processor": processor.get("name")
        }

        documents.append(
            Document(
                page_content=content.strip(),
                metadata=metadata
            )
        )

    print(f"Converted {len(documents)} records into Documents")

    return documents


# --------------------------------------------------
# Create FAISS Vector Store
# --------------------------------------------------

def create_vector_store(documents, embeddings):

    vector_store = FAISS.from_documents(
        documents,
        embeddings
    )

    print("FAISS vector store created successfully!")

    return vector_store


# --------------------------------------------------
# Save FAISS Vector Store
# --------------------------------------------------

def save_vector_store(vector_store):

    VECTOR_STORE_PATH.mkdir(
        parents=True,
        exist_ok=True
    )

    vector_store.save_local(
        str(VECTOR_STORE_PATH)
    )

    print("FAISS vector store saved successfully!")


# --------------------------------------------------
# Load Existing Vector Store or Create New One
# --------------------------------------------------

def load_or_create_vector_store(embeddings):

    faiss_file = VECTOR_STORE_PATH / "index.faiss"
    pickle_file = VECTOR_STORE_PATH / "index.pkl"

    if faiss_file.exists() and pickle_file.exists():

        print("\nExisting FAISS vector store found.")
        print("Loading vector store from local storage...")

        vector_store = FAISS.load_local(
            str(VECTOR_STORE_PATH),
            embeddings,
            allow_dangerous_deserialization=True
        )

        print("Existing FAISS vector store loaded successfully!")

        return vector_store

    print("\nNo existing vector store found.")
    print("Fetching data from MongoDB...")

    mobiles = fetch_mobile_data()

    if not mobiles:

        raise ValueError(
            "No mobile records found in MongoDB"
        )

    documents = convert_to_documents(mobiles)

    vector_store = create_vector_store(
        documents,
        embeddings
    )

    save_vector_store(vector_store)

    return vector_store


# --------------------------------------------------
# OpenAI Client
# --------------------------------------------------

def get_openai_client():

    client = OpenAI(
        api_key=OPENAI_API_KEY
    )

    print("OpenAI client initialized successfully!")

    return client


# --------------------------------------------------
# Retrieve Relevant Documents from FAISS
# --------------------------------------------------

def retrieve_documents(vector_store, question, k=10):

    documents = vector_store.similarity_search(
        question,
        k=k
    )

    return documents


# --------------------------------------------------
# Generate Answer using OpenAI
# --------------------------------------------------

def generate_answer(vector_store, client, question):

    documents = retrieve_documents(
        vector_store,
        question,
        k=10
    )

    if not documents:

        return (
            "I couldn't find relevant information "
            "in the mobile database."
        )

    context = "\n\n".join(
        document.page_content
        for document in documents
    )

    prompt = f"""
You are a mobile phone product assistant.

Answer the user's question using ONLY the information
available in the provided context.

Instructions:
- Do not make up mobile phone specifications.
- Do not introduce information that is not in the context.
- If the requested information is not available, clearly say so.
- If the user asks for multiple matching phones, list all
  relevant matching phones present in the context.
- Keep the answer clear and concise.

Context:
{context}

User Question:
{question}

Answer:
"""

    response = client.chat.completions.create(
        model=OPENAI_MODEL,
        messages=[
            {
                "role": "system",
                "content": "You are a helpful mobile phone product assistant."
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0
    )

    return response.choices[0].message.content


# --------------------------------------------------
# Interactive Question Loop
# --------------------------------------------------

def ask_questions(vector_store, client):

    print("\n------------------------------------")
    print(" Mobile Store RAG Assistant")
    print("------------------------------------")
    print("Ask questions about mobile phones.")
    print("Type 'exit' to stop the application.")
    print("------------------------------------")

    while True:

        question = input("\nYou: ").strip()

        if question.lower() in ["exit", "quit"]:

            print("\nExiting Mobile Store RAG Assistant.")

            break

        if not question:

            print("Please enter a question.")

            continue

        try:

            answer = generate_answer(
                vector_store,
                client,
                question
            )

            print("\nAI:", answer)

        except Exception as error:

            print(f"\nError while generating answer: {error}")


# --------------------------------------------------
# Main
# --------------------------------------------------

def main():

    # Load FastEmbed model
    embeddings = get_embedding_model()

    # Load existing FAISS vector store or create new one
    vector_store = load_or_create_vector_store(
        embeddings
    )

    # Initialize OpenAI
    client = get_openai_client()

    # Start interactive chatbot
    ask_questions(
        vector_store,
        client
    )


if __name__ == "__main__":

    main()
