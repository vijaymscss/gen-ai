
import requests
import json

from pathlib import Path
from bs4 import BeautifulSoup
from urllib.parse import urljoin

BASE_URL = "https://www.tn.gov.in"

LISTING_URL = (
    "https://www.tn.gov.in/scheme_list.php?dep_id=Mg=="
)

OUTPUT_FILE = Path("data/raw/scheme_urls.json")
DEBUG_FILE = Path("data/raw/listing_debug.html")

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9"
}


def scrape_scheme_urls():

    print("Fetching scheme listing page...")

    response = requests.get(
        LISTING_URL,
        headers=HEADERS,
        timeout=30
    )

    print("HTTP Status:", response.status_code)
    print("Final URL:", response.url)

    response.raise_for_status()

    soup = BeautifulSoup(
        response.text,
        "lxml"
    )

    title = (
        soup.title.get_text(strip=True)
        if soup.title else "Unknown"
    )

    print("Page Title:", title)

    # Save HTML for debugging
    DEBUG_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    DEBUG_FILE.write_text(
        response.text,
        encoding="utf-8"
    )

    schemes = []

    for link in soup.find_all("a", href=True):

        href = link["href"].strip()

        if "scheme_details.php" not in href:
            continue

        scheme_url = urljoin(
            BASE_URL,
            href
        )

        scheme_name = (
            link.get_text(" ", strip=True)
            or link.get("title", "")
        )

        if not scheme_name:
            scheme_name = link.parent.get_text(
                " ",
                strip=True
            )

        if not scheme_name:
            continue

        schemes.append({
            "scheme_name": scheme_name,
            "scheme_url": scheme_url
        })

    # Remove duplicate URLs
    unique_schemes = {
        item["scheme_url"]: item
        for item in schemes
    }

    schemes = list(unique_schemes.values())

    if not schemes:
        print("\nNo scheme detail links found.")

        print("\nAvailable links containing 'scheme':")

        for link in soup.find_all("a", href=True):
            if "scheme" in link["href"].lower():
                print(
                    link.get_text(" ", strip=True),
                    "->",
                    link["href"]
                )

        print("\nHTML saved to:", DEBUG_FILE)

        return

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    OUTPUT_FILE.write_text(
        json.dumps(
            schemes,
            indent=4,
            ensure_ascii=False
        ),
        encoding="utf-8"
    )

    print("\nTotal schemes found:", len(schemes))

    print("\nFirst 10 schemes:")

    for scheme in schemes[:10]:

        print(
            scheme["scheme_name"],
            "->",
            scheme["scheme_url"]
        )

    print("\nSaved to:", OUTPUT_FILE)


if __name__ == "__main__":
    scrape_scheme_urls()
