# E-Commerce Analytics Dashboard

End-to-end data analyst portfolio project using the Olist Brazilian
E-Commerce dataset. Built with Python, SQLite, SQL, and Streamlit.

---

## What this project does

- Loads 100k+ real e-commerce orders from CSV into a SQLite database
- Builds a layered SQL data model (Bronze → Silver → Gold)
- Creates 7 KPI views covering revenue, customers, products, delivery,
  cohort retention, geography, and payments
- Serves a 7-page interactive Streamlit dashboard

---

## Project structure

```
ecommerce_analytics/
├── data/                        ← CSV files go here (downloaded from Kaggle)
├── setup/
│   ├── step1_download_data.py   ← Download dataset from Kaggle
│   ├── step2_load_database.py   ← Load CSVs into SQLite
│   └── step3_build_models.py    ← Run all SQL views
├── sql/
│   ├── silver/
│   │   ├── dim_customers.sql    ← Clean customer dimension
│   │   ├── dim_products.sql     ← Clean product dimension
│   │   └── fact_orders.sql      ← Central fact table
│   └── gold/
│       └── kpi_models.sql       ← All 7 KPI aggregate views
├── app/
│   └── dashboard.py             ← 7-page Streamlit dashboard
├── requirements.txt
└── README.md
```

---

## Complete setup guide

### Step 0 — Prerequisites

Make sure you have:
- Python 3.9 or higher installed
- VS Code installed
- A free Kaggle account (kaggle.com)

### Step 1 — Create project folder and virtual environment

Open your terminal (VS Code: Ctrl + `) and run:

```bash
# Go to your project directory
cd C:\Users\ahdaa\Downloads\churn_prediction_project

# Create and enter the project folder
mkdir ecommerce_analytics
cd ecommerce_analytics

# Create virtual environment
python -m venv venv

# Activate it
# On Windows:
venv\Scripts\activate
# On Mac/Linux:
source venv/bin/activate

# You should now see (venv) at the start of your terminal line
```

### Step 2 — Install dependencies

```bash
pip install -r requirements.txt
```

### Step 3 — Download the dataset

**Option A: Kaggle API (automatic)**

```bash
# Install kaggle package
pip install kaggle

# Set up API key:
# 1. Go to kaggle.com → Account → API → Create New Token
# 2. This downloads kaggle.json
# 3. Place it at: C:\Users\ahdaa\.kaggle\kaggle.json

python setup/step1_download_data.py
```

**Option B: Manual download (no API key needed)**

1. Go to: https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce
2. Click **Download** (requires free Kaggle account)
3. Extract the ZIP file
4. Copy ALL .csv files into the `data/` folder
5. Run the verification:
   ```bash
   python setup/step1_download_data.py
   ```

### Step 4 — Load data into SQLite

```bash
python setup/step2_load_database.py
```

Expected output:
```
Loading into: ecommerce.db
stg_orders              99,441 rows
stg_order_items        112,650 rows
stg_products            32,951 rows
stg_customers           99,441 rows
stg_payments           103,886 rows
stg_reviews             99,224 rows
stg_sellers              3,095 rows
stg_categories              71 rows
Total rows loaded: 651,159
```

### Step 5 — Build SQL models

```bash
python setup/step3_build_models.py
```

Expected output:
```
Building views...
[Silver]  dim_products.sql
[Silver]  dim_customers.sql
[Silver]  fact_orders.sql
[Gold]    kpi_models.sql

Sanity checks...
fact_orders rows              95,000+
Total GMV ($)                 13,591,644
Avg delivery days             12.5
On-time delivery rate (%)     92.1
```

### Step 6 — Launch the dashboard

```bash
streamlit run app/dashboard.py
```

Open your browser at: **http://localhost:8501**

---

## Dashboard pages

| Page | What you see |
|------|-------------|
| Executive Summary | GMV, orders, customers, review score — all at a glance |
| Revenue Analysis | Monthly trends, AOV, growth rate, freight |
| Customer Insights | New vs repeat, repeat rate, LTV, segments |
| Product Analysis | Top categories, revenue vs rating scatter, delivery |
| Delivery & Ops | Fulfilment speed, on-time %, late orders |
| Cohort Retention | Retention heatmap by acquisition cohort |
| Geography | Revenue and orders by Brazilian state |

---

## Tech stack

| Layer | Tool | Why |
|-------|------|-----|
| Storage | SQLite | zero setup, file-based, perfect for portfolio |
| Transform | SQL views | industry-standard, version-controlled, readable |
| Orchestration | Python scripts | simple, explicit, easy to explain |
| Dashboard | Streamlit | Python-native, deploys free to Streamlit Cloud |
| Charts | Plotly | interactive, professional-looking |

---

## Deploying to Streamlit Cloud (free)

1. Push this project to GitHub
2. Go to share.streamlit.io
3. Connect your GitHub repo
4. Set main file path to: `app/dashboard.py`
5. Done — your dashboard is live at a public URL

Note: You will need to commit `ecommerce.db` to the repo for cloud deploy,
or modify the app to rebuild it from CSVs on startup.

---

## Key SQL concepts demonstrated

- **CTEs** (WITH clauses) for readable, step-by-step logic
- **Window functions** (LAG, FIRST_VALUE, AVG OVER) for growth rates
  and rolling averages
- **LEFT JOINs** across multiple tables to build the fact table
- **CASE WHEN** for business logic (segments, on-time flag, sentiment)
- **JULIANDAY** for date arithmetic (delivery days)
- **COALESCE** for handling NULLs gracefully
- **Layered modelling** (Bronze → Silver → Gold) matching real data warehouse patterns
