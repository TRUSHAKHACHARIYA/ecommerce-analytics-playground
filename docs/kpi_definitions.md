# KPI Definitions

| KPI | Formula | Source Table | Grain |
|-----|---------|--------------|-------|
| **Total Revenue (USD)** | SUM(revenue_usd) | order_facts | Per order |
| **Gross Profit (USD)** | SUM(profit_usd) | order_facts | Per order |
| **Gross Margin %** | profit_usd / revenue_usd | order_facts | Per order |
| **Average Order Value (AOV)** | AVG(revenue_usd) | order_facts | Per order |
| **Total Orders** | COUNT(order_id) | order_facts | Per order |
| **Repeat Purchase Rate** | customers with total_orders > 1 / customers with total_orders >= 1 | customer_features | Per customer |
| **Customer Lifetime Value (CLV)** | avg_order_value × (orders / tenure_years) × 2 | customer_features | Per customer (heuristic) |
| **Conversion Rate** | converted sessions / total sessions | website_sessions | Per session |
| **Bounce Rate** | bounced sessions / total sessions | website_sessions | Per session |
| **Return Rate** | returned units / units sold | product_features | Per product |
| **Average Rating** | AVG(rating) | reviews | Per review |
| **Inventory Turnover** | (units_sold_90d / stock_on_hand) × 4 | inventory_features | Per product-warehouse |
| **Reorder Alert Count** | COUNT where needs_reorder = TRUE | inventory_features | Per product-warehouse |
| **RFM Segment Distribution** | COUNT by rfm_segment | customer_features | Per customer |
| **Cohort Retention %** | active customers in period N / cohort size at period 0 | order_facts + customer_features | Per signup cohort |

## Notes
- All revenue/profit metrics are converted to USD via the static FX table in `src/utils/config.py`.
- CLV is a simple 2-year heuristic, not a probabilistic model — suitable for dashboard KPIs, not financial forecasting.
- RFM scores are quantile-based relative to this dataset snapshot.
