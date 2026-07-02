-- ============================================================================
-- Data Analytics Playground — Schema DDL (PostgreSQL-flavored, portable)
-- Mirrors the cleaned tables in data/processed/. Raw tables in data/raw/
-- have the same shape but without constraints enforced (by design, since
-- they intentionally contain dirty data for the cleaning exercise).
-- ============================================================================

-- ---------------------------------------------------------------------------
-- DIMENSION TABLES
-- ---------------------------------------------------------------------------

CREATE TABLE categories (
    category_id     INTEGER PRIMARY KEY,
    category_name   VARCHAR(100) NOT NULL,
    department      VARCHAR(50)
);

CREATE TABLE suppliers (
    supplier_id         INTEGER PRIMARY KEY,
    supplier_name       VARCHAR(200) NOT NULL,
    country             VARCHAR(100),
    reliability_score   DECIMAL(4,3) CHECK (reliability_score BETWEEN 0 AND 1),
    avg_lead_time_days  INTEGER CHECK (avg_lead_time_days >= 0),
    contact_email       VARCHAR(200)
);

CREATE TABLE employees (
    employee_id       INTEGER PRIMARY KEY,
    employee_name     VARCHAR(200) NOT NULL,
    role              VARCHAR(50),
    department        VARCHAR(50),
    country           VARCHAR(100),
    hire_date         DATE,
    manager_id        INTEGER REFERENCES employees(employee_id),  -- -1 sentinel = no manager
    annual_salary_usd DECIMAL(12,2),
    is_active         BOOLEAN DEFAULT TRUE
);

CREATE TABLE products (
    product_id      INTEGER PRIMARY KEY,
    product_name    VARCHAR(200) NOT NULL,
    brand           VARCHAR(200),
    category_id     INTEGER REFERENCES categories(category_id),
    supplier_id     INTEGER REFERENCES suppliers(supplier_id),
    unit_cost_usd   DECIMAL(10,2) CHECK (unit_cost_usd >= 0),
    unit_price_usd  DECIMAL(10,2) CHECK (unit_price_usd >= 0),
    currency        VARCHAR(3) DEFAULT 'USD',
    weight_kg       DECIMAL(8,2),
    launch_date     DATE,
    is_active       BOOLEAN DEFAULT TRUE
);

CREATE TABLE warehouses (
    warehouse_id      INTEGER PRIMARY KEY,
    warehouse_country VARCHAR(100),
    warehouse_city    VARCHAR(100),
    capacity_units    INTEGER
);

CREATE TABLE inventory (
    inventory_id       INTEGER PRIMARY KEY,
    product_id         INTEGER REFERENCES products(product_id),
    warehouse_id       INTEGER REFERENCES warehouses(warehouse_id),
    stock_on_hand      INTEGER CHECK (stock_on_hand >= 0),
    reorder_level      INTEGER CHECK (reorder_level >= 0),
    last_restock_date  DATE,
    UNIQUE (product_id, warehouse_id)
);

CREATE TABLE marketing_campaigns (
    campaign_id     INTEGER PRIMARY KEY,
    campaign_name   VARCHAR(200) NOT NULL,
    channel         VARCHAR(50),
    start_date      DATE,
    end_date        DATE,
    budget_usd      DECIMAL(12,2) CHECK (budget_usd >= 0),
    target_segment  VARCHAR(50),
    CHECK (end_date >= start_date)
);

CREATE TABLE customers (
    customer_id           INTEGER PRIMARY KEY,
    customer_name         VARCHAR(200) NOT NULL,
    email                 VARCHAR(200),          -- nullable: ~3% missing by design
    gender                VARCHAR(30),
    birth_date            DATE,
    country               VARCHAR(100),
    city                  VARCHAR(100),           -- nullable: ~1.5% missing by design
    preferred_currency    VARCHAR(3),
    signup_date           DATE NOT NULL,
    acquisition_channel   VARCHAR(50),
    marketing_opt_in      BOOLEAN,
    is_churned            BOOLEAN DEFAULT FALSE,
    churn_date            DATE                    -- NULL unless is_churned = TRUE
);

-- ---------------------------------------------------------------------------
-- FACT TABLES
-- ---------------------------------------------------------------------------

CREATE TABLE website_sessions (
    session_id             BIGINT PRIMARY KEY,
    customer_id            INTEGER REFERENCES customers(customer_id),  -- -1 sentinel = anonymous
    session_start          TIMESTAMP NOT NULL,
    device                 VARCHAR(20),
    channel                VARCHAR(50),
    campaign_id            INTEGER REFERENCES marketing_campaigns(campaign_id), -- -1 = none
    country                VARCHAR(100),
    pages_viewed           INTEGER CHECK (pages_viewed >= 1),
    session_duration_sec   INTEGER CHECK (session_duration_sec >= 0),
    bounced                BOOLEAN,
    converted              BOOLEAN
);

CREATE TABLE orders (
    order_id           BIGINT PRIMARY KEY,
    customer_id        INTEGER NOT NULL REFERENCES customers(customer_id),
    employee_id        INTEGER REFERENCES employees(employee_id),      -- -1 = no rep
    campaign_id        INTEGER REFERENCES marketing_campaigns(campaign_id), -- -1 = none
    order_date         TIMESTAMP NOT NULL,
    channel            VARCHAR(50),
    payment_method     VARCHAR(50),
    currency           VARCHAR(3),
    shipping_country   VARCHAR(100),
    status             VARCHAR(20) CHECK (status IN ('Delivered','Shipped','Processing','Cancelled','Returned')),
    is_return          BOOLEAN DEFAULT FALSE,
    is_fraud           BOOLEAN DEFAULT FALSE,
    discount_pct       DECIMAL(5,3) CHECK (discount_pct BETWEEN 0 AND 1)
);

CREATE TABLE order_items (
    order_item_id      BIGINT PRIMARY KEY,
    order_id           BIGINT NOT NULL REFERENCES orders(order_id),
    product_id         INTEGER NOT NULL REFERENCES products(product_id),
    quantity           INTEGER CHECK (quantity > 0),
    unit_price_local   DECIMAL(10,2) CHECK (unit_price_local >= 0),
    discount_pct       DECIMAL(5,3) CHECK (discount_pct BETWEEN 0 AND 1),
    line_total_local   DECIMAL(12,2) CHECK (line_total_local >= 0)
);

CREATE TABLE payments (
    payment_id      BIGINT PRIMARY KEY,
    order_id        BIGINT NOT NULL REFERENCES orders(order_id),
    payment_method  VARCHAR(50),
    currency        VARCHAR(3),
    amount_local    DECIMAL(12,2),
    amount_usd      DECIMAL(12,2),
    payment_date    TIMESTAMP,
    payment_status  VARCHAR(20) CHECK (payment_status IN ('Completed','Failed','Flagged','Reversed')),
    is_fraud_flag   BOOLEAN DEFAULT FALSE
);

CREATE TABLE shipping (
    shipping_id         BIGINT PRIMARY KEY,
    order_id            BIGINT NOT NULL REFERENCES orders(order_id),
    warehouse_id        INTEGER REFERENCES warehouses(warehouse_id),
    carrier             VARCHAR(50),
    ship_date           TIMESTAMP,
    delivery_date       TIMESTAMP,
    delivery_days       INTEGER CHECK (delivery_days >= 0),
    shipping_cost_usd   DECIMAL(10,2) CHECK (shipping_cost_usd >= 0),
    status              VARCHAR(20) CHECK (status IN ('Delivered','In Transit','Returned')),
    delayed             BOOLEAN DEFAULT FALSE
);

CREATE TABLE reviews (
    review_id           BIGINT PRIMARY KEY,
    order_id            BIGINT NOT NULL REFERENCES orders(order_id),
    product_id          INTEGER NOT NULL REFERENCES products(product_id),
    customer_id         INTEGER NOT NULL REFERENCES customers(customer_id),
    rating              SMALLINT CHECK (rating BETWEEN 1 AND 5),
    sentiment           VARCHAR(20) CHECK (sentiment IN ('Positive','Neutral','Negative')),
    review_text         TEXT,
    review_date         TIMESTAMP,
    verified_purchase   BOOLEAN DEFAULT TRUE
);

-- ---------------------------------------------------------------------------
-- Helpful indexes for common analytical query patterns
-- ---------------------------------------------------------------------------
CREATE INDEX idx_orders_customer     ON orders(customer_id);
CREATE INDEX idx_orders_date         ON orders(order_date);
CREATE INDEX idx_orders_campaign     ON orders(campaign_id);
CREATE INDEX idx_order_items_order   ON order_items(order_id);
CREATE INDEX idx_order_items_product ON order_items(product_id);
CREATE INDEX idx_sessions_customer   ON website_sessions(customer_id);
CREATE INDEX idx_sessions_date       ON website_sessions(session_start);
CREATE INDEX idx_payments_order      ON payments(order_id);
CREATE INDEX idx_shipping_order      ON shipping(order_id);
CREATE INDEX idx_reviews_product     ON reviews(product_id);
