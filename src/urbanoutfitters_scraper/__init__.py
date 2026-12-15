"""Scrape Urban Outfitters category listings (prices, markdowns, ratings) and product pages (stock per color and size) with Python."""

from .client import ScrapeError, UrbanOutfittersScraper
from .parser import (
    DETAIL_FIELDS,
    PRODUCT_FIELDS,
    PageError,
    category_url,
    parse_category,
    parse_product,
    pinia_state,
    product_slug,
    product_url,
)

__version__ = "0.1.0"

__all__ = [
    "UrbanOutfittersScraper",
    "ScrapeError",
    "PageError",
    "DETAIL_FIELDS",
    "PRODUCT_FIELDS",
    "category_url",
    "parse_category",
    "parse_product",
    "pinia_state",
    "product_slug",
    "product_url",
]
