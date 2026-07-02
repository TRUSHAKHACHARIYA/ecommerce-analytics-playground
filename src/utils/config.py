"""Central configuration for the Data Analytics Playground project."""
import os

SEED = 42
START_DATE = "2022-01-01"
END_DATE = "2025-12-31"

# Set SCALE=0.1 for a quick smoke test (~10% row counts)
SCALE = float(os.environ.get("SCALE", "1.0"))

# Target row counts at SCALE=1.0 (from data dictionary)
ROW_TARGETS = {
    "customers": int(151_800 * SCALE),
    "website_sessions": int(1_206_000 * SCALE),
    "orders": int(1_003_000 * SCALE),
    "order_items": int(2_405_042 * SCALE),
    "payments": int(1_003_000 * SCALE),
    "shipping": int(912_894 * SCALE),
    "reviews": int(564_060 * SCALE),
    "products": int(5_050 * SCALE),
    "inventory": int(15_307 * SCALE),
}

COUNTRIES = [
    ("United States", "USD"), ("Canada", "CAD"), ("United Kingdom", "GBP"),
    ("Germany", "EUR"), ("France", "EUR"), ("Spain", "EUR"),
    ("India", "INR"), ("Australia", "AUD"), ("Brazil", "BRL"),
    ("Japan", "JPY"), ("Mexico", "MXN"), ("South Africa", "ZAR"),
    ("United Arab Emirates", "AED"), ("Italy", "EUR"), ("Netherlands", "EUR"),
]

CURRENCY_TO_USD = {
    "USD": 1.0, "CAD": 0.74, "GBP": 1.27, "EUR": 1.08, "INR": 0.012,
    "AUD": 0.66, "BRL": 0.20, "JPY": 0.0067, "MXN": 0.058, "ZAR": 0.055, "AED": 0.27,
}

HOLIDAY_WINDOWS = [
    (11, 24, 30, "Black Friday / Cyber Monday"),
    (12, 15, 26, "Christmas"),
    (1, 1, 3, "New Year"),
    (7, 1, 15, "Summer Sale"),
    (5, 1, 10, "May Bump"),
]

CHANNELS = ["Organic Search", "Paid Search", "Paid Social", "Email", "Direct",
            "Referral", "Affiliate", "In-Store", "Influencer", "Word of Mouth"]
DEVICES = ["Desktop", "Mobile", "Tablet"]
PAYMENT_METHODS = ["Credit Card", "Debit Card", "PayPal", "Buy Now Pay Later", "Bank Transfer"]
ORDER_STATUSES = ["Delivered", "Shipped", "Processing", "Cancelled", "Returned"]
GENDERS = ["Male", "Female", "Non-binary", "Prefer not to say"]
DEPARTMENTS = ["Electronics", "Fashion", "Home", "Sports", "Beauty", "Books", "Toys", "Grocery"]
SENTIMENTS = {5: "Positive", 4: "Positive", 3: "Neutral", 2: "Negative", 1: "Negative"}
REVIEW_TEMPLATES = {
    "Positive": ["Great product, exactly as described.", "Fast shipping and good quality.",
                 "Works perfectly, would buy again.", "Exceeded my expectations!",
                 "Good value for the price.", "Really happy with this purchase."],
    "Neutral": ["Decent but could be improved.", "Average product, nothing special.",
                "It works, but not amazing."],
    "Negative": ["Not what I expected, quality is poor.", "Arrived damaged.",
                 "Would not recommend.", "Stopped working after a week."],
}

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RAW_DIR = os.path.join(PROJECT_ROOT, "data", "raw")
PROC_DIR = os.path.join(PROJECT_ROOT, "data", "processed")
FEAT_DIR = os.path.join(PROC_DIR, "features")
DOCS_DIR = os.path.join(PROJECT_ROOT, "docs")
