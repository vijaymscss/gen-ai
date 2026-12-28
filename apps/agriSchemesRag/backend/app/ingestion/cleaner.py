
import re
import unicodedata


class MarkdownCleaner:
    """
    Cleans scraped Markdown while preserving
    meaningful document structure.
    """

    @staticmethod
    def clean(text: str) -> str:

        if not text:
            return ""

        # Normalize Unicode characters.
        text = unicodedata.normalize("NFC", text)

        # Normalize line endings.
        text = text.replace("\r\n", "\n")
        text = text.replace("\r", "\n")

        # Remove HTML comments.
        text = re.sub(
            r"<!--.*?-->",
            "",
            text,
            flags=re.DOTALL,
        )

        # Remove invisible characters.
        text = re.sub(
            r"[\u200b\u200c\u200d\ufeff]",
            "",
            text,
        )

        # Normalize non-breaking spaces.
        text = text.replace("\xa0", " ")

        # Remove trailing whitespace.
        text = re.sub(
            r"[ \t]+$",
            "",
            text,
            flags=re.MULTILINE,
        )

        # Normalize excessive blank lines.
        text = re.sub(
            r"\n{3,}",
            "\n\n",
            text,
        )

        # Remove whitespace around document boundaries.
        text = text.strip()

        return text
