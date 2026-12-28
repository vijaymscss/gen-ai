
import asyncio
import logging
import re
from datetime import datetime, timezone
from pathlib import Path

from markdownify import markdownify
from playwright.async_api import async_playwright
from bs4 import BeautifulSoup


# --------------------------------------------------
# Configuration
# --------------------------------------------------

BASE_URL = (
    "https://agritech.tnau.ac.in/"
    "expert_system/paddy/Schemes.html"
)

SECTIONS = {
    "sls": {
        "title": "State Level Schemes",
        "url": f"{BASE_URL}#sls",
    },
    "cs": {
        "title": "Central Schemes",
        "url": f"{BASE_URL}#cs",
    },
}

PROJECT_ROOT = Path(__file__).resolve().parent.parent

OUTPUT_FILE = (
    PROJECT_ROOT / "data" / "raw" / "scrapedData.md"
)

LOG_LEVEL = logging.INFO


# --------------------------------------------------
# Logging
# --------------------------------------------------

logging.basicConfig(
    level=LOG_LEVEL,
    format=(
        "%(asctime)s | %(levelname)s | %(message)s"
    ),
)

logger = logging.getLogger(__name__)


# --------------------------------------------------
# DOM Extraction
# --------------------------------------------------

async def extract_section_html(page, section_id: str) -> str:
    """
    Extract HTML between two section anchors.

    For example:
        sls -> content after #sls until #cs
        cs  -> content after #cs until the end of body
    """

    html = await page.evaluate(
        """
        (sectionId) => {
            const findAnchor = (id) => {
                return (
                    document.getElementById(id) ||
                    document.querySelector(`a[name="${id}"]`)
                );
            };

            const start = findAnchor(sectionId);

            if (!start) {
                throw new Error(
                    `Section anchor not found: ${sectionId}`
                );
            }

            const sectionIds = ["sls", "cs"];

            const currentIndex = sectionIds.indexOf(sectionId);

            const nextSectionId =
                sectionIds[currentIndex + 1];

            const end = nextSectionId
                ? findAnchor(nextSectionId)
                : null;

            const range = document.createRange();

            range.setStartAfter(start);

            if (end) {
                range.setEndBefore(end);
            } else {
                range.setEnd(
                    document.body,
                    document.body.childNodes.length
                );
            }

            const container = document.createElement("div");

            container.appendChild(
                range.cloneContents()
            );

            return container.innerHTML;
        }
        """,
        section_id,
    )

    if not html.strip():
        raise ValueError(
            f"No HTML content extracted for {section_id}"
        )

    return html


# --------------------------------------------------
# HTML Cleaning and Markdown Conversion
# --------------------------------------------------

def clean_html_to_markdown(html: str) -> str:
    """
    Remove unwanted HTML elements and convert
    the extracted content into Markdown.
    """

    soup = BeautifulSoup(html, "html.parser")

    # Remove unnecessary elements.
    for element in soup.find_all(
        ["script", "style", "noscript", "iframe"]
    ):
        element.decompose()

    # Remove empty elements.
    for element in soup.find_all(["a"]):
        if not element.get_text(strip=True):
            element.decompose()

    cleaned_html = str(soup)

    # Convert HTML to Markdown.
    markdown = markdownify(
        cleaned_html,
        heading_style="ATX",
        bullets="-",
        strip=["script", "style"],
    )

    # Normalize whitespace.
    markdown = markdown.replace("\xa0", " ")
    markdown = markdown.replace("\u200b", "")

    markdown = re.sub(
        r"[ \t]+\n",
        "\n",
        markdown,
    )

    markdown = re.sub(
        r"\n{3,}",
        "\n\n",
        markdown,
    )

    markdown = re.sub(
        r"[ \t]{2,}",
        " ",
        markdown,
    )

    return markdown.strip()


# --------------------------------------------------
# Scraping Pipeline
# --------------------------------------------------

async def scrape_tnau_schemes():
    """
    Scrape State Level and Central schemes
    from the TNAU website.
    """

    logger.info("Starting TNAU scraping pipeline")

    async with async_playwright() as playwright:

        browser = await playwright.chromium.launch(
            headless=True
        )

        context = await browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/131.0.0.0 Safari/537.36"
            )
        )

        page = await context.new_page()

        try:
            logger.info("Opening TNAU schemes website")

            response = await page.goto(
                BASE_URL,
                wait_until="domcontentloaded",
                timeout=60000,
            )

            if response is None or response.status >= 400:
                raise RuntimeError(
                    "Unable to access TNAU website. "
                    f"HTTP status: "
                    f"{response.status if response else 'No response'}"
                )

            logger.info(
                "Website loaded successfully. HTTP %s",
                response.status,
            )

            # Wait until both section anchors exist.
            for section_id in SECTIONS:
                await page.wait_for_function(
                    """
                    (id) => (
                        document.getElementById(id) ||
                        document.querySelector(
                            `a[name="${id}"]`
                        )
                    )
                    """,
                    arg=section_id,
                    timeout=30000,
                )

            scraped_sections = {}

            # Extract each section independently.
            for section_id, metadata in SECTIONS.items():

                logger.info(
                    "Extracting section: %s",
                    metadata["title"],
                )

                section_html = await extract_section_html(
                    page,
                    section_id,
                )

                section_markdown = clean_html_to_markdown(
                    section_html
                )

                if len(section_markdown) < 100:
                    raise ValueError(
                        f"Extracted content is too short: "
                        f"{metadata['title']}"
                    )

                scraped_sections[section_id] = (
                    section_markdown
                )

                logger.info(
                    "Extracted %s characters from %s",
                    len(section_markdown),
                    metadata["title"],
                )

            # Generate final Markdown document.
            timestamp = datetime.now(
                timezone.utc
            ).strftime("%Y-%m-%d %H:%M:%S UTC")

            document_parts = [
                "# TNAU Paddy Agricultural Schemes",
                "",
                "> Source: Tamil Nadu Agricultural University",
                f"> Source URL: {BASE_URL}",
                f"> Scraped At: {timestamp}",
                "",
                "---",
                "",
            ]

            for section_id, metadata in SECTIONS.items():

                document_parts.extend([
                    f"# {metadata['title']}",
                    "",
                    f"Source: {metadata['url']}",
                    "",
                    scraped_sections[section_id],
                    "",
                    "---",
                    "",
                ])

            final_markdown = "\n".join(
                document_parts
            )

            # Ensure output directory exists.
            OUTPUT_FILE.parent.mkdir(
                parents=True,
                exist_ok=True,
            )

            # Write output file.
            OUTPUT_FILE.write_text(
                final_markdown,
                encoding="utf-8",
            )

            logger.info(
                "Scraping completed successfully"
            )

            logger.info(
                "Output file: %s",
                OUTPUT_FILE,
            )

            logger.info(
                "Total characters: %s",
                len(final_markdown),
            )

            logger.info(
                "Total words: %s",
                len(final_markdown.split()),
            )

        finally:
            await context.close()
            await browser.close()


# --------------------------------------------------
# Application Entry Point
# --------------------------------------------------

if __name__ == "__main__":

    try:
        asyncio.run(scrape_tnau_schemes())

    except Exception:
        logger.exception(
            "TNAU scraping pipeline failed"
        )
        raise
