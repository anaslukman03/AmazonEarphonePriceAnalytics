import pandas as pd

from amazon_earphones.quality import run_quality_checks


def _good_fact_df():
    return pd.DataFrame({
        "listing_id": ["a", "b"],
        "product_name": ["Sony Earbuds", "JBL Earbuds"],
        "price_usd": [49.99, 29.99],
        "original_price_usd": [69.99, 39.99],
        "brand_id": [1, 2],
        "rating": [4.5, 4.0],
        "discount_pct": [28.58, 25.01],
        "product_url": ["https://x/a", "https://x/b"],
    })


def test_all_checks_pass_on_clean_data():
    report = run_quality_checks(_good_fact_df())
    assert report["all_passed"] is True
    assert report["row_count"] == 2
    assert all(c["passed"] for c in report["checks"])


def test_detects_price_above_original():
    df = _good_fact_df()
    df.loc[0, "price_usd"] = 999.0
    report = run_quality_checks(df)
    assert report["all_passed"] is False
    names = {c["name"]: c for c in report["checks"]}
    assert names["price_not_above_original"]["passed"] is False


def test_detects_rating_out_of_range():
    df = _good_fact_df()
    df.loc[0, "rating"] = 7.0
    report = run_quality_checks(df)
    names = {c["name"]: c for c in report["checks"]}
    assert names["rating_in_range_0_5"]["passed"] is False


def test_detects_duplicate_listing_id():
    df = _good_fact_df()
    df.loc[1, "listing_id"] = df.loc[0, "listing_id"]
    report = run_quality_checks(df)
    names = {c["name"]: c for c in report["checks"]}
    assert names["unique_listing_id"]["passed"] is False
