-- Star schema for the Amazon wireless-earphones price-intelligence dataset.
-- Portable ANSI SQL; tested shape against SQLite/Postgres/BigQuery-style types.
-- Load order: dim_date, dim_brand, then fact_listings (FK dependencies).

CREATE TABLE dim_date (
    date_id     CHAR(8)     PRIMARY KEY,   -- YYYYMMDD, matches fact_listings.date_id
    date        DATE        NOT NULL,
    year        SMALLINT    NOT NULL,
    month       SMALLINT    NOT NULL,
    day         SMALLINT    NOT NULL
);

CREATE TABLE dim_brand (
    brand_id    INTEGER     PRIMARY KEY,
    brand_name  VARCHAR(100) NOT NULL UNIQUE
);

CREATE TABLE fact_listings (
    listing_id          VARCHAR(12)  PRIMARY KEY,  -- sha1(product_url)[:12], stable across runs
    date_id             CHAR(8)      NOT NULL REFERENCES dim_date(date_id),
    brand_id            INTEGER      NOT NULL REFERENCES dim_brand(brand_id),
    product_name        VARCHAR(255) NOT NULL,
    price_usd            NUMERIC(10,2) NOT NULL CHECK (price_usd > 0),
    original_price_usd   NUMERIC(10,2) NOT NULL CHECK (original_price_usd >= price_usd),
    discount_pct         NUMERIC(5,2)  NOT NULL CHECK (discount_pct > 0 AND discount_pct <= 100),
    rating               NUMERIC(2,1)  NOT NULL CHECK (rating BETWEEN 0 AND 5),
    review_count         INTEGER       NOT NULL CHECK (review_count >= 0),
    delivery_info        VARCHAR(255),
    product_url          VARCHAR(500)  NOT NULL
);

-- Example analytical queries ------------------------------------------------

-- Average discount and listing count per brand, ranked.
-- SELECT b.brand_name,
--        COUNT(*)            AS listing_count,
--        ROUND(AVG(f.discount_pct), 2) AS avg_discount_pct,
--        ROUND(AVG(f.rating), 2)       AS avg_rating
-- FROM fact_listings f
-- JOIN dim_brand b ON b.brand_id = f.brand_id
-- GROUP BY b.brand_name
-- ORDER BY avg_discount_pct DESC;

-- Price vs. rating correlation input (pull raw pairs, correlate in BI/Python).
-- SELECT price_usd, rating, review_count FROM fact_listings;
