"""Playwright scraper for TNAU paddy agricultural schemes."""

import asyncio
import re
from datetime import datetime, timezone

from playwright.async_api import async_playwright

from app.config import DATA_FILE, TNAU_SCHEMES_URL


def clean_text(text: str) -> str:
    """Clean extracted webpage text."""
    lines = []
    for line in text.splitlines():
        line = re.sub(r"\s+", " ", line).strip()
        if line:
            lines.append(line)
    return "\n\n".join(lines)


async def scrape_tnau():
    """Scrape State Level and Central Schemes from TNAU and save as Markdown."""
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()

        print("Fetching TNAU schemes webpage...")
        await page.goto(
            TNAU_SCHEMES_URL,
            wait_until="domcontentloaded",
            timeout=60000,
        )
        await page.wait_for_timeout(1500)

        body_text = await page.locator("body").inner_text()

        sls_start = body_text.rfind("State Level Schemes")
        cs_start = body_text.rfind("Central Schemes")

        if sls_start == -1 or cs_start == -1 or sls_start >= cs_start:
            raise ValueError("Could not identify SLS and CS sections.")

        copyright_pos = body_text.find("Copyright © TNAU", cs_start)
        if copyright_pos == -1:
            copyright_pos = len(body_text)

        sls_content = clean_text(body_text[sls_start:cs_start])
        cs_content = clean_text(body_text[cs_start:copyright_pos])

        if not sls_content or not cs_content:
            raise ValueError("One or more sections are empty.")

        markdown_content = f"""# TNAU Agricultural Schemes

Source: {TNAU_SCHEMES_URL}

Scraped At: {datetime.now(timezone.utc).isoformat()}

---

# 1. State Level Schemes (SLS)

Source: {TNAU_SCHEMES_URL}#sls

{sls_content}

---

# 2. Central Schemes (CS)

Source: {TNAU_SCHEMES_URL}#cs

{cs_content}

---

End of TNAU Agricultural Schemes.
"""

        DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
        DATA_FILE.write_text(markdown_content, encoding="utf-8")

        print("\nScraping completed!")
        print(f"SLS characters: {len(sls_content)}")
        print(f"CS characters: {len(cs_content)}")
        print(f"Saved to: {DATA_FILE}")

        await browser.close()


if __name__ == "__main__":
    asyncio.run(scrape_tnau())
