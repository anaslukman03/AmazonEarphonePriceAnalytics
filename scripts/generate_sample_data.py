"""Generate a realistic synthetic dataset of Amazon wireless-earphone listings.

Live scraping of Amazon search results pages is fragile (markup changes constantly)
and against Amazon's Terms of Service for anything beyond personal, ad-hoc use. To
keep this project reproducible, testable, and safe to demo without hitting Amazon at
all, this script generates a synthetic-but-realistic dataset with the same shape and
statistical quirks as the live scraper's raw output (missing prices, placeholder
brands, inconsistent ratings, duplicate listings) so the cleaning pipeline has real
work to do.

Usage:
    python scripts/generate_sample_data.py
"""

from __future__ import annotations

import random
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 42
N_ROWS = 700
OUTPUT_PATH = Path(__file__).resolve().parent.parent / "data" / "sample" / "amazon_wireless_earphones_raw.csv"

BRANDS = {
    "Sony": (24, 199),
    "Bose": (59, 329),
    "JBL": (19, 179),
    "Apple": (89, 249),
    "Samsung": (39, 189),
    "Anker Soundcore": (15, 99),
    "boAt": (12, 59),
    "Noise": (14, 54),
    "Skullcandy": (18, 89),
    "Sennheiser": (29, 229),
    "Beats": (79, 299),
    "Realme": (13, 49),
    "OnePlus": (24, 99),
    "Boult Audio": (10, 45),
    "pTron": (8, 29),
    "Jabra": (34, 199),
    "Mpow": (15, 39),
    "TOZO": (19, 59),
    "Edifier": (17, 69),
    "Raycon": (29, 129),
}

ADJECTIVES = [
    "Wireless Bluetooth 5.3 Earbuds", "True Wireless Earbuds with ANC",
    "Bluetooth Earphones with Mic", "Noise Cancelling Wireless Earbuds",
    "Sports Wireless Earbuds Waterproof", "Bluetooth 5.0 In-Ear Headphones",
    "Wireless Earbuds with Charging Case", "Gaming Wireless Earbuds Low Latency",
    "Wireless Neckband Earphones", "Hi-Fi Stereo Wireless Earbuds",
]

SUFFIXES = [
    "- 40H Playtime", "- IPX7 Waterproof", "- for iPhone & Android",
    "- Touch Control", "- Deep Bass", "| Model {sku}", ": 2025 Edition",
    "", "", "",
]

DELIVERY_OPTIONS = [
    "FREE delivery Tomorrow", "FREE delivery Mon, Dec 15", "Get it as soon as tomorrow",
    "FREE delivery Wed, Dec 10", None, None,
]


def _price_display(value: float) -> str:
    return f"${value:,.2f}"


def generate(n_rows: int = N_ROWS, seed: int = SEED) -> pd.DataFrame:
    rng = random.Random(seed)
    np_rng = np.random.default_rng(seed)

    rows = []
    brand_names = list(BRANDS.keys())

    for i in range(n_rows):
        brand = rng.choice(brand_names)
        low, high = BRANDS[brand]
        original_price = round(np_rng.uniform(low, high), 2)

        # Most listings are discounted; a few aren't (no strike-through price).
        has_discount = rng.random() < 0.72
        if has_discount:
            discount_pct = np_rng.uniform(0.03, 0.55)
            price = round(original_price * (1 - discount_pct), 2)
        else:
            price = original_price

        sku = rng.randint(1000, 9999)
        name = f"{brand} {rng.choice(ADJECTIVES)} {rng.choice(SUFFIXES)}".format(sku=sku).strip()

        rating = round(float(np.clip(np_rng.normal(4.2, 0.45), 1.0, 5.0)) * 2) / 2  # snap to .0/.5
        reviews = int(np.clip(np_rng.lognormal(mean=6.5, sigma=1.6), 0, 85000))

        # Inject realistic messiness so the cleaning step has real work to do.
        row = {
            "Product Name": name,
            "Price": _price_display(price) if rng.random() > 0.04 else None,
            "Original Price": _price_display(original_price) if has_discount else "N/A",
            "Brand": brand.upper() if rng.random() > 0.08 else "N/A",
            "Rating": f"{rating} out of 5 stars" if rng.random() > 0.05 else "N/A",
            "Number of Reviews": f"{reviews:,}" if rng.random() > 0.05 else "N/A",
            "Delivery Info": rng.choice(DELIVERY_OPTIONS),
            "Product URL": f"https://www.amazon.com/dp/B0{sku}EARPH{i:04d}" if rng.random() > 0.03 else None,
        }
        rows.append(row)

    df = pd.DataFrame(rows)

    # A handful of exact duplicate listings, same as re-appearing across result pages.
    dup_sample = df.sample(frac=0.05, random_state=seed)
    df = pd.concat([df, dup_sample], ignore_index=True)

    return df.sample(frac=1, random_state=seed).reset_index(drop=True)


def main() -> None:
    df = generate()
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUTPUT_PATH, index=False)
    print(f"Wrote {len(df)} synthetic raw listings to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
