"""Scrape product data (title, price, availability) from a catalog page.

Target: https://books.toscrape.com — a sandbox site built specifically for
practicing web scraping, so this code is safe and stable to run.

The site serves static HTML, so `requests` + `BeautifulSoup` is the right tool
here (no JavaScript rendering needed, which keeps it fast and reliable).
"""

from __future__ import annotations

import logging
import re
import time
from dataclasses import dataclass
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (compatible; PriceTrackerBot/1.0; "
        "+https://github.com/yourname/price-tracker)"
    )
}


@dataclass
class Product:
    """A single scraped product."""

    title: str
    price: float
    in_stock: bool
    url: str

    def key(self) -> str:
        """Stable identifier used to match the same product across runs."""
        return self.url


def _parse_price(raw: str) -> float:
    """Turn a price string like '£51.77' into a float (51.77)."""
    match = re.search(r"[\d.]+", raw.replace(",", ""))
    if not match:
        raise ValueError(f"Could not parse price from {raw!r}")
    return float(match.group())


def parse_products(html: str, base_url: str) -> list[Product]:
    """Parse all products found on a catalog page's HTML.

    Kept separate from network code so it can be unit-tested offline.
    """
    soup = BeautifulSoup(html, "html.parser")
    products: list[Product] = []

    for card in soup.select("article.product_pod"):
        title_el = card.select_one("h3 a")
        price_el = card.select_one(".price_color")
        stock_el = card.select_one(".availability")

        if not (title_el and price_el):
            logger.warning("Skipping a card with missing title/price")
            continue

        title = title_el.get("title", title_el.get_text(strip=True))
        price = _parse_price(price_el.get_text(strip=True))
        in_stock = bool(stock_el and "in stock" in stock_el.get_text().lower())
        url = urljoin(base_url, title_el.get("href", ""))

        products.append(Product(title=title, price=price, in_stock=in_stock, url=url))

    return products


def fetch_page(url: str, *, retries: int = 3, timeout: int = 15) -> str:
    """Fetch a URL with simple retry/backoff and return the HTML text."""
    last_error: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            resp = requests.get(url, headers=DEFAULT_HEADERS, timeout=timeout)
            resp.raise_for_status()
            return resp.text
        except requests.RequestException as exc:  # network / HTTP errors
            last_error = exc
            wait = 2 ** attempt
            logger.warning("Fetch failed (attempt %s/%s): %s — retrying in %ss",
                           attempt, retries, exc, wait)
            time.sleep(wait)
    raise RuntimeError(f"Failed to fetch {url} after {retries} attempts") from last_error


def scrape_catalog(base_url: str, *, max_pages: int = 1) -> list[Product]:
    """Scrape one or more catalog pages and return all products found.

    Pages are fetched politely (small delay) and the crawl stops early once a
    page returns no products.
    """
    all_products: list[Product] = []
    for page in range(1, max_pages + 1):
        page_url = urljoin(base_url, f"catalogue/page-{page}.html") if page > 1 else base_url
        logger.info("Scraping page %s: %s", page, page_url)
        html = fetch_page(page_url)
        products = parse_products(html, base_url=page_url)
        if not products:
            logger.info("No products on page %s — stopping.", page)
            break
        all_products.extend(products)
        time.sleep(1)  # be polite between requests
    logger.info("Scraped %s products total.", len(all_products))
    return all_products
