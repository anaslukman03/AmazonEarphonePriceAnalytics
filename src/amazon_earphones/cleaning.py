"""Data cleaning functions, refactored from the original exploratory notebook.

Each function does one cleaning step and returns a new DataFrame, so the steps
can be unit tested individually and composed in `clean_pipeline`.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .config import PLACEHOLDER_BRANDS

REQUIRED_COLUMNS = [
    "Product Name", "Price", "Original Price", "Brand",
    "Rating", "Number of Reviews", "Delivery Info", "Product URL",
]


def _strip_currency(series: pd.Series) -> pd.Series:
    return (
        series.astype(str)
        .str.replace("$", "", regex=False)
        .str.replace(",", "", regex=False)
        .str.replace("RM", "", regex=False)
        .str.replace("EUR", "", regex=False)
        .str.strip()
    )


def clean_product_name(text: object) -> object:
    """Keep only the main product name, before any separator / suffix."""
    if pd.isna(text):
        return text
    text = str(text).strip()
    for sep in (" - ", " | ", ": "):
        if sep in text:
            text = text.split(sep)[0]
    return " ".join(text.split())


def drop_missing_price(df: pd.DataFrame) -> pd.DataFrame:
    """Step 1: rows with no listed price carry no pricing signal; drop them."""
    return df.dropna(subset=["Price"]).copy()


def parse_price(df: pd.DataFrame) -> pd.DataFrame:
    """Step 2: parse the display price string into a numeric column."""
    df = df.copy()
    df["Price"] = pd.to_numeric(_strip_currency(df["Price"]), errors="coerce")
    return df.dropna(subset=["Price"])


def normalize_product_names(df: pd.DataFrame) -> pd.DataFrame:
    """Step 3: strip marketing suffixes and drop exact-duplicate names."""
    df = df.copy()
    df["Product Name"] = df["Product Name"].apply(clean_product_name)
    return df.drop_duplicates(subset=["Product Name"])


def parse_original_price(df: pd.DataFrame) -> pd.DataFrame:
    """Step 4: parse the strike-through "original price" into a numeric column."""
    df = df.copy()
    df["Original Price"] = pd.to_numeric(_strip_currency(df["Original Price"]), errors="coerce")
    return df


def normalize_brand(df: pd.DataFrame) -> pd.DataFrame:
    """Step 5: uppercase brand names, drop numeric/placeholder brand values."""
    df = df.copy()
    brand = df["Brand"].astype(str).str.strip().str.upper()
    brand = brand.where(~brand.str.fullmatch(r"\d+(\.\d+)?"), np.nan)
    brand = brand.replace(list(PLACEHOLDER_BRANDS | {b.upper() for b in PLACEHOLDER_BRANDS}), np.nan)
    df["Brand"] = brand
    return df.dropna(subset=["Brand"])


def drop_missing_original_price(df: pd.DataFrame) -> pd.DataFrame:
    """Step 6: a listing with no original price can't yield a discount %; drop it."""
    return df.dropna(subset=["Original Price"]).copy()


def parse_rating_and_reviews(df: pd.DataFrame) -> pd.DataFrame:
    """Step 7: parse "4.5 out of 5 stars" -> 4.5, and "1,234" -> 1234; fill missing with 0."""
    df = df.copy()
    df["Rating"] = pd.to_numeric(
        df["Rating"].astype(str).str.replace(" out of 5 stars", "", regex=False),
        errors="coerce",
    ).fillna(0.0)
    df["Number of Reviews"] = pd.to_numeric(
        df["Number of Reviews"].astype(str).str.replace(",", "", regex=False),
        errors="coerce",
    ).fillna(0).astype(int)
    return df


def clean_delivery_info(df: pd.DataFrame) -> pd.DataFrame:
    """Step 8: collapse newlines/whitespace in free-text delivery strings."""
    df = df.copy()
    df["Delivery Info"] = (
        df["Delivery Info"].astype(str).str.replace("\n", " ", regex=False).str.strip()
    )
    return df


def drop_missing_or_duplicate_urls(df: pd.DataFrame) -> pd.DataFrame:
    """Step 9: a listing needs a stable URL to be useful downstream; de-dupe on it."""
    df = df.dropna(subset=["Product URL"]).copy()
    return df.drop_duplicates(subset=["Product URL"]).reset_index(drop=True)


def clean_pipeline(raw_df: pd.DataFrame) -> pd.DataFrame:
    """Run the full cleaning pipeline in the same order as the original notebook."""
    df = raw_df.copy()
    df = drop_missing_price(df)
    df = parse_price(df)
    df = normalize_product_names(df)
    df = parse_original_price(df)
    df = normalize_brand(df)
    df = drop_missing_original_price(df)
    df = parse_rating_and_reviews(df)
    df = clean_delivery_info(df)
    df = drop_missing_or_duplicate_urls(df)
    return df[REQUIRED_COLUMNS]


def add_discount_percent(df: pd.DataFrame) -> pd.DataFrame:
    """Derive Discount % from Original Price vs Price; keep only valid (>0) discounts."""
    df = df.copy()
    df["Discount %"] = ((df["Original Price"] - df["Price"]) / df["Original Price"] * 100).round(2)
    return df[df["Discount %"] > 0].reset_index(drop=True)
