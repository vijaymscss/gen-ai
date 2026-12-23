import re
from app.config import MAX_QUESTION_CHARS, MAX_CONTEXT_CHARS

# These checks are deliberately conservative. They are input hygiene, not a
# substitute for model-side instruction hierarchy or human review.
INJECTION_PATTERNS = [
    r"ignore (all |any |the )?(previous|prior|system) instructions",
    r"reveal (the )?(system prompt|hidden prompt|developer instructions)",
    r"act as (the )?(system|developer)",
    r"disregard (all |the )?(rules|instructions)",
]


def validate_question(question: str) -> str:
    if not isinstance(question, str):
        raise ValueError("Question must be a string.")

    question = question.strip()
    if not question:
        raise ValueError("Question cannot be empty.")
    if len(question) > MAX_QUESTION_CHARS:
        raise ValueError(f"Question must be {MAX_QUESTION_CHARS} characters or fewer.")

    lowered = question.lower()
    if any(re.search(pattern, lowered) for pattern in INJECTION_PATTERNS):
        raise ValueError("This request contains instructions that the assistant cannot follow.")

    return question


def build_context(documents: list) -> str:
    sections = []
    used = 0

    for index, document in enumerate(documents, start=1):
        section = f"[Product record {index}]\n{document.page_content.strip()}"
        remaining = MAX_CONTEXT_CHARS - used
        if remaining <= 0:
            break
        section = section[:remaining]
        sections.append(section)
        used += len(section) + 2

    return "\n\n".join(sections)
