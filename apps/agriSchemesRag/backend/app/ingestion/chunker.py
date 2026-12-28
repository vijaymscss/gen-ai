
import hashlib

from langchain_core.documents import Document
from langchain_text_splitters import (
    MarkdownHeaderTextSplitter,
    RecursiveCharacterTextSplitter,
)


class DocumentChunker:
    """
    Creates canonical, metadata-rich document chunks
    for Vector RAG, BM25 and Knowledge Graph RAG.
    """

    def __init__(
        self,
        chunk_size: int = 1000,
        chunk_overlap: int = 150,
    ):

        if chunk_size <= 0:
            raise ValueError("chunk_size must be positive")

        if chunk_overlap < 0 or chunk_overlap >= chunk_size:
            raise ValueError(
                "chunk_overlap must be smaller than chunk_size"
            )

        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

        # Stage 1: Markdown heading-aware splitting.
        self.header_splitter = MarkdownHeaderTextSplitter(
            headers_to_split_on=[
                ("#", "header_1"),
                ("##", "header_2"),
                ("###", "header_3"),
            ],
            strip_headers=False,
        )

        # Stage 2: Recursive character splitting.
        self.recursive_splitter = (
            RecursiveCharacterTextSplitter(
                chunk_size=chunk_size,
                chunk_overlap=chunk_overlap,
                separators=[
                    "\n\n",
                    "\n",
                    ". ",
                    " ",
                    "",
                ],
                length_function=len,
                add_start_index=True,
            )
        )


    @staticmethod
    def generate_chunk_id(
        document_id: str,
        content: str,
        heading_path: str,
        chunk_index: int,
        start_index: int,
    ) -> str:
        """
        Generate a deterministic, position-aware chunk ID.
        """

        fingerprint = (
            f"{document_id}|"
            f"{heading_path}|"
            f"{start_index}|"
            f"{chunk_index}|"
            f"{content}"
        )

        digest = hashlib.sha256(
            fingerprint.encode("utf-8")
        ).hexdigest()

        return f"chunk-{digest[:20]}"

    @staticmethod
    def build_heading_path(metadata: dict) -> str:
        """
        Build hierarchical heading context.
        """

        headings = [
            metadata.get("header_1"),
            metadata.get("header_2"),
            metadata.get("header_3"),
        ]

        return " > ".join(
            heading for heading in headings if heading
        )

    def chunk_document(self, record: dict) -> list[dict]:
        """
        Convert one normalized document into chunks.
        """

        document_id = record["document_id"]

        content = record["content"]

        # Stage 1: Split by Markdown headings.
        header_documents = self.header_splitter.split_text(
            content
        )

        chunks = []

        # Stage 2: Split each heading section recursively.
        for header_document in header_documents:

            heading_metadata = header_document.metadata

            heading_path = self.build_heading_path(
                heading_metadata
            )

            source_document = Document(
                page_content=header_document.page_content,
                metadata={
                    "document_id": document_id,
                    "section_id": record["section_id"],
                    "section_title": record["section_title"],
                    "source_url": record["source_url"],
                    "scraped_at": record["scraped_at"],
                    "content_hash": record["content_hash"],
                    "heading_path": heading_path,
                },
            )

            split_documents = (
                self.recursive_splitter.split_documents(
                    [source_document]
                )
            )

            for split_document in split_documents:

                chunk_content = (
                    split_document.page_content.strip()
                )

                if not chunk_content:
                    continue

                metadata = split_document.metadata

                chunk_index = len(chunks)

                start_index = metadata.get("start_index", 0)

                chunk_id = self.generate_chunk_id(
                    document_id=document_id,
                    content=chunk_content,
                    heading_path=metadata["heading_path"],
                    chunk_index=chunk_index,
                    start_index=start_index,
)

                chunk = {
                    "chunk_id": chunk_id,
                    "document_id": document_id,
                    "section_id": record["section_id"],
                    "section_title": record["section_title"],
                    "heading_path": metadata["heading_path"],
                    "source_url": record["source_url"],
                    "scraped_at": record["scraped_at"],
                    "content_hash": record["content_hash"],
                    "chunk_index": chunk_index,
                    "start_index": start_index,
                    "chunk_size": len(chunk_content),
                    "content": chunk_content,
                }

                chunks.append(chunk)

        return chunks

    def chunk_records(
        self,
        records: list[dict],
    ) -> list[dict]:
        """
        Process all normalized records.
        """

        all_chunks = []

        for record in records:

            document_chunks = self.chunk_document(record)

            all_chunks.extend(document_chunks)

        return all_chunks
