# Entity-Relationship Diagram

```mermaid
erDiagram
    CATEGORIES ||--o{ PRODUCTS : contains
    SUPPLIERS ||--o{ PRODUCTS : supplies
    PRODUCTS ||--o{ ORDER_ITEMS : "sold in"
    PRODUCTS ||--o{ INVENTORY : stocked
    PRODUCTS ||--o{ REVIEWS : reviewed
    WAREHOUSES ||--o{ INVENTORY : holds
    WAREHOUSES ||--o{ SHIPPING : ships_from
    CUSTOMERS ||--o{ ORDERS : places
    CUSTOMERS ||--o{ WEBSITE_SESSIONS : browses
    CUSTOMERS ||--o{ REVIEWS : writes
    EMPLOYEES ||--o{ ORDERS : handles
    MARKETING_CAMPAIGNS ||--o{ ORDERS : attributes
    MARKETING_CAMPAIGNS ||--o{ WEBSITE_SESSIONS : drives
    ORDERS ||--|{ ORDER_ITEMS : contains
    ORDERS ||--|| PAYMENTS : paid_by
    ORDERS ||--o| SHIPPING : shipped_via
    ORDERS ||--o{ REVIEWS : generates

    CATEGORIES {
        int category_id PK
        string category_name
        string department
    }
    SUPPLIERS {
        int supplier_id PK
        string supplier_name
        string country
    }
    PRODUCTS {
        int product_id PK
        string product_name
        int category_id FK
        int supplier_id FK
        decimal unit_cost_usd
        decimal unit_price_usd
    }
    CUSTOMERS {
        int customer_id PK
        string customer_name
        string email
        string country
        date signup_date
        boolean is_churned
    }
    ORDERS {
        bigint order_id PK
        int customer_id FK
        timestamp order_date
        string channel
        string status
        decimal discount_pct
    }
    ORDER_ITEMS {
        bigint order_item_id PK
        bigint order_id FK
        int product_id FK
        int quantity
        decimal line_total_local
    }
    PAYMENTS {
        bigint payment_id PK
        bigint order_id FK
        decimal amount_usd
        string payment_status
    }
    SHIPPING {
        bigint shipping_id PK
        bigint order_id FK
        int warehouse_id FK
        int delivery_days
    }
    REVIEWS {
        bigint review_id PK
        bigint order_id FK
        int product_id FK
        int customer_id FK
        int rating
        string sentiment
    }
    WEBSITE_SESSIONS {
        bigint session_id PK
        int customer_id FK
        timestamp session_start
        string device
        boolean converted
    }
    MARKETING_CAMPAIGNS {
        int campaign_id PK
        string campaign_name
        string channel
        decimal budget_usd
    }
    WAREHOUSES {
        int warehouse_id PK
        string warehouse_country
    }
    INVENTORY {
        int inventory_id PK
        int product_id FK
        int warehouse_id FK
        int stock_on_hand
        int reorder_level
    }
    EMPLOYEES {
        int employee_id PK
        string employee_name
        int manager_id FK
    }
```

## Feature Layer (derived tables)
| Table | Grain | Built From |
|-------|-------|------------|
| order_facts | 1 row / order | orders + order_items + products (USD revenue/profit) |
| customer_features | 1 row / customer | customers + order_facts (RFM, CLV) |
| product_features | 1 row / product | products + order_items + reviews |
| inventory_features | 1 row / product-warehouse | inventory + recent sales |

## Sentinel Values
`-1` = no FK (anonymous session, no campaign, no employee). Used instead of NULL for optional foreign keys.
