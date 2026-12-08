"""Unit tests for the polite quotes web scraper."""

import json
import os
import tempfile
import unittest
from unittest.mock import Mock

import requests

import scraper

PAGE_1_HTML = """
<html><body>
  <div class="quote">
    <span class="text">“Be yourself; everyone else is already taken.”</span>
    <small class="author">Oscar Wilde</small>
    <div class="tags">
      <a class="tag" href="/tag/inspirational/">inspirational</a>
      <a class="tag" href="/tag/humor/">humor</a>
    </div>
  </div>
  <div class="quote">
    <span class="text">“A room without books is like a body without a soul.”</span>
    <small class="author">Marcus Tullius Cicero</small>
    <div class="tags">
      <a class="tag" href="/tag/books/">books</a>
    </div>
  </div>
  <div class="quote">
    <span class="text">Broken block missing author</span>
  </div>
  <ul class="pager">
    <li class="next"><a href="/page/2/">Next</a></li>
  </ul>
</body></html>
"""

PAGE_2_HTML = """
<html><body>
  <div class="quote">
    <span class="text">“Always forgive your enemies; nothing annoys them so much.”</span>
    <small class="author">Oscar Wilde</small>
    <div class="tags">
      <a class="tag" href="/tag/humor/">humor</a>
    </div>
  </div>
</body></html>
"""


class TestQuotesScraper(unittest.TestCase):
    def test_parse_quotes_skips_missing_elements_and_resolves_next_link(self) -> None:
        quotes, next_url = scraper.parse_quotes_page(PAGE_1_HTML, "https://quotes.toscrape.com/")
        self.assertEqual(len(quotes), 2)
        self.assertEqual(quotes[0]["author"], "Oscar Wilde")
        self.assertEqual(quotes[0]["tags"], ["inspirational", "humor"])
        self.assertEqual(next_url, "https://quotes.toscrape.com/page/2/")

    def test_scrape_pagination_sleeps_between_pages_and_summarizes(self) -> None:
        pages = {
            "https://quotes.toscrape.com/": PAGE_1_HTML,
            "https://quotes.toscrape.com/page/2/": PAGE_2_HTML,
        }
        sleeps: list[float] = []
        quotes = scraper.scrape_quotes(
            delay_seconds=0.5,
            sleep_fn=sleeps.append,
            fetcher=lambda url: pages.get(url),
        )
        self.assertEqual(len(quotes), 3)
        self.assertEqual(sleeps, [0.5])

        summary = scraper.summarize_quotes(quotes)
        self.assertEqual(summary["total"], 3)
        self.assertEqual(summary["top_author"], ("Oscar Wilde", 2))
        self.assertEqual(summary["top_tag"], ("humor", 2))

    def test_fetch_page_handles_request_exception(self) -> None:
        fake_session = Mock()
        fake_session.get.side_effect = requests.exceptions.Timeout("timed out")
        result = scraper.fetch_page("https://quotes.toscrape.com/", session=fake_session)
        self.assertIsNone(result)

    def test_save_json_and_readable_text(self) -> None:
        sample = [{"text": "“Test quote”", "author": "Author A", "tags": ["life", "code"]}]
        with tempfile.TemporaryDirectory() as tmp_dir:
            json_path = os.path.join(tmp_dir, "quotes.json")
            txt_path = os.path.join(tmp_dir, "quotes.txt")
            scraper.save_json(sample, json_path)
            scraper.save_readable_text(sample, txt_path)

            with open(json_path, "r", encoding="utf-8") as handle:
                loaded = json.load(handle)
            self.assertEqual(loaded, sample)

            with open(txt_path, "r", encoding="utf-8") as handle:
                text = handle.read()
            self.assertIn("Author A", text)
            self.assertIn("[tags: life, code]", text)


if __name__ == "__main__":
    unittest.main()
