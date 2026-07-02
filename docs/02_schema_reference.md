# Column Reference — Processed Layer

Mirrors `sql/01_create_tables.sql`. Raw tables have the same columns but without constraints enforced.

## Dimension Tables

### categories
| Column | Type | Description |
|--------|------|-------------|
| category_id | INTEGER PK | Unique category identifier |
| category_name | VARCHAR | Display name |
| department | VARCHAR | Parent department (Electronics, Fashion, etc.) |

### products (cleaned)
| Column | Type | Description |
|--------|------|-------------|
| product_id | INTEGER PK | Unique product identifier |
| product_name | VARCHAR | Product display name |
| brand | VARCHAR | Brand name |
| category_id | INTEGER FK | Reference to categories |
| supplier_id | INTEGER FK | Reference to suppliers |
| unit_cost_usd | DECIMAL | Cost in USD |
| unit_price_usd | DECIMAL | List price in USD |
| weight_kg | DECIMAL | Product weight (imputed where missing) |
| weight_kg_imputed | BOOLEAN | Flag: weight was imputed |
| launch_date | DATE | Product launch date |
| is_active | BOOLEAN | Whether product is currently sold |

### customers (cleaned)
| Column | Type | Description |
|--------|------|-------------|
| customer_id | INTEGER PK | Unique customer identifier |
| customer_name | VARCHAR | Full name |
| email | VARCHAR | Email (nullable, ~3% missing) |
| has_email | BOOLEAN | Flag: email is present |
| gender | VARCHAR | Gender identity |
| birth_date | DATE | Date of birth (invalid dates nulled) |
| country | VARCHAR | Country of residence |
| city | VARCHAR | City ('Unknown' if missing) |
| preferred_currency | VARCHAR(3) | Preferred currency code |
| signup_date | DATE | Account creation date |
| acquisition_channel | VARCHAR | How customer was acquired |
| marketing_opt_in | BOOLEAN | Marketing consent |
| is_churned | BOOLEAN | Whether customer has churned |
| churn_date | DATE | Date of churn (NULL if active) |

## Fact Tables

### orders
| Column | Type | Description |
|--------|------|-------------|
| order_id | BIGINT PK | Unique order identifier |
| customer_id | INTEGER FK | Customer who placed order |
| employee_id | INTEGER FK | Sales rep (-1 = none) |
| campaign_id | INTEGER FK | Attributed campaign (-1 = none) |
| order_date | TIMESTAMP | When order was placed |
| channel | VARCHAR | Sales channel |
| payment_method | VARCHAR | Payment method used |
| currency | VARCHAR(3) | Order currency |
| shipping_country | VARCHAR | Destination country |
| status | VARCHAR | Delivered/Shipped/Processing/Cancelled/Returned |
| is_return | BOOLEAN | Whether order was returned |
| is_fraud | BOOLEAN | Fraud flag |
| discount_pct | DECIMAL | Discount as fraction (0-1) |
| is_likely_duplicate | BOOLEAN | Flag: probable duplicate submission |

### order_items
| Column | Type | Description |
|--------|------|-------------|
| order_item_id | BIGINT PK | Unique line item identifier |
| order_id | BIGINT FK | Parent order |
| product_id | INTEGER FK | Product purchased |
| quantity | INTEGER | Units ordered |
| unit_price_local | DECIMAL | Unit price in order currency |
| discount_pct | DECIMAL | Line-level discount |
| line_total_local | DECIMAL | Line total in order currency |
| quantity_imputed | BOOLEAN | Flag: quantity was imputed |
| is_bulk_outlier | BOOLEAN | Flag: unusually large quantity |

See `docs/04_feature_dictionary.md` for the feature layer tables.
