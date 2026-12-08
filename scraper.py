"""Polite web scraper for quotes.toscrape.com saving JSON, readable text, and summary stats."""

import json
import time
from collections import Counter
from pathlib import Path
from typing import Any, Callable, Optional
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

BASE_URL = "https://quotes.toscrape.com"
HEADERS = {
    "User-Agent": "InternCircle-Learning-Project/1.0 (educational python scraper)",
}
REQUEST_TIMEOUT_SECONDS = 10
POLITE_DELAY_SECONDS = 1.0

# Keep CSS selectors in one place so changes to page markup are easy to update.
SELECTORS = {
    "quote_block": "div.quote",
    "text": "span.text",
    "author": "small.author",
    "tag": "a.tag",
    "next_page": "li.next a",
}


# Fetch a single web page with timeout, descriptive User-Agent, and safe error handling.
def fetch_page(
    url: str,
    session: Optional[requests.Session] = None,
    timeout: int = REQUEST_TIMEOUT_SECONDS,
) -> Optional[str]:
    client = session if session is not None else requests
    try:
        response = client.get(url, headers=HEADERS, timeout=timeout)
        response.raise_for_status()
        return response.text
    except requests.exceptions.RequestException as exc:
        print(f"Request failed for {url}: {exc}")
        return None


# Parse quotes and the optional next-page URL from an HTML page.
def parse_quotes_page(html: str, current_url: str) -> tuple[list[dict[str, Any]], Optional[str]]:
    soup = BeautifulSoup(html, "html.parser")
    parsed_quotes: list[dict[str, Any]] = []

    for block in soup.select(SELECTORS["quote_block"]):
        text_el = block.select_one(SELECTORS["text"])
        author_el = block.select_one(SELECTORS["author"])
        if text_el is None or author_el is None:
            continue

        tags = [tag_el.get_text(strip=True) for tag_el in block.select(SELECTORS["tag"]) if tag_el.get_text(strip=True)]
        parsed_quotes.append({
            "text": text_el.get_text(strip=True),
            "author": author_el.get_text(strip=True),
            "tags": tags,
        })

    next_link = soup.select_one(SELECTORS["next_page"])
    next_href = next_link.get("href") if next_link is not None else None
    next_url = urljoin(current_url, str(next_href)) if next_href else None
    return parsed_quotes, next_url


# Scrape all paginated quote pages politely using a sleep interval between requests.
def scrape_quotes(
    start_url: str = BASE_URL + "/",
    max_pages: Optional[int] = None,
    delay_seconds: float = POLITE_DELAY_SECONDS,
    sleep_fn: Callable[[float], None] = time.sleep,
    fetcher: Optional[Callable[[str], Optional[str]]] = None,
) -> list[dict[str, Any]]:
    all_quotes: list[dict[str, Any]] = []
    next_url: Optional[str] = start_url
    page_count = 0

    with requests.Session() as session:
        fetch = fetcher if fetcher is not None else (lambda u: fetch_page(u, session=session))

        while next_url:
            if max_pages is not None and page_count >= max_pages:
                break

            print(f"Fetching page {page_count + 1}: {next_url}")
            html = fetch(next_url)
            if html is None:
                print("Stopping scrape due to fetch error.")
                break

            page_quotes, next_url = parse_quotes_page(html, next_url)
            all_quotes.extend(page_quotes)
            page_count += 1

            if next_url and (max_pages is None or page_count < max_pages):
                sleep_fn(delay_seconds)

    return all_quotes


# Save scraped quotes to UTF-8 JSON with readable indentation.
def save_json(quotes: list[dict[str, Any]], path: str | Path = "quotes.json") -> Path:
    out_path = Path(path)
    with open(out_path, "w", encoding="utf-8") as handle:
        json.dump(quotes, handle, indent=2, ensure_ascii=False)
    return out_path


# Save scraped quotes to a human-readable plain-text file.
def save_readable_text(quotes: list[dict[str, Any]], path: str | Path = "quotes.txt") -> Path:
    out_path = Path(path)
    lines: list[str] = []
    for idx, item in enumerate(quotes, start=1):
        tags_str = ", ".join(item.get("tags", [])) or "none"
        lines.append(f"{idx}. {item['text']}")
        lines.append(f"   — {item['author']} [tags: {tags_str}]")
        lines.append("")

    with open(out_path, "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines))
    return out_path


# Summarize total quotes, most quoted author, and most common tag.
def summarize_quotes(quotes: list[dict[str, Any]]) -> dict[str, Any]:
    if not quotes:
        return {"total": 0, "top_author": None, "top_tag": None}

    author_counts = Counter(item["author"] for item in quotes)
    tag_counts = Counter(tag for item in quotes for tag in item.get("tags", []))

    top_author = author_counts.most_common(1)[0] if author_counts else None
    top_tag = tag_counts.most_common(1)[0] if tag_counts else None
    return {
        "total": len(quotes),
        "unique_authors": len(author_counts),
        "unique_tags": len(tag_counts),
        "top_author": top_author,
        "top_tag": top_tag,
    }


# Print the formatted summary to the terminal.
def print_summary(summary: dict[str, Any]) -> None:
    print("\n=== Scraping Summary ===")
    print(f"Total quotes saved: {summary['total']}")
    if summary["total"] == 0:
        return
    print(f"Unique authors:     {summary['unique_authors']}")
    print(f"Unique tags:        {summary['unique_tags']}")
    if summary["top_author"]:
        author, count = summary["top_author"]
        print(f"Most quoted author: {author} ({count} quotes)")
    if summary["top_tag"]:
        tag, count = summary["top_tag"]
        print(f"Most common tag:    {tag} ({count} occurrences)")


def main() -> None:
    quotes = scrape_quotes()
    if not quotes:
        print("No quotes were scraped. Output files were not overwritten.")
        return

    json_path = save_json(quotes, "quotes.json")
    txt_path = save_readable_text(quotes, "quotes.txt")
    print(f"\nSaved {len(quotes)} quotes to {json_path} and {txt_path}.")
    print_summary(summarize_quotes(quotes))


if __name__ == "__main__":
    main()
