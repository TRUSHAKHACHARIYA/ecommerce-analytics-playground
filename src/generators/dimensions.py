"""Generate dimension tables: categories, suppliers, employees, products, warehouses, inventory, campaigns."""
import numpy as np
import pandas as pd

from utils import config as cfg
from generators._helpers import make_names, rand_dates, pick_countries


def generate_categories() -> pd.DataFrame:
    rows = []
    cat_id = 1
    for dept in cfg.DEPARTMENTS:
        n_cats = 3 if dept == "Electronics" else 2
        for i in range(n_cats):
            if cat_id > 20:
                break
            rows.append({"category_id": cat_id, "category_name": f"{dept} Category {i+1}", "department": dept})
            cat_id += 1
    return pd.DataFrame(rows)


def generate_suppliers(n: int = 200) -> pd.DataFrame:
    countries, _ = pick_countries(n)
    return pd.DataFrame({
        "supplier_id": np.arange(1, n + 1),
        "supplier_name": [f"{name} Ltd" for name in make_names(n)],
        "country": countries,
        "reliability_score": np.round(np.random.uniform(0.5, 1.0, n), 3),
        "avg_lead_time_days": np.random.randint(3, 30, size=n),
        "contact_email": [f"contact{i}@supplier.com" for i in range(1, n + 1)],
    })


def generate_employees(n: int = 500) -> pd.DataFrame:
    countries, _ = pick_countries(n)
    hire_dates = rand_dates(n)
    manager_ids = np.full(n, -1)
    for i in range(1, n):
        manager_ids[i] = np.random.randint(0, min(i, 50)) + 1 if np.random.random() < 0.85 else -1
    return pd.DataFrame({
        "employee_id": np.arange(1, n + 1),
        "employee_name": make_names(n),
        "role": np.random.choice(["Sales Rep", "Manager", "Support", "Analyst", "Director"], n),
        "department": np.random.choice(cfg.DEPARTMENTS, n),
        "country": countries,
        "hire_date": hire_dates,
        "manager_id": manager_ids,
        "annual_salary_usd": np.round(np.random.uniform(35000, 150000, n), 2),
        "is_active": np.random.random(n) > 0.05,
    })


def generate_products(categories: pd.DataFrame, suppliers: pd.DataFrame, n: int = None) -> pd.DataFrame:
    n = n or cfg.ROW_TARGETS["products"]
    n_base = max(int(n * 0.99), n - 50)
    cat_ids = categories["category_id"].values
    sup_ids = suppliers["supplier_id"].values
    brands = ["Acme", "Pro", "Classic", "Ultra", "Max", "Deluxe", "Compact", "Elite"]

    base = pd.DataFrame({
        "product_id": np.arange(1, n_base + 1),
        "product_name": [f"{np.random.choice(brands)} {np.random.choice(['Widget','Gadget','Notebook','Lamp','Chair'])} {np.random.randint(100,999)}" for _ in range(n_base)],
        "brand": np.random.choice(brands, n_base),
        "category_id": np.random.choice(cat_ids, n_base),
        "supplier_id": np.random.choice(sup_ids, n_base),
        "unit_cost_usd": np.round(np.random.uniform(5, 80, n_base), 2),
        "unit_price_usd": np.round(np.random.uniform(15, 150, n_base), 2),
        "currency": "USD",
        "weight_kg": np.round(np.random.uniform(0.1, 5.0, n_base), 2),
        "launch_date": rand_dates(n_base),
        "is_active": np.random.random(n_base) > 0.03,
    })
    base["unit_price_usd"] = np.maximum(base["unit_price_usd"], base["unit_cost_usd"] * 1.2)

    # ~2% missing weights
    miss_w = np.random.choice(n_base, size=max(1, int(n_base * 0.02)), replace=False)
    base.loc[miss_w, "weight_kg"] = np.nan

    # ~1% duplicate listings (same name+brand+category+supplier, new product_id)
    n_dupes = max(1, n - n_base)
    dupes = base.sample(n_dupes, replace=True).copy()
    dupes["product_id"] = np.arange(n_base + 1, n_base + n_dupes + 1)
    return pd.concat([base, dupes], ignore_index=True)


def generate_warehouses() -> pd.DataFrame:
    wh_data = [
        (1, "United States", "Newark", 500000),
        (2, "United Kingdom", "London", 300000),
        (3, "Germany", "Frankfurt", 250000),
        (4, "India", "Mumbai", 400000),
        (5, "Australia", "Sydney", 200000),
        (6, "Brazil", "São Paulo", 350000),
    ]
    return pd.DataFrame(wh_data, columns=["warehouse_id", "warehouse_country", "warehouse_city", "capacity_units"])


def generate_inventory(products: pd.DataFrame, warehouses: pd.DataFrame) -> pd.DataFrame:
    n = cfg.ROW_TARGETS["inventory"]
    active_products = products[products["is_active"]]["product_id"].values
    wh_ids = warehouses["warehouse_id"].values
    pairs = []
    for pid in active_products:
        for wid in wh_ids:
            pairs.append((pid, wid))
    rng = np.random.default_rng(cfg.SEED)
    rng.shuffle(pairs)
    pairs = pairs[:n]
    restock_dates = rand_dates(len(pairs))
    return pd.DataFrame({
        "inventory_id": np.arange(1, len(pairs) + 1),
        "product_id": [p[0] for p in pairs],
        "warehouse_id": [p[1] for p in pairs],
        "stock_on_hand": np.random.randint(0, 500, len(pairs)),
        "reorder_level": np.random.randint(10, 100, len(pairs)),
        "last_restock_date": restock_dates,
    })


def generate_campaigns(n: int = 120) -> pd.DataFrame:
    starts = rand_dates(n)
    durations = np.random.randint(7, 90, size=n)
    return pd.DataFrame({
        "campaign_id": np.arange(1, n + 1),
        "campaign_name": [f"Campaign {i} — {ch}" for i, ch in zip(range(1, n + 1), np.random.choice(cfg.CHANNELS, n))],
        "channel": np.random.choice(cfg.CHANNELS, n),
        "start_date": starts,
        "end_date": starts + pd.to_timedelta(durations, unit="D"),
        "budget_usd": np.round(np.random.uniform(5000, 500000, n), 2),
        "target_segment": np.random.choice(["New", "Returning", "VIP", "At Risk", "All"], n),
    })
