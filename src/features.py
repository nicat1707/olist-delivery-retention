"""Feature engineering: turn the clean tables into analysis-ready fact tables.

Main output is `fct_orders`, one row per order with every feature the
analysis needs: delivery timing, lateness, seller hand-off, basket value,
payment, review outcome and the customer's purchase history.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from src.config import (
    ANALYSIS_END,
    DELAY_BINS,
    DELAY_LABELS,
    NEGATIVE_REVIEW_MAX,
    REPEAT_WINDOW_DAYS,
)


def _order_items_summary(items: pd.DataFrame, products: pd.DataFrame) -> pd.DataFrame:
    """Aggregate item lines to one row per order."""
    items = items.merge(products[["product_id", "category"]], on="product_id", how="left")

    agg = items.groupby("order_id").agg(
        n_items=("order_item_id", "size"),
        n_sellers=("seller_id", "nunique"),
        items_value=("price", "sum"),
        freight_value=("freight_value", "sum"),
        shipping_limit_date=("shipping_limit_date", "max"),
        has_price_outlier=("is_price_outlier", "any"),
    )
    # "Main" seller and category = the line with the highest price.
    main = (
        items.sort_values("price", ascending=False)
        .drop_duplicates("order_id")
        .set_index("order_id")[["seller_id", "category"]]
        .rename(columns={"seller_id": "main_seller_id", "category": "main_category"})
    )
    return agg.join(main)


def _order_payments_summary(payments: pd.DataFrame) -> pd.DataFrame:
    """Aggregate payment rows (vouchers, split payments) to one row per order."""
    main_type = (
        payments.sort_values("payment_value", ascending=False)
        .drop_duplicates("order_id")
        .set_index("order_id")["payment_type"]
        .rename("main_payment_type")
    )
    agg = payments.groupby("order_id").agg(
        payment_value=("payment_value", "sum"),
        max_installments=("payment_installments", "max"),
    )
    return agg.join(main_type)


def _customer_history(orders: pd.DataFrame) -> pd.DataFrame:
    """Order sequence per customer and whether they bought again.

    Repeat purchase is measured only for first orders placed at least
    REPEAT_WINDOW_DAYS before the data ends; later customers haven't had the
    full window to come back (right-censoring), so including them would
    understate retention.
    """
    h = orders[["order_id", "customer_unique_id", "order_purchase_timestamp"]].sort_values(
        "order_purchase_timestamp"
    )
    h["order_seq"] = h.groupby("customer_unique_id").cumcount() + 1
    h["next_order_ts"] = h.groupby("customer_unique_id")["order_purchase_timestamp"].shift(-1)
    h["days_to_next_order"] = (h["next_order_ts"] - h["order_purchase_timestamp"]).dt.days

    cutoff = pd.Timestamp(ANALYSIS_END) - pd.Timedelta(days=REPEAT_WINDOW_DAYS)
    h["repeat_eligible"] = (h["order_seq"] == 1) & (h["order_purchase_timestamp"] <= cutoff)
    h["repeat_within_window"] = h["days_to_next_order"].le(REPEAT_WINDOW_DAYS)
    return h.set_index("order_id")[
        ["order_seq", "days_to_next_order", "repeat_eligible", "repeat_within_window"]
    ]


def build_order_fact(clean: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Build the one-row-per-order fact table."""
    o = clean["orders"].merge(
        clean["customers"][["customer_id", "customer_unique_id", "customer_state", "customer_city"]],
        on="customer_id",
        how="left",
    )
    o = (
        o.set_index("order_id")
        .join(_order_items_summary(clean["items"], clean["products"]))
        .join(_order_payments_summary(clean["payments"]))
        .join(clean["reviews"].set_index("order_id")[["review_score", "has_comment"]])
        .join(_customer_history(o))
        .reset_index()
    )
    o = o.merge(
        clean["sellers"][["seller_id", "seller_state"]].rename(columns={"seller_id": "main_seller_id"}),
        on="main_seller_id",
        how="left",
    )

    # ---- delivery timing --------------------------------------------------- #
    purchase = o["order_purchase_timestamp"]
    delivered = o["order_delivered_customer_date"].where(o["is_delivered"])
    o["promised_days"] = (o["order_estimated_delivery_date"] - purchase.dt.normalize()).dt.days
    o["actual_days"] = (delivered - purchase).dt.total_seconds() / 86_400
    # Compare calendar dates: delivery any time on the promised day is on time.
    o["delay_days"] = (delivered.dt.normalize() - o["order_estimated_delivery_date"]).dt.days
    o["is_late"] = o["delay_days"].gt(0).where(o["is_delivered"])
    o["delay_bucket"] = pd.cut(o["delay_days"], bins=DELAY_BINS, labels=DELAY_LABELS)

    # ---- process stages ---------------------------------------------------- #
    o["approval_hours"] = (o["order_approved_at"] - purchase).dt.total_seconds() / 3_600
    o["seller_handling_days"] = (
        o["order_delivered_carrier_date"] - o["order_approved_at"]
    ).dt.total_seconds() / 86_400
    o["carrier_transit_days"] = (
        o["order_delivered_customer_date"] - o["order_delivered_carrier_date"]
    ).dt.total_seconds() / 86_400
    # Did the seller hand the parcel to the carrier after Olist's deadline?
    o["seller_missed_handoff"] = (
        o["order_delivered_carrier_date"] > o["shipping_limit_date"]
    ).where(o["order_delivered_carrier_date"].notna() & o["shipping_limit_date"].notna())

    # ---- value ------------------------------------------------------------- #
    o["order_value"] = o["items_value"] + o["freight_value"]
    o["freight_ratio"] = o["freight_value"] / o["order_value"]

    # ---- review outcome ---------------------------------------------------- #
    o["is_negative_review"] = o["review_score"].le(NEGATIVE_REVIEW_MAX).where(
        o["review_score"].notna()
    )

    # ---- calendar ---------------------------------------------------------- #
    o["purchase_weekday"] = purchase.dt.day_name()
    o["purchase_hour"] = purchase.dt.hour

    # Orders with no item lines (e.g. unavailable) have no outlier items.
    o["has_price_outlier"] = o["has_price_outlier"].fillna(False).astype(bool)

    # Nullable booleans keep NaN meaning "not applicable" instead of False.
    for col in ["is_late", "seller_missed_handoff", "is_negative_review", "has_comment"]:
        o[col] = o[col].astype("boolean")
    return o


def build_customer_table(fct: pd.DataFrame) -> pd.DataFrame:
    """One row per customer (customer_unique_id) with RFM-style metrics."""
    snapshot = pd.Timestamp(ANALYSIS_END) + pd.Timedelta(days=1)
    c = fct.groupby("customer_unique_id").agg(
        customer_state=("customer_state", "first"),
        first_purchase=("order_purchase_timestamp", "min"),
        last_purchase=("order_purchase_timestamp", "max"),
        n_orders=("order_id", "nunique"),
        total_spend=("payment_value", "sum"),
        avg_review=("review_score", "mean"),
        n_late_orders=("is_late", "sum"),
    )
    c["recency_days"] = (snapshot - c["last_purchase"]).dt.days
    c["is_repeat_customer"] = c["n_orders"] > 1
    c["value_tier"] = pd.qcut(
        c["total_spend"].rank(method="first"), q=4,
        labels=["Low", "Mid-low", "Mid-high", "High"],
    )
    return c.reset_index()


def wilson_interval(successes: float, n: float, z: float = 1.96) -> tuple[float, float]:
    """95% Wilson score interval for a proportion (stable for small rates)."""
    if n == 0:
        return (np.nan, np.nan)
    p = successes / n
    denom = 1 + z**2 / n
    centre = (p + z**2 / (2 * n)) / denom
    half = z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / denom
    return (centre - half, centre + half)
