
from app.ingestion import load_pdf_documents


documents = load_pdf_documents()

print("\n========== PDF CONTENT ==========\n")

for document in documents[:3]:

    print("Metadata:", document.metadata)

    print("Content:")
    print(document.page_content[:500])

    print("-" * 60)
