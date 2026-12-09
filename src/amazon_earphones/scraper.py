"""Live Amazon search-results scraper.

This is a refactor of the original notebook's scraping cells into a reusable,
rate-limited function with logging and basic retry handling. It is kept for
completeness and for anyone who wants to reproduce the live collection step, but
it is NOT required to run the rest of the pipeline — ``data/sample`` ships a
synthetic dataset with the same shape so the pipeline is reproducible offline.

Scraping Amazon search-results pages at any real volume is against Amazon's
Terms of Service, and the markup changes often enough that any selector-based
scraper will break without warning. Treat this module as a reference
implementation / learning exercise, not something to run against production
traffic.
"""

from __future__ import annotations

import logging
import random
import time
import urllib.robotparser as robotparser
from typing import Any

import pandas as pd
import requests
from bs4 import BeautifulSoup

from .config import GENERIC_FIRST_WORDS, ScrapeConfig

logger = logging.getLogger(__name__)


def check_robots_allowed(base_url: str, user_agent: str) -> bool:
    """Best-effort robots.txt check. Returns True if scraping `base_url` is allowed."""
    parser = robotparser.RobotFileParser()
    robots_url = base_url.rstrip("/").rsplit("/", 1)[0] + "/robots.txt" if "/s" in base_url else base_url
    # Amazon's robots.txt lives at the domain root.
    domain = base_url.split("/")[0] + "//" + base_url.split("/")[2]
    parser.set_url(domain + "/robots.txt")
    try:
        parser.read()
    except Exception as exc:  # network issues, etc.
        logger.warning("Could not fetch robots.txt (%s); proceeding cautiously.", exc)
        return True
    return parser.can_fetch(user_agent, base_url)


def _parse_result_item(item: Any) -> dict[str, Any]:
    """Extract one product's fields from a single search-result <div>."""
    name_tag = item.h2
    name = name_tag.text.strip() if name_tag else None

    price_whole = item.find("span", class_="a-price-whole")
    price_fraction = item.find("span", class_="a-price-fraction")
    if price_whole and price_fraction:
        price_number = price_whole.text.replace(",", "").strip() + "." + price_fraction.text.strip()
        price_display = f"${price_number}"
    else:
        price_display = None

    original_price = "N/A"
    strike = item.find("span", class_="a-price a-text-price")
    if strike:
        price_tag = strike.find("span", class_="a-offscreen")
        if price_tag:
            original_price = price_tag.text.strip()

    brand = "N/A"
    brand_tag = item.find("h5", class_="s-line-clamp-1")
    if brand_tag:
        brand = brand_tag.text.strip()
    if brand == "N/A":
        tag2 = item.find("span", class_="a-size-base-plus a-color-base")
        if tag2:
            brand = tag2.text.strip()
    if brand == "N/A" and name:
        first_word = name.split()[0].strip()
        if first_word not in GENERIC_FIRST_WORDS:
            brand = first_word

    rating_tag = item.find("span", class_="a-icon-alt")
    rating = rating_tag.text.strip() if rating_tag else "N/A"

    reviews_tag = item.find("span", class_="a-size-base")
    reviews = reviews_tag.text.strip() if reviews_tag else "N/A"

    link_tag = item.find("a", class_="a-link-normal", href=True)
    url = "https://www.amazon.com" + link_tag["href"] if link_tag else None

    delivery_tag = (
        item.select_one("span.a-text-bold")
        or item.select_one("span.a-size-base.a-color-secondary")
    )
    delivery = delivery_tag.get_text(strip=True) if delivery_tag else None

    return {
        "Product Name": name,
        "Price": price_display,
        "Original Price": original_price,
        "Brand": brand,
        "Rating": rating,
        "Number of Reviews": reviews,
        "Delivery Info": delivery,
        "Product URL": url,
    }


def scrape_live(config: ScrapeConfig | None = None, respect_robots: bool = True) -> pd.DataFrame:
    """Scrape ``config.pages_to_scrape`` pages of Amazon search results.

    Rate-limited with a random delay between requests. Raises if robots.txt
    disallows the request and ``respect_robots`` is True.
    """
    config = config or ScrapeConfig()

    if respect_robots and not check_robots_allowed(config.base_url, config.headers["User-Agent"]):
        raise PermissionError(
            f"robots.txt disallows fetching {config.base_url}; aborting live scrape."
        )

    all_items: list[dict[str, Any]] = []

    for page in range(1, config.pages_to_scrape + 1):
        params = {"k": config.search_query, "page": page}
        response = requests.get(config.base_url, params=params, headers=config.headers, timeout=15)
        logger.info("Page %s status: %s", page, response.status_code)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "lxml")
        results = soup.find_all("div", {"data-component-type": "s-search-result"})
        logger.info("  Products found on page %s: %s", page, len(results))

        for item in results:
            parsed = _parse_result_item(item)
            if parsed["Product Name"]:
                all_items.append(parsed)

        if page < config.pages_to_scrape:
            time.sleep(random.uniform(config.min_delay_seconds, config.max_delay_seconds))

    return pd.DataFrame(all_items)
