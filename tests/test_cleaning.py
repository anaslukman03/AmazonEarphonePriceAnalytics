import pandas as pd

from amazon_earphones.cleaning import (
    add_discount_percent,
    clean_pipeline,
    clean_product_name,
    normalize_brand,
    parse_rating_and_reviews,
)


def _raw_row(**overrides):
    row = {
        "Product Name": "Sony Wireless Earbuds - 40H Playtime",
        "Price": "$49.99",
        "Original Price": "$69.99",
        "Brand": "SONY",
        "Rating": "4.5 out of 5 stars",
        "Number of Reviews": "1,234",
        "Delivery Info": "FREE delivery Tomorrow",
        "Product URL": "https://www.amazon.com/dp/B0TEST1",
    }
    row.update(overrides)
    return row


def test_clean_product_name_strips_suffix():
    assert clean_product_name("Sony Earbuds - 40H Playtime") == "Sony Earbuds"
    assert clean_product_name("Sony Earbuds | Model 123") == "Sony Earbuds"
    assert clean_product_name("Sony Earbuds: 2025 Edition") == "Sony Earbuds"
    assert clean_product_name("Plain Name") == "Plain Name"


def test_normalize_brand_drops_placeholders_and_numeric():
    df = pd.DataFrame({"Brand": ["sony", "N/A", "123", "jbl"]})
    out = normalize_brand(df)
    assert list(out["Brand"]) == ["SONY", "JBL"]


def test_parse_rating_and_reviews_handles_missing():
    df = pd.DataFrame({
        "Rating": ["4.5 out of 5 stars", "N/A"],
        "Number of Reviews": ["1,234", "N/A"],
    })
    out = parse_rating_and_reviews(df)
    assert out["Rating"].tolist() == [4.5, 0.0]
    assert out["Number of Reviews"].tolist() == [1234, 0]


def test_clean_pipeline_end_to_end_happy_path():
    raw_df = pd.DataFrame([_raw_row()])
    cleaned = clean_pipeline(raw_df)
    assert len(cleaned) == 1
    row = cleaned.iloc[0]
    assert row["Product Name"] == "Sony Wireless Earbuds"
    assert row["Price"] == 49.99
    assert row["Original Price"] == 69.99
    assert row["Brand"] == "SONY"


def test_clean_pipeline_drops_rows_missing_price():
    raw_df = pd.DataFrame([_raw_row(Price=None)])
    cleaned = clean_pipeline(raw_df)
    assert len(cleaned) == 0


def test_clean_pipeline_drops_rows_missing_brand():
    raw_df = pd.DataFrame([_raw_row(Brand="N/A")])
    cleaned = clean_pipeline(raw_df)
    assert len(cleaned) == 0


def test_clean_pipeline_dedupes_on_url():
    raw_df = pd.DataFrame([_raw_row(), _raw_row(**{"Product Name": "Sony Wireless Earbuds - different suffix"})])
    cleaned = clean_pipeline(raw_df)
    assert len(cleaned) == 1


def test_add_discount_percent_computes_and_filters():
    df = pd.DataFrame({
        "Price": [50.0, 100.0],
        "Original Price": [100.0, 100.0],
    })
    out = add_discount_percent(df)
    # Second row has 0% discount and should be filtered out.
    assert len(out) == 1
    assert out.iloc[0]["Discount %"] == 50.0
