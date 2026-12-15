import os

import pytest

from urbanoutfitters_scraper import (
    PageError,
    UrbanOutfittersScraper,
    category_url,
    parse_category,
    parse_product,
    product_slug,
    product_url,
)
from urbanoutfitters_scraper.client import ScrapeError

FIX = os.path.join(os.path.dirname(__file__), "fixtures")


def load(name):
    with open(os.path.join(FIX, name), encoding="utf-8") as handle:
        return handle.read()


def test_category_url_paging_and_robots():
    base = "https://www.urbanoutfitters.com/womens-tops"
    assert category_url(base) == base
    assert category_url(base + "?page=5", 2) == base + "?page=2"
    assert category_url("/womens-tops?brand=Example", 3) == base + "?brand=Example&page=3"
    with pytest.raises(ValueError):
        category_url("https://www.urbanoutfitters.com/search?q=tee")
    with pytest.raises(ValueError):
        category_url("https://www.urbanoutfitters.com/wishlist/abc")
    with pytest.raises(ValueError):
        category_url("https://www.urbanoutfitters.com/shop/example-tee")
    with pytest.raises(ValueError):
        category_url("https://www.example.com/womens-tops")


def test_product_url():
    assert product_slug("examplewerk-tee-0") == "examplewerk-tee-0"
    assert product_url("https://www.urbanoutfitters.com/shop/examplewerk-tee-0?color=001&type=REGULAR") == \
        "https://www.urbanoutfitters.com/shop/examplewerk-tee-0"
    with pytest.raises(ValueError):
        product_url("https://www.urbanoutfitters.com/womens-tops")


def test_parse_category():
    page = parse_category(load("category_page1.html"))
    assert page["total_products"] == 3 and page["total_pages"] == 2 and page["page"] == 1
    first = page["products"][0]
    assert first["brand"] == "Examplewerk" and first["price"] == 30.0 and first["list_price"] == 40.0
    assert first["on_sale"] is True and first["percent_off"] == 25 and first["markdown_state"] == "TEMPORARY"
    assert first["rating"] == 4.5 and first["review_count"] == 12
    assert first["colors"] == "Black, Cream" and first["color_count"] == 2
    assert first["badges"] == "NEW_COLOR_AVAILABLE" and first["promotions"] == "EXAMPLE-OFFER"
    assert first["url"] == "https://www.urbanoutfitters.com/shop/examplewerk-tee-0"
    assert first["image_url"] == "https://images.urbndata.com/is/image/UrbanOutfitters/100000_001_b?$xlarge$"
    assert page["products"][1]["on_sale"] is False and page["products"][1]["percent_off"] == 0
    assert page["filters"] == [{"name": "Brand", "values": [{"value": "Examplewerk", "count": 2}, {"value": "Sampleco", "count": 1}]}]


def test_parse_product():
    d = parse_product(load("product_page.html"))
    assert d["name"] == "Examplewerk Example Tee 0" and d["category"] == "Women's > Tops > Example Tees"
    assert (d["price"], d["list_price"], d["on_sale"], d["percent_off"]) == (30.0, 40.0, True, 25)
    assert d["likes"] == 321 and d["review_count"] == 12 and d["rating"] == 4.5
    assert d["sizes"] == "S, M" and d["colors"] == "Black, Cream"
    assert (d["sku_count"], d["skus_in_stock"], d["total_stock"]) == (4, 3, 22)
    assert d["web_exclusive"] is True and d["pickup_eligible"] is False
    assert d["description"] == "A fictional tee for tests."
    sold_out = [s for s in d["skus"] if not s["in_stock"]]
    assert sold_out == [{"sku_id": "900002", "color_code": "001", "color": "Black", "size": "M", "size_type": "REGULAR",
                         "stock": 0, "in_stock": False, "list_price": 40.0, "sale_price": 30.0}]


def test_blocked_page_raises():
    with pytest.raises(PageError):
        parse_category(load("blocked_page.html"))
    with pytest.raises(PageError):
        parse_product(load("blocked_page.html"))
    with pytest.raises(PageError):
        parse_product(load("category_page1.html"))


class FakeScraper(UrbanOutfittersScraper):
    def __init__(self, pages):
        super().__init__(token="test", delay=0)
        self.pages = pages
        self.calls = []

    def fetch(self, url):
        self.calls.append(url)
        self.requests += 1
        name = self.pages.get("page=2" if "page=2" in url else "first")
        if not name:
            raise ScrapeError("not found", 404)
        return load(name)


def test_iter_category_pages_and_dedupes():
    s = FakeScraper({"first": "category_page1.html", "page=2": "category_page2.html"})
    rows = s.category("https://www.urbanoutfitters.com/example-tops")
    assert [r["product_id"] for r in rows] == ["UO-100000-000", "UO-100001-000", "UO-100002-000"]
    assert s.calls == ["https://www.urbanoutfitters.com/example-tops", "https://www.urbanoutfitters.com/example-tops?page=2"]


def test_max_products_stops_early():
    s = FakeScraper({"first": "category_page1.html", "page=2": "category_page2.html"})
    assert len(s.category("https://www.urbanoutfitters.com/example-tops", max_products=1)) == 1
    assert len(s.calls) == 1


def test_product_retries_once_on_block():
    s = FakeScraper({"first": "blocked_page.html"})
    with pytest.raises(PageError):
        s.product("examplewerk-tee-0")
    assert len(s.calls) == 2


def test_token_required(monkeypatch):
    monkeypatch.delenv("SCRAPEDO_TOKEN", raising=False)
    with pytest.raises(ValueError):
        UrbanOutfittersScraper()
