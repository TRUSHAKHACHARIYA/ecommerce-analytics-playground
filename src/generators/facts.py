"""Generate fact tables with intentional dirty data baked in."""
import os
import numpy as np
import pandas as pd

from utils import config as cfg
from generators._helpers import (
    make_names, make_emails, make_cities, rand_dates, pick_countries, seasonality_multiplier,
)


def generate_customers(n: int = None) -> pd.DataFrame:
    n = n or cfg.ROW_TARGETS["customers"]
    n_base = max(int(n * 0.988), n - int(n * 0.012))
    countries, currencies = pick_countries(n_base)
    signup_dates = rand_dates(n_base)
    birth_dates = signup_dates - pd.to_timedelta(np.random.randint(18 * 365, 65 * 365, n_base), unit="D")
    emails = make_emails(n_base)
    cities = make_cities(n_base)

    # ~3% missing emails
    miss_email = np.random.choice(n_base, size=int(n_base * 0.03), replace=False)
    emails[miss_email] = None

    # ~1.5% missing cities
    miss_city = np.random.choice(n_base, size=int(n_base * 0.015), replace=False)
    cities[miss_city] = None

    # 50 invalid birth dates
    bad_birth = np.random.choice(n_base, size=min(50, n_base), replace=False)
    birth_dates_arr = birth_dates.values.copy()
    birth_dates_arr[bad_birth] = np.datetime64("1900-01-01")
    birth_dates = pd.DatetimeIndex(birth_dates_arr)

    is_churned = np.random.random(n_base) < 0.176
    churn_dates = pd.Series([pd.NaT] * n_base)
    churn_dates[is_churned] = signup_dates[is_churned] + pd.to_timedelta(
        np.random.randint(30, 800, is_churned.sum()), unit="D"
    )

    base = pd.DataFrame({
        "customer_id": np.arange(1, n_base + 1),
        "customer_name": make_names(n_base),
        "email": emails,
        "gender": np.random.choice(cfg.GENDERS, n_base),
        "birth_date": birth_dates,
        "country": countries,
        "city": cities,
        "preferred_currency": currencies,
        "signup_date": signup_dates,
        "acquisition_channel": np.random.choice(cfg.CHANNELS, n_base),
        "marketing_opt_in": np.random.random(n_base) > 0.3,
        "is_churned": is_churned,
        "churn_date": churn_dates,
    })

    # ~1.2% duplicate signups
    n_dupes = n - n_base
    if n_dupes > 0:
        dupes = base.sample(n_dupes, replace=True).copy()
        dupes["customer_id"] = np.arange(n_base + 1, n + 1)
        dupes["signup_date"] = dupes["signup_date"] + pd.to_timedelta(np.random.randint(1, 30, n_dupes), unit="D")
        base = pd.concat([base, dupes], ignore_index=True)

    return base


def generate_orders(customers: pd.DataFrame, employees: pd.DataFrame, campaigns: pd.DataFrame, n: int = None) -> pd.DataFrame:
    n = n or cfg.ROW_TARGETS["orders"]
    cust_ids = customers["customer_id"].values
    emp_ids = np.concatenate([[-1], employees["employee_id"].values])
    camp_ids = np.concatenate([[-1], campaigns["campaign_id"].values])

    order_dates = rand_dates(n)
    seasonality_multiplier(order_dates)
    spike_idx = np.random.choice(n, size=int(n * 0.15), replace=False)
    od = order_dates.to_series().copy()
    for idx in spike_idx:
        month, ds, de, _ = cfg.HOLIDAY_WINDOWS[np.random.randint(len(cfg.HOLIDAY_WINDOWS))]
        day = np.random.randint(ds, de + 1)
        od.iloc[idx] = pd.Timestamp(f"{od.iloc[idx].year}-{month:02d}-{day:02d}")
    order_dates = pd.DatetimeIndex(od)

    countries, currencies = pick_countries(n)
    discount = np.round(np.random.uniform(0, 0.15, n), 3)

    # 30 invalid discounts > 100%
    bad_disc = np.random.choice(n, size=min(30, n), replace=False)
    discount[bad_disc] = np.round(np.random.uniform(1.05, 1.5, len(bad_disc)), 3)

    is_return = np.random.random(n) < 0.05
    status = np.where(is_return, "Returned",
                      np.random.choice(["Delivered", "Shipped", "Processing", "Cancelled"],
                                       n, p=[0.55, 0.20, 0.15, 0.10]))
    is_fraud = np.random.random(n) < 0.004

    base = pd.DataFrame({
        "order_id": np.arange(1, n + 1),
        "customer_id": np.random.choice(cust_ids, n),
        "employee_id": np.random.choice(emp_ids, n, p=[0.3] + [0.7 / len(emp_ids[1:])] * (len(emp_ids) - 1)),
        "campaign_id": np.random.choice(camp_ids, n, p=[0.4] + [0.6 / len(camp_ids[1:])] * (len(camp_ids) - 1)),
        "order_date": order_dates + pd.to_timedelta(np.random.randint(0, 86400, n), unit="s"),
        "channel": np.random.choice(cfg.CHANNELS, n),
        "payment_method": np.random.choice(cfg.PAYMENT_METHODS, n),
        "currency": currencies,
        "shipping_country": countries,
        "status": status,
        "is_return": is_return,
        "is_fraud": is_fraud,
        "discount_pct": discount,
    })

    # ~0.3% duplicate order submissions (new order_id, same customer+date+channel+payment)
    n_dupes = max(1, int(n * 0.003))
    dupes = base.sample(n_dupes, replace=True).copy()
    dupes["order_id"] = np.arange(n + 1, n + n_dupes + 1)
    return pd.concat([base, dupes], ignore_index=True)


def generate_order_items(orders: pd.DataFrame, products: pd.DataFrame, chunk_size: int = 100_000) -> pd.DataFrame:
    """Generate ~2.4 line items per order in chunks."""
    prod_ids = products["product_id"].values
    prices = products.set_index("product_id")["unit_price_usd"]
    fx_map = cfg.CURRENCY_TO_USD

    all_items = []
    item_id = 1
    order_ids = orders["order_id"].values
    order_discount = orders.set_index("order_id")["discount_pct"]
    order_currency = orders.set_index("order_id")["currency"]

    n_orders = len(orders)
    total_target = cfg.ROW_TARGETS["order_items"]
    avg_items = max(2, round(total_target / n_orders))
    items_per_order = np.random.choice(
        list(range(1, avg_items + 2)), size=n_orders,
        p=np.array([0.35, 0.30, 0.20, 0.10, 0.05][:avg_items + 1]) / np.array([0.35, 0.30, 0.20, 0.10, 0.05][:avg_items + 1]).sum()
    )

    for start in range(0, n_orders, chunk_size):
        end = min(start + chunk_size, n_orders)
        chunk_orders = order_ids[start:end]
        chunk_counts = items_per_order[start:end]
        rows = []
        for oid, n_items in zip(chunk_orders, chunk_counts):
            if item_id > total_target:
                break
            disc = order_discount[oid]
            curr = order_currency[oid]
            fx = fx_map.get(curr, 1.0)
            for _ in range(n_items):
                if item_id > total_target:
                    break
                pid = np.random.choice(prod_ids)
                qty = int(np.random.choice([1, 1, 1, 2, 3], p=[0.5, 0.2, 0.1, 0.1, 0.1]))
                unit_local = round(float(prices[pid]) / fx, 2)
                line_total = round(unit_local * qty * (1 - disc), 2)
                rows.append({
                    "order_item_id": item_id,
                    "order_id": oid,
                    "product_id": pid,
                    "quantity": qty,
                    "unit_price_local": unit_local,
                    "discount_pct": disc,
                    "line_total_local": line_total,
                })
                item_id += 1
        all_items.extend(rows)
        if item_id > total_target:
            break

    df = pd.DataFrame(all_items[:total_target])

    # ~0.4% missing quantity
    miss_q = np.random.choice(len(df), size=max(1, int(len(df) * 0.004)), replace=False)
    df.loc[miss_q, "quantity"] = np.nan

    # 200 bulk outliers
    bulk_idx = np.random.choice(len(df), size=min(200, len(df)), replace=False)
    df.loc[bulk_idx, "quantity"] = np.random.randint(50, 500, size=len(bulk_idx))

    # Negative line totals for orders with bad discount (will be fixed in cleaning)
    bad_orders = orders[orders["discount_pct"] > 1.0]["order_id"].values
    bad_mask = df["order_id"].isin(bad_orders)
    df.loc[bad_mask, "line_total_local"] = -df.loc[bad_mask, "line_total_local"].abs()

    return df


def generate_payments(orders: pd.DataFrame) -> pd.DataFrame:
    n = len(orders)
    fx = orders["currency"].map(cfg.CURRENCY_TO_USD)
    amount_local = np.round(np.random.uniform(20, 500, n), 2)
    amount_usd = np.round(amount_local * fx, 2)

    df = pd.DataFrame({
        "payment_id": np.arange(1, n + 1),
        "order_id": orders["order_id"].values,
        "payment_method": orders["payment_method"].values,
        "currency": orders["currency"].values,
        "amount_local": amount_local,
        "amount_usd": amount_usd,
        "payment_date": orders["order_date"].values + pd.to_timedelta(np.random.randint(0, 3600, n), unit="s"),
        "payment_status": np.where(orders["is_fraud"], "Flagged",
                                   np.random.choice(["Completed", "Failed", "Reversed"], n, p=[0.95, 0.03, 0.02])),
        "is_fraud_flag": orders["is_fraud"].values,
    })

    # ~0.5% missing USD amounts
    miss = np.random.choice(n, size=max(1, int(n * 0.005)), replace=False)
    df.loc[miss, "amount_usd"] = np.nan
    return df


def generate_shipping(orders: pd.DataFrame, warehouses: pd.DataFrame) -> pd.DataFrame:
    shippable = orders[~orders["status"].isin(["Cancelled", "Processing"])].copy()
    n = min(len(shippable), cfg.ROW_TARGETS["shipping"])
    shippable = shippable.sample(n, random_state=cfg.SEED) if len(shippable) > n else shippable
    wh_ids = warehouses["warehouse_id"].values
    delivery_days = np.random.randint(1, 14, len(shippable))

    return pd.DataFrame({
        "shipping_id": np.arange(1, len(shippable) + 1),
        "order_id": shippable["order_id"].values,
        "warehouse_id": np.random.choice(wh_ids, len(shippable)),
        "carrier": np.random.choice(["FedEx", "UPS", "DHL", "USPS", "Local"], len(shippable)),
        "ship_date": shippable["order_date"].values + pd.to_timedelta(np.random.randint(1, 3, len(shippable)), unit="D"),
        "delivery_date": shippable["order_date"].values + pd.to_timedelta(delivery_days, unit="D"),
        "delivery_days": delivery_days,
        "shipping_cost_usd": np.round(np.random.uniform(3, 25, len(shippable)), 2),
        "status": np.where(shippable["is_return"], "Returned", np.random.choice(["Delivered", "In Transit"], len(shippable), p=[0.85, 0.15])),
        "delayed": np.random.random(len(shippable)) < 0.08,
    })


def generate_reviews(orders: pd.DataFrame, order_items: pd.DataFrame, customers: pd.DataFrame, n: int = None) -> pd.DataFrame:
    n = n or cfg.ROW_TARGETS["reviews"]
    delivered = orders[orders["status"].isin(["Delivered", "Returned"])]
    sample_orders = delivered.sample(min(n, len(delivered)), random_state=cfg.SEED)["order_id"]
    items = order_items[order_items["order_id"].isin(sample_orders)][["order_id", "product_id"]]
    items = items.drop_duplicates(subset=["order_id", "product_id"]).head(n)

    order_cust = orders.set_index("order_id")["customer_id"]
    ratings = np.random.choice([1, 2, 3, 4, 5], len(items), p=[0.05, 0.08, 0.15, 0.32, 0.40])
    sentiments = [cfg.SENTIMENTS[r] for r in ratings]
    texts = []
    for s in sentiments:
        texts.append(np.random.choice(cfg.REVIEW_TEMPLATES[s]))

    return pd.DataFrame({
        "review_id": np.arange(1, len(items) + 1),
        "order_id": items["order_id"].values,
        "product_id": items["product_id"].values,
        "customer_id": items["order_id"].map(order_cust).values,
        "rating": ratings,
        "sentiment": sentiments,
        "review_text": texts,
        "review_date": orders.set_index("order_id").loc[items["order_id"].values, "order_date"].values
                       + pd.to_timedelta(np.random.randint(1, 30, len(items)), unit="D"),
        "verified_purchase": np.random.random(len(items)) > 0.05,
    })


def generate_sessions(customers: pd.DataFrame, campaigns: pd.DataFrame, n: int = None) -> pd.DataFrame:
    n = n or cfg.ROW_TARGETS["website_sessions"]
    n_base = max(int(n * 0.995), n - int(n * 0.005))
    cust_ids = np.concatenate([[-1], customers["customer_id"].values])
    camp_ids = np.concatenate([[-1], campaigns["campaign_id"].values])
    countries, _ = pick_countries(n_base)
    session_starts = rand_dates(n_base) + pd.to_timedelta(np.random.randint(0, 86400, n_base), unit="s")

    base = pd.DataFrame({
        "session_id": np.arange(1, n_base + 1),
        "customer_id": np.random.choice(cust_ids, n_base, p=[0.35] + [0.65 / (len(cust_ids) - 1)] * (len(cust_ids) - 1)),
        "session_start": session_starts,
        "device": np.random.choice(cfg.DEVICES, n_base),
        "channel": np.random.choice(cfg.CHANNELS, n_base),
        "campaign_id": np.random.choice(camp_ids, n_base, p=[0.5] + [0.5 / (len(camp_ids) - 1)] * (len(camp_ids) - 1)),
        "country": countries,
        "pages_viewed": np.random.randint(1, 15, n_base),
        "session_duration_sec": np.random.randint(5, 1800, n_base),
        "bounced": np.random.random(n_base) < 0.25,
        "converted": np.random.random(n_base) < 0.04,
    })

    # ~0.5% duplicate sessions
    n_dupes = n - n_base
    if n_dupes > 0:
        dupes = base.sample(n_dupes, replace=True).copy()
        dupes["session_id"] = np.arange(n_base + 1, n + 1)
        base = pd.concat([base, dupes], ignore_index=True)

    return base
