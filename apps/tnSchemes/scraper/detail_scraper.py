
import json
import time
import re

from pathlib import Path
from datetime import datetime, timezone
from urllib.parse import urljoin, urlparse, parse_qs

import requests
from bs4 import BeautifulSoup


INPUT_FILE = Path("data/raw/scheme_urls.json")
OUTPUT_FILE = Path("data/processed/schemes.json")
ERROR_FILE = Path("data/processed/scraping_errors.json")

BASE_URL = "https://www.tn.gov.in"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36"
    )
}


def clean_text(value):

    if not value:
        return None

    value = re.sub(r"\s+", " ", value)
    value = value.strip()

    if value.lower() in ["", "-", "na", "n/a"]:
        return None

    return value


def get_scheme_id(url):

    query = parse_qs(urlparse(url).query)

    return query.get("id", [None])[0]


def extract_table_data(soup):

    tables = soup.find_all("table")

    if not tables:
        raise ValueError("No HTML tables found")

    # Inspect the table containing Scheme Title/Name
    detail_table = None

    for table in tables:

        if "Scheme Title/Name" in table.get_text():
            detail_table = table
            break

    if detail_table is None:
        raise ValueError("Scheme details table not found")

    fields = {}
    documents = []

    for row in detail_table.find_all("tr"):

        cells = row.find_all(
            ["td", "th"],
            recursive=False
        )

        if not cells:
            continue

        values = [
            cell.get_text(" ", strip=True)
            for cell in cells
        ]

        # Capture document links
        for cell in cells:
            for anchor in cell.find_all("a", href=True):

                document_url = urljoin(
                    BASE_URL,
                    anchor["href"]
                )

                document_name = anchor.get_text(
                    " ",
                    strip=True
                )

                documents.append({
                    "name": document_name or document_url,
                    "url": document_url
                })

        if len(values) >= 2:

            label = clean_text(values[0])
            value = clean_text(" ".join(values[1:]))

            if label:
                fields[label.rstrip(":")] = value

        elif len(values) == 1:

            # Some pages contain standalone section headings
            heading = clean_text(values[0])

            if heading and heading not in [
                "Scheme Details:",
                "Eligibility criteria:",
                "Validity of the Scheme:"
            ]:
                fields.setdefault("_section_headings", []).append(
                    heading
                )

    return fields, documents


def get_field(fields, *possible_names):

    for name in possible_names:

        for key, value in fields.items():

            if key.lower().strip().rstrip(":") == name.lower():
                return value

    return None


def extract_scheme(url, scheme_name, session):

    print(f"\nScraping: {scheme_name}")

    response = session.get(
        url,
        timeout=30
    )

    response.raise_for_status()

    soup = BeautifulSoup(
        response.text,
        "lxml"
    )

    fields, documents = extract_table_data(soup)

    scheme = {

        "scheme_id": get_scheme_id(url),

        "scheme_name": (
            get_field(fields, "Scheme Title/Name")
            or scheme_name
        ),

        "department": get_field(
            fields,
            "Concerned Department"
        ),

        "districts": [],

        "organisation_name": get_field(
            fields,
            "Organisation Name"
        ),

        "associated_scheme": get_field(
            fields,
            "Associated Scheme"
        ),

        "sponsored_by": get_field(
            fields,
            "Sponsered By",
            "Sponsored By"
        ),

        "funding_pattern": get_field(
            fields,
            "Funding Pattern"
        ),

        "beneficiaries": [
            item.strip()
            for item in (
                get_field(fields, "Beneficiaries") or ""
            ).split(",")
            if item.strip()
        ],

        "types_of_benefits": [
            item.strip()
            for item in (
                get_field(fields, "Types of Benefits") or ""
            ).split(",")
            if item.strip()
        ],

        "eligibility": {

            "income": get_field(fields, "Income"),

            "age_from": get_field(fields, "Age From"),

            "age_to": get_field(fields, "Age To"),

            "community": get_field(fields, "Community")
        },

        "application_process": get_field(
            fields,
            "How To avail"
        ),

        "validity": get_field(
            fields,
            "Validity of the Scheme"
        ),

        "introduced_on": get_field(
            fields,
            "Introduced On"
        ),

        "description": get_field(
            fields,
            "Description"
        ),

        "scheme_type": get_field(
            fields,
            "Scheme Type"
        ),

        "uploaded_documents": documents,

        "source_url": url,

        "scraped_at": datetime.now(
            timezone.utc
        ).isoformat(),

        # Preserve original extracted fields for auditing
        "raw_fields": fields
    }

    # Extract districts from the description when explicitly listed.
    # Keep the original description as the authoritative source.
    description = scheme["description"] or ""

    known_districts = [
        "Ariyalur", "Chengalpattu", "Chennai",
        "Coimbatore", "Cuddalore", "Dharmapuri",
        "Dindigul", "Erode", "Kallakurichi",
        "Kancheepuram", "Kanniyakumari", "Karur",
        "Krishnagiri", "Madurai", "Mayiladuthurai",
        "Nagapattinam", "Namakkal", "Nilgiris",
        "Perambalur", "Pudukkottai", "Ramanathapuram",
        "Ranipet", "Salem", "Sivaganga",
        "Tenkasi", "Thanjavur", "Theni",
        "Thoothukudi", "Tiruchirappalli",
        "Tirunelveli", "Tirupathur", "Tiruppur",
        "Tiruvallur", "Tiruvannamalai",
        "Tiruvarur", "Vellore", "Viluppuram",
        "Virudhunagar"
    ]

    for district in known_districts:

        if re.search(
            rf"\b{re.escape(district)}\b",
            description,
            re.IGNORECASE
        ):
            scheme["districts"].append(district)

    return scheme


def scrape_all_schemes():

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    schemes = json.loads(
        INPUT_FILE.read_text(
            encoding="utf-8"
        )
    )

    results = []
    errors = []

    session = requests.Session()
    session.headers.update(HEADERS)

    total = len(schemes)

    print(f"\nTotal schemes to scrape: {total}")

    for index, item in enumerate(schemes, start=1):

        print(f"\nProcessing {index}/{total}")

        try:

            result = extract_scheme(
                item["scheme_url"],
                item["scheme_name"],
                session
            )

            results.append(result)

            print("Successfully extracted:", result["scheme_name"])

        except Exception as error:

            print("Failed:", item["scheme_name"])
            print("Error:", str(error))

            errors.append({
                "scheme_name": item["scheme_name"],
                "scheme_url": item["scheme_url"],
                "error": str(error)
            })

        # Save progress after every scheme
        OUTPUT_FILE.write_text(
            json.dumps(
                results,
                indent=4,
                ensure_ascii=False
            ),
            encoding="utf-8"
        )

        ERROR_FILE.write_text(
            json.dumps(
                errors,
                indent=4,
                ensure_ascii=False
            ),
            encoding="utf-8"
        )

        # Be polite to the government website
        time.sleep(1)

    print("\n========== SCRAPING SUMMARY ==========")

    print("Total schemes:", total)
    print("Successfully scraped:", len(results))
    print("Failed:", len(errors))

    print("\nOutput:", OUTPUT_FILE)
    print("Errors:", ERROR_FILE)


if __name__ == "__main__":
    scrape_all_schemes()
