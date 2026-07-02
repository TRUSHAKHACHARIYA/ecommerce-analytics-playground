"""
Cleans each raw table and writes the result to data/processed/.

Run:
    set PYTHONPATH=src
    python src/cleaning/clean_all.py
"""
import os
import sys
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils import config as cfg

RAW_DIR = cfg.RAW_DIR
PROC_DIR = cfg.PROC_DIR
report_lines = []


PARQUET_TABLES = {
    "customers", "orders", "order_items", "payments", "shipping",
    "reviews", "website_sessions",
}


def _save_table(name, df):
    fmt = "parquet" if name in PARQUET_TABLES else ("csv" if len(df) < 20_000 else "parquet")
    path = f"{PROC_DIR}/{name}.{fmt}"
    if fmt == "csv":
        df.to_csv(path, index=False)
    else:
        df.to_parquet(path, index=False)


def log(msg):
    print(msg)
    report_lines.append(msg)


def clean_customers(df: pd.DataFrame):
    before = len(df)
    df = df.sort_values("signup_date")
    dup_key = ["customer_name", "birth_date", "country"]
    canonical_id = df.groupby(dup_key)["customer_id"].transform("first")
    id_remap = dict(zip(df["customer_id"], canonical_id))
    dup_mask = df.duplicated(subset=dup_key, keep="first")
    n_dupes = dup_mask.sum()
    df = df.loc[~dup_mask].copy()
    df["has_email"] = df["email"].notna()
    df["city"] = df["city"].fillna("Unknown")
    df.loc[df["birth_date"] < pd.Timestamp("1920-01-01"), "birth_date"] = pd.NaT
    df = df.reset_index(drop=True)
    log(f"customers: {before:,} -> {len(df):,} rows "
        f"(removed {n_dupes:,} duplicate signups; "
        f"{(~df['has_email']).sum():,} missing emails flagged; "
        f"{df['city'].eq('Unknown').sum():,} cities filled 'Unknown')")
    return df, id_remap


def clean_products(df: pd.DataFrame):
    before = len(df)
    dup_key = ["product_name", "brand", "category_id", "supplier_id"]
    canonical_id = df.groupby(dup_key)["product_id"].transform("first")
    id_remap = dict(zip(df["product_id"], canonical_id))
    dup_mask = df.duplicated(subset=dup_key, keep="first")
    n_dupes = dup_mask.sum()
    df = df.loc[~dup_mask].copy()
    df["weight_kg_imputed"] = df["weight_kg"].isna()
    df["weight_kg"] = df.groupby("category_id")["weight_kg"].transform(lambda s: s.fillna(s.median()))
    df = df.reset_index(drop=True)
    log(f"products: {before:,} -> {len(df):,} rows "
        f"(removed {n_dupes:,} duplicate listings; "
        f"{df['weight_kg_imputed'].sum():,} weights imputed via category median)")
    return df, id_remap


def clean_orders(df: pd.DataFrame, customer_remap: dict) -> pd.DataFrame:
    before = len(df)
    df["customer_id"] = df["customer_id"].map(customer_remap).fillna(df["customer_id"]).astype(int)
    valid_cap = df.loc[df["discount_pct"] <= 1.0, "discount_pct"].quantile(0.99)
    bad_discount_mask = df["discount_pct"] > 1.0
    df.loc[bad_discount_mask, "discount_pct"] = valid_cap
    df["is_likely_duplicate"] = df.duplicated(
        subset=["customer_id", "order_date", "channel", "payment_method"], keep="first"
    )
    df = df.reset_index(drop=True)
    log(f"orders: {before:,} -> {len(df):,} rows "
        f"({bad_discount_mask.sum():,} invalid discounts capped at {valid_cap:.1%}; "
        f"{df['is_likely_duplicate'].sum():,} flagged as likely duplicate submissions)")
    return df


def clean_order_items(df: pd.DataFrame, orders_clean: pd.DataFrame, product_remap: dict) -> pd.DataFrame:
    before = len(df)
    df["product_id"] = df["product_id"].map(product_remap).fillna(df["product_id"]).astype(int)
    df = df[df["order_id"].isin(orders_clean["order_id"])].copy()
    df["quantity_imputed"] = df["quantity"].isna()
    df["quantity"] = df["quantity"].fillna(1).astype(int)
    bad_mask = df["line_total_local"] < 0
    if bad_mask.any():
        fixed_discount = orders_clean.set_index("order_id")["discount_pct"]
        df.loc[bad_mask, "discount_pct"] = df.loc[bad_mask, "order_id"].map(fixed_discount)
        df.loc[bad_mask, "line_total_local"] = (
            df.loc[bad_mask, "unit_price_local"] * df.loc[bad_mask, "quantity"] *
            (1 - df.loc[bad_mask, "discount_pct"])
        ).round(2)
    q99 = df["quantity"].quantile(0.99)
    df["is_bulk_outlier"] = df["quantity"] > q99
    df = df.reset_index(drop=True)
    log(f"order_items: {before:,} -> {len(df):,} rows "
        f"({df['quantity_imputed'].sum():,} missing quantities imputed as 1; "
        f"{bad_mask.sum():,} negative line totals recomputed; "
        f"{df['is_bulk_outlier'].sum():,} bulk-order outliers flagged)")
    return df


def clean_payments(df: pd.DataFrame) -> pd.DataFrame:
    before = len(df)
    df["amount_missing"] = df["amount_usd"].isna()
    fx = df["currency"].map(cfg.CURRENCY_TO_USD)
    recomputed = np.round(df["amount_local"] * fx, 2)
    df["amount_usd"] = df["amount_usd"].fillna(recomputed)
    df = df.reset_index(drop=True)
    log(f"payments: {before:,} -> {len(df):,} rows "
        f"({df['amount_missing'].sum():,} missing USD amounts reconstructed)")
    return df


def clean_sessions(df: pd.DataFrame) -> pd.DataFrame:
    before = len(df)
    subset_cols = [c for c in df.columns if c != "session_id"]
    dup_mask = df.duplicated(subset=subset_cols, keep="first")
    df = df.loc[~dup_mask].reset_index(drop=True)
    log(f"website_sessions: {before:,} -> {len(df):,} rows ({dup_mask.sum():,} duplicate sessions dropped)")
    return df


def clean_reviews(df: pd.DataFrame, customer_remap: dict, product_remap: dict, orders_clean: pd.DataFrame) -> pd.DataFrame:
    before = len(df)
    df["customer_id"] = df["customer_id"].map(customer_remap).fillna(df["customer_id"]).astype(int)
    df["product_id"] = df["product_id"].map(product_remap).fillna(df["product_id"]).astype(int)
    df = df[df["order_id"].isin(orders_clean["order_id"])].reset_index(drop=True)
    log(f"reviews: {before:,} -> {len(df):,} rows (remapped FKs to canonical ids)")
    return df


def passthrough(df: pd.DataFrame, name: str) -> pd.DataFrame:
    log(f"{name}: {len(df):,} rows (no cleaning needed, passed through)")
    return df


def main():
    os.makedirs(PROC_DIR, exist_ok=True)
    os.makedirs(cfg.DOCS_DIR, exist_ok=True)

    categories = pd.read_csv(f"{RAW_DIR}/categories.csv")
    suppliers = pd.read_csv(f"{RAW_DIR}/suppliers.csv")
    employees = pd.read_csv(f"{RAW_DIR}/employees.csv", parse_dates=["hire_date"])
    products_raw = pd.read_csv(f"{RAW_DIR}/products.csv", parse_dates=["launch_date"])
    warehouses = pd.read_csv(f"{RAW_DIR}/warehouses.csv")
    inventory = pd.read_csv(f"{RAW_DIR}/inventory.csv", parse_dates=["last_restock_date"])
    campaigns = pd.read_csv(f"{RAW_DIR}/marketing_campaigns.csv", parse_dates=["start_date", "end_date"])
    customers_raw = pd.read_parquet(f"{RAW_DIR}/customers.parquet")
    sessions_raw = pd.read_parquet(f"{RAW_DIR}/website_sessions.parquet")
    orders_raw = pd.read_parquet(f"{RAW_DIR}/orders.parquet")
    order_items_raw = pd.read_parquet(f"{RAW_DIR}/order_items.parquet")
    payments_raw = pd.read_parquet(f"{RAW_DIR}/payments.parquet")
    shipping = pd.read_parquet(f"{RAW_DIR}/shipping.parquet")
    reviews = pd.read_parquet(f"{RAW_DIR}/reviews.parquet")

    log("=== DATA CLEANING REPORT ===\n")
    customers, customer_remap = clean_customers(customers_raw)
    products, product_remap = clean_products(products_raw)
    orders = clean_orders(orders_raw, customer_remap)
    order_items = clean_order_items(order_items_raw, orders, product_remap)
    payments = clean_payments(payments_raw)
    sessions = clean_sessions(sessions_raw)
    reviews = clean_reviews(reviews, customer_remap, product_remap, orders)

    passthrough(categories, "categories")
    passthrough(suppliers, "suppliers")
    passthrough(employees, "employees")
    passthrough(warehouses, "warehouses")
    passthrough(inventory, "inventory")
    passthrough(campaigns, "marketing_campaigns")
    passthrough(shipping, "shipping")

    tables = {
        "categories": categories, "suppliers": suppliers, "employees": employees,
        "products": products, "warehouses": warehouses, "inventory": inventory,
        "marketing_campaigns": campaigns, "customers": customers, "website_sessions": sessions,
        "orders": orders, "order_items": order_items, "payments": payments,
        "shipping": shipping, "reviews": reviews,
    }
    for name, df in tables.items():
        _save_table(name, df)

    with open(os.path.join(cfg.DOCS_DIR, "03_data_quality_report.md"), "w", encoding="utf-8") as f:
        f.write("# Data Quality Report\n\n```\n" + "\n".join(report_lines) + "\n```\n")
    log("\n=== Cleaning complete. Processed tables written to data/processed/ ===")


if __name__ == "__main__":
    main()
