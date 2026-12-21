
import json
import os
import time

from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI


PROJECT_ROOT = Path(__file__).resolve().parent.parent

INPUT_FILE = (
    PROJECT_ROOT / "data" / "processed" / "schemes.json"
)

OUTPUT_FILE = (
    PROJECT_ROOT / "data" / "processed" / "llm_extractions.json"
)

load_dotenv(PROJECT_ROOT / ".env")

API_KEY = os.getenv("OPENAI_API_KEY")
MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

if not API_KEY:
    raise ValueError("OPENAI_API_KEY is missing from .env")

client = OpenAI(api_key=API_KEY)


EXTRACTION_PROMPT = """
You are an information extraction system for Tamil Nadu
government schemes.

Extract information ONLY from the supplied scheme data.

Do not use external knowledge.
Do not invent missing information.
Do not convert preferences into mandatory eligibility conditions.

Return a JSON object with exactly these four keys:

{
  "eligibility_conditions": [
    {
      "condition": "Condition text",
      "evidence": "Exact supporting text from source"
    }
  ],
  "preferences": [
    {
      "preference": "Preference text",
      "evidence": "Exact supporting text from source"
    }
  ],
  "allocation_provisions": [
    {
      "provision": "Allocation or percentage detail",
      "evidence": "Exact supporting text from source"
    }
  ],
  "application_authorities": [
    {
      "official_title": "Official name of authority",
      "level": "Village / Block / District / Unknown",
      "evidence": "Exact supporting text from source"
    }
  ]
}

Extraction rules:

1. Eligibility conditions describe who is eligible to apply.
2. Preferences describe priority given to certain groups.
3. Allocation provisions include percentages, quotas or
   earmarked benefits.
4. Application authorities are officials or offices
   explicitly mentioned in the application process.
5. Preserve official titles as closely as possible.
6. If the authority level is unclear, use "Unknown".
7. Evidence must be supported by the supplied text.
8. Return empty arrays when information is unavailable.
9. Do not treat funding amounts as eligibility conditions.
10. Do not duplicate the same information across categories
    unless the source explicitly supports both.

Return valid JSON only.
"""


def extract_scheme_information(scheme):

    source_text = {
        "scheme_name": scheme.get("scheme_name"),
        "eligibility": scheme.get("eligibility"),
        "description": scheme.get("description"),
        "application_process": scheme.get("application_process")
    }

    response = client.chat.completions.create(
        model=MODEL,
        temperature=0,
        response_format={"type": "json_object"},
        messages=[
            {
                "role": "system",
                "content": EXTRACTION_PROMPT
            },
            {
                "role": "user",
                "content": json.dumps(
                    source_text,
                    ensure_ascii=False
                )
            }
        ]
    )

    content = response.choices[0].message.content

    if not content:
        raise ValueError("Empty response from OpenAI")

    result = json.loads(content)

    expected_keys = [
        "eligibility_conditions",
        "preferences",
        "allocation_provisions",
        "application_authorities"
    ]

    for key in expected_keys:
        if not isinstance(result.get(key), list):
            raise ValueError(
                f"Invalid extraction format: {key}"
            )

    return result


def save_results(results):

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(
        OUTPUT_FILE,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            results,
            file,
            indent=2,
            ensure_ascii=False
        )


def main():

    with open(
        INPUT_FILE,
        "r",
        encoding="utf-8"
    ) as file:

        schemes = json.load(file)

    print(f"Total schemes: {len(schemes)}")
    print(f"Model: {MODEL}")

    results = []
    failures = []

    for index, scheme in enumerate(schemes, start=1):

        scheme_id = scheme.get("scheme_id")
        scheme_name = scheme.get("scheme_name")

        print(
            f"\n[{index}/{len(schemes)}] "
            f"Processing: {scheme_name}"
        )

        try:

            extracted = extract_scheme_information(scheme)

            record = {
                "scheme_id": scheme_id,
                "scheme_name": scheme_name,
                "source_url": scheme.get("source_url"),
                **extracted
            }

            results.append(record)

            print("Extraction successful")

        except Exception as error:

            print(f"Extraction failed: {error}")

            failures.append({
                "scheme_id": scheme_id,
                "scheme_name": scheme_name,
                "error": str(error)
            })

        # Save progress after every scheme
        save_results({
            "results": results,
            "failures": failures
        })

        time.sleep(0.5)

    print("\nExtraction completed")
    print(f"Successful: {len(results)}")
    print(f"Failed: {len(failures)}")
    print(f"Output: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
