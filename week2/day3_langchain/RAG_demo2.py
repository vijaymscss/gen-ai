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


#text loader
text_path = Path(__file__).with_name("sample.txt")
loader = TextLoader(str(text_path))
documents = loader.load()
print(f"Loaded {len(documents)} documents")
