# =============================================================
# FILE  : setup/step1_download_data.py
# PURPOSE: Download the Olist e-commerce dataset from Kaggle
# RUN   : python setup/step1_download_data.py
#
# BEFORE RUNNING:
#   1. Create a free Kaggle account at https://kaggle.com
#   2. Go to kaggle.com → Account → API → "Create New Token"
#      This downloads kaggle.json to your Downloads folder
#   3. Copy kaggle.json to:
#      Windows : C:\Users\<you>\.kaggle\kaggle.json
#      Mac/Linux: ~/.kaggle/kaggle.json
#   4. Run: pip install kaggle
#
# ALTERNATIVE (no API key needed):
#   Go to: https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce
#   Click Download → extract the zip → copy all CSVs into data/
# =============================================================

import os
import sys
import zipfile

DATA_DIR = os.path.join(os.path.dirname(__file__), '..', 'data')
os.makedirs(DATA_DIR, exist_ok=True)

REQUIRED_FILES = [
    'olist_orders_dataset.csv',
    'olist_order_items_dataset.csv',
    'olist_products_dataset.csv',
    'olist_customers_dataset.csv',
    'olist_order_payments_dataset.csv',
    'olist_order_reviews_dataset.csv',
    'olist_sellers_dataset.csv',
    'product_category_name_translation.csv',
]


def check_files_exist():
    """Check if data files are already present."""
    missing = []
    for f in REQUIRED_FILES:
        path = os.path.join(DATA_DIR, f)
        if not os.path.exists(path):
            missing.append(f)
    return missing


def download_via_kaggle_api():
    """Download dataset using the Kaggle API."""
    try:
        import kaggle
    except ImportError:
        print("kaggle package not found. Run: pip install kaggle")
        return False

    print("Downloading Olist dataset from Kaggle API...")
    print("Dataset: olistbr/brazilian-ecommerce")

    try:
        os.system(
            f'kaggle datasets download -d olistbr/brazilian-ecommerce '
            f'--path "{DATA_DIR}" --unzip'
        )
        print("Download complete!")
        return True
    except Exception as e:
        print(f"Download failed: {e}")
        return False


def manual_instructions():
    """Print instructions for manual download."""
    print("\n" + "=" * 60)
    print("MANUAL DOWNLOAD INSTRUCTIONS")
    print("=" * 60)
    print("\nStep 1: Go to this URL:")
    print("  https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce")
    print("\nStep 2: Click the 'Download' button (top right)")
    print("  (You need a free Kaggle account)")
    print("\nStep 3: Extract the downloaded ZIP file")
    print("\nStep 4: Copy ALL .csv files into this folder:")
    print(f"  {os.path.abspath(DATA_DIR)}")
    print("\nStep 5: Run this script again to verify files are present")
    print("\nRequired files:")
    for f in REQUIRED_FILES:
        print(f"  - {f}")
    print("=" * 60)


def verify_files():
    """Check all required files are present and show sizes."""
    print("\nVerifying data files...")
    print("-" * 55)

    all_ok   = True
    total_mb = 0

    for filename in REQUIRED_FILES:
        path = os.path.join(DATA_DIR, filename)
        if os.path.exists(path):
            size_mb = os.path.getsize(path) / (1024 * 1024)
            total_mb += size_mb
            print(f"  OK  {filename:<45} {size_mb:.1f} MB")
        else:
            print(f"  MISSING  {filename}")
            all_ok = False

    print("-" * 55)
    print(f"  Total: {total_mb:.1f} MB")

    if all_ok:
        print("\nAll files present! Run next step:")
        print("  python setup/step2_load_database.py")
    else:
        print("\nSome files are missing. See instructions above.")

    return all_ok


if __name__ == '__main__':
    print("=" * 60)
    print("STEP 1: Download Olist E-Commerce Dataset")
    print("=" * 60)
    print(f"\nData directory: {os.path.abspath(DATA_DIR)}")

    missing = check_files_exist()

    if not missing:
        print("\nAll data files already present!")
        verify_files()
        sys.exit(0)

    print(f"\nMissing {len(missing)} files. Attempting Kaggle API download...")
    success = download_via_kaggle_api()

    if not success:
        manual_instructions()

    verify_files()
