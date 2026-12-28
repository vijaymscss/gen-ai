
import hashlib
import json
import re

from datetime import datetime, timezone
from pathlib import Path

from app.ingestion.cleaner import MarkdownCleaner


class DataNormalizer:
    """
    Converts cleaned scraped Markdown into
    structured section-level records.
    """

    SECTIONS = {
        "sls": {
            "title": "State Level Schemes",
            "url": (
                "https://agritech.tnau.ac.in/"
                "expert_system/paddy/Schemes.html#sls"
            ),
        },
        "cs": {
            "title": "Central Schemes",
            "url": (
                "https://agritech.tnau.ac.in/"
                "expert_system/paddy/Schemes.html#cs"
            ),
        },
    }

    @staticmethod
    def generate_hash(content: str) -> str:

        return hashlib.sha256(
            content.encode("utf-8")
        ).hexdigest()

    @staticmethod
    def generate_document_id(
        section_id: str,
        content_hash: str,
    ) -> str:

        return f"tnau-{section_id}-{content_hash[:16]}"

    @staticmethod
    def extract_scraped_at(text: str) -> str:

        match = re.search(
            r"Scraped At:\s*(.+)",
            text,
            re.IGNORECASE,
        )

        if match:
            return match.group(1).strip()

        return "Unknown"

    def extract_sections(self, markdown: str) -> dict:

        section_positions = {}

        for section_id, metadata in self.SECTIONS.items():

            title = re.escape(metadata["title"])

            pattern = re.compile(
                rf"^#\s+{title}\s*$",
                re.MULTILINE,
            )

            match = pattern.search(markdown)

            if not match:
                raise ValueError(
                    f"Missing section: {metadata['title']}"
                )

            section_positions[section_id] = match.start()

        ordered_sections = sorted(
            section_positions.items(),
            key=lambda item: item[1],
        )

        extracted = {}

        for index, (section_id, start) in enumerate(
            ordered_sections
        ):

            end = (
                ordered_sections[index + 1][1]
                if index + 1 < len(ordered_sections)
                else len(markdown)
            )

            section_content = markdown[start:end]

            # Remove the section heading itself.
            section_content = re.sub(
                r"^#\s+.*?\n",
                "",
                section_content,
                count=1,
            )

            extracted[section_id] = (
                MarkdownCleaner.clean(section_content)
            )

        return extracted

    def normalize(self, source_file: Path):

        if not source_file.exists():
            raise FileNotFoundError(
                f"Source file not found: {source_file}"
            )

        raw_markdown = source_file.read_text(
            encoding="utf-8"
        )

        scraped_at = self.extract_scraped_at(
            raw_markdown
        )

        cleaned_markdown = MarkdownCleaner.clean(
            raw_markdown
        )

        sections = self.extract_sections(
            cleaned_markdown
        )

        records = []

        for section_id, content in sections.items():

            if len(content) < 100:
                raise ValueError(
                    f"Insufficient content in {section_id}"
                )

            content_hash = self.generate_hash(content)

            metadata = self.SECTIONS[section_id]

            record = {
                "document_id": self.generate_document_id(
                    section_id,
                    content_hash,
                ),
                "section_id": section_id,
                "section_title": metadata["title"],
                "source_url": metadata["url"],
                "scraped_at": scraped_at,
                "content_hash": content_hash,
                "content": content,
            }

            records.append(record)

        return cleaned_markdown, records

    @staticmethod
    def save_records(records: list, output_file: Path):

        output_file.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        with output_file.open(
            "w",
            encoding="utf-8",
        ) as file:

            for record in records:

                file.write(
                    json.dumps(
                        record,
                        ensure_ascii=False,
                    )
                    + "\n"
                )

    @staticmethod
    def save_markdown(content: str, output_file: Path):

        output_file.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        output_file.write_text(
            content,
            encoding="utf-8",
        )
