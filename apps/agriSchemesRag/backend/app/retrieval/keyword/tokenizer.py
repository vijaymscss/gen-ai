
import re
import unicodedata


class BM25Tokenizer:
    """
    Unicode-aware tokenizer for BM25 keyword retrieval.

    Preserves:
    - Scheme names
    - Hyphenated terms
    - Numbers
    - Percentages
    - Unicode agricultural terminology
    """

    TOKEN_PATTERN = re.compile(
        r"[^\W_]+(?:[-/][^\W_]+)*%?",
        flags=re.UNICODE,
    )

    def tokenize(self, text: str) -> list[str]:

        if not text:
            return []

        # Normalize Unicode.
        text = unicodedata.normalize("NFC", text)

        # Convert to lowercase.
        text = text.lower()

        # Extract Unicode-aware tokens.
        raw_tokens = self.TOKEN_PATTERN.findall(text)

        tokens = []

        for token in raw_tokens:

            if not token:
                continue

            # Preserve compound terms.
            tokens.append(token)

            # Also index individual components.
            if "-" in token or "/" in token:

                components = re.split(
                    r"[-/]",
                    token,
                )

                tokens.extend(
                    component
                    for component in components
                    if component
                )

        return tokens
