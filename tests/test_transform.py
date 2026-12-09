import datetime as dt

import pandas as pd

from amazon_earphones.transform import build_dim_brand, build_fact_listings, build_star_schema


def _cleaned_df():
    return pd.DataFrame({
        "Product Name": ["Sony Earbuds", "JBL Earbuds"],
        "Price": [49.99, 29.99],
        "Original Price": [69.99, 39.99],
        "Brand": ["SONY", "JBL"],
        "Rating": [4.5, 4.0],
        "Number of Reviews": [1234, 500],
        "Delivery Info": ["FREE delivery Tomorrow", "FREE delivery Monday"],
        "Product URL": ["https://www.amazon.com/dp/B0A", "https://www.amazon.com/dp/B0B"],
        "Discount %": [28.58, 25.01],
    })


def test_build_dim_brand_is_unique_and_sorted():
    dim_brand = build_dim_brand(_cleaned_df())
    assert dim_brand["brand_name"].tolist() == ["JBL", "SONY"]
    assert dim_brand["brand_id"].tolist() == [1, 2]


def test_build_fact_listings_has_stable_surrogate_key():
    df = _cleaned_df()
    dim_brand = build_dim_brand(df)
    fact = build_fact_listings(df, dim_brand, as_of=dt.date(2026, 1, 1))
    assert fact["date_id"].eq("20260101").all()
    assert fact["listing_id"].is_unique
    assert set(fact["brand_id"]) == set(dim_brand["brand_id"])


def test_build_star_schema_returns_three_tables():
    star = build_star_schema(_cleaned_df(), as_of=dt.date(2026, 1, 1))
    assert set(star.keys()) == {"fact_listings", "dim_brand", "dim_date"}
    assert len(star["fact_listings"]) == 2
    assert len(star["dim_date"]) == 1
