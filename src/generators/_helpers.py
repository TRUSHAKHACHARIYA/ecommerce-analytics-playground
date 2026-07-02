"""Shared helpers for synthetic data generation."""
import numpy as np
import pandas as pd

from utils import config as cfg

np.random.seed(cfg.SEED)

FIRST = ["Alex", "Jordan", "Taylor", "Morgan", "Casey", "Riley", "Jamie", "Avery",
         "Dylan", "Denise", "Charlene", "Alec", "Maria", "James", "Sarah", "Chris",
         "Emily", "Michael", "Jessica", "David", "Ashley", "Daniel", "Amanda", "Robert"]
LAST = ["Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis",
        "Rodriguez", "Martinez", "Walsh", "Dean", "Chen", "Patel", "Kim", "Nguyen",
        "Singh", "Wilson", "Anderson", "Thomas", "Jackson", "White", "Harris", "Martin"]
CITY_SUFFIX = ["view", "town", "ville", "berg", "port", "dale", "field", "haven"]


def rand_dates(n: int, start: str = cfg.START_DATE, end: str = cfg.END_DATE) -> pd.DatetimeIndex:
    start_ts = pd.Timestamp(start)
    end_ts = pd.Timestamp(end)
    days = (end_ts - start_ts).days
    offsets = np.random.randint(0, days + 1, size=n)
    return start_ts + pd.to_timedelta(offsets, unit="D")


def seasonality_multiplier(dates: pd.DatetimeIndex) -> np.ndarray:
    mult = np.ones(len(dates))
    for month, day_start, day_end, _ in cfg.HOLIDAY_WINDOWS:
        mask = (dates.month == month) & (dates.day >= day_start) & (dates.day <= day_end)
        mult[mask] *= np.random.uniform(1.8, 2.5, mask.sum())
    return mult


def pick_countries(n: int) -> tuple[np.ndarray, np.ndarray]:
    countries = np.array([c[0] for c in cfg.COUNTRIES])
    currencies = np.array([c[1] for c in cfg.COUNTRIES])
    idx = np.random.randint(0, len(countries), size=n)
    return countries[idx], currencies[idx]


def make_names(n: int) -> np.ndarray:
    first = np.random.choice(FIRST, size=n)
    last = np.random.choice(LAST, size=n)
    return np.char.add(np.char.add(first, " "), last)


def make_emails(n: int) -> np.ndarray:
    domains = ["gmail.com", "yahoo.com", "hotmail.com", "outlook.com", "icloud.com"]
    users = np.array([f"user{i}" for i in np.random.randint(1000, 999999, size=n)])
    dom = np.random.choice(domains, size=n)
    return np.char.add(np.char.add(users, "@"), dom)


def make_cities(n: int) -> np.ndarray:
    prefixes = np.random.choice(["North", "South", "East", "West", "Lake", "New", "Old", ""], size=n)
    bases = np.random.choice(LAST, size=n)
    suffixes = np.random.choice(CITY_SUFFIX, size=n)
    return np.char.add(np.char.add(np.char.add(prefixes, " "), bases), suffixes)
