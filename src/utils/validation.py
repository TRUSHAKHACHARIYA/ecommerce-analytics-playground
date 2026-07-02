"""
Automated validation suite — run before trusting processed data.

Run:
    set PYTHONPATH=src
    python src/utils/validation.py
"""
import os
import sys
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils import config as cfg

PROC_DIR = cfg.PROC_DIR
FEAT_DIR = cfg.FEAT_DIR
results = []


def check(name, condition, detail=""):
    status = "PASS" if condition else "FAIL"
    results.append((status, name, detail))
    print(f"[{status}] {name}" + (f" — {detail}" if detail else ""))


def main():
    customers = pd.read_parquet(f"{PROC_DIR}/customers.parquet")
    products = pd.read_csv(f"{PROC_DIR}/products.csv")
    orders = pd.read_parquet(f"{PROC_DIR}/orders.parquet")
    order_items = pd.read_parquet(f"{PROC_DIR}/order_items.parquet")
    payments = pd.read_parquet(f"{PROC_DIR}/payments.parquet")
    shipping = pd.read_parquet(f"{PROC_DIR}/shipping.parquet")
    reviews = pd.read_parquet(f"{PROC_DIR}/reviews.parquet")
    order_facts = pd.read_parquet(f"{FEAT_DIR}/order_facts.parquet")
    customer_features = pd.read_parquet(f"{FEAT_DIR}/customer_features.parquet")

    print("=== PRIMARY KEY UNIQUENESS ===")
    check("customers.customer_id unique", customers["customer_id"].is_unique)
    check("products.product_id unique", products["product_id"].is_unique)
    check("orders.order_id unique", orders["order_id"].is_unique)
    check("order_items.order_item_id unique", order_items["order_item_id"].is_unique)

    print("\n=== REFERENTIAL INTEGRITY ===")
    check("orders.customer_id all valid", orders["customer_id"].isin(customers["customer_id"]).all())
    check("order_items.order_id all valid", order_items["order_id"].isin(orders["order_id"]).all())
    check("order_items.product_id all valid", order_items["product_id"].isin(products["product_id"]).all())
    check("payments.order_id all valid", payments["order_id"].isin(orders["order_id"]).all())
    check("shipping.order_id all valid", shipping["order_id"].isin(orders["order_id"]).all())
    check("reviews.product_id all valid", reviews["product_id"].isin(products["product_id"]).all())

    print("\n=== RANGE / DOMAIN CHECKS ===")
    check("orders.discount_pct within [0,1]", orders["discount_pct"].between(0, 1).all(),
          f"max={orders['discount_pct'].max():.3f}")
    check("reviews.rating within [1,5]", reviews["rating"].between(1, 5).all())
    check("order_items.quantity > 0", (order_items["quantity"] > 0).all())
    check("order_facts.margin_pct within [-1, 1] for 99% of rows",
          order_facts["margin_pct"].between(-1, 1).mean() > 0.99,
          f"share_in_range={order_facts['margin_pct'].between(-1,1).mean():.3f}")

    print("\n=== NULL-RATE THRESHOLDS ===")
    email_null_rate = customers["email"].isna().mean()
    check("customers.email null rate < 5%", email_null_rate < 0.05, f"{email_null_rate:.2%}")
    check("orders.order_id no nulls", orders["order_id"].notna().all())
    check("customer_features.customer_id no nulls", customer_features["customer_id"].notna().all())

    print("\n=== CROSS-TABLE CONSISTENCY ===")
    order_rev_check = order_facts["revenue_usd"].sum()
    check("order_facts revenue_usd is non-negative and finite",
          (order_facts["revenue_usd"] >= 0).all() and pd.notna(order_rev_check),
          f"total_revenue_usd={order_rev_check:,.0f}")
    check("every order has at least one order_item",
          orders["order_id"].isin(order_items["order_id"]).all())

    n_pass = sum(1 for r in results if r[0] == "PASS")
    n_fail = sum(1 for r in results if r[0] == "FAIL")
    print(f"\n=== SUMMARY: {n_pass} passed, {n_fail} failed (of {len(results)} checks) ===")

    os.makedirs(cfg.DOCS_DIR, exist_ok=True)
    with open(os.path.join(cfg.DOCS_DIR, "05_validation_report.md"), "w", encoding="utf-8") as f:
        f.write("# Data Validation Report\n\n")
        f.write(f"**{n_pass} passed / {n_fail} failed** (of {len(results)} checks)\n\n")
        f.write("| Status | Check | Detail |\n|---|---|---|\n")
        for status, name, detail in results:
            f.write(f"| {status} | {name} | {detail} |\n")
    return n_fail == 0


if __name__ == "__main__":
    ok = main()
    sys.exit(0 if ok else 1)
