-- =============================================================
-- FILE  : sql/gold/kpi_models.sql
-- LAYER : Gold (final KPI aggregates for the dashboard)
-- PURPOSE: All Gold views in one file, run in order
--
-- Gold views built here:
--   1. kpi_revenue        - monthly revenue, AOV, growth
--   2. kpi_customers      - new vs repeat, retention rate
--   3. kpi_products       - top categories by revenue and rating
--   4. kpi_delivery       - fulfilment speed and on-time rate
--   5. kpi_cohort         - cohort retention matrix
--   6. kpi_geo            - revenue and orders by state
--   7. kpi_payment        - payment method breakdown
-- =============================================================


-- =============================================================
-- KPI 1: Revenue — monthly GMV, AOV, order count, growth rate
-- =============================================================
DROP VIEW IF EXISTS kpi_revenue;

CREATE VIEW kpi_revenue AS
WITH monthly AS (
    SELECT
        year_month,

        -- GMV = Gross Merchandise Value (total revenue)
        ROUND(SUM(payment_value), 2)            AS gmv,

        -- Total number of orders placed
        COUNT(DISTINCT order_id)                AS total_orders,

        -- Unique customers who bought this month
        COUNT(DISTINCT customer_id)             AS unique_customers,

        -- AOV = Average Order Value
        ROUND(AVG(payment_value), 2)            AS aov,

        -- Total freight collected
        ROUND(SUM(freight_value), 2)            AS total_freight,

        -- Freight as % of revenue
        ROUND(
            SUM(freight_value) * 100.0
            / NULLIF(SUM(payment_value), 0)
        , 2)                                    AS freight_pct_of_revenue

    FROM fact_orders
    WHERE year_month IS NOT NULL
    GROUP BY year_month
),
with_prev AS (
    SELECT
        m.*,
        LAG(m.gmv)         OVER (ORDER BY m.year_month) AS prev_gmv,
        LAG(m.total_orders)OVER (ORDER BY m.year_month) AS prev_orders,
        LAG(m.aov)         OVER (ORDER BY m.year_month) AS prev_aov
    FROM monthly m
)
SELECT
    year_month,
    gmv,
    total_orders,
    unique_customers,
    aov,
    total_freight,
    freight_pct_of_revenue,

    -- Month-over-month revenue change ($)
    ROUND(gmv - COALESCE(prev_gmv, 0), 2)      AS revenue_change,

    -- Month-over-month revenue growth (%)
    ROUND(
        (gmv - prev_gmv) / NULLIF(prev_gmv, 0) * 100
    , 2)                                        AS revenue_growth_pct,

    -- Month-over-month order count growth (%)
    ROUND(
        (total_orders - prev_orders)
        / NULLIF(prev_orders, 0) * 100
    , 2)                                        AS order_growth_pct,

    -- Rolling 3-month average GMV (smooths out spikes)
    ROUND(AVG(gmv) OVER (
        ORDER BY year_month
        ROWS BETWEEN 2 PRECEDING AND CURRENT ROW
    ), 2)                                       AS gmv_3mo_avg

FROM with_prev
ORDER BY year_month;


-- =============================================================
-- KPI 2: Customers — new, repeat, retention, LTV
-- =============================================================
DROP VIEW IF EXISTS kpi_customers;

CREATE VIEW kpi_customers AS
WITH customer_first_order AS (
    -- Find each customer's very first purchase month
    SELECT
        customer_id,
        MIN(year_month) AS first_order_month,
        MIN(order_date) AS first_order_date
    FROM fact_orders
    GROUP BY customer_id
),
customer_stats AS (
    -- Aggregate each customer's full history
    SELECT
        fo.customer_id,
        cfo.first_order_month,
        COUNT(DISTINCT fo.order_id)     AS total_orders,
        ROUND(SUM(fo.payment_value), 2) AS total_spent
    FROM fact_orders fo
    JOIN customer_first_order cfo USING (customer_id)
    GROUP BY fo.customer_id, cfo.first_order_month
),
monthly_new AS (
    -- How many new customers acquired each month?
    SELECT
        first_order_month                           AS year_month,
        COUNT(*)                                    AS new_customers,
        ROUND(AVG(total_spent), 2)                  AS avg_new_ltv
    FROM customer_stats
    GROUP BY first_order_month
),
monthly_activity AS (
    -- How many customers active each month, how many repeated?
    SELECT
        fo.year_month,
        COUNT(DISTINCT fo.customer_id)              AS active_customers,
        COUNT(DISTINCT CASE
            WHEN cs.total_orders > 1
            THEN fo.customer_id END)                AS repeat_customers
    FROM fact_orders fo
    JOIN customer_stats cs USING (customer_id)
    GROUP BY fo.year_month
)
SELECT
    ma.year_month,
    COALESCE(mn.new_customers, 0)                   AS new_customers,
    ma.active_customers,
    ma.repeat_customers,
    ma.active_customers - ma.repeat_customers       AS one_time_customers,
    COALESCE(mn.avg_new_ltv, 0)                     AS avg_new_ltv,

    -- Repeat rate: what % of active customers bought more than once?
    ROUND(
        ma.repeat_customers * 100.0
        / NULLIF(ma.active_customers, 0)
    , 2)                                            AS repeat_rate_pct

FROM monthly_activity ma
LEFT JOIN monthly_new mn ON ma.year_month = mn.year_month
ORDER BY ma.year_month;


-- =============================================================
-- KPI 3: Products — revenue, rating, delivery by category
-- =============================================================
DROP VIEW IF EXISTS kpi_products;

CREATE VIEW kpi_products AS
SELECT
    COALESCE(product_category, 'Unknown')           AS product_category,

    COUNT(DISTINCT order_id)                        AS total_orders,
    COUNT(DISTINCT customer_id)                     AS unique_buyers,
    COUNT(DISTINCT product_id)                      AS unique_products,

    ROUND(SUM(payment_value),  2)                   AS total_revenue,
    ROUND(AVG(payment_value),  2)                   AS avg_order_value,
    ROUND(SUM(freight_value),  2)                   AS total_freight,
    ROUND(AVG(item_price),     2)                   AS avg_item_price,

    -- Customer satisfaction for this category
    ROUND(AVG(review_score),   2)                   AS avg_review_score,
    COUNT(CASE WHEN review_score >= 4 THEN 1 END)   AS positive_reviews,
    COUNT(CASE WHEN review_score <= 2 THEN 1 END)   AS negative_reviews,

    -- Fulfilment performance
    ROUND(AVG(days_to_deliver), 1)                  AS avg_delivery_days,
    ROUND(
        SUM(delivered_on_time) * 100.0
        / NULLIF(COUNT(delivered_on_time), 0)
    , 2)                                            AS on_time_pct,

    -- Revenue share (will be calculated as % of total in app)
    ROUND(
        SUM(payment_value) * 100.0
        / (SELECT SUM(payment_value) FROM fact_orders)
    , 2)                                            AS revenue_share_pct

FROM fact_orders
WHERE product_category IS NOT NULL
GROUP BY product_category
ORDER BY total_revenue DESC;


-- =============================================================
-- KPI 4: Delivery performance — speed and on-time by month
-- =============================================================
DROP VIEW IF EXISTS kpi_delivery;

CREATE VIEW kpi_delivery AS
SELECT
    year_month,

    COUNT(DISTINCT order_id)                        AS total_orders,

    -- Average time from purchase to delivery
    ROUND(AVG(days_to_deliver), 1)                  AS avg_days_to_deliver,
    ROUND(MIN(days_to_deliver), 1)                  AS min_days_to_deliver,
    ROUND(MAX(days_to_deliver), 1)                  AS max_days_to_deliver,

    -- On-time delivery rate
    ROUND(
        SUM(delivered_on_time) * 100.0
        / NULLIF(COUNT(delivered_on_time), 0)
    , 2)                                            AS on_time_pct,

    -- How early/late on average? (positive = early)
    ROUND(AVG(days_early_late), 1)                  AS avg_days_early_late,

    -- Count of late orders
    COUNT(CASE WHEN delivered_on_time = 0 THEN 1 END) AS late_orders,

    -- Count of orders with no delivery date (still in transit or lost)
    COUNT(CASE WHEN delivered_date IS NULL THEN 1 END) AS undelivered_orders

FROM fact_orders
WHERE year_month IS NOT NULL
GROUP BY year_month
ORDER BY year_month;


-- =============================================================
-- KPI 5: Cohort retention — what % of each cohort returns?
-- =============================================================
DROP VIEW IF EXISTS kpi_cohort;

CREATE VIEW kpi_cohort AS
WITH customer_cohort AS (
    -- Assign each customer to their acquisition cohort (first purchase month)
    SELECT
        customer_id,
        MIN(year_month) AS cohort_month
    FROM fact_orders
    GROUP BY customer_id
),
cohort_activity AS (
    -- For each cohort, count how many customers bought in each subsequent month
    SELECT
        cc.cohort_month,
        fo.year_month       AS activity_month,
        COUNT(DISTINCT fo.customer_id) AS active_customers
    FROM fact_orders fo
    JOIN customer_cohort cc USING (customer_id)
    GROUP BY cc.cohort_month, fo.year_month
),
cohort_size AS (
    -- How big was each cohort at acquisition?
    SELECT cohort_month, MAX(active_customers) AS cohort_size
    FROM cohort_activity
    WHERE cohort_month = activity_month
    GROUP BY cohort_month
)
SELECT
    ca.cohort_month,
    ca.activity_month,
    ca.active_customers,
    cs.cohort_size,

    -- Period number: 0 = acquisition month, 1 = month after, etc.
    (
        (CAST(strftime('%Y', ca.activity_month) AS INTEGER) -
         CAST(strftime('%Y', ca.cohort_month)   AS INTEGER)) * 12
        +
        (CAST(strftime('%m', ca.activity_month) AS INTEGER) -
         CAST(strftime('%m', ca.cohort_month)   AS INTEGER))
    )                                               AS period_number,

    -- Retention rate vs cohort size
    ROUND(
        ca.active_customers * 100.0
        / NULLIF(cs.cohort_size, 0)
    , 2)                                            AS retention_rate_pct

FROM cohort_activity ca
JOIN cohort_size cs USING (cohort_month)
ORDER BY ca.cohort_month, ca.activity_month;


-- =============================================================
-- KPI 6: Geography — revenue and orders by state
-- =============================================================
DROP VIEW IF EXISTS kpi_geo;

CREATE VIEW kpi_geo AS
SELECT
    customer_state                                  AS state,

    COUNT(DISTINCT order_id)                        AS total_orders,
    COUNT(DISTINCT customer_id)                     AS total_customers,
    ROUND(SUM(payment_value), 2)                    AS total_revenue,
    ROUND(AVG(payment_value), 2)                    AS avg_order_value,
    ROUND(AVG(review_score),  2)                    AS avg_review_score,
    ROUND(AVG(days_to_deliver), 1)                  AS avg_delivery_days

FROM fact_orders
WHERE customer_state IS NOT NULL
GROUP BY customer_state
ORDER BY total_revenue DESC;


-- =============================================================
-- KPI 7: Payment methods — how customers prefer to pay
-- =============================================================
DROP VIEW IF EXISTS kpi_payment;

CREATE VIEW kpi_payment AS
SELECT
    payment_type,

    COUNT(DISTINCT order_id)                        AS total_orders,
    ROUND(SUM(payment_value),  2)                   AS total_revenue,
    ROUND(AVG(payment_value),  2)                   AS avg_order_value,

    -- Share of all orders
    ROUND(
        COUNT(DISTINCT order_id) * 100.0
        / (SELECT COUNT(DISTINCT order_id) FROM fact_orders)
    , 2)                                            AS order_share_pct,

    -- Share of all revenue
    ROUND(
        SUM(payment_value) * 100.0
        / (SELECT SUM(payment_value) FROM fact_orders)
    , 2)                                            AS revenue_share_pct

FROM fact_orders
WHERE payment_type IS NOT NULL
GROUP BY payment_type
ORDER BY total_revenue DESC;
