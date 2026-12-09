# Amazon Wireless Earphones — Price Intelligence Pipeline

[![CI](https://img.shields.io/github/actions/workflow/status/anaslukman03/AmazonEarphonePriceAnalytics/ci.yml?label=CI)](https://github.com/anaslukman03/AmazonEarphonePriceAnalytics/actions)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](requirements.txt)

An end-to-end data engineering project that turns messy, scraped ecommerce
listings into a clean, validated, analysis-ready dataset — and three ways to
look at it: an **interactive web dashboard**, a **Power BI** report, and raw
**SQL-ready tables**.

It started as a university assignment (scrape Amazon, clean it, chart it).
This version rebuilds that idea as something closer to how a real data team
would ship it: a tested Python package, a reproducible pipeline, automated
data-quality checks, CI, and a proper star schema — the pattern an ecommerce
company would actually use to track competitor pricing over time.

## Live Dashboard

[**Open the interactive dashboard →**](https://claude.ai/artifact/2tvXbVQdaCVD3W5qXmfC3h)
*(brand filters, light/dark mode, hover tooltips, raw-data table view — all
client-side, no backend)*

Once [GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site)
is enabled for this repo (Settings → Pages → Source: `main` branch, `/docs`
folder), the same dashboard is also served at
`https://anaslukman03.github.io/AmazonEarphonePriceAnalytics/`.

![Dashboard preview](docs/images/dashboard-preview.png)

## Why this project

Ecommerce pricing is noisy and adversarial: sellers reprice constantly, list
pages change their HTML without notice, and the "deal" shown to a shopper is
whatever the merchandising team decided to display. A price-intelligence
pipeline has to answer three practical questions for a category manager:

1. **Are discounts shallow or aggressive**, and is that changing?
2. **Which brands compete on price** vs. which compete on perceived quality
   (rating, review volume)?
3. **Is a higher price actually buying a better rating**, or is that an
   illusion created by marketing?

Everything downstream of the raw scrape — the cleaning rules, the star
schema, the dashboard, the Power BI model — exists to make those three
questions answerable in seconds instead of a spreadsheet full of `#N/A`.

## Architecture

```mermaid
flowchart LR
    subgraph Extract
        A[Amazon search results] -->|requests + BeautifulSoup,<br/>rate-limited, robots.txt-aware| B[Raw listings]
        S[Synthetic sample generator] -.offline, reproducible.-> B
    end
    subgraph Transform
        B --> C[Cleaning pipeline<br/>9 named steps]
        C --> D[Cleaned listings CSV]
        D --> E[Star schema builder]
        E --> F[(fact_listings)]
        E --> G[(dim_brand)]
        E --> H[(dim_date)]
    end
    subgraph Validate
        F --> Q[Data quality checks]
        Q --> R[quality_report.json]
    end
    subgraph Serve
        F --> W[Interactive web dashboard]
        F --> P[Power BI report]
        F --> SQL[(SQL warehouse schema)]
    end
```

Why a scraper **and** a synthetic generator: live scraping of Amazon search
results is fragile (the markup changes without notice) and is restricted by
Amazon's Terms of Service for anything beyond ad-hoc personal use. So the
default path (`--source sample`) runs entirely offline against a synthetic
dataset shaped like real scraped output — same messiness, same columns, same
cleaning problems — which is what makes the pipeline, tests, and CI
reproducible on anyone's machine. The live scraper (`--source live`) is kept
as a reference implementation, rate-limited and robots.txt-aware, for anyone
who wants to reproduce the original collection step.

## Project structure

```
.
├── src/amazon_earphones/      # the package
│   ├── config.py              # paths, scrape settings
│   ├── scraper.py             # live Amazon scraper (optional, reference)
│   ├── cleaning.py            # 9 named, individually-tested cleaning steps
│   ├── transform.py           # flat table -> star schema (fact + dims)
│   ├── quality.py             # data-quality checks -> quality_report.json
│   └── pipeline.py             # CLI: extract -> clean -> transform -> validate -> load
├── scripts/generate_sample_data.py  # synthetic raw dataset (realistically messy)
├── data/
│   ├── sample/                 # committed synthetic raw data (offline-safe)
│   └── processed/              # pipeline output (gitignored, regenerated)
├── tests/                      # pytest, no network required
├── sql/schema.sql              # star schema DDL for a SQL warehouse
├── powerbi/                    # Power BI build guide, DAX measures, sample data export
├── docs/index.html             # the live dashboard (GitHub Pages source)
├── notebooks/                  # original exploratory analysis (kept for history)
└── .github/workflows/ci.yml    # tests run on every push
```

## Quickstart

```bash
pip install -r requirements.txt

# Run the full pipeline on the bundled synthetic dataset (no network needed)
make pipeline
# -> data/processed/{amazon_wireless_earphones_cleaned,fact_listings,dim_brand,dim_date}.csv
# -> data/processed/quality_report.json

make test
```

<details>
<summary>Run against live Amazon data instead (fragile, rate-limited, reference only)</summary>

```bash
make pipeline-live
```
</details>

## The cleaning pipeline

Each step in `src/amazon_earphones/cleaning.py` is a small, named, unit-tested
function (not one giant notebook cell), composed in `clean_pipeline()`:

| # | Step | What it handles |
|---|------|------------------|
| 1 | `drop_missing_price` | Listings with no price carry no pricing signal |
| 2 | `parse_price` | `"$49.99"` → `49.99` (float) |
| 3 | `normalize_product_names` | Strips marketing suffixes (`" - 40H Playtime"`), de-dupes |
| 4 | `parse_original_price` | Strike-through price → float, for discount calculation |
| 5 | `normalize_brand` | Uppercases, drops numeric/placeholder brand values |
| 6 | `drop_missing_original_price` | No original price → no discount % possible |
| 7 | `parse_rating_and_reviews` | `"4.5 out of 5 stars"` → `4.5`; `"1,234"` → `1234` |
| 8 | `clean_delivery_info` | Collapses whitespace/newlines in free-text delivery strings |
| 9 | `drop_missing_or_duplicate_urls` | A listing needs a stable key; de-dupes on URL |

`add_discount_percent` then derives `Discount %` and keeps only valid (`>0%`)
discounts — the same logic as the original notebook, refactored so each rule
can be tested in isolation.

## Data quality checks

`quality.py` runs six assertions against the star schema on every pipeline
run and writes the result to `data/processed/quality_report.json` — a small,
dependency-free stand-in for a tool like Great Expectations:

- No nulls in required fields (`product_name`, `price_usd`, `brand_id`, `product_url`)
- `price_usd > 0`
- `rating` within `[0, 5]`
- `discount_pct` within `(0, 100]`
- `listing_id` is unique
- `price_usd` never exceeds `original_price_usd`

A failing check fails the pipeline (`pipeline.py` exits non-zero), and CI
runs it on every push.

## Data dictionary (`fact_listings`)

| Column | Type | Description |
|---|---|---|
| `listing_id` | string(12) | Stable surrogate key, `sha1(product_url)[:12]` |
| `date_id` | string(8) | `YYYYMMDD`, FK to `dim_date` |
| `brand_id` | int | FK to `dim_brand` |
| `product_name` | string | Cleaned product title |
| `price_usd` | float | Current (discounted) price |
| `original_price_usd` | float | Strike-through / list price |
| `discount_pct` | float | `(original - price) / original * 100` |
| `rating` | float | 0–5 stars |
| `review_count` | int | Number of customer reviews |
| `delivery_info` | string | Free-text delivery estimate |
| `product_url` | string | Canonical Amazon product URL |

Full DDL with constraints: [`sql/schema.sql`](sql/schema.sql).

## Power BI

A full build guide (data model, relationships, DAX measures, suggested
visual layout) plus a ready-to-import CSV snapshot lives in
[`powerbi/`](powerbi/README.md). Power BI Desktop is Windows-only and can't
be built inside this repo's Linux CI, so that folder is written to get you
from the committed CSVs to a finished report in about 15 minutes.

## Ethics & Terms of Service

Scraping Amazon search results at volume is against Amazon's Terms of
Service, and selector-based scrapers break the moment Amazon tweaks its
markup. This project takes that seriously:

- The default data path never touches Amazon — it runs on a synthetic,
  realistically-messy dataset (`scripts/generate_sample_data.py`).
- The live scraper (`scraper.py`) checks `robots.txt` before making any
  request and is rate-limited with a randomized delay between pages.
- It's included as a learning/reference artifact, not something meant to run
  at production volume or against production traffic.

## Roadmap

What this project is one step toward — the direction a real price-intelligence
product grows in, roughly in order of what a hiring team would want to see next:

- [ ] **Time series**: append (not overwrite) `fact_listings`/`dim_date` on
      each run to track price & discount changes over time, not a single snapshot.
- [ ] **Orchestration**: schedule the pipeline with Airflow or Prefect instead
      of a manual CLI run.
- [ ] **Warehouse**: load `sql/schema.sql` into BigQuery/Snowflake/Postgres
      and point Power BI at it directly instead of flat CSVs.
- [ ] **dbt**: move the cleaning/transform logic into dbt models for
      lineage, testing, and documentation generation.
- [ ] **Containerization**: `Dockerfile` + `docker-compose.yml` so the whole
      pipeline runs identically anywhere.
- [ ] **Alerting**: notify (Slack/email) when a tracked brand's average
      discount crosses a threshold.
- [ ] **ML**: a simple price-prediction or "is this a genuine deal" model
      using `rating`, `review_count`, and `discount_pct`.
- [ ] **Multi-marketplace**: extend the same schema to a second retailer to
      prove the model generalizes.

## Tech stack

Python · pandas · BeautifulSoup4 · pytest · GitHub Actions · SQL · Power BI ·
HTML/CSS/vanilla JS (dashboard)

## License

[MIT](LICENSE)
