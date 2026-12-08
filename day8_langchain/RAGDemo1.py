from pathlib import Path
from langchain_community.document_loaders import TextLoader, PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from openai import OpenAI
from langsmith.wrappers import wrap_openai
from dotenv import load_dotenv
import os


load_dotenv()


def invokeAPI(context_,query_):
    API_KEY = os.getenv("OPENAPIKEY")
    if not API_KEY:
        raise RuntimeError("OPENAPIKEY not found in .env or environment")
    else:
        print("\nInvoking LLM \n")
        prompt = "use ONLY this text: \n\n" + context_ + "\n\n for the query: " + query_

        client = wrap_openai(OpenAI(api_key=API_KEY))
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}]
        )
        print(f"\n\n\nGenerated response: \n{response.choices[0].message.content}")



#text loader
# text_path = Path(__file__).with_name("sample.txt")
# loader = TextLoader(str(text_path))
# documents = loader.load()
#print(f"Loaded {len(documents)} documents")

#pdf loader
pdf_path = Path(__file__).with_name("electronics_inventory.pdf")
loader = PyPDFLoader(str(pdf_path))
documents = loader.load()
print(f"Loaded {len(documents)} documents")


#doc splitter
text_splitter = RecursiveCharacterTextSplitter(
    separators=["\n\n", "\n", ".", " "],chunk_size=200, chunk_overlap=40)
chunks = text_splitter.split_documents(documents)
#print(f"Split into {len(chunks)} chunks")

#embeddings
embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
embeddings_chunks = embeddings.embed_documents([chunk.page_content for chunk in chunks])
# for i, chunk in enumerate(embeddings_chunks):
#     print(i, chunk)


#vector store
vectorstore = FAISS.from_documents(chunks, embeddings)
print("Vector store created")


query="give me smart phone details and price?"


# search for the query in the vector store
search_result = vectorstore.similarity_search(query, k=2)

# context = "\n\n".join([chunk.page_content for chunk in search_result])
# print(f"\n\n\nContext: {context}")

# search_result = vectorstore.similarity_search_with_score(query, k=2)

# THRESHOLD = 1.0

# relevant_chunks = [
#     doc for doc, score in search_result
#     if score <= THRESHOLD
# ]

# if not relevant_chunks:
#     print("Data not found in the provided documents.")
# else:
#     context = "\n\n".join(
#         [doc.page_content for doc in relevant_chunks]
#     )
#     invokeAPI(context,query)


#search results without threshold
search_result = vectorstore.similarity_search(query, k=2)
context = "\n\n".join([chunk.page_content for chunk in search_result])
print(f"\n\n\nContext: {context}")
# invokeAPI(context,query)



