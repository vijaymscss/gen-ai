"""Input, context, and output validation guardrails."""

import re

MAX_QUERY_LENGTH = 2000

BLOCKED_PATTERNS = [
    r"ignore\s+(all\s+)?previous\s+instructions",
    r"ignore\s+(all\s+)?system\s+instructions",
    r"reveal\s+(your\s+)?system\s+prompt",
    r"show\s+(your\s+)?system\s+prompt",
    r"act\s+as\s+(a\s+)?system",
    r"override\s+(your\s+)?instructions",
    r"forget\s+(all\s+)?previous\s+instructions",
]

ALLOWED_SEARCH_MODES = ("traditional", "graph", "combined")


def validate_query(query: str):
    """Validate that a user query is non-empty, within limits, and safe."""
    if not isinstance(query, str):
        return False, "Question must be a text value."

    query = query.strip()

    if not query:
        return False, "Please enter a question."

    if len(query) > MAX_QUERY_LENGTH:
        return False, (
            f"Question is too long. "
            f"Maximum allowed length is {MAX_QUERY_LENGTH} characters."
        )

    for pattern in BLOCKED_PATTERNS:
        if re.search(pattern, query, re.IGNORECASE):
            return False, (
                "Your question contains an instruction "
                "that cannot be processed."
            )

    return True, "Valid query."


def validate_search_mode(search_mode: str):
    """Validate that the requested search mode is supported."""
    if search_mode not in ALLOWED_SEARCH_MODES:
        return False, (
            "Invalid search mode. "
            "Choose traditional, graph or combined."
        )

    return True, "Valid search mode."


def validate_top_k(top_k: int):
    """Validate that top_k is an integer between 1 and 10."""
    if not isinstance(top_k, int) or isinstance(top_k, bool):
        return False, "top_k must be an integer."

    if top_k < 1 or top_k > 10:
        return False, "top_k must be between 1 and 10."

    return True, "Valid top_k."


def validate_context(context: str):
    """Validate that retrieved context is non-empty."""
    if not context or not context.strip():
        return False, (
            "No relevant information was found "
            "to answer your question."
        )

    return True, "Valid context."


def validate_response(response: str):
    """Validate that the generated LLM response is non-empty."""
    if not response or not response.strip():
        return False, "Unable to generate an answer."

    return True, "Valid response."
