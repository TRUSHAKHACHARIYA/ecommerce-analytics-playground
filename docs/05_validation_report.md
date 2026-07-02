# Data Validation Report

**19 passed / 0 failed** (of 19 checks)

| Status | Check | Detail |
|---|---|---|
| PASS | customers.customer_id unique |  |
| PASS | products.product_id unique |  |
| PASS | orders.order_id unique |  |
| PASS | order_items.order_item_id unique |  |
| PASS | orders.customer_id all valid |  |
| PASS | order_items.order_id all valid |  |
| PASS | order_items.product_id all valid |  |
| PASS | payments.order_id all valid |  |
| PASS | shipping.order_id all valid |  |
| PASS | reviews.product_id all valid |  |
| PASS | orders.discount_pct within [0,1] | max=0.150 |
| PASS | reviews.rating within [1,5] |  |
| PASS | order_items.quantity > 0 |  |
| PASS | order_facts.margin_pct within [-1, 1] for 99% of rows | share_in_range=0.998 |
| PASS | customers.email null rate < 5% | 0.00% |
| PASS | orders.order_id no nulls |  |
| PASS | customer_features.customer_id no nulls |  |
| PASS | order_facts revenue_usd is non-negative and finite | total_revenue_usd=19,778,494 |
| PASS | every order has at least one order_item |  |
