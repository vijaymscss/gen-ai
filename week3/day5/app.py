
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
import json
import time


# Website URL
BASE_URL = "https://www.indiatoday.in/"
URL = BASE_URL


# Browser headers
headers = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    )
}


# Create a session
session = requests.Session()
session.headers.update(headers)


# Function to extract metadata
def get_meta_content(soup, property_name):

    tag = soup.find("meta", property=property_name)

    if not tag:
        tag = soup.find(
            "meta",
            attrs={"name": property_name}
        )

    return tag.get("content", "").strip() if tag else None


# Main scraping function
def scrape_news():

    print("Fetching India Today homepage...")

    response = session.get(URL, timeout=30)
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")

    # Find all news article containers
    articles = soup.find_all("article")

    news_list = []
    visited_urls = set()

    # Extract news
    for article in articles:

        # Get news headline
        heading = article.find(["h1", "h2", "h3"])

        if not heading:
            continue

        anchor = heading.find("a", href=True)

        if not anchor:
            continue

        title = anchor.get_text(" ", strip=True)

        # Convert relative URL to absolute URL
        news_url = urljoin(BASE_URL, anchor["href"])

        # Skip duplicate news
        if news_url in visited_urls:
            continue

        visited_urls.add(news_url)

        # Get image URL from homepage
        image = article.find("img")

        image_url = None

        if image:
            image_url = (
                image.get("data-src")
                or image.get("src")
            )

        if image_url:
            image_url = urljoin(BASE_URL, image_url)

            if "default_image.jpg" in image_url:
                image_url = None

        # Get description from homepage
        description_tag = article.find("p")

        description = (
            description_tag.get_text(" ", strip=True)
            if description_tag else None
        )

        published_date = None

        # Fetch individual news article
        try:

            time.sleep(0.5)

            detail_response = session.get(
                news_url,
                timeout=30
            )

            detail_response.raise_for_status()

            detail_soup = BeautifulSoup(
                detail_response.text,
                "html.parser"
            )

            # Extract description from metadata
            description = (
                get_meta_content(
                    detail_soup,
                    "og:description"
                )
                or description
            )

            # Extract publication date
            published_date = (
                get_meta_content(
                    detail_soup,
                    "article:published_time"
                )
                or get_meta_content(
                    detail_soup,
                    "datePublished"
                )
            )

            # Extract original image
            detail_image = get_meta_content(
                detail_soup,
                "og:image"
            )

            if detail_image:
                image_url = detail_image

        except requests.RequestException as error:

            print(f"Unable to fetch article: {news_url}")
            print(f"Error: {error}")

        # Store news information
        news = {
            "title": title,
            "url": news_url,
            "description": description,
            "published_date": published_date,
            "image_url": image_url
        }

        news_list.append(news)

        # Stop after extracting 5 articles
        if len(news_list) == 5:
            break

    return news_list


# Execute scraper
if __name__ == "__main__":

    news = scrape_news()

    # Display news in numbered format
    print("\n========== INDIA TODAY LATEST 5 NEWS ==========\n")

    for index, item in enumerate(news, start=1):

        print(f"{index}. {item['title']}\n")

        print(
            f"   - {item['description'] or 'Description not available'}\n"
        )

    # Save extracted news into JSON
    with open(
        "latest_news.json",
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            news,
            file,
            indent=4,
            ensure_ascii=False
        )

    print(f"Total news extracted: {len(news)}")
    print("News saved successfully in latest_news.json")
