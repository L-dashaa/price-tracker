"""Price Tracker — a small, production-style web scraper + change notifier."""

from .scraper import Product, scrape_catalog, parse_products
from .storage import Storage, PriceChange
from .notifier import notify

__all__ = [
    "Product",
    "scrape_catalog",
    "parse_products",
    "Storage",
    "PriceChange",
    "notify",
]
