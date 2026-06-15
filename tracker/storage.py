"""Persist price snapshots to SQLite and detect changes between runs.

SQLite (from the standard library) keeps the project dependency-light and gives
us a real database that survives between runs — so we can compare today's prices
against the last time we checked.
"""

from __future__ import annotations

import logging
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from .scraper import Product

logger = logging.getLogger(__name__)


@dataclass
class PriceChange:
    """A detected change for a single product."""

    title: str
    url: str
    old_price: float
    new_price: float

    @property
    def diff(self) -> float:
        return round(self.new_price - self.old_price, 2)

    @property
    def pct(self) -> float:
        if self.old_price == 0:
            return 0.0
        return round((self.new_price - self.old_price) / self.old_price * 100, 1)

    def __str__(self) -> str:
        arrow = "🔻" if self.diff < 0 else "🔺"
        return (f"{arrow} {self.title}\n"
                f"   {self.old_price:.2f} → {self.new_price:.2f} "
                f"({self.pct:+.1f}%)\n   {self.url}")


class Storage:
    """Thin SQLite wrapper for storing and comparing price snapshots."""

    def __init__(self, db_path: str | Path = "data/prices.db") -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self) -> None:
        self.conn.execute(
            """
            CREATE TABLE IF NOT EXISTS price_history (
                id        INTEGER PRIMARY KEY AUTOINCREMENT,
                url       TEXT    NOT NULL,
                title     TEXT    NOT NULL,
                price     REAL    NOT NULL,
                in_stock  INTEGER NOT NULL,
                checked_at TEXT   NOT NULL
            )
            """
        )
        self.conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_url_time "
            "ON price_history (url, checked_at)"
        )
        self.conn.commit()

    def last_price(self, url: str) -> float | None:
        """Return the most recently recorded price for a product, or None."""
        row = self.conn.execute(
            "SELECT price FROM price_history WHERE url = ? "
            "ORDER BY checked_at DESC LIMIT 1",
            (url,),
        ).fetchone()
        return row["price"] if row else None

    def detect_changes(self, products: list[Product]) -> list[PriceChange]:
        """Compare scraped products against their last stored price."""
        changes: list[PriceChange] = []
        for p in products:
            previous = self.last_price(p.url)
            if previous is not None and previous != p.price:
                changes.append(
                    PriceChange(title=p.title, url=p.url,
                                old_price=previous, new_price=p.price)
                )
        return changes

    def save_snapshot(self, products: list[Product]) -> None:
        """Insert the current scrape as a new snapshot."""
        now = datetime.now(timezone.utc).isoformat()
        self.conn.executemany(
            "INSERT INTO price_history (url, title, price, in_stock, checked_at) "
            "VALUES (?, ?, ?, ?, ?)",
            [(p.url, p.title, p.price, int(p.in_stock), now) for p in products],
        )
        self.conn.commit()
        logger.info("Saved snapshot of %s products.", len(products))

    def export_csv(self, path: str | Path = "data/latest.csv") -> Path:
        """Export the latest price for every product to CSV (uses pandas)."""
        import pandas as pd

        df = pd.read_sql_query(
            """
            SELECT url, title, price, in_stock, checked_at
            FROM price_history ph
            WHERE checked_at = (
                SELECT MAX(checked_at) FROM price_history WHERE url = ph.url
            )
            ORDER BY title
            """,
            self.conn,
        )
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(path, index=False)
        logger.info("Exported %s rows to %s", len(df), path)
        return path

    def close(self) -> None:
        self.conn.close()
