# Web Scraper for Quotes (`quotes.toscrape.com`)

A polite Python web scraper using `requests` and `BeautifulSoup` to extract paginated quotes, authors, and tags from [quotes.toscrape.com](https://quotes.toscrape.com), exporting the results to both structured JSON (`quotes.json`) and readable plain text (`quotes.txt`), along with summary statistics.

## Data Source & Scraping Ethics

- **Source**: `https://quotes.toscrape.com` — an intentionally public sandbox website built specifically for learning and practicing web scraping.
- **Politeness Rules**:
  - Sends a descriptive `User-Agent` header (`InternCircle-Learning-Project/1.0`).
  - Sets an explicit `timeout=10` seconds on every HTTP request and checks status codes via `raise_for_status()`.
  - Sleeps `1.0` second (`time.sleep(1.0)`) between paginated requests so the server is never hammered.
  - Handles network/HTTP exceptions gracefully (`requests.exceptions.RequestException`) and validates every BeautifulSoup selector against `None`.
  - Keeps CSS selectors centralized in a single `SELECTORS` dictionary at the top of `scraper.py`.

## Setup

```bash
pip install -r requirements.txt
```

## How to Run

```bash
python scraper.py
```

This creates/updates:
- `quotes.json` — UTF-8 JSON array of `{ "text", "author", "tags" }` objects
- `quotes.txt` — human-readable numbered list of quotes

## Running Tests

```bash
python -m unittest test_scraper.py -v
```

## Sample Run

See [sample_run.txt](sample_run.txt) and [screenshots/sample_run.png](screenshots/sample_run.png) for a live scrape transcript and summary report.
