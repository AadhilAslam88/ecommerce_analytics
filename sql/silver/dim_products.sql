-- =============================================================
-- FILE  : sql/silver/dim_products.sql
-- LAYER : Silver (cleaned product dimension with English names)
-- PURPOSE: One row per product with category translations
-- =============================================================

DROP VIEW IF EXISTS dim_products;

CREATE VIEW dim_products AS
SELECT
    p.product_id,
    p.product_category_name,

    -- Use English category name when available, fall back to Portuguese
    COALESCE(
        t.product_category_name_english,
        p.product_category_name,
        'Unknown'
    )                                   AS category_english,

    -- Physical dimensions (useful for shipping cost analysis)
    p.product_weight_g,
    p.product_length_cm,
    p.product_height_cm,
    p.product_width_cm,

    -- Calculated volume (L × H × W)
    ROUND(
        COALESCE(p.product_length_cm, 0)
        * COALESCE(p.product_height_cm, 0)
        * COALESCE(p.product_width_cm,  0)
    , 2)                                AS volume_cm3,

    -- Weight bucket for shipping analysis
    CASE
        WHEN p.product_weight_g IS NULL    THEN 'Unknown'
        WHEN p.product_weight_g < 500      THEN 'Light (<500g)'
        WHEN p.product_weight_g < 5000     THEN 'Medium (0.5-5kg)'
        ELSE                                    'Heavy (>5kg)'
    END                                 AS weight_bucket

FROM stg_products p
LEFT JOIN stg_categories t
       ON p.product_category_name = t.product_category_name;
