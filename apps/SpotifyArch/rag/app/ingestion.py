
from pathlib import Path
from langchain_community.document_loaders import PyPDFLoader


# Resolve project directories
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"


def load_pdf_documents():
    """
    Load all PDF documents from the data directory.
    Returns a list of LangChain Document objects.
    """

    documents = []

    pdf_files = list(DATA_DIR.glob("*.pdf"))

    if not pdf_files:
        raise FileNotFoundError(
            f"No PDF files found in {DATA_DIR}"
        )

    for pdf_file in pdf_files:

        print(f"Loading PDF: {pdf_file.name}")

        loader = PyPDFLoader(str(pdf_file))

        pdf_documents = loader.load()

        documents.extend(pdf_documents)

        print(
            f"Extracted {len(pdf_documents)} pages "
            f"from {pdf_file.name}"
        )

    print(f"Total pages extracted: {len(documents)}")

    return documents
