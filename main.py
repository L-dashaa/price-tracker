"""Entry point: scrape -> detect changes -> save -> notify -> export.

Usage:
    python main.py                 # scrape 1 page
    python main.py --pages 3       # scrape 3 catalogue pages
    python main.py --export        # also write data/latest.csv
"""

from __future__ import annotations

import argparse
import logging

from dotenv import load_dotenv

from tracker import Storage, notify, scrape_catalog

BASE_URL = "https://books.toscrape.com/"


def main() -> None:
    load_dotenv()  # load TELEGRAM_* vars from .env if present
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s  %(levelname)-7s  %(message)s",
        datefmt="%H:%M:%S",
    )

    parser = argparse.ArgumentParser(description="Track product prices over time.")
    parser.add_argument("--pages", type=int, default=1,
                        help="Number of catalogue pages to scrape (default: 1)")
    parser.add_argument("--export", action="store_true",
                        help="Export the latest prices to data/latest.csv")
    parser.add_argument("--db", default="data/prices.db",
                        help="Path to the SQLite database")
    args = parser.parse_args()

    storage = Storage(db_path=args.db)
    try:
        products = scrape_catalog(BASE_URL, max_pages=args.pages)
        changes = storage.detect_changes(products)
        storage.save_snapshot(products)
        notify(changes)
        if args.export:
            storage.export_csv()
    finally:
        storage.close()


if __name__ == "__main__":
    main()
