"""
Generate all 14 raw tables and write to data/raw/.
Seed = 42 (reproducible). Intentional dirty data baked in for the cleaning exercise.

Run:
    set PYTHONPATH=src
    python src/generators/run_all.py

Quick smoke test (~10% scale):
    set SCALE=0.1
    python src/generators/run_all.py
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils import config as cfg
from generators import dimensions as dim
from generators import facts


PARQUET_TABLES = {
    "customers", "orders", "order_items", "payments", "shipping",
    "reviews", "website_sessions",
}


def save_df(df, name: str):
    os.makedirs(cfg.RAW_DIR, exist_ok=True)
    fmt = "parquet" if name in PARQUET_TABLES else ("csv" if len(df) < 20_000 else "parquet")
    path = os.path.join(cfg.RAW_DIR, f"{name}.{fmt}")
    if fmt == "csv":
        df.to_csv(path, index=False)
    else:
        df.to_parquet(path, index=False)
    print(f"  {name}: {len(df):,} rows -> {path}")


def main():
    t0 = time.time()
    print(f"=== Generating synthetic data (SEED={cfg.SEED}, SCALE={cfg.SCALE}) ===\n")

    print("Dimension tables...")
    categories = dim.generate_categories()
    suppliers = dim.generate_suppliers()
    employees = dim.generate_employees()
    products = dim.generate_products(categories, suppliers)
    warehouses = dim.generate_warehouses()
    inventory = dim.generate_inventory(products, warehouses)
    campaigns = dim.generate_campaigns()

    for name, df in [("categories", categories), ("suppliers", suppliers), ("employees", employees),
                     ("products", products), ("warehouses", warehouses), ("inventory", inventory),
                     ("marketing_campaigns", campaigns)]:
        save_df(df, name)

    print("\nFact tables...")
    customers = facts.generate_customers()
    save_df(customers, "customers")

    orders = facts.generate_orders(customers, employees, campaigns)
    save_df(orders, "orders")

    print("  order_items (chunked, may take a few minutes)...")
    order_items = facts.generate_order_items(orders, products)
    save_df(order_items, "order_items")

    payments = facts.generate_payments(orders)
    save_df(payments, "payments")

    shipping = facts.generate_shipping(orders, warehouses)
    save_df(shipping, "shipping")

    reviews = facts.generate_reviews(orders, order_items, customers)
    save_df(reviews, "reviews")

    sessions = facts.generate_sessions(customers, campaigns)
    save_df(sessions, "website_sessions")

    total = sum(len(df) for df in [categories, suppliers, employees, products, warehouses, inventory,
                                    campaigns, customers, orders, order_items, payments, shipping,
                                    reviews, sessions])
    elapsed = time.time() - t0
    print(f"\n=== Done: {total:,} total rows in {elapsed:.1f}s ===")
    print(f"Raw data written to {cfg.RAW_DIR}")


if __name__ == "__main__":
    main()
