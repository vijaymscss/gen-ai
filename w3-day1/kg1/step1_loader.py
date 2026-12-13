from pathlib import Path
from pypdf import PdfReader
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

def load_and_chunk_pdf(file_path: str, chunk_size: int = 800, chunk_overlap: int = 100):
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"PDF not found at: {path.resolve()}")

    # 1. Read PDF pages directly with pypdf
    reader = PdfReader(str(path))
    raw_docs = []
    for page_idx, page in enumerate(reader.pages):
        text = page.extract_text() or ""
        raw_docs.append(
            Document(
                page_content=text,
                metadata={"source": str(path), "source_file": path.name, "page": page_idx},
            )
        )

    # 2. Split into chunks
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    chunks = splitter.split_documents(raw_docs)

    # 3. Assign metadata for downstream graph storage
    for idx, chunk in enumerate(chunks):
        chunk.metadata["chunk_id"] = f"{path.stem}_chunk_{idx}"

    return chunks

if __name__ == "__main__":
    pdf_path = Path(__file__).resolve().parent / "data" / "samplePdf.pdf"
    chunks = load_and_chunk_pdf(str(pdf_path))

    print(f"Loaded {len(chunks)} chunk(s) from {pdf_path}\n")
    for c in chunks:
        print(f"Chunk ID : {c.metadata['chunk_id']}")
        print(f"Page     : {c.metadata.get('page', 0) + 1}")
        print(f"Content  : {c.page_content}\n")