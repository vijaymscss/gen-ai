
from playwright.sync_api import sync_playwright
import re

with sync_playwright() as p:

    browser = p.chromium.launch(headless=False)
    page = browser.new_page()

    print("Opening Cricbuzz...", flush=True)

    page.goto(
        "https://www.cricbuzz.com",
        wait_until="domcontentloaded",
        timeout=60000
    )

    # Wait until the page contains a cricket score
    page.wait_for_function(
        """() => /\\d{1,3}\\s*[/\\-]\\s*\\d{1,2}/.test(document.body.innerText)""",
        timeout=30000
    )

    print("Inspecting score cards...", flush=True)

    # Inspect visible links and identify those containing scores
    score_cards = page.locator("a").evaluate_all(
        """links => links
            .filter(link => {
                const text = (link.innerText || "").trim();
                const rect = link.getBoundingClientRect();

                return (
                    rect.width > 0 &&
                    rect.height > 0 &&
                    /\\d{1,3}\\s*[/\\-]\\s*\\d{1,2}/.test(text) &&
                    link.href.includes("cricbuzz.com")
                );
            })
            .map(link => ({
                text: link.innerText.trim(),
                href: link.href
            }))
        """
    )

    if not score_cards:
        print("No score cards found.")
        browser.close()
        raise SystemExit

    print("\nFound score card candidates:")

    for index, card in enumerate(score_cards[:5], start=1):
        print(f"\n{index}. {card['text']}")
        print("URL:", card["href"])

    # Select the first candidate
    first_card = score_cards[0]

    print("\nClicking first score card...", flush=True)

    page.goto(
        first_card["href"],
        wait_until="domcontentloaded",
        timeout=60000
    )

    # Wait for match page content
    page.locator("body").wait_for()

    match_data = page.locator("body").inner_text()

    print("\n========== MATCH DETAILS ==========")
    print(match_data)

    # Save extracted data
    with open("match_data.txt", "w", encoding="utf-8") as file:
        file.write(match_data)

    print("\nMatch data saved to match_data.txt")

    page.screenshot(
        path="score.png",
        full_page=True
    )

    print("Screenshot saved as score.png")

    input("\nPress Enter to close browser...")

    browser.close()

