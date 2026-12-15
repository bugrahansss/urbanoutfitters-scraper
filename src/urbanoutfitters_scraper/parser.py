"""Parse Urban Outfitters category and product pages.

Urban Outfitters is a Vue app. Every page ships its server-side store as JSON
inside ``<script type="mime/invalid" id="urbnInitialPiniaState">``: a JSON
string that holds JSON, so it is decoded twice. Category pages keep their
product tiles under ``category.pages[<page>].wrapper.tiles`` (72 per page), and
product pages keep the catalog record under ``catalog.products[<slug>]``. The
per-SKU stock (color x size) sits in a second block, ``urbnInitialState``,
under ``product--<slug>.skuSelection.selectorMap``.
"""

from __future__ import annotations

import json
import re
from typing import Dict, List, Optional
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

BASE = "https://www.urbanoutfitters.com"
IMAGE_BASE = "https://images.urbndata.com/is/image/UrbanOutfitters/"
PAGE_SIZE = 72

# Paths robots.txt disallows (plus search, which it blocks as /*search?).
BLOCKED = ("/search", "/claims", "/order-tracking", "/order/", "/password/reset", "/wishlist", "/wp-content/")

PRODUCT_FIELDS = [
    "product_id", "style_number", "name", "brand", "price", "price_high", "list_price", "on_sale", "percent_off",
    "markdown_state", "rating", "review_count", "color_count", "colors", "badges", "promotions", "available",
    "url", "image_url",
]
DETAIL_FIELDS = [
    "product_id", "style_number", "name", "brand", "category", "price", "price_high", "list_price", "on_sale",
    "percent_off", "rating", "review_count", "likes", "color_count", "colors", "sizes", "sku_count",
    "skus_in_stock", "total_stock", "web_exclusive", "pickup_eligible", "description", "url", "image_url",
]


class PageError(ValueError):
    """The HTML has no store data (a block page or an unexpected layout)."""


def _host_ok(netloc: str) -> bool:
    return netloc in ("", "www.urbanoutfitters.com", "urbanoutfitters.com")


def category_url(url: str, page: int = 1) -> str:
    """Absolute category URL for ``page`` (1-based). Filters in the query string are kept."""
    if not url.startswith("http"):
        url = BASE + "/" + url.lstrip("/")
    parts = urlsplit(url)
    if not _host_ok(parts.netloc):
        raise ValueError(f"Not an urbanoutfitters.com URL: {url}")
    path = parts.path.rstrip("/") or "/"
    if path.startswith("/shop/"):
        raise ValueError(f"That is a product URL, not a category: {url}")
    if any(path.startswith(b.rstrip("/")) for b in BLOCKED) or "webview=true" in parts.query:
        raise ValueError(f"robots.txt disallows this path: {url}")
    query = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True) if k != "page"]
    if page > 1:
        query.append(("page", str(page)))
    return urlunsplit(("https", "www.urbanoutfitters.com", path, urlencode(query), ""))


def product_slug(url_or_slug: str) -> str:
    """The product slug from a /shop/ URL, or the slug itself."""
    ref = url_or_slug.strip()
    if "/" not in ref and "?" not in ref:
        return ref
    parts = urlsplit(ref if ref.startswith("http") else BASE + "/" + ref.lstrip("/"))
    if not _host_ok(parts.netloc):
        raise ValueError(f"Not an urbanoutfitters.com URL: {url_or_slug}")
    m = re.match(r"^/shop/([^/?#]+)", parts.path)
    if not m:
        raise ValueError(f"Not a product URL (/shop/<slug>): {url_or_slug}")
    return m.group(1)


def product_url(url_or_slug: str) -> str:
    return f"{BASE}/shop/{product_slug(url_or_slug)}"


def _store(html: str, element_id: str) -> Dict:
    m = re.search(r'<script[^>]*id="%s"[^>]*>(.*?)</script>' % re.escape(element_id), html, re.S)
    if not m:
        raise PageError(f"No {element_id} block in the page (blocked or not an Urban Outfitters page)")
    data = json.loads(m.group(1).strip())
    if isinstance(data, str):
        data = json.loads(data)
    return data


def pinia_state(html: str) -> Dict:
    """The decoded ``urbnInitialPiniaState`` store."""
    return _store(html, "urbnInitialPiniaState")


def _num(value) -> Optional[float]:
    try:
        return float(value) if value is not None else None
    except (TypeError, ValueError):
        return None


def _prices(sku: Dict) -> Dict:
    sale = _num(sku.get("salePriceLow"))
    listp = _num(sku.get("listPriceLow"))
    on_sale = bool(sku.get("hasMarkdown")) or (sale is not None and listp is not None and sale < listp)
    pct = round((1 - sale / listp) * 100) if on_sale and sale and listp else 0
    return {
        "price": sale,
        "price_high": _num(sku.get("salePriceHigh")),
        "list_price": listp,
        "on_sale": on_sale,
        "percent_off": pct,
        "markdown_state": sku.get("markdownState"),
        "available": bool(sku.get("hasAvailableSku")),
    }


def _rating(value) -> Optional[float]:
    number = _num(value)
    return round(number, 2) if number is not None else None


def _image(code: Optional[str]) -> Optional[str]:
    return f"{IMAGE_BASE}{code}?$xlarge$" if code else None


def _colors(sku: Dict) -> List[str]:
    items = ((sku.get("primarySlice") or {}).get("sliceItems")) or []
    return [i.get("displayName") for i in items if i.get("displayName")]


def parse_tile(tile: Dict) -> Dict:
    product = tile.get("product") or {}
    sku = tile.get("skuInfo") or {}
    reviews = tile.get("reviews") or {}
    colors = _colors(sku)
    slug = product.get("productSlug")
    row = {
        "product_id": product.get("productId"),
        "style_number": product.get("styleNumber"),
        "name": product.get("displayName"),
        "brand": product.get("brand"),
    }
    row.update(_prices(sku))
    row.update({
        "rating": _rating(reviews.get("averageRating")),
        "review_count": int(reviews.get("count") or 0),
        "color_count": len(colors) or len(((product.get("facets") or {}).get("colors")) or []),
        "colors": ", ".join(colors),
        "badges": ", ".join(sorted({b.get("type", "") for b in (product.get("badges") or []) if b.get("type")})),
        "promotions": ", ".join(p.get("id", "") for p in (product.get("promotionLabels") or []) if p.get("id")),
        "url": f"{BASE}/shop/{slug}" if slug else None,
        "image_url": _image(tile.get("faceOutImage") or product.get("defaultImage")),
    })
    order = ["product_id", "style_number", "name", "brand", "price", "price_high", "list_price", "on_sale",
             "percent_off", "markdown_state", "rating", "review_count", "color_count", "colors", "badges",
             "promotions", "available", "url", "image_url"]
    return {k: row.get(k) for k in order}


def parse_category(html: str) -> Dict:
    """One category page: products, totals and filters."""
    state = pinia_state(html)
    cat = state.get("category")
    if not cat or "pages" not in cat:
        raise PageError("The store has no category data (not a category page)")
    current = int(cat.get("currentPage") or 1)
    page = (cat.get("pages") or {}).get(str(current)) or {}
    tiles = ((page.get("wrapper") or page).get("tiles")) or []
    products = [parse_tile(t) for t in tiles if t.get("recordType", "PRODUCT") == "PRODUCT" and t.get("product")]
    filters = []
    for facet in cat.get("facets") or []:
        values = [{"value": r.get("value"), "count": r.get("count")} for r in (facet.get("refinements") or [])]
        if values:
            filters.append({"name": facet.get("displayName"), "values": values})
    return {
        "category": cat.get("slug"),
        "page": current,
        "total_pages": int(cat.get("totalPages") or 0),
        "total_products": int(cat.get("totalRecordCount") or 0),
        "page_size": len(tiles) or PAGE_SIZE,
        "products": products,
        "filters": filters,
    }


def parse_product(html: str, slug: Optional[str] = None) -> Dict:
    """One product page: prices, rating, likes and the stock of every color and size."""
    state = pinia_state(html)
    products = ((state.get("catalog") or {}).get("products")) or {}
    if not products:
        raise PageError("The store has no catalog data (not a product page)")
    if slug is None:
        slug = ((state.get("product") or {}).get("currentSlug")) or next(iter(products))
    record = products.get(slug) or next(iter(products.values()))
    product = record.get("product") or {}
    if not product.get("displayName"):
        raise PageError("The product record is empty")
    sku = record.get("skuInfo") or {}
    reviews = record.get("reviews") or {}
    color_names = {i.get("code"): i.get("displayName") for i in ((sku.get("primarySlice") or {}).get("sliceItems") or [])}

    skus: List[Dict] = []
    try:
        legacy = _store(html, "urbnInitialState")
        block = legacy.get(f"product--{slug}") or next((v for k, v in legacy.items() if k.startswith("product--")), {})
        selector = ((block.get("skuSelection") or {}).get("selectorMap")) or {}
    except PageError:
        selector = {}
    for key, s in selector.items():
        if not isinstance(s, dict):  # sizes that exist in the grid but have no SKU come back as null
            continue
        color, size_type = (key.split("|") + ["", ""])[:2]
        stock = int(s.get("stockLevel") or 0)
        skus.append({
            "sku_id": s.get("skuId"),
            "color_code": s.get("colorId") or color,
            "color": color_names.get(s.get("colorId") or color),
            "size": s.get("size"),
            "size_type": size_type,
            "stock": stock,
            "in_stock": stock > 0,
            "list_price": _num(s.get("listPrice")),
            "sale_price": _num(s.get("salePrice")),
        })
    sizes: List[str] = []
    for item in ((sku.get("secondarySlice") or {}).get("sliceItems")) or []:
        for size in item.get("includedSizes") or []:
            name = size.get("displayName")
            if name and name not in sizes:
                sizes.append(name)

    row = {
        "product_id": product.get("productId") or record.get("productId"),
        "style_number": product.get("styleNumber"),
        "name": product.get("displayName"),
        "brand": product.get("brand"),
        "category": ((product.get("parentCategory") or {}).get("displayName")),
    }
    prices = _prices(sku)
    prices.pop("markdown_state")
    prices.pop("available")
    row.update(prices)
    row.update({
        "rating": _rating(reviews.get("averageRating")),
        "review_count": int(reviews.get("count") or 0),
        "likes": int(((record.get("social") or {}).get("likes")) or 0),
        "color_count": len(color_names),
        "colors": ", ".join(n for n in color_names.values() if n),
        "sizes": ", ".join(sizes),
        "sku_count": len(skus),
        "skus_in_stock": sum(1 for s in skus if s["in_stock"]),
        "total_stock": sum(s["stock"] for s in skus),
        "web_exclusive": bool(product.get("webExclusive")),
        "pickup_eligible": bool(product.get("availableForISPU")),
        "description": (product.get("longDescription") or "").strip(),
        "url": f"{BASE}/shop/{record.get('productSlug') or slug}",
        "image_url": _image(product.get("defaultImage")),
        "skus": skus,
    })
    return row
