"""Tinytrot Wardrobe catalog and lookup functions. Plain Python: no AI involved."""

from dataclasses import dataclass
from typing import Any

LOW_STOCK_THRESHOLD = 2

RETURN_POLICY = (
    "Items can be returned or exchanged within 7 days of delivery if unused, "
    "unwashed, and in original packaging with tags attached."
)

@dataclass(frozen=True)
class Product:
    sku: str
    name: str
    category: str
    gender: str
    price_inr: int
    stock_by_age_range: dict[str, int]


CATALOG: list[Product] = [
    Product("TT-CT-01", "Tinytrot Cotton Flutter-Sleeve Casual Top", "Casual", "Girls", 599,
            {"18-24M": 0, "2-3Y": 5, "4-5Y": 6, "6-7Y": 3, "8-9Y": 2, "10-11Y": 5, "12Y": 4}),
    Product("TT-CS-01", "Tinytrot Everyday Woven Casual Shorts Set", "Casual", "Boys", 899,
            {"12-18M": 4, "18-24M": 7, "2-3Y": 5, "4-5Y": 3}),
    Product("TT-FS-01", "Tinytrot Crisp Poplin Formal Shirt", "Formal", "Boys", 1299,
            {"2-3Y": 0, "4-5Y": 4, "6-7Y": 5, "8-9Y": 2, "10-11Y": 4, "12Y": 0}),
    Product("TT-FD-01", "Tinytrot Pleated Formal Pinafore Dress", "Formal", "Girls", 1499,
            {"18-24M": 2, "2-3Y": 3, "4-5Y": 4, "6-7Y": 0}),
    Product("TT-PB-01", "Tinytrot Velvet Party Blazer & Trouser Set", "Party", "Boys", 2499,
            {"2-3Y": 0, "4-5Y": 3, "6-7Y": 3, "8-9Y": 1, "10-11Y": 2, "12Y": 3}),
    Product("TT-PD-01", "Tinytrot Shimmer Fit-and-Flare Party Dress", "Party", "Girls", 1999,
            {"12-18M": 0, "18-24M": 3, "2-3Y": 4, "4-5Y": 3, "6-7Y": 2, "8-9Y": 3, "10-11Y": 0, "12Y": 2}),
]

_BY_SKU = {p.sku: p for p in CATALOG}


def stock_label(qty: int) -> str:
    if qty <= 0:
        return "out of stock"
    if qty <= LOW_STOCK_THRESHOLD:
        return "only a few left"
    return "in stock"

def _summary(p: Product) -> dict[str, Any]:
    return {
        "sku": p.sku,
        "name": p.name,
        "category": p.category,
        "gender": p.gender,
        "price_inr": p.price_inr,
        "age_ranges": {age_range: stock_label(qty) for age_range, qty in p.stock_by_age_range.items()},
    }


def search_products(
    query: str | None = None,
    category: str | None = None,
    gender: str | None = None,
) -> list[dict[str, Any]]:
    """Return products matching all given filters (case-insensitive). No filters returns everything."""
    words = query.lower().split() if query else []
    results = []
    for p in CATALOG:
        if not all(word in p.name.lower() for word in words):
            continue
        if category and category.lower() != p.category.lower():
            continue
        if gender and gender.lower() != p.gender.lower():
            continue
        results.append(_summary(p))
    return results


def check_stock(sku: str, age_range: str) -> dict[str, Any]:
    product = _BY_SKU.get(sku)
    if product is None:
        return {"found": False, "sku": sku}

    qty = product.stock_by_age_range.get(age_range)
    if qty is None:
        return {
            "found": True,
            "name": product.name,
            "age_range": age_range,
            "age_range_offered": False,
            "offered_age_ranges": list(product.stock_by_age_range),
        }

    return {
        "found": True,
        "name": product.name,
        "age_range": age_range,
        "age_range_offered": True,
        "status": stock_label(qty),
        "price_inr": product.price_inr,
    }


def get_return_policy() -> dict[str, str]:
    return {"return_policy": RETURN_POLICY}