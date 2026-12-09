# Power BI Dashboard — Build Guide

This folder contains everything needed to build a Power BI desktop report on top
of this project's star schema, **without needing to re-run the Python pipeline**:
`data/` holds a ready-to-load snapshot of `fact_listings`, `dim_brand`, and
`dim_date`. (Power BI Desktop is Windows-only, so it can't be built inside this
repo's Linux CI — this guide + data get you to a finished `.pbix` in ~15 minutes.)

If you want a live, no-install preview first, see the [interactive web
dashboard](../README.md#live-dashboard) built from the same data.

## 1. Load the data

1. Open Power BI Desktop → **Get Data → Text/CSV**.
2. Import, in order: `powerbi/data/dim_date.csv`, `powerbi/data/dim_brand.csv`,
   `powerbi/data/fact_listings.csv`.
3. In **Power Query Editor**, set column types explicitly (Power BI sometimes
   guesses wrong on first import):
   - `fact_listings`: `price_usd`, `original_price_usd`, `discount_pct`, `rating`
     → Decimal Number; `review_count`, `brand_id` → Whole Number; `date_id` → Text.
   - `dim_date.date` → Date; `dim_brand.brand_id` → Whole Number.
4. **Close & Apply**.

## 2. Build the data model

In the **Model** view, create these relationships (drag field to field):

| From                     | To                  | Cardinality  |
|--------------------------|---------------------|--------------|
| `fact_listings.brand_id` | `dim_brand.brand_id`| many-to-one  |
| `fact_listings.date_id`  | `dim_date.date_id`  | many-to-one  |

Both should auto-detect as single-direction, many-to-one — this is the standard
star-schema pattern (one fact table surrounded by dimension tables).

## 3. Add the DAX measures

Create a new table **Measures** (Modeling → New Table → `Measures = {}`) and
add each of these (Modeling → New Measure), or copy from `dax_measures.txt`:

```dax
Total Listings = COUNTROWS(fact_listings)

Avg Discount % = AVERAGE(fact_listings[discount_pct])

Avg Price ($) = AVERAGE(fact_listings[price_usd])

Avg Rating = AVERAGE(fact_listings[rating])

Total Reviews = SUM(fact_listings[review_count])

Deep Discount Listings =
    CALCULATE(
        COUNTROWS(fact_listings),
        fact_listings[discount_pct] >= 30
    )

% Deep Discounts =
    DIVIDE([Deep Discount Listings], [Total Listings])

Top Brand by Avg Discount =
    CALCULATE(
        SELECTEDVALUE(dim_brand[brand_name]),
        TOPN(1,
            SUMMARIZE(fact_listings, dim_brand[brand_name], "AvgDisc", AVERAGE(fact_listings[discount_pct])),
            [AvgDisc], DESC
        )
    )

Price per Review (Value Signal) =
    DIVIDE([Avg Price ($)], [Total Reviews])
```

## 4. Build the report page

Suggested layout — **"Amazon Earphones Price Intelligence"**:

- **KPI card row** (top): `Total Listings`, `Avg Discount %`, `Avg Price ($)`,
  `Avg Rating`, `% Deep Discounts`.
- **Discount distribution** (histogram / column chart): `discount_pct` binned
  (right-click the field → New Group → bin size 5) on the X axis, count of
  listings on Y. Answers: *are discounts shallow (5–10%) or aggressive
  (30–50%)?*
- **Avg discount by brand** (horizontal bar chart, top 10): `dim_brand[brand_name]`
  on Y, `Avg Discount %` on X, sorted descending. Answers: *which brands compete
  on price vs. compete on perceived value?*
- **Price vs. Rating** (scatter chart): `price_usd` on X, `rating` on Y, bubble
  size = `review_count`, legend = `brand_name`. Answers: *do buyers pay more for
  higher-rated products, or is price disconnected from perceived quality?*
- **Brand slicer** + **discount % slider** on the right, filtering all visuals.

## 5. Publish

**File → Publish → Publish to Power BI** (needs a free Power BI account) to get
a shareable link, or **Export → Export to PDF** for a static copy to attach to
a resume/portfolio site. Either way, drop the link/screenshot into the main
[README](../README.md).

## Known limitation: single snapshot

`dim_date` currently has exactly one row because the sample dataset represents
one point-in-time scrape. Re-running `make pipeline` on a new day's scrape and
appending (rather than overwriting) `fact_listings`/`dim_date` turns this into
a real time series — see the "Roadmap" section of the main README for how this
project is meant to grow into tracking price changes over time, which is where
a star schema actually starts to pay for itself.
