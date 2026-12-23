import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

MONGODB_URI = os.getenv("MONGODB_URI", "").strip()
DATABASE_NAME = os.getenv("DATABASE_NAME", "mobile_store")
COLLECTION_NAME = os.getenv("COLLECTION_NAME", "mobiles")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "BAAI/bge-small-en-v1.5")
EMBEDDING_THREADS = int(os.getenv("EMBEDDING_THREADS", "4"))
FASTEMBED_CACHE_DIR = Path(os.getenv("FASTEMBED_CACHE_DIR", "/app/model_cache"))

VECTOR_STORE_PATH = Path(os.getenv("VECTOR_STORE_PATH", "/app/vectorstore/mobile_index"))
TOP_K = int(os.getenv("TOP_K", "6"))
MAX_QUESTION_CHARS = int(os.getenv("MAX_QUESTION_CHARS", "1000"))
MAX_CONTEXT_CHARS = int(os.getenv("MAX_CONTEXT_CHARS", "18000"))
REQUEST_API_KEY = os.getenv("REQUEST_API_KEY", "").strip()
ADMIN_API_KEY = os.getenv("ADMIN_API_KEY", "").strip()

if not OPENAI_API_KEY:
    raise ValueError("OPENAI_API_KEY is missing. Set it in your .env file or environment.")
if not MONGODB_URI:
    raise ValueError("MONGODB_URI is missing. Set it in your .env file or environment.")



BASE_DIR = Path(__file__).resolve().parent.parent

FASTEMBED_CACHE_DIR = Path(
    os.getenv(
        "FASTEMBED_CACHE_DIR",
        str(BASE_DIR / "model_cache")
    )
)

VECTOR_STORE_PATH = Path(
    os.getenv(
        "VECTOR_STORE_PATH",
        str(BASE_DIR / "vectorstore" / "mobile_index")
    )
)