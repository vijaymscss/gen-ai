#extract text from pdf file in the data directory 
#placed 6 pdfs for this project in ./src/data directory using PyPDFLoader


# from pathlib import Path
# from langchain_community.document_loaders import PyPDFLoader

# data_dir = Path(__file__).resolve().parent.parent/"data"



# extracted_dir = data_dir / "extractedData"
# extracted_dir.mkdir(exist_ok=True)

# for pdf_path in data_dir.glob("*.pdf"):
#     txt_path = extracted_dir / pdf_path.with_suffix(".txt").name
#     if txt_path.exists():
#         continue
#     loader = PyPDFLoader(str(pdf_path))
#     docs = loader.load()
#     text = "\n".join(doc.page_content for doc in docs)
#     txt_path.write_text(text, encoding="utf-8")
         

# print("PDFs extracted successfully")





from pathlib import Path
import logging

from langchain_community.document_loaders import PyPDFLoader


#directory
data_dir = Path(__file__).resolve().parent.parent / "data"

# Logging configuration
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger(__name__)


# Extracted text directory
extracted_dir = data_dir / "extractedData"
extracted_dir.mkdir(exist_ok=True)


def extract_pdf_text(pdf_path):

    try:
        txt_path = extracted_dir / pdf_path.with_suffix(".txt").name

        if txt_path.exists():
            logger.info(f"Skipping already extracted file: {pdf_path.name}")
            return True

        loader = PyPDFLoader(str(pdf_path))
        docs = loader.load()

        pages = [
            f"--- PAGE {doc.metadata.get('page', i) + 1} ---\n{doc.page_content}"
            for i, doc in enumerate(docs)
        ]
        text = "\n\n".join(pages)

        txt_path.write_text(text, encoding="utf-8")

        logger.info(f"Successfully extracted: {pdf_path.name}")

        return True

    except Exception:
        logger.exception(f"Failed to extract: {pdf_path.name}")
        return False


def main():

    try:
        pdf_files = list(data_dir.glob("*.pdf"))

        if not pdf_files:
            logger.warning("No PDF files found.")
            return

        success_count = 0
        failed_count = 0

        for pdf_path in pdf_files:

            if extract_pdf_text(pdf_path):
                success_count += 1
            else:
                failed_count += 1

        logger.info("--------------------------------")
        logger.info(f"Total PDFs: {len(pdf_files)}")
        logger.info(f"Successful: {success_count}")
        logger.info(f"Failed: {failed_count}")
        logger.info("--------------------------------")

    except Exception:
        logger.exception("PDF extraction process failed.")


if __name__ == "__main__":
    main()


