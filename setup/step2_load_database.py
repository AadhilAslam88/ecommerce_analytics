# =============================================================
# FILE  : setup/step2_load_database.py
# PURPOSE: Load all Olist CSV files into a SQLite database
# RUN   : python setup/step2_load_database.py
#
# WHAT IT DOES:
#   - Reads each CSV from the data/ folder
#   - Creates a table for each CSV in ecommerce.db
#   - Prints row counts so you can verify the data loaded
#
# AFTER RUNNING:
#   You will have ecommerce.db in your project root.
#   Next run: python setup/step3_build_models.py
# =============================================================

import os
import sys
import sqlite3
import pandas as pd

BASE_DIR = os.path.join(os.path.dirname(__file__), '..')
DATA_DIR = os.path.join(BASE_DIR, 'data')
DB_PATH  = os.path.join(BASE_DIR, 'ecommerce.db')

# Maps: SQLite table name → CSV filename
CSV_FILES = {
    'stg_orders'      : 'olist_orders_dataset.csv',
    'stg_order_items' : 'olist_order_items_dataset.csv',
    'stg_products'    : 'olist_products_dataset.csv',
    'stg_customers'   : 'olist_customers_dataset.csv',
    'stg_payments'    : 'olist_order_payments_dataset.csv',
    'stg_reviews'     : 'olist_order_reviews_dataset.csv',
    'stg_sellers'     : 'olist_sellers_dataset.csv',
    'stg_categories'  : 'product_category_name_translation.csv',
}


def check_data_dir():
    """Make sure the data directory has the required CSVs."""
    missing = []
    for table, filename in CSV_FILES.items():
        path = os.path.join(DATA_DIR, filename)
        if not os.path.exists(path):
            missing.append(filename)

    if missing:
        print("ERROR: Missing CSV files in data/ folder:")
        for f in missing:
            print(f"  - {f}")
        print("\nRun step 1 first: python setup/step1_download_data.py")
        sys.exit(1)


def load_csv_to_sqlite(conn, table_name, filepath):
    """
    Load a single CSV into SQLite.
    if_exists='replace' means: drop the table and recreate it fresh.
    This makes the script safe to run multiple times.
    """
    df = pd.read_csv(filepath, low_memory=False)

    # Clean column names: lowercase, replace spaces with underscores
    df.columns = (
        df.columns
        .str.lower()
        .str.replace(' ', '_')
        .str.replace('-', '_')
    )

    df.to_sql(table_name, conn, if_exists='replace', index=False)
    return len(df)


def run():
    print("=" * 60)
    print("STEP 2: Load CSVs into SQLite Database")
    print("=" * 60)

    # Verify all CSVs are present before starting
    check_data_dir()

    # Remove old database if it exists (fresh start)
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
        print(f"\nRemoved old database: {DB_PATH}")

    conn       = sqlite3.connect(DB_PATH)
    total_rows = 0

    print(f"\nLoading into: {os.path.abspath(DB_PATH)}")
    print("-" * 60)

    for table_name, filename in CSV_FILES.items():
        filepath = os.path.join(DATA_DIR, filename)
        try:
            n_rows    = load_csv_to_sqlite(conn, table_name, filepath)
            total_rows += n_rows
            print(f"  {table_name:<22} {n_rows:>8,} rows   ← {filename}")
        except Exception as e:
            print(f"  ERROR loading {filename}: {e}")
            conn.close()
            sys.exit(1)

    conn.close()

    print("-" * 60)
    print(f"  Total rows loaded: {total_rows:,}")
    print(f"  Database size    : {os.path.getsize(DB_PATH) / 1024 / 1024:.1f} MB")

    print("\nAll data loaded successfully!")
    print("Next step: python setup/step3_build_models.py")


if __name__ == '__main__':
    run()
