# urbanoutfitters-scraper

[![PyPI](https://img.shields.io/pypi/v/urbanoutfitters-scraper)](https://pypi.org/project/urbanoutfitters-scraper/)
[![Python](https://img.shields.io/pypi/pyversions/urbanoutfitters-scraper)](https://pypi.org/project/urbanoutfitters-scraper/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

A Python scraper for [Urban Outfitters](https://www.urbanoutfitters.com) product data. Two jobs:

- **Categories:** every product of a category URL with sale price and list price, percent off, markdown state, rating and review count, colors, badges and promotions.
- **Product pages:** category path, likes, sizes, description, and the stock of every color and size (one SKU per row if you want it).

Output as Python dicts, JSON or CSV.

```bash
pip install urbanoutfitters-scraper
```

## Why a plain request fails

Urban Outfitters runs DataDome. A plain request gets a 403 and a "Please enable JS and disable any ad blocker" challenge page:

| Request | Result |
| --- | --- |
| `requests.get(...)` | 403, DataDome challenge page (779 bytes) |
| Scrape.do, default | 200, the full server-rendered page (about 1.2 MB) in 2 to 4 seconds |

Pages are fetched through the [Scrape.do](https://scrape.do/?utm_source=github&utm_medium=readme&utm_campaign=urbanoutfitters-scraper) API: 1 credit per page, no browser rendering and no residential IPs needed. You need a Scrape.do API token; the free plan includes 1,000 credits a month.

## Where the data is

Urban Outfitters is a Vue app, and the server embeds its whole store in the HTML: `<script type="mime/invalid" id="urbnInitialPiniaState">`. The content is a JSON string that holds JSON, so it is decoded twice. A category page keeps its product tiles under `category.pages[<page>].wrapper.tiles` with the total count, page count and filters next to them; a product page keeps its record under `catalog.products[<slug>]`. The stock of every color and size sits in a second block, `urbnInitialState`, under `product--<slug>.skuSelection.selectorMap`.

## Paging

The server renders 72 products per category page, and `?page=N` moves through them. Women's Tops (997 listed products) took 14 requests, 14 credits, and gave 989 unique products. Search pages and the other paths robots.txt disallows are refused before any request is sent.

## Quick start

```python
from urbanoutfitters_scraper import UrbanOutfittersScraper

uo = UrbanOutfittersScraper(token="YOUR_SCRAPEDO_TOKEN")  # or set SCRAPEDO_TOKEN

tops = uo.category("https://www.urbanoutfitters.com/womens-tops")
for p in tops[:3]:
    print(p["brand"], p["name"], p["price"], p["list_price"], p["rating"], p["review_count"])

detail = uo.product(tops[0]["url"])
print(detail["total_stock"], detail["skus_in_stock"], "of", detail["sku_count"], "SKUs in stock")
for sku in detail["skus"][:5]:
    print(sku["color"], sku["size"], sku["stock"])
```

### Command line

```bash
export SCRAPEDO_TOKEN=your_token

urbanoutfitters-scraper category "https://www.urbanoutfitters.com/womens-tops" -f csv -o womens-tops.csv
urbanoutfitters-scraper category "https://www.urbanoutfitters.com/mens-clothing" --max-products 144 -f csv -o mens.csv
urbanoutfitters-scraper product -i womens-tops.csv --limit 10 -f csv -o details.csv
urbanoutfitters-scraper product <product-slug> --skus -f csv -o stock.csv
```

`category` takes any category URL, including the filters you set on the site. `product` takes a slug or a `/shop/` URL and reads the `url` column of the category CSV, so the commands chain. `--skus` writes one row per color and size with its stock.

### Output

Category row (from the fictional test page in [`tests/fixtures`](tests/fixtures/category_page1.html)):

```json
{
  "product_id": "UO-100000-000",
  "style_number": "100000",
  "name": "Examplewerk Example Tee 0",
  "brand": "Examplewerk",
  "price": 30.0,
  "price_high": 30.0,
  "list_price": 40.0,
  "on_sale": true,
  "percent_off": 25,
  "markdown_state": "TEMPORARY",
  "rating": 4.5,
  "review_count": 12,
  "color_count": 2,
  "colors": "Black, Cream",
  "badges": "NEW_COLOR_AVAILABLE",
  "promotions": "EXAMPLE-OFFER",
  "available": true,
  "url": "https://www.urbanoutfitters.com/shop/examplewerk-tee-0",
  "image_url": "https://images.urbndata.com/is/image/UrbanOutfitters/100000_001_b?$xlarge$"
}
```

Product page (fictional, two of its four SKUs):

```json
{
  "product_id": "UO-100000-000",
  "name": "Examplewerk Example Tee 0",
  "brand": "Examplewerk",
  "category": "Women's > Tops > Example Tees",
  "price": 30.0,
  "list_price": 40.0,
  "on_sale": true,
  "percent_off": 25,
  "rating": 4.5,
  "review_count": 12,
  "likes": 321,
  "colors": "Black, Cream",
  "sizes": "S, M",
  "sku_count": 4,
  "skus_in_stock": 3,
  "total_stock": 22,
  "web_exclusive": true,
  "pickup_eligible": false,
  "description": "A fictional tee for tests.",
  "url": "https://www.urbanoutfitters.com/shop/examplewerk-tee-0",
  "skus": [
    {"sku_id": "900001", "color": "Black", "size": "S", "stock": 10, "in_stock": true, "list_price": 40.0, "sale_price": 30.0},
    {"sku_id": "900002", "color": "Black", "size": "M", "stock": 0, "in_stock": false, "list_price": 40.0, "sale_price": 30.0}
  ]
}
```

The scraper does not collect review texts or reviewer details, only the rating and the count.

## Using it responsibly

The scraper only requests category and product pages that robots.txt allows, one request per second by default. Read Urban Outfitters' terms of use before any commercial or large-scale use, and keep volumes modest. This is not legal advice.

## Run it at scale with Scrape.do

Every category or product page is one Scrape.do call at 1 credit: no proxy pool to run, no DataDome to work around, no browser to host. 1,000 free credits cover about 1,000 pages, up to 72,000 products from category pages. [Get 1000 free credits and start scraping with Scrape.do](https://dashboard.scrape.do/sign-up?utm_source=github&utm_medium=readme&utm_campaign=urbanoutfitters-scraper).

Also: [Apify actor](https://apify.com/scrapedo/urbanoutfitters-scraper) (no code) · [Hugging Face Space](https://huggingface.co/spaces/bugrahans/urbanoutfitters-scraper) (demo).

## License

MIT
