"""Reshape the cleaned, flat listing table into a small star schema.

A star schema (one fact table + descriptive dimension tables) is the standard
shape for anything that will be loaded into a BI tool (Power BI, Tableau) or a
warehouse: it keeps the fact table narrow and numeric, and pushes repeated
descriptive attributes (brand name) into their own table, which is both more
compact and matches how Power BI's relationship model expects data.
"""

from __future__ import annotations

import datetime as dt
import hashlib

import pandas as pd


def _listing_id(url: str) -> str:
    """Stable surrogate key derived from the product URL."""
    return hashlib.sha1(url.encode("utf-8")).hexdigest()[:12]


def build_dim_brand(df: pd.DataFrame) -> pd.DataFrame:
    brands = sorted(df["Brand"].dropna().unique())
    return pd.DataFrame({
        "brand_id": range(1, len(brands) + 1),
        "brand_name": brands,
    })


def build_fact_listings(df: pd.DataFrame, dim_brand: pd.DataFrame, as_of: dt.date | None = None) -> pd.DataFrame:
    as_of = as_of or dt.date.today()
    fact = df.merge(dim_brand, left_on="Brand", right_on="brand_name", how="left")
    fact["listing_id"] = fact["Product URL"].apply(_listing_id)
    fact["date_id"] = as_of.strftime("%Y%m%d")

    return fact.rename(columns={
        "Product Name": "product_name",
        "Price": "price_usd",
        "Original Price": "original_price_usd",
        "Discount %": "discount_pct",
        "Rating": "rating",
        "Number of Reviews": "review_count",
        "Delivery Info": "delivery_info",
        "Product URL": "product_url",
    })[[
        "listing_id", "date_id", "brand_id", "product_name", "price_usd",
        "original_price_usd", "discount_pct", "rating", "review_count",
        "delivery_info", "product_url",
    ]]


def build_dim_date(as_of: dt.date | None = None) -> pd.DataFrame:
    as_of = as_of or dt.date.today()
    return pd.DataFrame([{
        "date_id": as_of.strftime("%Y%m%d"),
        "date": as_of.isoformat(),
        "year": as_of.year,
        "month": as_of.month,
        "day": as_of.day,
    }])


def build_star_schema(df: pd.DataFrame, as_of: dt.date | None = None) -> dict[str, pd.DataFrame]:
    dim_brand = build_dim_brand(df)
    fact_listings = build_fact_listings(df, dim_brand, as_of=as_of)
    dim_date = build_dim_date(as_of=as_of)
    return {
        "fact_listings": fact_listings,
        "dim_brand": dim_brand,
        "dim_date": dim_date,
    }
