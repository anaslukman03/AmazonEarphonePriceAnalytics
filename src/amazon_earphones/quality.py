"""Lightweight data-quality checks for the cleaned dataset.

This is a hand-rolled stand-in for a tool like Great Expectations: a small set
of named assertions that each return a pass/fail result plus a human-readable
detail, so a pipeline run produces an auditable quality report instead of a
silent assumption that the data "looks fine".
"""

from __future__ import annotations

from dataclasses import dataclass, asdict
from datetime import datetime, timezone

import pandas as pd


@dataclass
class CheckResult:
    name: str
    passed: bool
    detail: str


def check_no_null_required_fields(df: pd.DataFrame) -> CheckResult:
    required = ["product_name", "price_usd", "brand_id", "product_url"]
    nulls = df[required].isna().sum()
    bad = nulls[nulls > 0]
    return CheckResult(
        name="no_null_required_fields",
        passed=bad.empty,
        detail="OK" if bad.empty else f"Null counts: {bad.to_dict()}",
    )


def check_price_positive(df: pd.DataFrame) -> CheckResult:
    bad = int((df["price_usd"] <= 0).sum())
    return CheckResult("price_positive", bad == 0, "OK" if bad == 0 else f"{bad} rows with price <= 0")


def check_rating_in_range(df: pd.DataFrame) -> CheckResult:
    bad = int((~df["rating"].between(0, 5)).sum())
    return CheckResult("rating_in_range_0_5", bad == 0, "OK" if bad == 0 else f"{bad} rows outside [0, 5]")


def check_discount_in_range(df: pd.DataFrame) -> CheckResult:
    bad = int((~df["discount_pct"].between(0, 100, inclusive="right")).sum())
    return CheckResult("discount_pct_in_range_0_100", bad == 0, "OK" if bad == 0 else f"{bad} rows outside (0, 100]")


def check_unique_listing_id(df: pd.DataFrame) -> CheckResult:
    dup = int(df["listing_id"].duplicated().sum())
    return CheckResult("unique_listing_id", dup == 0, "OK" if dup == 0 else f"{dup} duplicate listing_id values")


def check_price_not_above_original(df: pd.DataFrame) -> CheckResult:
    bad = int((df["price_usd"] > df["original_price_usd"]).sum())
    return CheckResult(
        "price_not_above_original",
        bad == 0,
        "OK" if bad == 0 else f"{bad} rows where price_usd > original_price_usd",
    )


DEFAULT_CHECKS = [
    check_no_null_required_fields,
    check_price_positive,
    check_rating_in_range,
    check_discount_in_range,
    check_unique_listing_id,
    check_price_not_above_original,
]


def run_quality_checks(fact_df: pd.DataFrame, checks=DEFAULT_CHECKS) -> dict:
    results = [check(fact_df) for check in checks]
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "row_count": int(len(fact_df)),
        "checks": [asdict(r) for r in results],
        "all_passed": all(r.passed for r in results),
    }
