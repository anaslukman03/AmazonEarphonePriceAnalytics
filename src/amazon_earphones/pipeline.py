"""End-to-end pipeline CLI: extract -> clean -> transform -> validate -> load.

Examples:
    python -m amazon_earphones.pipeline --source sample
    python -m amazon_earphones.pipeline --source live
"""

from __future__ import annotations

import argparse
import json
import logging
import sys

import pandas as pd

from . import config
from .cleaning import add_discount_percent, clean_pipeline
from .quality import run_quality_checks
from .transform import build_star_schema

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger(__name__)


def load_raw(source: str) -> pd.DataFrame:
    if source == "sample":
        return pd.read_csv(config.RAW_SAMPLE_CSV)
    if source == "live":
        from .scraper import scrape_live  # imported lazily: needs network

        return scrape_live()
    raise ValueError(f"Unknown source: {source!r} (expected 'sample' or 'live')")


def run(source: str = "sample") -> dict:
    config.PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    logger.info("Loading raw data from source=%s", source)
    raw_df = load_raw(source)
    logger.info("Raw rows: %d", len(raw_df))

    cleaned_df = clean_pipeline(raw_df)
    cleaned_df = add_discount_percent(cleaned_df)
    logger.info("Cleaned rows: %d", len(cleaned_df))
    cleaned_df.to_csv(config.CLEANED_CSV, index=False)

    star = build_star_schema(cleaned_df)
    star["fact_listings"].to_csv(config.FACT_LISTINGS_CSV, index=False)
    star["dim_brand"].to_csv(config.DIM_BRAND_CSV, index=False)
    star["dim_date"].to_csv(config.DIM_DATE_CSV, index=False)

    report = run_quality_checks(star["fact_listings"])
    with open(config.QUALITY_REPORT_JSON, "w") as f:
        json.dump(report, f, indent=2)

    logger.info(
        "Quality checks: %s (%d/%d passed)",
        "PASSED" if report["all_passed"] else "FAILED",
        sum(c["passed"] for c in report["checks"]),
        len(report["checks"]),
    )
    logger.info("Outputs written to %s", config.PROCESSED_DIR)
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source", choices=["sample", "live"], default="sample",
        help="'sample' uses the bundled synthetic dataset (default, no network). "
             "'live' re-scrapes Amazon search results (fragile, rate-limited).",
    )
    args = parser.parse_args(argv)

    report = run(source=args.source)
    return 0 if report["all_passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
