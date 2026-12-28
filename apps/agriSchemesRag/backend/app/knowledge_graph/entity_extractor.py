import json
import logging
import os

from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)


class EntityExtractor:

    def __init__(self):

        api_key = os.getenv("OPENAI_API_KEY")

        if not api_key:
            raise ValueError("OPENAI_API_KEY is missing")

        self.model = os.getenv(
            "OPENAI_MODEL",
            "gpt-4.1-mini"
        )

        self.client = OpenAI(api_key=api_key)

    def extract(self, chunk: dict) -> dict:

        chunk_id = chunk["chunk_id"]
        content = chunk["content"]

        system_prompt = """
You are an expert agricultural knowledge graph extraction system.

Extract entities and relationships strictly from the supplied content.

ENTITY TYPES:
- SCHEME
- CROP
- BENEFIT
- DEPARTMENT
- LOCATION
- ELIGIBILITY
- AUTHORITY
- DOCUMENT

ALLOWED RELATIONSHIP TYPES:
- INCLUDES
- APPLICABLE_TO
- SUPPORTS_CROP
- PROVIDES_BENEFIT
- HAS_ELIGIBILITY
- IMPLEMENTED_BY
- ADMINISTERED_BY
- LOCATED_IN
- REQUIRES_DOCUMENT
- CONTACTED_AT
- MANAGED_BY

RULES:

1. Extract only explicitly supported facts.
2. Never invent information or relationships.
3. Preserve subsidy amounts, percentages and conditions exactly.
4. Use concise, consistent entity names.
5. Every relationship source and target must match an extracted entity.
6. Use only the allowed relationship types.
7. Do not infer a relationship merely because two entities appear together.
8. Include a short evidence quotation from the supplied content
   for every relationship.
9. If no meaningful entities or relationships exist,
   return empty arrays.

Return valid JSON in this format:

{
    "entities": [
        {
            "name": "Entity name",
            "type": "ENTITY_TYPE"
        }
    ],
    "relationships": [
        {
            "source": "Source entity",
            "target": "Target entity",
            "type": "RELATIONSHIP_TYPE",
            "evidence": "Supporting text from the source"
        }
    ]
}
"""

        response = self.client.chat.completions.create(
            model=self.model,
            temperature=0,
            response_format={"type": "json_object"},
            messages=[
                {
                    "role": "system",
                    "content": system_prompt
                },
                {
                    "role": "user",
                    "content": content
                }
            ]
        )

        result = json.loads(
            response.choices[0].message.content
        )

        return {
            "chunk_id": chunk_id,
            "entities": result.get("entities", []),
            "relationships": result.get("relationships", [])
        }