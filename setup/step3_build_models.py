# =============================================================
# FILE  : setup/step3_build_models.py
# PURPOSE: Run all SQL files to create Silver and Gold views
# RUN   : python setup/step3_build_models.py
#
# WHAT IT DOES:
#   - Runs Silver SQL models (dim_customers, dim_products, fact_orders)
#   - Runs Gold SQL models (all KPI views)
#   - Runs sanity checks to verify data looks correct
#
# AFTER RUNNING:
#   Launch the dashboard: streamlit run app/dashboard.py
# =============================================================

import os
import sys
import sqlite3

BASE_DIR = os.path.join(os.path.dirname(__file__), '..')
DB_PATH  = os.path.join(BASE_DIR, 'ecommerce.db')

# SQL files in the order they must be built
# Silver must come before Gold (Gold depends on Silver views)
SQL_FILES = [
    ('Silver', 'sql/silver/dim_products.sql'),
    ('Silver', 'sql/silver/dim_customers.sql'),
    ('Silver', 'sql/silver/fact_orders.sql'),
    ('Gold',   'sql/gold/kpi_models.sql'),
]

# After building, run these checks to verify data is correct
SANITY_CHECKS = [
    ("fact_orders rows",
     "SELECT COUNT(*) FROM fact_orders"),

    ("Unique orders",
     "SELECT COUNT(DISTINCT order_id) FROM fact_orders"),

    ("Unique customers",
     "SELECT COUNT(DISTINCT customer_id) FROM fact_orders"),

    ("Total GMV ($)",
     "SELECT ROUND(SUM(payment_value), 2) FROM fact_orders"),

    ("Average order value ($)",
     "SELECT ROUND(AVG(payment_value), 2) FROM fact_orders"),

    ("Avg delivery days",
     "SELECT ROUND(AVG(days_to_deliver), 1) FROM fact_orders WHERE days_to_deliver IS NOT NULL"),

    ("On-time delivery rate (%)",
     "SELECT ROUND(AVG(delivered_on_time)*100, 1) FROM fact_orders WHERE delivered_on_time IS NOT NULL"),

    ("Average review score",
     "SELECT ROUND(AVG(review_score), 2) FROM fact_orders WHERE review_score IS NOT NULL"),

    ("Product categories",
     "SELECT COUNT(DISTINCT product_category) FROM fact_orders"),

    ("kpi_revenue rows",
     "SELECT COUNT(*) FROM kpi_revenue"),

    ("kpi_customers rows",
     "SELECT COUNT(*) FROM kpi_customers"),

    ("kpi_products rows",
     "SELECT COUNT(*) FROM kpi_products"),

    ("kpi_cohort rows",
     "SELECT COUNT(*) FROM kpi_cohort"),

    ("kpi_geo (states)",
     "SELECT COUNT(*) FROM kpi_geo"),

    ("Top category by revenue",
     "SELECT product_category FROM kpi_products LIMIT 1"),

    ("Top state by revenue",
     "SELECT state FROM kpi_geo LIMIT 1"),
]


def run_sql_file(conn, filepath):
    """Read and execute a SQL file against the database."""
    full_path = os.path.join(BASE_DIR, filepath)

    if not os.path.exists(full_path):
        print(f"  ERROR: File not found: {full_path}")
        return False

    with open(full_path, 'r') as f:
        sql = f.read()

    try:
        # executescript runs multiple SQL statements separated by semicolons
        conn.executescript(sql)
        return True
    except sqlite3.Error as e:
        print(f"  SQL ERROR in {filepath}: {e}")
        return False


def run():
    print("=" * 60)
    print("STEP 3: Build SQL Models (Silver → Gold)")
    print("=" * 60)

    # Check database exists
    if not os.path.exists(DB_PATH):
        print(f"\nERROR: Database not found at {DB_PATH}")
        print("Run step 2 first: python setup/step2_load_database.py")
        sys.exit(1)

    conn = sqlite3.connect(DB_PATH)

    # ── Build each SQL file ──────────────────────────────────
    print("\nBuilding views...")
    print("-" * 60)
    all_ok = True

    for layer, filepath in SQL_FILES:
        filename = os.path.basename(filepath)
        success  = run_sql_file(conn, filepath)

        if success:
            print(f"  [{layer}]  {filename}")
        else:
            print(f"  [{layer}]  {filename}  ← FAILED")
            all_ok = False

    if not all_ok:
        print("\nSome SQL files failed. Check errors above.")
        conn.close()
        sys.exit(1)

    # ── Sanity checks ────────────────────────────────────────
    print("\nRunning sanity checks...")
    print("-" * 60)

    for label, query in SANITY_CHECKS:
        try:
            result = conn.execute(query).fetchone()[0]
            if isinstance(result, float):
                print(f"  {label:<40} {result:,.2f}")
            elif isinstance(result, int):
                print(f"  {label:<40} {result:,}")
            else:
                print(f"  {label:<40} {result}")
        except sqlite3.Error as e:
            print(f"  {label:<40} ERROR: {e}")

    conn.close()

    print("\n" + "=" * 60)
    print("All models built successfully!")
    print("=" * 60)
    print("\nLaunch the dashboard:")
    print("streamlit run app/dashboard.py")
    print("\nOr open your browser at: http://localhost:8501")


if __name__ == '__main__':
    run()
