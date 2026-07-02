"""
Builds analysis-ready feature tables on top of data/processed/.

Run:
    set PYTHONPATH=src
    python src/features/build_features.py
"""
import os
import sys
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils import config as cfg

PROC_DIR = cfg.PROC_DIR
FEAT_DIR = cfg.FEAT_DIR
REF_DATE = pd.Timestamp(cfg.END_DATE)


def load():
    d = {}
    d["customers"] = pd.read_parquet(f"{PROC_DIR}/customers.parquet")
    d["orders"] = pd.read_parquet(f"{PROC_DIR}/orders.parquet")
    d["order_items"] = pd.read_parquet(f"{PROC_DIR}/order_items.parquet")
    d["products"] = pd.read_csv(f"{PROC_DIR}/products.csv", parse_dates=["launch_date"])
    d["payments"] = pd.read_parquet(f"{PROC_DIR}/payments.parquet")
    d["shipping"] = pd.read_parquet(f"{PROC_DIR}/shipping.parquet")
    d["reviews"] = pd.read_parquet(f"{PROC_DIR}/reviews.parquet")
    d["sessions"] = pd.read_parquet(f"{PROC_DIR}/website_sessions.parquet")
    d["campaigns"] = pd.read_csv(f"{PROC_DIR}/marketing_campaigns.csv", parse_dates=["start_date", "end_date"])
    return d


def _in_holiday_window(date) -> bool:
    for month, day_start, day_end, _ in cfg.HOLIDAY_WINDOWS:
        if date.month == month and day_start <= date.day <= day_end:
            return True
    return False


def build_order_facts(d):
    items = d["order_items"].merge(
        d["products"][["product_id", "unit_cost_usd", "category_id"]], on="product_id", how="left"
    )
    orders = d["orders"]
    items = items.merge(orders[["order_id", "currency"]], on="order_id", how="left")
    items["fx_rate"] = items["currency"].map(cfg.CURRENCY_TO_USD)
    items["revenue_usd"] = items["line_total_local"] * items["fx_rate"]
    items["cost_usd"] = items["unit_cost_usd"] * items["quantity"]
    items["profit_usd"] = items["revenue_usd"] - items["cost_usd"]

    order_agg = items.groupby("order_id").agg(
        revenue_usd=("revenue_usd", "sum"),
        cost_usd=("cost_usd", "sum"),
        profit_usd=("profit_usd", "sum"),
        n_items=("order_item_id", "count"),
        total_units=("quantity", "sum"),
        n_categories=("category_id", "nunique"),
    ).reset_index()

    order_facts = orders.merge(order_agg, on="order_id", how="left")
    order_facts["margin_pct"] = np.where(
        order_facts["revenue_usd"] > 0, order_facts["profit_usd"] / order_facts["revenue_usd"], np.nan
    )
    order_facts["order_year"] = order_facts["order_date"].dt.year
    order_facts["order_month"] = order_facts["order_date"].dt.month
    order_facts["order_quarter"] = order_facts["order_date"].dt.quarter
    order_facts["order_dow"] = order_facts["order_date"].dt.day_name()
    order_facts["order_yyyymm"] = order_facts["order_date"].dt.to_period("M").astype(str)
    order_facts["is_holiday_window"] = order_facts["order_date"].apply(_in_holiday_window)
    order_facts = order_facts.sort_values("order_date")
    order_facts["is_first_order"] = ~order_facts.duplicated(subset="customer_id", keep="first")
    order_facts["order_seq_num"] = order_facts.groupby("customer_id").cumcount() + 1
    return order_facts.reset_index(drop=True)


def build_customer_features(d, order_facts):
    customers = d["customers"].copy()
    agg = order_facts.groupby("customer_id").agg(
        total_orders=("order_id", "count"),
        total_revenue_usd=("revenue_usd", "sum"),
        total_profit_usd=("profit_usd", "sum"),
        first_order_date=("order_date", "min"),
        last_order_date=("order_date", "max"),
        avg_order_value_usd=("revenue_usd", "mean"),
        return_orders=("is_return", "sum"),
    ).reset_index()
    cust = customers.merge(agg, on="customer_id", how="left")
    cust["total_orders"] = cust["total_orders"].fillna(0)
    cust["total_revenue_usd"] = cust["total_revenue_usd"].fillna(0)
    cust["total_profit_usd"] = cust["total_profit_usd"].fillna(0)
    cust["recency_days"] = (REF_DATE - cust["last_order_date"]).dt.days
    cust["frequency"] = cust["total_orders"]
    cust["monetary_usd"] = cust["total_revenue_usd"]
    has_orders = cust["total_orders"] > 0
    for col, score_col, ascending in [
        ("recency_days", "R_score", True),
        ("frequency", "F_score", False),
        ("monetary_usd", "M_score", False),
    ]:
        cust[score_col] = np.nan
        ranked = cust.loc[has_orders, col].rank(pct=True, ascending=ascending)
        cust.loc[has_orders, score_col] = np.ceil(ranked * 5).clip(1, 5)
    cust["rfm_segment"] = "No Purchases"
    rfm_sum = cust["R_score"] + cust["F_score"] + cust["M_score"]
    cust.loc[has_orders & (rfm_sum >= 12), "rfm_segment"] = "Champions"
    cust.loc[has_orders & (rfm_sum >= 9) & (rfm_sum < 12), "rfm_segment"] = "Loyal"
    cust.loc[has_orders & (rfm_sum >= 6) & (rfm_sum < 9), "rfm_segment"] = "Potential Loyalist"
    cust.loc[has_orders & (rfm_sum < 6), "rfm_segment"] = "At Risk"
    tenure_years = ((REF_DATE - cust["signup_date"]).dt.days / 365.25).clip(lower=0.25)
    purchase_rate_per_year = cust["total_orders"] / tenure_years
    cust["clv_estimate_usd"] = (cust["avg_order_value_usd"].fillna(0) * purchase_rate_per_year * 2).round(2)
    cust["signup_cohort"] = cust["signup_date"].dt.to_period("M").astype(str)
    cust["is_repeat_customer"] = cust["total_orders"] > 1
    return cust


def build_product_features(d, order_facts):
    products = d["products"].copy()
    items = d["order_items"].merge(order_facts[["order_id", "currency", "status", "order_date"]], on="order_id")
    items["fx_rate"] = items["currency"].map(cfg.CURRENCY_TO_USD)
    items["revenue_usd"] = items["line_total_local"] * items["fx_rate"]
    agg = items.groupby("product_id").agg(
        units_sold=("quantity", "sum"),
        total_revenue_usd=("revenue_usd", "sum"),
        n_orders=("order_id", "nunique"),
        returned_units=("quantity", lambda s: s[items.loc[s.index, "status"] == "Returned"].sum()),
    ).reset_index()
    agg["return_rate"] = np.where(agg["units_sold"] > 0, agg["returned_units"] / agg["units_sold"], 0)
    rev_agg = d["reviews"].groupby("product_id").agg(
        avg_rating=("rating", "mean"), n_reviews=("review_id", "count")
    ).reset_index()
    prod_feat = products.merge(agg, on="product_id", how="left").merge(rev_agg, on="product_id", how="left")
    prod_feat["units_sold"] = prod_feat["units_sold"].fillna(0)
    prod_feat["total_revenue_usd"] = prod_feat["total_revenue_usd"].fillna(0)
    prod_feat["total_profit_usd"] = prod_feat["total_revenue_usd"] - (prod_feat["units_sold"] * prod_feat["unit_cost_usd"])
    prod_feat["margin_pct"] = np.where(
        prod_feat["total_revenue_usd"] > 0, prod_feat["total_profit_usd"] / prod_feat["total_revenue_usd"], np.nan
    )
    return prod_feat


def build_inventory_features(d):
    inv = pd.read_csv(f"{PROC_DIR}/inventory.csv", parse_dates=["last_restock_date"])
    items = d["order_items"].merge(d["orders"][["order_id", "order_date"]], on="order_id")
    units_sold_90d_cutoff = REF_DATE - pd.Timedelta(days=90)
    recent_sales = items[items["order_date"] >= units_sold_90d_cutoff].groupby("product_id")["quantity"].sum()
    inv = inv.merge(recent_sales.rename("units_sold_last_90d"), on="product_id", how="left")
    inv["units_sold_last_90d"] = inv["units_sold_last_90d"].fillna(0)
    inv["inventory_turnover_annualized"] = np.where(
        inv["stock_on_hand"] > 0, (inv["units_sold_last_90d"] / inv["stock_on_hand"]) * 4, np.nan
    )
    inv["needs_reorder"] = inv["stock_on_hand"] <= inv["reorder_level"]
    return inv


def main():
    os.makedirs(FEAT_DIR, exist_ok=True)
    d = load()
    order_facts = build_order_facts(d)
    order_facts.to_parquet(f"{FEAT_DIR}/order_facts.parquet", index=False)
    print("order_facts:", order_facts.shape)
    customer_features = build_customer_features(d, order_facts)
    customer_features.to_parquet(f"{FEAT_DIR}/customer_features.parquet", index=False)
    print("customer_features:", customer_features.shape)
    print(customer_features["rfm_segment"].value_counts())
    product_features = build_product_features(d, order_facts)
    product_features.to_csv(f"{FEAT_DIR}/product_features.csv", index=False)
    print("product_features:", product_features.shape)
    inventory_features = build_inventory_features(d)
    inventory_features.to_csv(f"{FEAT_DIR}/inventory_features.csv", index=False)
    print("inventory_features:", inventory_features.shape)
    print("\nAll feature tables written to", FEAT_DIR)


if __name__ == "__main__":
    main()
