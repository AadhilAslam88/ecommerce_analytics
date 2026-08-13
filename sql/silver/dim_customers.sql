-- =============================================================
-- FILE  : sql/silver/dim_customers.sql
-- LAYER : Silver (cleaned + enriched customer dimension)
-- PURPOSE: One row per customer with derived segments and LTV
-- =============================================================

DROP VIEW IF EXISTS dim_customers;

CREATE VIEW dim_customers AS
SELECT
    c.customer_id,
    c.customer_unique_id,
    c.customer_city,
    c.customer_state,

    -- How many orders has this customer placed?
    COUNT(DISTINCT o.order_id)                          AS total_orders,

    -- Total money spent (lifetime value)
    ROUND(SUM(p.payment_value), 2)                      AS lifetime_value,

    -- When did this customer first and last buy?
    MIN(DATE(o.order_purchase_timestamp))               AS first_order_date,
    MAX(DATE(o.order_purchase_timestamp))               AS last_order_date,

    -- How many days between first and last order?
    ROUND(
        JULIANDAY(MAX(o.order_purchase_timestamp))
        - JULIANDAY(MIN(o.order_purchase_timestamp))
    , 0)                                                AS active_days,

    -- Customer segment based on order frequency
    CASE
        WHEN COUNT(DISTINCT o.order_id) = 1  THEN 'One-time'
        WHEN COUNT(DISTINCT o.order_id) <= 3 THEN 'Occasional'
        ELSE                                      'Loyal'
    END                                                 AS customer_segment,

    -- LTV bucket: easy to filter on in the dashboard
    CASE
        WHEN SUM(p.payment_value) IS NULL  THEN 'No orders'
        WHEN SUM(p.payment_value) < 100    THEN 'Low (<$100)'
        WHEN SUM(p.payment_value) < 500    THEN 'Mid ($100-500)'
        ELSE                                    'High (>$500)'
    END                                                 AS ltv_bucket

FROM stg_customers c
LEFT JOIN stg_orders   o ON c.customer_id = o.customer_id
LEFT JOIN stg_payments p ON o.order_id    = p.order_id
GROUP BY
    c.customer_id,
    c.customer_unique_id,
    c.customer_city,
    c.customer_state;
