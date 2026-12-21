
import json
import requests

from pathlib import Path
from bs4 import BeautifulSoup

INPUT_FILE = Path("data/raw/scheme_urls.json")
OUTPUT_DIR = Path("data/raw")

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36"
}


def inspect_scheme():

    schemes = json.loads(
        INPUT_FILE.read_text(encoding="utf-8")
    )

    scheme = schemes[0]

    print("Inspecting:", scheme["scheme_name"])
    print("URL:", scheme["scheme_url"])

    response = requests.get(
        scheme["scheme_url"],
        headers=HEADERS,
        timeout=30
    )

    print("HTTP Status:", response.status_code)

    response.raise_for_status()

    soup = BeautifulSoup(
        response.text,
        "lxml"
    )

    # Save original HTML
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    (OUTPUT_DIR / "sample_scheme.html").write_text(
        response.text,
        encoding="utf-8"
    )

    # Extract visible text
    page_text = soup.get_text(
        separator="\n",
        strip=True
    )

    print("\n========== PAGE TITLE ==========")
    print(soup.title.get_text(strip=True) if soup.title else "N/A")

    print("\n========== HEADINGS ==========")

    for heading in soup.find_all(
        ["h1", "h2", "h3", "h4"]
    ):
        print(heading.get_text(" ", strip=True))

    print("\n========== TABLES ==========")

    for table_index, table in enumerate(
        soup.find_all("table")
    ):

        print(f"\nTable {table_index + 1}")

        for row in table.find_all("tr"):

            cells = [
                cell.get_text(" ", strip=True)
                for cell in row.find_all(["th", "td"])
            ]

            if cells:
                print(" | ".join(cells))

    print("\n========== PAGE CONTENT ==========")
    print(page_text[:10000])

    print("\nHTML saved to data/raw/sample_scheme.html")


if __name__ == "__main__":
    inspect_scheme()
