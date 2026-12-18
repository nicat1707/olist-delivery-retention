"""Central configuration: paths, file names and analysis parameters.

Every other module imports from here, so changing a threshold or a path
only ever happens in one place.
"""
from pathlib import Path

# --------------------------------------------------------------------------- #
# Paths
# --------------------------------------------------------------------------- #
ROOT_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
DB_PATH = DATA_DIR / "olist.db"
SQL_DIR = ROOT_DIR / "sql"
VISUALS_DIR = ROOT_DIR / "visuals"
REPORTS_DIR = ROOT_DIR / "reports"

# --------------------------------------------------------------------------- #
# Source data
# --------------------------------------------------------------------------- #
# Olist publishes the dataset in its own GitHub repo (MIT licence) and on Kaggle
# (olistbr/brazilian-ecommerce). The geolocation table is not needed here.
SOURCE_BASE_URL = (
    "https://raw.githubusercontent.com/olist/work-at-olist-data/master/datasets"
)

RAW_FILES = {
    "orders": "olist_orders_dataset.csv",
    "customers": "olist_customers_dataset.csv",
    "items": "olist_order_items_dataset.csv",
    "payments": "olist_order_payments_dataset.csv",
    "reviews": "olist_order_reviews_dataset.csv",
    "products": "olist_products_dataset.csv",
    "sellers": "olist_sellers_dataset.csv",
    "category_translation": "product_category_name_translation.csv",
}

# --------------------------------------------------------------------------- #
# Analysis parameters
# --------------------------------------------------------------------------- #
# Sep-Dec 2016 and Sep-Oct 2018 hold only a handful of orders (platform launch
# and data-extraction cut-off). Time-based KPIs use full months only.
ANALYSIS_START = "2017-01-01"
ANALYSIS_END = "2018-08-31"

# A customer "came back" if they placed a second order within this many days.
REPEAT_WINDOW_DAYS = 180

# Review scores at or below this value count as a negative review.
NEGATIVE_REVIEW_MAX = 2

# Minimum delivered orders before a seller or state is ranked (avoids
# ranking noise from tiny samples).
MIN_SELLER_ORDERS = 50
MIN_STATE_ORDERS = 300

# Delivery delay buckets in days (delivered date minus promised date).
# Negative = early, positive = late.
DELAY_BINS = [-float("inf"), -10, -5, 0, 3, 7, 14, float("inf")]
DELAY_LABELS = [
    "10+ days early",
    "5-9 days early",
    "0-4 days early",
    "1-3 days late",
    "4-7 days late",
    "8-14 days late",
    "15+ days late",
]

RANDOM_SEED = 42
