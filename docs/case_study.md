# Case Study — E-Commerce Analytics Playground

## Problem Statement
A mid-size e-commerce company operates across 15 countries with 11 currencies, multiple sales channels, and a complex product catalog. Leadership needs a unified analytics layer to answer questions about revenue trends, customer retention, product performance, and marketing effectiveness — but the raw operational data contains duplicates, missing values, invalid entries, and multi-currency complexity.

## Approach

### Phase 1 — Synthetic Data Generation
Built a reproducible Python generator (seed=42) producing **7M+ rows across 14 tables** with intentionally dirty data: duplicate signups, missing emails, invalid discounts, bulk-order outliers, fraud flags, and seasonal volume spikes around holiday windows.

### Phase 2 — Cleaning, Validation & Feature Engineering
- **Cleaning:** Deduplicated customers/products, capped invalid discounts, imputed missing quantities, reconstructed USD payment amounts, flagged (not dropped) duplicate orders and bulk outliers.
- **Validation:** 19 automated checks covering PK uniqueness, referential integrity, domain ranges, and cross-table consistency.
- **Features:** Built 4 analysis-ready tables — `order_facts`, `customer_features`, `product_features`, `inventory_features` — with USD-normalized revenue, RFM segmentation, CLV estimates, and inventory turnover.

### Phase 3 — Exploratory Analysis
Jupyter notebook covering:
- Monthly revenue trends with seasonality
- Cohort retention heatmaps
- Session-to-order conversion funnel
- RFM segment distribution and revenue contribution
- Top products and review rating analysis

### Phase 4 — Dashboard
Interactive Plotly Dash dashboard with KPI cards, revenue trends, RFM breakdown, channel performance, conversion funnel, and top products table. Power BI wireframe provided for enterprise deployment.

### Phase 5 — Documentation
KPI definitions, 20 business questions mapped to artifacts, ER diagram, data dictionaries, quality/validation reports, and this case study.

## Key Findings (typical results at full scale)
- **~$165M** total revenue (USD-normalized) across ~1M orders
- **~17%** customer churn rate; RFM segments show clear revenue concentration in Champions/Loyal tiers
- **Holiday windows** produce 1.8–2.5× order volume spikes
- **~5%** return rate on orders; return rate varies significantly by product category
- **Data quality:** 1,802 duplicate signups removed, 30 invalid discounts capped, 19/19 validation checks pass post-cleaning

## Tools & Stack
Python, pandas, numpy, pyarrow, Plotly, Dash, Jupyter, SQL (PostgreSQL DDL), Markdown documentation

## Limitations (documented honestly)
- CLV uses a simple 2-year heuristic, not BG/NBD or Pareto/NBD survival models
- FX rates are static, not time-varying
- RFM quantile scores are relative to this dataset, not absolute thresholds
- Inventory turnover is an annualized proxy, not a proper moving-average calculation

## Portfolio Value
Demonstrates end-to-end analytics engineering: raw data → clean pipeline → feature layer → analysis → dashboard → documentation, with transparent handling of real-world data quality issues.
