-- =============================================================
-- FILE  : sql/silver/fact_orders.sql
-- LAYER : Silver (central fact table - the most important model)
-- PURPOSE: One row per order item, joined with all dimensions
--          Every Gold KPI model queries this table
-- =============================================================

DROP VIEW IF EXISTS fact_orders;

CREATE VIEW fact_orders AS
SELECT
    -- Keys
    o.order_id,
    o.customer_id,
    oi.product_id,
    oi.seller_id,

    -- ── Date dimensions ─────────────────────────────────────
    -- Raw timestamp
    o.order_purchase_timestamp,

    -- Parsed date parts for easy grouping in the dashboard
    DATE(o.order_purchase_timestamp)                    AS order_date,
    CAST(strftime('%Y', o.order_purchase_timestamp) AS INTEGER)
                                                        AS order_year,
    CAST(strftime('%m', o.order_purchase_timestamp) AS INTEGER)
                                                        AS order_month,
    strftime('%Y-%m', o.order_purchase_timestamp)       AS year_month,
    CAST(strftime('%W', o.order_purchase_timestamp) AS INTEGER)
                                                        AS order_week,

    -- Day of week (1=Sunday, 7=Saturday in SQLite)
    CAST(strftime('%w', o.order_purchase_timestamp) AS INTEGER)
                                                        AS day_of_week,
    CASE strftime('%w', o.order_purchase_timestamp)
        WHEN '0' THEN 'Sunday'
        WHEN '1' THEN 'Monday'
        WHEN '2' THEN 'Tuesday'
        WHEN '3' THEN 'Wednesday'
        WHEN '4' THEN 'Thursday'
        WHEN '5' THEN 'Friday'
        WHEN '6' THEN 'Saturday'
    END                                                 AS day_name,

    -- ── Order status ─────────────────────────────────────────
    o.order_status,

    -- Simplified status for dashboard filters
    CASE o.order_status
        WHEN 'delivered'  THEN 'Delivered'
        WHEN 'shipped'    THEN 'Shipped'
        WHEN 'processing' THEN 'Processing'
        WHEN 'canceled'   THEN 'Cancelled'
        ELSE 'Other'
    END                                                 AS status_group,

    -- ── Financial metrics ────────────────────────────────────
    ROUND(oi.price,          2)                         AS item_price,
    ROUND(oi.freight_value,  2)                         AS freight_value,
    ROUND(oi.price + oi.freight_value, 2)               AS total_item_value,
    ROUND(p.payment_value,   2)                         AS payment_value,
    p.payment_type,

    -- Freight as a % of item price (high = expensive to ship)
    CASE
        WHEN oi.price > 0
        THEN ROUND(oi.freight_value / oi.price * 100, 2)
        ELSE NULL
    END                                                 AS freight_pct,

    -- ── Delivery metrics ─────────────────────────────────────
    DATE(o.order_delivered_customer_date)               AS delivered_date,
    DATE(o.order_estimated_delivery_date)               AS estimated_date,

    -- Days from purchase to delivery
    ROUND(
        JULIANDAY(o.order_delivered_customer_date)
        - JULIANDAY(o.order_purchase_timestamp)
    , 1)                                                AS days_to_deliver,

    -- Was this delivered on or before the estimated date? (1=yes, 0=no)
    CASE
        WHEN o.order_delivered_customer_date IS NULL THEN NULL
        WHEN o.order_delivered_customer_date
             <= o.order_estimated_delivery_date THEN 1
        ELSE 0
    END                                                 AS delivered_on_time,

    -- How many days early/late? (positive = early, negative = late)
    ROUND(
        JULIANDAY(o.order_estimated_delivery_date)
        - JULIANDAY(o.order_delivered_customer_date)
    , 1)                                                AS days_early_late,

    -- ── Customer satisfaction ────────────────────────────────
    r.review_score,
    CASE
        WHEN r.review_score >= 4 THEN 'Positive'
        WHEN r.review_score = 3  THEN 'Neutral'
        WHEN r.review_score <= 2 THEN 'Negative'
        ELSE 'No review'
    END                                                 AS sentiment,

    -- ── Product info ─────────────────────────────────────────
    dp.category_english                                 AS product_category,
    dp.weight_bucket,

    -- ── Customer location ─────────────────────────────────────
    c.customer_state,
    c.customer_city

FROM stg_orders o

-- Order line items (one row per item in an order)
LEFT JOIN stg_order_items oi ON o.order_id    = oi.order_id

-- Payment info
LEFT JOIN stg_payments    p  ON o.order_id    = p.order_id

-- Customer review
LEFT JOIN stg_reviews     r  ON o.order_id    = r.order_id

-- Product details
LEFT JOIN dim_products    dp ON oi.product_id = dp.product_id

-- Customer location
LEFT JOIN stg_customers   c  ON o.customer_id = c.customer_id

-- Exclude cancelled and unavailable orders from analytics
WHERE o.order_status NOT IN ('canceled', 'unavailable');
