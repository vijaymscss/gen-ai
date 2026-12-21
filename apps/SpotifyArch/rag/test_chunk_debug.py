
from app.ingestion import load_pdf_documents
from app.embeddings import split_documents


# Load original PDF pages
documents = load_pdf_documents()

print("\n========== ORIGINAL PAGE 1 ==========\n")

page_one = documents[0]

print("Original page length:", len(page_one.page_content))
print(page_one.page_content)


# Generate chunks
chunks = split_documents(documents)

print("\n========== ALL CHUNKS FROM PAGE 1 ==========\n")

for index, chunk in enumerate(chunks):

    if chunk.metadata.get("page") == 0:

        print(f"\nChunk {index + 1}")
        print("Length:", len(chunk.page_content))
        print(chunk.page_content)

        print("-" * 70)
