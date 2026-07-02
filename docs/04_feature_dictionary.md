# Feature Dictionary — `data/processed/features/`

## `order_facts.parquet` (1,003,000 rows, grain = 1 row per order)
| Column | Description |
|---|---|
| `revenue_usd`, `cost_usd`, `profit_usd`, `margin_pct` | Resolved to USD via `CURRENCY_TO_USD` FX table, summed across the order's line items |
| `n_items`, `total_units`, `n_categories` | Basket composition |
| `order_year/month/quarter/dow/yyyymm` | Standard time dimensions for trend analysis |
| `is_holiday_window` | True if order fell inside a defined seasonal spike window |
| `is_first_order` | True for a customer's earliest order — powers new-vs-returning analysis |
| `order_seq_num` | 1st, 2nd, 3rd... order for that customer — powers repeat-purchase / retention curves |

## `customer_features.parquet` (149,998 rows, grain = 1 row per customer)
| Column | Description |
|---|---|
| `total_orders`, `total_revenue_usd`, `total_profit_usd`, `avg_order_value_usd` | Lifetime aggregates |
| `recency_days`, `frequency`, `monetary_usd` | Raw RFM inputs (recency relative to 2025-12-31) |
| `R_score`, `F_score`, `M_score` | 1–5 quantile-based RFM scores (5 = best) |
| `rfm_segment` | Champions / Loyal / Potential Loyalist / At Risk / No Purchases — derived from summed RFM score |
| `clv_estimate_usd` | `avg_order_value x (orders / tenure_years) x 2` — a simple 2-year projected-value heuristic, not a probabilistic CLV model |
| `signup_cohort` | Signup year-month, used for cohort retention analysis |
| `is_repeat_customer` | `total_orders > 1` |

## `product_features.csv` (5,000 rows, grain = 1 row per product)
| Column | Description |
|---|---|
| `units_sold`, `total_revenue_usd`, `total_profit_usd`, `margin_pct` | Lifetime product performance |
| `return_rate` | Returned units / units sold |
| `avg_rating`, `n_reviews` | From the reviews table |

## `inventory_features.csv` (15,307 rows, grain = 1 row per product-warehouse)
| Column | Description |
|---|---|
| `units_sold_last_90d` | Rolling 90-day sales velocity (relative to 2025-12-31) |
| `inventory_turnover_annualized` | `(units_sold_90d / stock_on_hand) x 4` — simple annualized turnover proxy |
| `needs_reorder` | `stock_on_hand <= reorder_level` |

## Design notes / limitations (documented honestly, as this is a learning project)
- CLV and inventory turnover use simple heuristics, not proper survival-model or moving-average methods — good enough for dashboard KPIs, but a limitation to call out in a portfolio writeup.
- RFM quantile scoring is relative to *this* dataset's customers, not fixed absolute thresholds — standard practice, but means scores aren't comparable across different data snapshots without recalibration.
