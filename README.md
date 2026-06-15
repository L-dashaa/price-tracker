# 📉 Price Tracker

A small but production-style Python tool that **scrapes product prices, stores them over time, detects changes, and sends alerts** when a price goes up or down.

Built to demonstrate a clean, maintainable approach to **web scraping, data persistence, and automation** — the kind of script a client can actually run and trust.

> Demo target: [`books.toscrape.com`](https://books.toscrape.com) — a sandbox site made specifically for scraping practice, so this runs safely out of the box. Swap in any catalog site by editing `scraper.py` and `BASE_URL`.

---

## What it does

1. **Scrapes** product title, price, and stock status from a catalog page.
2. **Stores** every run as a timestamped snapshot in a local SQLite database.
3. **Compares** the latest prices against the previous run and finds what changed.
4. **Notifies** you in the console and (optionally) via Telegram.
5. **Exports** the latest prices to CSV with one flag.

## Why these choices

| Decision | Reason |
|---|---|
| `requests` + `BeautifulSoup` | The target serves static HTML — no need for a heavy headless browser. Right tool for the job. |
| SQLite (stdlib) | Real persistence with zero setup, so price history survives between runs. |
| Parser split from network code | Lets the parsing logic be **unit-tested offline** — no flaky tests that depend on a live site. |
| Retry with backoff | Real-world scraping hits transient errors; the scraper retries gracefully. |
| Telegram optional | Works fully without any config; alerts are an opt-in extra. |

## Quick start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run it (scrapes the first catalogue page)
python main.py

# 3. Run again later — it reports any price changes since last time
python main.py --pages 3 --export
```

Output looks like:

```
💰 1 price change(s) detected:

🔻 A Light in the Attic
   51.77 → 45.00 (-13.1%)
   https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html
```

## Telegram alerts (optional)

1. Create a bot with [@BotFather](https://t.me/BotFather) → copy the token.
2. Get your chat id from [@userinfobot](https://t.me/userinfobot).
3. Copy `.env.example` to `.env` and fill in the values.

Now every run with price changes will also ping your Telegram.

## Run with Docker (recommended)

The included Docker setup runs the tracker **on a schedule** with one command —
no Python install needed on the host, and the price history persists in a
named volume.

```bash
# Build and start (scrapes 3 pages every 24h by default)
docker compose up -d --build

# Watch the logs
docker compose logs -f
```

Configure the schedule and arguments without touching code:

```bash
# Scrape every hour instead of daily
RUN_INTERVAL_SECONDS=3600 docker compose up -d
```

Change the scrape arguments in `docker-compose.yml` under `command:`
(e.g. `["--pages", "5", "--export"]`). For one-shot mode (run once, then exit),
remove `RUN_INTERVAL_SECONDS` and run `docker compose run --rm price-tracker`.

Telegram alerts work the same way — just create a `.env` file (see below) and
Compose will pick it up automatically.

Grab the exported CSV out of the running container:

```bash
docker compose cp price-tracker:/app/data/latest.csv ./latest.csv
```

The image runs as a **non-root user** and persists data in the `tracker-data` volume.

## Run it automatically (without Docker)

**Linux/macOS (cron)** — check every day at 9am:

```cron
0 9 * * * cd /path/to/price-tracker && /usr/bin/python3 main.py --export
```

**Windows** — use Task Scheduler to run `python main.py` on a schedule.

## Project structure

```
price-tracker/
├── main.py                 # CLI entry point: orchestrates the run
├── tracker/
│   ├── scraper.py          # fetch + parse (parsing is pure & testable)
│   ├── storage.py          # SQLite persistence + change detection
│   └── notifier.py         # console + optional Telegram alerts
├── tests/
│   └── test_scraper.py     # offline unit tests
├── Dockerfile              # slim, non-root image
├── docker-compose.yml      # scheduled service + persistent volume
├── entrypoint.sh           # one-shot or scheduled-loop runner
├── requirements.txt        # runtime dependencies
└── requirements-dev.txt    # runtime + pytest
```

## Tests

```bash
pip install -r requirements-dev.txt
python -m pytest
```

## License

MIT — free to use and adapt.
