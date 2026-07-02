# Power BI Wireframe Guidance

## Recommended Report Structure (4 pages)

### Page 1 — Executive Summary
**Layout:** 2×3 KPI cards top row, full-width line chart below, donut chart right.

| Visual | Field Mapping | Type |
|--------|---------------|------|
| Total Revenue | SUM(order_facts[revenue_usd]) | Card |
| Total Orders | COUNT(order_facts[order_id]) | Card |
| AOV | AVERAGE(order_facts[revenue_usd]) | Card |
| Repeat Rate | % customer_features[is_repeat_customer] | Card |
| Monthly Revenue | order_yyyymm × revenue_usd | Line chart |
| RFM Segments | rfm_segment × COUNT | Donut chart |

**Data source:** Import `order_facts.parquet` and `customer_features.parquet` from `data/processed/features/`.

---

### Page 2 — Customer Deep Dive
| Visual | Fields | Type |
|--------|--------|------|
| Cohort Retention Matrix | signup_cohort × period_number × retention% | Matrix / heatmap |
| CLV by Channel | acquisition_channel × AVG(clv_estimate_usd) | Bar chart |
| Recency Distribution | recency_days (binned) × COUNT | Histogram |
| Churn Overview | is_churned × COUNT | Pie chart |

**DAX example — Repeat Rate:**
```
Repeat Rate = DIVIDE(
    CALCULATE(COUNTROWS(customer_features), customer_features[is_repeat_customer] = TRUE),
    CALCULATE(COUNTROWS(customer_features), customer_features[total_orders] > 0)
)
```

---

### Page 3 — Product & Inventory
| Visual | Fields | Type |
|--------|--------|------|
| Top 20 Products | product_name × total_revenue_usd | Horizontal bar |
| Return Rate vs Rating | avg_rating × return_rate (scatter) | Scatter plot |
| Reorder Alerts | needs_reorder = TRUE rows | Table |
| Margin by Category | category × AVG(margin_pct) | Bar chart |

**Relationships:** products → product_features (product_id), products → inventory_features (product_id)

---

### Page 4 — Marketing Funnel
| Visual | Fields | Type |
|--------|--------|------|
| Funnel | Sessions → Converted → Orders | Funnel visual |
| Channel Performance | channel × revenue + conversion | Clustered bar |
| Campaign ROI | campaign_name × budget vs attributed revenue | Table |
| Device Split | device × session count | Treemap |

---

## Data Model Tips
1. Use a **star schema**: `order_facts` as fact table, `customers`, `products`, `campaigns` as dimensions.
2. Set `order_yyyymm` as a proper date hierarchy (Year → Quarter → Month).
3. Hide surrogate keys from report view; show business-friendly names.
4. Create a **Date table** (2022-01-01 to 2025-12-31) and relate via order_date.
5. For cohort analysis, create a calculated column `period_number` in Power Query mirroring the notebook logic.

## Refresh Strategy
- **Import mode** for this dataset size (~7M rows total, ~1M in order_facts).
- Schedule daily refresh if connected to a live database; for local parquet/CSV, manual refresh is fine.
