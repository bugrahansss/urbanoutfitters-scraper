"""Read a category, then open the five most-reviewed products for their stock per color and size.

    SCRAPEDO_TOKEN=... python examples/category_to_stock.py "https://www.urbanoutfitters.com/womens-tops"
"""

import sys

from urbanoutfitters_scraper import UrbanOutfittersScraper

url = sys.argv[1] if len(sys.argv) > 1 else "https://www.urbanoutfitters.com/womens-tops"
uo = UrbanOutfittersScraper()

products = uo.category(url)
on_sale = [p for p in products if p["on_sale"]]
print(f"{len(products)} products, {len(on_sale)} on sale")

for p in sorted(products, key=lambda p: p["review_count"] or 0, reverse=True)[:5]:
    d = uo.product(p["url"])
    print(f"{d['name'][:48]:<48} ${d['price']:>7.2f}  {d['rating']}★ ({d['review_count']:,})  "
          f"{d['skus_in_stock']}/{d['sku_count']} SKUs in stock, {d['total_stock']:,} units")

print(f"{uo.requests} requests", file=sys.stderr)
