
from playwright.sync_api import sync_playwright
import re

with sync_playwright() as p:

    browser = p.chromium.launch(headless=False)
    page = browser.new_page()

    #print("Opening Cricbuzz...", flush=True)

    page.goto(
        "https://www.cricbuzz.com",
        wait_until="domcontentloaded",
        timeout=60000
    )
    
    page.wait_for_function(
        """() => /\\d{1,3}\\s*[/\\-]\\s*\\d{1,2}/.test(document.body.innerText)""",
        timeout=30000
    )

    #print("Inspecting score cards...", flush=True)

    # open a tag
    page.click('a[href="/cricket-match/live-scores"]')


    #open first match link

    first_match = page.locator(
        'a[href*="/live-cricket-scores/"]'
    ).first
    
    # print(first_match.inner_text())

    # click the first match link
    first_match.click()
    
    print("\n\nMatch Title:\n\n")
    print(page.locator("h1").inner_text())

    # pause the screen and take screenshot
    # page.pause()
    page.screenshot(path="cricbuzz_live_scores.png")
    
    #toprint the scores
    # Identify the score container
    score_container = page.locator(
        'div.flex.flex-row.justify-between.items-end'
    ).first

    # Extract values
    team = score_container.locator(
        'div.font-bold.text-xl > div.mr-2'
    ).inner_text()

    score = score_container.locator(
        'div.font-bold.text-xl > div.flex > span'
    ).evaluate("(el) => el.previousSibling.textContent + el.innerText")

    wickets = score_container.locator(
        'div.font-bold.text-xl > div.flex > span'
    ).inner_text()

    overs = score_container.locator(
        'div.font-bold.text-xl > div.flex > div.font-bold.text-lg'
    ).inner_text()

    crr = score_container.locator(
        'span.text-xs.font-normal'
    ).inner_text()

    print("\n\nScore Card:\n\n")
    print(f"{team} : {score}")
    print(f"Overs : {overs}")
    print(f"Current runrate : {crr}")

  