# import logging
# import re
# import unicodedata
# from pathlib import Path
# from typing import List, Optional

# from langchain_core.documents import Document
# from langchain_huggingface import HuggingFaceEmbeddings
# from langchain_text_splitters import RecursiveCharacterTextSplitter

# # Set up logging
# logging.basicConfig(
#     level=logging.INFO,
#     format="%(asctime)s - %(levelname)s - %(message)s",
# )
# logger = logging.getLogger(__name__)


# # ==============================================================================
# # 1. Text Preprocessing
# # ==============================================================================
# def preprocess_text(text: str) -> str:
#     """
#     Preprocess extracted text:
#     - Normalize extracted text (Unicode NFKC normalization, unify line endings)
#     - Remove unwanted characters (control characters, non-printable chars)
#     - Remove unnecessary whitespace (collapse spaces/tabs, limit blank lines)
#     """
#     if not text:
#         return ""

#     # Normalize Unicode characters (e.g., ligatures, full-width chars) and line endings
#     text = unicodedata.normalize("NFKC", text)
#     text = text.replace("\r\n", "\n").replace("\r", "\n")

#     # Remove unwanted control / non-printable characters (keep \n and \t)
#     text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]", "", text)

#     # Collapse multiple spaces or tabs into a single space
#     text = re.sub(r"[ \t]+", " ", text)

#     # Strip trailing whitespace on each line
#     text = "\n".join(line.strip() for line in text.split("\n"))

#     # Collapse 3 or more consecutive newlines into 2 newlines
#     text = re.sub(r"\n{3,}", "\n\n", text)

#     return text.strip()


# # ==============================================================================
# # 2. Document Chunking
# # ==============================================================================
# def chunk_documents(
#     documents: List[Document],
#     chunk_size: int = 200,
#     chunk_overlap: int = 50,
# ) -> List[Document]:
#     """
#     Split documents into chunks while preserving and enriching metadata.
#     """
#     text_splitter = RecursiveCharacterTextSplitter(
#         separators=["\n\n", "\n", ". ", " ", ""],
#         chunk_size=chunk_size,
#         chunk_overlap=chunk_overlap,
#         length_function=len,
#     )

#     chunks = text_splitter.split_documents(documents)

#     # Enrich metadata with chunk index while preserving existing metadata
#     for idx, chunk in enumerate(chunks):
#         chunk.metadata["chunk_index"] = idx

#     logger.info(
#         "Created %d chunks (chunk_size=%d, chunk_overlap=%d)",
#         len(chunks),
#         chunk_size,
#         chunk_overlap,
#     )
#     return chunks


# # ==============================================================================
# # 3. Embedding Generation
# # ==============================================================================
# def get_embedding_model(
#     model_name: str = "sentence-transformers/all-MiniLM-L6-v2",
# ) -> HuggingFaceEmbeddings:
#     """Initialize and return the HuggingFace embedding model."""
#     logger.info("Loading embedding model: %s", model_name)
#     return HuggingFaceEmbeddings(model_name=model_name)


# def generate_embeddings(
#     chunks: List[Document],
#     embeddings_model: Optional[HuggingFaceEmbeddings] = None,
# ) -> List[List[float]]:
#     """Generate vector embeddings for a list of document chunks."""
#     if not chunks:
#         logger.warning("No chunks provided for embedding generation.")
#         return []

#     if embeddings_model is None:
#         embeddings_model = get_embedding_model()

#     texts = [chunk.page_content for chunk in chunks]
#     vectors = embeddings_model.embed_documents(texts)
#     logger.info("Generated %d embeddings (dim=%d)", len(vectors), len(vectors[0]))
#     return vectors


# def load_and_process_directory(
#     data_dir: Path,
#     chunk_size: int = 200,
#     chunk_overlap: int = 30,
# ) -> tuple[List[Document], List[List[float]]]:
#     """Load .txt files from a directory, preprocess, chunk, and embed them."""
#     documents: List[Document] = []

#     for txt_file in sorted(data_dir.glob("*.txt")):
#         raw_text = txt_file.read_text(encoding="utf-8", errors="ignore")
#         cleaned_text = preprocess_text(raw_text)
#         if cleaned_text:
#             documents.append(
#                 Document(
#                     page_content=cleaned_text,
#                     metadata={
#                         "source": str(txt_file),
#                         "filename": txt_file.name,
#                     },
#                 )
#             )

#     logger.info("Loaded and preprocessed %d documents from %s", len(documents), data_dir)
#     chunks = chunk_documents(documents, chunk_size=chunk_size, chunk_overlap=chunk_overlap)
#     vectors = generate_embeddings(chunks, embeddings_model=embeddings_model)
#     return chunks, vectors


# if __name__ == "__main__":
#     extracted_dir = Path(__file__).resolve().parents[1] / "data" / "extractedData"
#     chunks, vectors = load_and_process_directory(extracted_dir)
#     if chunks:
#         logger.info("Sample chunk metadata: %s", chunks[0].metadata)
#         logger.info("Sample chunk preview: %s", chunks[0].page_content[:120])




import logging
import re
import unicodedata
from collections import defaultdict
from pathlib import Path
from typing import List, Optional

from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter


# ==============================================================================
# Logging Configuration
# ==============================================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)

logger = logging.getLogger(__name__)


# ==============================================================================
# 1. Text Preprocessing
# ==============================================================================

def preprocess_text(text: str) -> str:
    """
    Preprocess extracted text:
    - Normalize Unicode characters
    - Unify line endings
    - Remove unwanted control characters
    - Remove unnecessary whitespace
    """

    if not text:
        return ""

    text = unicodedata.normalize("NFKC", text)

    text = text.replace("\r\n", "\n").replace("\r", "\n")

    # Remove unwanted control characters
    text = re.sub(
        r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]",
        "",
        text
    )

    # Collapse multiple spaces and tabs
    text = re.sub(r"[ \t]+", " ", text)

    # Strip trailing whitespace
    text = "\n".join(line.strip() for line in text.split("\n"))

    # Collapse excessive newlines
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


# ==============================================================================
# 2. Document Chunking
# ==============================================================================

def chunk_documents(
    documents: List[Document],
    chunk_size: int = 1000,
    chunk_overlap: int = 150,
) -> List[Document]:

    """
    Split documents into chunks while preserving metadata.
    Add document-specific chunk indexes.
    """

    text_splitter = RecursiveCharacterTextSplitter(
        separators=["\n\n", "\n", ". ", " ", ""],
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        length_function=len,
    )

    chunks = text_splitter.split_documents(documents)

    # Document-specific chunk indexing
    chunk_counts = defaultdict(int)

    for chunk in chunks:

        source = chunk.metadata.get("source", "unknown")

        chunk.metadata["chunk_index"] = chunk_counts[source]

        chunk_counts[source] += 1

    logger.info(
        "Created %d chunks (chunk_size=%d, chunk_overlap=%d)",
        len(chunks),
        chunk_size,
        chunk_overlap,
    )

    return chunks


# ==============================================================================
# 3. Embedding Generation
# ==============================================================================

def get_embedding_model(
    model_name: str = "sentence-transformers/all-MiniLM-L6-v2",
) -> HuggingFaceEmbeddings:

    """Initialize and return the HuggingFace embedding model."""

    logger.info("Loading embedding model: %s", model_name)

    return HuggingFaceEmbeddings(
        model_name=model_name
    )


def generate_embeddings(
    chunks: List[Document],
    embeddings_model: Optional[HuggingFaceEmbeddings] = None,
) -> List[List[float]]:

    """Generate vector embeddings for document chunks."""

    if not chunks:
        logger.warning("No chunks provided for embedding generation.")
        return []

    try:

        if embeddings_model is None:
            embeddings_model = get_embedding_model()

        texts = [chunk.page_content for chunk in chunks]

        vectors = embeddings_model.embed_documents(texts)

        logger.info(
            "Generated %d embeddings (dim=%d)",
            len(vectors),
            len(vectors[0])
        )

        return vectors

    except Exception:
        logger.exception("Embedding generation failed")
        return []


# ==============================================================================
# 4. Load, Preprocess, Chunk and Generate Embeddings
# ==============================================================================

def load_and_process_directory(
    data_dir: Path,
    chunk_size: int = 1000,
    chunk_overlap: int = 150,
    embeddings_model: Optional[HuggingFaceEmbeddings] = None,
) -> tuple[List[Document], List[List[float]]]:

    """
    Load TXT files, preprocess, chunk and generate embeddings.
    """

    documents: List[Document] = []

    for txt_file in sorted(data_dir.glob("*.txt")):

        try:

            raw_text = txt_file.read_text(
                encoding="utf-8",
                errors="ignore"
            )

            page_sections = re.split(r"--- PAGE (\d+) ---\n?", raw_text)
            if len(page_sections) > 1:
                for i in range(1, len(page_sections), 2):
                    page_num = int(page_sections[i])
                    cleaned_text = preprocess_text(page_sections[i + 1])
                    if cleaned_text:
                        documents.append(
                            Document(
                                page_content=cleaned_text,
                                metadata={
                                    "source": f"{txt_file.stem}.pdf",
                                    "filename": txt_file.name,
                                    "file_type": "pdf",
                                    "page": page_num,
                                },
                            )
                        )
            else:
                cleaned_text = preprocess_text(raw_text)
                if cleaned_text:
                    documents.append(
                        Document(
                            page_content=cleaned_text,
                            metadata={
                                "source": f"{txt_file.stem}.pdf",
                                "filename": txt_file.name,
                                "file_type": "pdf",
                            },
                        )
                    )

            logger.info("Processed document: %s", txt_file.name)

        except Exception:
            logger.exception(
                "Failed to process document: %s",
                txt_file.name
            )

    logger.info(
        "Loaded and preprocessed %d documents from %s",
        len(documents),
        data_dir
    )

    chunks = chunk_documents(
        documents,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap
    )

    vectors = generate_embeddings(chunks, embeddings_model=embeddings_model)

    return chunks, vectors


# ==============================================================================
# 5. Main Execution
# ==============================================================================

def main():

    extracted_dir = (
        Path(__file__).resolve().parents[1]
        / "data"
        / "extractedData"
    )

    try:

        chunks, vectors = load_and_process_directory(extracted_dir)

        if chunks and vectors:

            logger.info("--------------------------------")
            logger.info("Total chunks: %d", len(chunks))
            logger.info("Total embeddings: %d", len(vectors))
            logger.info("Embedding dimensions: %d", len(vectors[0]))
            logger.info("--------------------------------")

            logger.info(
                "Sample chunk metadata: %s",
                chunks[0].metadata
            )

            logger.info(
                "Sample chunk preview: %s",
                chunks[0].page_content[:120]
            )

        else:
            logger.warning("No chunks or embeddings generated.")

    except Exception:
        logger.exception("Document processing pipeline failed.")


if __name__ == "__main__":
    main()
