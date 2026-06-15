"""Offline tests for the parser — no network needed.

Run with:  python -m pytest
A small sample of real books.toscrape.com markup is embedded so the parser can
be tested deterministically (this is good practice: parsing logic shouldn't
depend on a live site being up).
"""

from tracker.scraper import parse_products, _parse_price

SAMPLE_HTML = """
<article class="product_pod">
  <h3><a href="catalogue/a-light-in-the-attic_1000/index.html"
         title="A Light in the Attic">A Light in the ...</a></h3>
  <p class="price_color">£51.77</p>
  <p class="instock availability">In stock</p>
</article>
<article class="product_pod">
  <h3><a href="catalogue/tipping-the-velvet_999/index.html"
         title="Tipping the Velvet">Tipping the Velvet</a></h3>
  <p class="price_color">£53.74</p>
  <p class="availability">Out of stock</p>
</article>
"""


def test_parse_price():
    assert _parse_price("£51.77") == 51.77
    assert _parse_price("$1,299.00") == 1299.00


def test_parse_products_count():
    products = parse_products(SAMPLE_HTML, base_url="https://books.toscrape.com/")
    assert len(products) == 2


def test_parse_products_fields():
    products = parse_products(SAMPLE_HTML, base_url="https://books.toscrape.com/")
    first = products[0]
    assert first.title == "A Light in the Attic"
    assert first.price == 51.77
    assert first.in_stock is True
    assert first.url.endswith("a-light-in-the-attic_1000/index.html")


def test_out_of_stock_detected():
    products = parse_products(SAMPLE_HTML, base_url="https://books.toscrape.com/")
    assert products[1].in_stock is False
