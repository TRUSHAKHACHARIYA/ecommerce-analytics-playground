# Data Quality Report

```
=== DATA CLEANING REPORT ===

customers: 15,180 -> 14,998 rows (removed 182 duplicate signups; 0 missing emails flagged; 0 cities filled 'Unknown')
products: 505 -> 499 rows (removed 6 duplicate listings; 9 weights imputed via category median)
orders: 100,600 -> 100,600 rows (30 invalid discounts capped at 14.8%; 300 flagged as likely duplicate submissions)
order_items: 183,506 -> 183,506 rows (732 missing quantities imputed as 1; 53 negative line totals recomputed; 200 bulk-order outliers flagged)
payments: 100,600 -> 100,600 rows (503 missing USD amounts reconstructed)
website_sessions: 120,600 -> 119,997 rows (603 duplicate sessions dropped)
reviews: 56,406 -> 56,406 rows (remapped FKs to canonical ids)
categories: 17 rows (no cleaning needed, passed through)
suppliers: 200 rows (no cleaning needed, passed through)
employees: 500 rows (no cleaning needed, passed through)
warehouses: 6 rows (no cleaning needed, passed through)
inventory: 1,530 rows (no cleaning needed, passed through)
marketing_campaigns: 120 rows (no cleaning needed, passed through)
shipping: 76,744 rows (no cleaning needed, passed through)
```
