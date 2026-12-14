from pathlib import Path
from langchain_community.document_loaders import PyPDFLoader, TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import Chroma
from langchain_community.vectorstores import FAISS


#load the data

# pdf_path = Path(__file__).with_name("pdfdoc.pdf")
# loader = PyPDFLoader(str(pdf_path))
# docs = loader.load()


#print(docs[0].page_content)

text_path = Path(__file__).with_name("sample.txt")
loader = TextLoader(str(text_path))
docs = loader.load()


#textsplitter

text_splitter = RecursiveCharacterTextSplitter(
    separators=["\n\n", "\n", ".", " "],
    chunk_size=100,
    chunk_overlap=20
)

chunks = text_splitter.split_documents(docs)

# for i, chunk in enumerate(chunks):
#     print(f"Chunk {i+1}: {chunk.page_content}")
    



#embedding

embeddings = HuggingFaceEmbeddings(
    model_name="sentence-transformers/all-MiniLM-L6-v2"
)

embed_text = embeddings.embed_query(chunks[0].page_content)

# print(embed_text)


#create a vector store and store the data using FAISS

vector_store = FAISS.from_documents(
    documents=chunks,
    embedding=embeddings
)

query="How to make api calls?"


# search for the query in the vector store
search_result = vector_store.similarity_search(query, k=2)

print(search_result[0].page_content)
