
import os
import re
from pathlib import Path
from collections import defaultdict

from dotenv import load_dotenv
from pymongo import MongoClient

from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS

from openai import OpenAI
import certifi

from rank_bm25 import BM25Okapi
from sentence_transformers import CrossEncoder

import time


# --------------------------------------------------
# Configuration
# --------------------------------------------------

load_dotenv()

MONGODB_URI = os.getenv("MONGODB_URI")
DATABASE_NAME = os.getenv("DATABASE_NAME", "mobile_store")
COLLECTION_NAME = os.getenv("COLLECTION_NAME", "mobiles")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

VECTOR_STORE_PATH = Path("vectorstore/mobile_index")

EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
RERANKER_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"
OPENAI_MODEL = "gpt-4o-mini"

# Set True once to rebuild the index from MongoDB.
# Change back to False after the new index is saved.
REBUILD_VECTOR_STORE = False

# Retrieval configuration
FAISS_TOP_K = 15
BM25_TOP_K = 15
RERANK_TOP_K = 5

RRF_CONSTANT = 60

if not OPENAI_API_KEY:
    raise ValueError("OPENAI_API_KEY is missing in your .env file")


# --------------------------------------------------
# MongoDB Connection
# --------------------------------------------------

def get_mongodb_collection():

    if not MONGODB_URI:
        raise ValueError("MONGODB_URI is missing in your .env file")

    client = MongoClient(
        MONGODB_URI,
        tls=True,
        tlsCAFile=certifi.where(),
        serverSelectionTimeoutMS=15000
    )

    # Verify MongoDB Atlas connectivity
    client.admin.command("ping")

    print("MongoDB Atlas connected successfully!")

    db = client[DATABASE_NAME]

    return client, db[COLLECTION_NAME]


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

        processor = mobile.get("processor", {})
        storage = mobile.get("storageDetails", {})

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
# Load Embedding Model
# --------------------------------------------------

def get_embedding_model():

    embeddings = HuggingFaceEmbeddings(
        model_name=EMBEDDING_MODEL,
        model_kwargs={"device": "cpu"}
    )

    print("Embedding model loaded successfully!")

    return embeddings


# --------------------------------------------------
# Create and Save FAISS Vector Store
# --------------------------------------------------

def create_vector_store(documents, embeddings):

    vector_store = FAISS.from_documents(
        documents,
        embeddings
    )

    print("FAISS vector store created successfully!")

    return vector_store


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
# Get All Documents from Existing FAISS Store
# --------------------------------------------------

def get_documents_from_vector_store(vector_store):

    documents = []

    # Retrieve document IDs stored in the FAISS index.
    for document_id in vector_store.index_to_docstore_id.values():

        document = vector_store.docstore.search(document_id)

        if isinstance(document, Document):
            documents.append(document)

    print(
        f"Loaded {len(documents)} documents from existing FAISS store"
    )

    return documents


# --------------------------------------------------
# Load Existing Vector Store or Create a New One
# --------------------------------------------------

def load_or_create_vector_store(embeddings):

    faiss_file = VECTOR_STORE_PATH / "index.faiss"
    pickle_file = VECTOR_STORE_PATH / "index.pkl"

    index_exists = (
        faiss_file.exists()
        and pickle_file.exists()
    )

    # Rebuild when explicitly requested.
    if REBUILD_VECTOR_STORE or not index_exists:

        print("\nCreating/rebuilding FAISS vector store...")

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

    # Otherwise load existing index.
    print("\nExisting FAISS vector store found.")
    print("Loading existing vector store...")

    vector_store = FAISS.load_local(
        str(VECTOR_STORE_PATH),
        embeddings,
        allow_dangerous_deserialization=True
    )

    print("FAISS vector store loaded successfully!")

    return vector_store


# --------------------------------------------------
# BM25 Keyword Search
# --------------------------------------------------

def tokenize(text):

    return re.findall(
        r"[a-z0-9]+",
        text.lower()
    )


def create_bm25_retriever(documents):

    if not documents:
        raise ValueError(
            "Cannot create BM25 retriever without documents"
        )

    tokenized_documents = [
        tokenize(document.page_content)
        for document in documents
    ]

    bm25 = BM25Okapi(tokenized_documents)

    print("BM25 retriever initialized successfully!")

    return bm25


def retrieve_with_bm25(bm25, documents, question, k=BM25_TOP_K):

    query_tokens = tokenize(question)

    scores = bm25.get_scores(query_tokens)

    ranked_indices = sorted(
        range(len(scores)),
        key=lambda index: scores[index],
        reverse=True
    )

    results = []

    for index in ranked_indices[:k]:

        if scores[index] > 0:
            results.append(documents[index])

    return results


# --------------------------------------------------
# Reciprocal Rank Fusion (RRF)
# --------------------------------------------------

def get_document_key(document):

    brand = document.metadata.get("brand", "")
    model = document.metadata.get("model", "")

    if brand and model:
        return f"{brand.lower()}::{model.lower()}"

    return document.page_content


def reciprocal_rank_fusion(
    faiss_results,
    bm25_results,
    rrf_constant=RRF_CONSTANT
):

    scores = defaultdict(float)
    document_map = {}

    # Add FAISS ranking scores.
    for rank, document in enumerate(faiss_results, start=1):

        key = get_document_key(document)

        scores[key] += 1 / (rrf_constant + rank)

        document_map[key] = document

    # Add BM25 ranking scores.
    for rank, document in enumerate(bm25_results, start=1):

        key = get_document_key(document)

        scores[key] += 1 / (rrf_constant + rank)

        document_map[key] = document

    ranked_keys = sorted(
        scores,
        key=lambda key: scores[key],
        reverse=True
    )

    fused_documents = [
        document_map[key]
        for key in ranked_keys
    ]

    print(
        f"RRF combined {len(fused_documents)} unique documents"
    )

    return fused_documents


# --------------------------------------------------
# Cross-Encoder Reranking
# --------------------------------------------------

def get_reranker():

    reranker = CrossEncoder(
        RERANKER_MODEL,
        max_length=512,
        device="cpu"
    )

    print("Cross-Encoder reranker loaded successfully!")

    return reranker


def rerank_documents(
    reranker,
    question,
    documents,
    top_k=RERANK_TOP_K
):

    if not documents:
        return []

    pairs = [
        (question, document.page_content)
        for document in documents
    ]

    scores = reranker.predict(
        pairs,
        batch_size=16,
        show_progress_bar=False
    )

    ranked_results = sorted(
        zip(documents, scores),
        key=lambda item: float(item[1]),
        reverse=True
    )

    return [
        document
        for document, score in ranked_results[:top_k]
    ]

    if not documents:
        return []

    pairs = [
        (question, document.page_content)
        for document in documents
    ]

    scores = reranker.predict(
        pairs,
        show_progress_bar=False
    )

    ranked_results = sorted(
        zip(documents, scores),
        key=lambda item: float(item[1]),
        reverse=True
    )

    reranked_documents = [
        document
        for document, score in ranked_results[:top_k]
    ]

    print(
        f"Reranking completed. Selected "
        f"{len(reranked_documents)} documents"
    )

    return reranked_documents


# --------------------------------------------------
# Hybrid Retrieval Pipeline
# --------------------------------------------------

def retrieve_documents(
    vector_store,
    bm25,
    reranker,
    documents,
    question
):

    start = time.perf_counter()

    faiss_results = vector_store.similarity_search(
        question,
        k=min(FAISS_TOP_K, len(documents))
    )

    faiss_time = time.perf_counter()

    bm25_results = retrieve_with_bm25(
        bm25,
        documents,
        question,
        k=min(BM25_TOP_K, len(documents))
    )

    bm25_time = time.perf_counter()

    combined_results = reciprocal_rank_fusion(
        faiss_results,
        bm25_results
    )

    rrf_time = time.perf_counter()

    final_results = rerank_documents(
        reranker,
        question,
        combined_results,
        top_k=RERANK_TOP_K
    )

    rerank_time = time.perf_counter()

    print("\n--- Retrieval Performance ---")
    print(f"FAISS:       {faiss_time - start:.3f}s")
    print(f"BM25:        {bm25_time - faiss_time:.3f}s")
    print(f"RRF:         {rrf_time - bm25_time:.3f}s")
    print(f"Reranking:   {rerank_time - rrf_time:.3f}s")
    print(f"Total:       {rerank_time - start:.3f}s")

    return final_results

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
# Generate Answer using OpenAI
# --------------------------------------------------


def generate_answer(
    client,
    question,
    documents
):

    import time

    if not documents:
        return (
            "I couldn't find relevant information "
            "in the mobile database."
        )

    # Use only the top 5 reranked documents
    context = "\n\n".join(
        document.page_content
        for document in documents[:5]
    )

    prompt = f"""
You are a precise mobile phone product assistant.

Answer the user's question using ONLY the provided context.

Rules:
- Never invent specifications or prices.
- Do not use external knowledge.
- Answer directly and concisely.
- For comparison questions, use a comparison table.
- For multiple matching phones, list model names and
  their relevant specifications.
- If the information is unavailable in the context,
  explicitly mention that.
- Do not claim that a phone matches a condition unless
  its specifications support that conclusion.

Context:
{context}

User Question:
{question}

Provide the answer:
"""

    start_time = time.perf_counter()

    response = client.chat.completions.create(
        model=OPENAI_MODEL,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a factual mobile phone assistant. "
                    "Use only the supplied product data."
                )
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0,
        max_tokens=500
    )

    generation_time = time.perf_counter() - start_time

    print(
        f"\nOpenAI generation time: {generation_time:.2f} seconds"
    )

    return response.choices[0].message.content


# --------------------------------------------------
# Interactive Question Loop
# --------------------------------------------------

def ask_questions(
    vector_store,
    bm25,
    reranker,
    documents,
    client
):

    print("\n------------------------------------")
    print(" Mobile Store Hybrid RAG Assistant")
    print("------------------------------------")
    print("FAISS + BM25 + Cross-Encoder")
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

            # Retrieve relevant documents.
            relevant_documents = retrieve_documents(
                vector_store,
                bm25,
                reranker,
                documents,
                question
            )

            # Generate answer.
            answer = generate_answer(
                client,
                question,
                relevant_documents
            )

            print("\nAI:", answer)

        except Exception as error:

            print(
                f"\nError while processing question: {error}"
            )


# --------------------------------------------------
# Main
# --------------------------------------------------

def main():

    # 1. Load embedding model.
    embeddings = get_embedding_model()

    # 2. Load existing FAISS or create a new one.
    vector_store = load_or_create_vector_store(
        embeddings
    )

    # 3. Get documents from FAISS.
    # No MongoDB extraction is needed when the index exists.
    documents = get_documents_from_vector_store(
        vector_store
    )

    if not documents:
        raise ValueError(
            "No documents found in the vector store"
        )

    # 4. Initialize BM25 using FAISS documents.
    bm25 = create_bm25_retriever(
        documents
    )

    # 5. Load Cross-Encoder reranker.
    reranker = get_reranker()

    # 6. Initialize OpenAI.
    client = get_openai_client()

    # 7. Start interactive question loop.
    ask_questions(
        vector_store,
        bm25,
        reranker,
        documents,
        client
    )


if __name__ == "__main__":
    main()
