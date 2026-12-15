"""Fetch Urban Outfitters pages through the Scrape.do API.

Urban Outfitters sits behind DataDome: a plain request gets a 403 and a
"Please enable JS" challenge page. Through Scrape.do the full server-rendered
page comes back in 2 to 4 seconds for 1 credit, store data included, so no
browser rendering is needed.
"""

from __future__ import annotations

import os
import time
from typing import Dict, Iterator, List, Optional

import requests

from .parser import PageError, category_url, parse_category, parse_product, product_slug, product_url

API_URL = "https://api.scrape.do/"
TOKEN_ENV = "SCRAPEDO_TOKEN"


class ScrapeError(RuntimeError):
    """Raised when a page cannot be fetched."""

    def __init__(self, message: str, status_code: Optional[int] = None):
        super().__init__(message)
        self.status_code = status_code


class UrbanOutfittersScraper:
    """Category and product pages from urbanoutfitters.com.

    >>> uo = UrbanOutfittersScraper(token="YOUR_SCRAPEDO_TOKEN")
    >>> tops = uo.category("https://www.urbanoutfitters.com/womens-tops", max_products=144)
    >>> detail = uo.product(tops[0]["url"])
    """

    def __init__(
        self,
        token: Optional[str] = None,
        delay: float = 1.0,
        timeout: float = 120.0,
        retries: int = 2,
        session: Optional[requests.Session] = None,
    ):
        self.token = token or os.environ.get(TOKEN_ENV, "")
        if not self.token:
            raise ValueError(f"A Scrape.do API token is required. Pass token=... or set {TOKEN_ENV}.")
        self.delay = max(0.0, delay)
        self.timeout = timeout
        self.retries = max(0, retries)
        self.session = session or requests.Session()
        self.requests = 0
        self._last = 0.0

    def fetch(self, url: str) -> str:
        """HTML of ``url`` through Scrape.do. Anything but a 200 is an error."""
        params = {"token": self.token, "url": url}
        last_error: Optional[ScrapeError] = None
        for attempt in range(self.retries + 1):
            wait = self.delay - (time.monotonic() - self._last)
            if self._last and wait > 0:
                time.sleep(wait)
            self._last = time.monotonic()
            self.requests += 1
            try:
                response = self.session.get(API_URL, params=params, timeout=self.timeout)
            except requests.RequestException as exc:
                last_error = ScrapeError(f"Request failed: {exc}")
            else:
                if response.status_code == 200 and response.content:
                    return response.content.decode("utf-8", errors="replace")
                last_error = ScrapeError(f"Request failed with status {response.status_code}", response.status_code)
                if 400 <= response.status_code < 500 and response.status_code != 429:
                    break
            if attempt < self.retries:
                time.sleep(2 * (attempt + 1))
        assert last_error is not None
        raise last_error

    def category_page(self, url: str, page: int = 1) -> Dict:
        """One page: up to 72 products, the totals and the filters."""
        last: Optional[Exception] = None
        for _ in range(2):  # a rare challenge page slips through; one retry
            try:
                return parse_category(self.fetch(category_url(url, page)))
            except PageError as exc:
                last = exc
        raise last

    def iter_category(self, url: str, max_products: int = 0, max_pages: int = 20) -> Iterator[Dict]:
        """Products of a category, page by page (72 per page, ``?page=N``)."""
        seen = set()
        count = 0
        for number in range(1, max(1, max_pages) + 1):
            page = self.category_page(url, number)
            if not page["products"]:
                break
            for row in page["products"]:
                if row["product_id"] in seen:
                    continue
                seen.add(row["product_id"])
                yield row
                count += 1
                if max_products and count >= max_products:
                    return
            if number >= (page["total_pages"] or 1):
                break

    def category(self, url: str, **kwargs) -> List[Dict]:
        return list(self.iter_category(url, **kwargs))

    def product(self, url_or_slug: str) -> Dict:
        """One product page: prices, rating, likes and the stock of every color and size."""
        url = product_url(url_or_slug)
        last: Optional[Exception] = None
        for _ in range(2):
            try:
                return parse_product(self.fetch(url), product_slug(url))
            except PageError as exc:
                last = exc
        raise last
