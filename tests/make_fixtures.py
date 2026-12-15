"""Write the fictional HTML fixtures the tests read.

The shapes follow Urban Outfitters' embedded stores (urbnInitialPiniaState and
urbnInitialState, each a JSON string holding JSON); every brand, product and
number is invented.
"""

import json
import os

HERE = os.path.join(os.path.dirname(__file__), "fixtures")


def tile(n, brand, price, listp, rating, reviews, badges=None):
    slug = f"examplewerk-tee-{n}"
    return {
        "faceOutColorCode": "001",
        "faceOutImage": f"10000{n}_001_b",
        "recordType": "PRODUCT",
        "product": {
            "brand": brand, "displayName": f"{brand} Example Tee {n}", "productId": f"UO-10000{n}-000",
            "styleNumber": f"10000{n}", "productSlug": slug, "defaultImage": f"10000{n}_001_b",
            "badges": badges, "promotionLabels": [{"id": "EXAMPLE-OFFER"}] if n == 0 else [],
            "facets": {"colors": [{"colorId": "001"}, {"colorId": "002"}]},
        },
        "reviews": {"averageRating": rating, "count": reviews},
        "skuInfo": {
            "hasAvailableSku": True, "hasMarkdown": price < listp, "listPriceHigh": listp, "listPriceLow": listp,
            "salePriceHigh": price, "salePriceLow": price, "markdownState": "TEMPORARY" if price < listp else "NONE",
            "primarySlice": {"sliceItems": [{"code": "001", "displayName": "Black"}, {"code": "002", "displayName": "Cream"}]},
        },
    }


def store(element_id, data):
    # Double-encoded, like the real page: a JSON string whose content is JSON.
    return f'<script nonce="x" type="mime/invalid" id="{element_id}">\n    {json.dumps(json.dumps(data))}\n</script>'


def page(*blocks):
    return "<!doctype html><html><head><title>Example</title></head><body><div id='app'></div>" + "".join(blocks) + "</body></html>"


def category(number, tiles):
    pinia = {"category": {
        "slug": "example-tops", "currentPage": number, "totalPages": 2, "totalRecordCount": 3,
        "pages": {str(number): {"wrapper": {"__freeze__": True, "tiles": tiles}}},
        "facets": [{"displayName": "Brand", "refinements": [{"value": "Examplewerk", "count": 2}, {"value": "Sampleco", "count": 1}]},
                   {"displayName": "Empty", "refinements": []}],
    }}
    return page(store("urbnInitialState", {"quickshop": {}}), store("urbnInitialPiniaState", pinia))


def product():
    slug = "examplewerk-tee-0"
    pinia = {
        "product": {"currentSlug": slug},
        "catalog": {"products": {slug: {
            "productSlug": slug, "productId": "UO-100000-000",
            "product": {"displayName": "Examplewerk Example Tee 0", "brand": "Examplewerk", "productId": "UO-100000-000",
                        "styleNumber": "100000", "defaultImage": "100000_001_b", "webExclusive": True, "availableForISPU": False,
                        "parentCategory": {"displayName": "Women's > Tops > Example Tees"},
                        "longDescription": "A fictional tee for tests. "},
            "skuInfo": {
                "hasAvailableSku": True, "hasMarkdown": True, "listPriceLow": 40, "listPriceHigh": 40,
                "salePriceLow": 30, "salePriceHigh": 30, "markdownState": "TEMPORARY",
                "primarySlice": {"sliceItems": [{"code": "001", "displayName": "Black"}, {"code": "002", "displayName": "Cream"}]},
                "secondarySlice": {"sliceItems": [{"code": "REGULAR", "includedSizes": [{"displayName": "S"}, {"displayName": "M"}]}]},
            },
            "reviews": {"count": 12, "averageRating": 4.5},
            "social": {"likes": 321},
        }}},
    }
    sku = lambda sid, color, size, stock: {"skuId": sid, "colorId": color, "size": size, "stockLevel": stock,
                                           "listPrice": 40, "salePrice": 30, "availableStatus": 1000 if stock else 1111}
    legacy = {"quickshop": {}, f"product--{slug}": {"skuSelection": {"selectorMap": {
        "001|REGULAR|5000": sku("900001", "001", "S", 10),
        "001|REGULAR|6000": sku("900002", "001", "M", 0),
        "002|REGULAR|5000": sku("900003", "002", "S", 5),
        "002|REGULAR|6000": sku("900004", "002", "M", 7),
        "002|REGULAR|7000": None,
    }}}}
    return page(store("urbnInitialState", legacy), store("urbnInitialPiniaState", pinia))


BLOCKED = ('<html lang="en"><head><title>example</title></head><body><p id="cmsg">Please enable JS and disable any ad blocker</p>'
           "<script>var dd={'rt':'c'}</script></body></html>")


def main():
    os.makedirs(HERE, exist_ok=True)
    files = {
        "category_page1.html": category(1, [tile(0, "Examplewerk", 30, 40, 4.5, 12, [{"type": "NEW_COLOR_AVAILABLE"}]),
                                            tile(1, "Sampleco", 25, 25, 4.0, 3)]),
        "category_page2.html": category(2, [tile(2, "Examplewerk", 55, 55, None, 0), tile(1, "Sampleco", 25, 25, 4.0, 3)]),
        "product_page.html": product(),
        "blocked_page.html": BLOCKED,
    }
    for name, html in files.items():
        with open(os.path.join(HERE, name), "w", encoding="utf-8") as handle:
            handle.write(html)


if __name__ == "__main__":
    main()
