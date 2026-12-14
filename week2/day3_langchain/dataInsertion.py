#create a sample text file

# text = """
# This is a sample text file.
# It contains some text data.
# We will use this file to demonstrate document loading and text splitting.
# """

# with open("sample.txt", "w") as f:
#     f.write(text)
    
# print("Sample file created successfully.")



#RAG step 1: load data
#text file
# from langchain_community.document_loaders import TextLoader

# loader = TextLoader("sample.txt")
# docs = loader.load()

# print(docs[0].page_content)


#pdf file
from pathlib import Path
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter

pdf_path = Path(__file__).with_name("pdfdoc.pdf")
loader = PyPDFLoader(str(pdf_path))
docs = loader.load()

# print(docs[0].page_content)

#RAG Step2: textsplitter

text_splitter = RecursiveCharacterTextSplitter(
    separators=["\n\n", "\n", ".", " "],
    chunk_size=100,
    chunk_overlap=20
)


chunks = text_splitter.split_documents(docs)

print(len(chunks))
for i, chunk in enumerate(chunks):
    print(f"Chunk {i+1}: {chunk.page_content}")