"""Central configuration for the pipeline."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
DATA_DIR = ROOT_DIR / "data"
SAMPLE_DIR = DATA_DIR / "sample"
PROCESSED_DIR = DATA_DIR / "processed"

RAW_SAMPLE_CSV = SAMPLE_DIR / "amazon_wireless_earphones_raw.csv"
CLEANED_CSV = PROCESSED_DIR / "amazon_wireless_earphones_cleaned.csv"
FACT_LISTINGS_CSV = PROCESSED_DIR / "fact_listings.csv"
DIM_BRAND_CSV = PROCESSED_DIR / "dim_brand.csv"
DIM_DATE_CSV = PROCESSED_DIR / "dim_date.csv"
QUALITY_REPORT_JSON = PROCESSED_DIR / "quality_report.json"

GENERIC_FIRST_WORDS = {
    "Wireless", "Wired", "Bluetooth", "Gaming", "Mouse",
    "RGB", "2.4G", "2.4GHz", "Ergonomic", "USB", "Rechargeable",
}

PLACEHOLDER_BRANDS = {"N/A", "NA", "NONE", ""}


@dataclass(frozen=True)
class ScrapeConfig:
    """Settings for the (optional, live) Amazon scraper."""

    base_url: str = "https://www.amazon.com/s"
    search_query: str = "wireless earphones"
    pages_to_scrape: int = 7
    min_delay_seconds: float = 2.0
    max_delay_seconds: float = 5.0
    headers: dict = field(
        default_factory=lambda: {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
            "Accept-Language": "en-US,en;q=0.9",
        }
    )
