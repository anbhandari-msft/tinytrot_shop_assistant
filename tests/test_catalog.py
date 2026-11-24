from tinytrot_shop_assistant.catalog import (
    CATALOG,
    check_stock,
    get_return_policy,
    search_products,
    stock_label,
)

STOCK_LABELS = {"in stock", "only a few left", "out of stock"}


def test_out_of_stock_is_not_the_same_as_not_offered():
    out = check_stock("TT-PB-01", "2-3Y")
    assert out["age_range_offered"] is True
    assert out["status"] == "out of stock"


def test_age_range_not_offered_lists_offered_ranges():
    result = check_stock("TT-PB-01", "12-18M")
    assert result["found"] is True
    assert result["age_range_offered"] is False
    assert "2-3Y" in result["offered_age_ranges"]
    assert "status" not in result and "price_inr" not in result


def test_unknown_sku_is_not_found():
    assert check_stock("NOPE", "2-3Y") == {"found": False, "sku": "NOPE"}


def test_offered_age_range_returns_status_and_price():
    result = check_stock("TT-PB-01", "10-11Y")
    assert result["status"] == "only a few left"
    assert result["price_inr"] == 2499


def test_search_matches_words_not_substring():
    # Regression: "velvet blazer" once missed "Velvet Party Blazer".
    skus = [p["sku"] for p in search_products("velvet blazer")]
    assert skus == ["TT-PB-01"]


def test_search_filters_are_case_insensitive():
    skus = {p["sku"] for p in search_products(category="party", gender="girls")}
    assert skus == {"TT-PD-01"}


def test_search_with_no_match_returns_empty_list():
    assert search_products("school shoes") == []


def test_stock_label_thresholds():
    assert stock_label(0) == "out of stock"
    assert stock_label(2) == "only a few left"
    assert stock_label(3) == "in stock"


def test_exact_stock_counts_never_leave_the_catalog():
    for product in search_products():
        assert set(product["age_ranges"].values()) <= STOCK_LABELS
    for product in CATALOG:
        for age_range in product.stock_by_age_range:
            assert check_stock(product.sku, age_range)["status"] in STOCK_LABELS


def test_return_policy_mentions_7_days():
    assert "7 days" in get_return_policy()["return_policy"]
