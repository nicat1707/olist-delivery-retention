"""Data cleaning for every Olist table.

Each `clean_*` function takes a raw DataFrame plus a `QualityLog`, fixes the
problems it finds, and records what it did (table, issue, rows affected,
action). The log becomes `reports/data_quality_report.md`, so every cleaning
decision is visible and auditable instead of hidden inside the code.

Guiding rule: *flag* rather than delete whenever a row is still useful for
some analysis, and delete only rows that are true duplicates or unusable.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

from src.config import ANALYSIS_END, ANALYSIS_START

logger = logging.getLogger(__name__)

ORDER_DATE_COLUMNS = [
    "order_purchase_timestamp",
    "order_approved_at",
    "order_delivered_carrier_date",
    "order_delivered_customer_date",
    "order_estimated_delivery_date",
]

VALID_ORDER_STATUSES = {
    "created", "approved", "invoiced", "processing",
    "shipped", "delivered", "canceled", "unavailable",
}


# --------------------------------------------------------------------------- #
# Quality log
# --------------------------------------------------------------------------- #
@dataclass
class QualityLog:
    """Collects every data-quality issue found and the action taken."""

    records: list[dict] = field(default_factory=list)

    def add(self, table: str, issue: str, rows: int, action: str) -> None:
        self.records.append(
            {"table": table, "issue": issue, "rows_affected": int(rows), "action": action}
        )
        if rows:
            logger.info("[%s] %s: %s rows -> %s", table, issue, f"{rows:,}", action)

    def to_frame(self) -> pd.DataFrame:
        return pd.DataFrame(self.records)

    def to_markdown(self, path: Path, row_counts: dict[str, tuple[int, int]]) -> None:
        """Write the log as a Markdown report (no extra dependencies)."""
        lines = [
            "# Data Quality Report",
            "",
            "Generated automatically by `src/run_pipeline.py`. Every issue found "
            "during cleaning is listed with the number of rows it affected and "
            "the action taken.",
            "",
            "## Row counts",
            "",
            "| Table | Raw rows | Clean rows |",
            "|---|---:|---:|",
        ]
        for table, (raw, clean) in row_counts.items():
            lines.append(f"| {table} | {raw:,} | {clean:,} |")
        lines += [
            "",
            "## Issues and actions",
            "",
            "| Table | Issue | Rows affected | Action |",
            "|---|---|---:|---|",
        ]
        for r in self.records:
            lines.append(
                f"| {r['table']} | {r['issue']} | {r['rows_affected']:,} | {r['action']} |"
            )
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def _drop_exact_duplicates(df: pd.DataFrame, table: str, log: QualityLog) -> pd.DataFrame:
    n = int(df.duplicated().sum())
    log.add(table, "Exact duplicate rows", n, "Dropped" if n else "None found")
    return df.drop_duplicates().reset_index(drop=True)


def _normalise_city(s: pd.Series) -> pd.Series:
    """Lower-case, trim and collapse whitespace so 'Sao Paulo ' == 'sao paulo'."""
    return s.astype("string").str.strip().str.lower().str.replace(r"\s+", " ", regex=True)


def _normalise_zip(s: pd.Series) -> pd.Series:
    """Restore 5-digit ZIP prefixes (leading zeros are lost if read as ints)."""
    return s.astype("string").str.strip().str.zfill(5)


# --------------------------------------------------------------------------- #
# Table cleaners
# --------------------------------------------------------------------------- #
def clean_orders(raw: pd.DataFrame, log: QualityLog) -> pd.DataFrame:
    """Parse dates, repair impossible timestamp sequences, add status flags."""
    t = "orders"
    df = _drop_exact_duplicates(raw.copy(), t, log)

    n_dup_ids = int(df["order_id"].duplicated().sum())
    log.add(t, "Duplicate order_id", n_dup_ids, "Kept first" if n_dup_ids else "None found")
    df = df.drop_duplicates("order_id")

    # --- data types ------------------------------------------------------- #
    for col in ORDER_DATE_COLUMNS:
        before = df[col].notna().sum()
        df[col] = pd.to_datetime(df[col], errors="coerce")
        bad = int(before - df[col].notna().sum())
        if bad:
            log.add(t, f"Unparseable {col}", bad, "Set to missing")
    log.add(t, "Date columns stored as text", len(df), "Converted to datetime")

    df["order_status"] = df["order_status"].str.strip().str.lower()
    unknown = ~df["order_status"].isin(VALID_ORDER_STATUSES)
    log.add(t, "Unknown order_status values", unknown.sum(), "Dropped" if unknown.any() else "None found")
    df = df[~unknown]

    # --- missing values --------------------------------------------------- #
    for col in ORDER_DATE_COLUMNS[1:4]:
        log.add(t, f"Missing {col}", df[col].isna().sum(),
                "Kept as missing (expected for orders not yet at that stage)")

    # --- logical consistency ------------------------------------------------ #
    purchase = df["order_purchase_timestamp"]
    for col in ["order_approved_at", "order_delivered_carrier_date", "order_delivered_customer_date"]:
        impossible = df[col] < purchase
        log.add(t, f"{col} earlier than purchase", impossible.sum(),
                "Set to missing" if impossible.any() else "None found")
        df.loc[impossible, col] = pd.NaT

    # The customer can't receive a parcel before the carrier picked it up. The
    # customer delivery date drives every KPI here, so we trust it and drop the
    # carrier date in these rows.
    carrier_after_delivery = (
        df["order_delivered_carrier_date"] > df["order_delivered_customer_date"]
    )
    log.add(t, "Carrier pick-up after customer delivery", carrier_after_delivery.sum(),
            "Carrier date set to missing")
    df.loc[carrier_after_delivery, "order_delivered_carrier_date"] = pd.NaT

    # --- flags -------------------------------------------------------------- #
    delivered_no_date = (df["order_status"] == "delivered") & df["order_delivered_customer_date"].isna()
    log.add(t, "Status 'delivered' but no delivery date", delivered_no_date.sum(),
            "Flagged; excluded from delivery KPIs")
    df["is_delivered"] = (df["order_status"] == "delivered") & ~delivered_no_date

    df["purchase_month"] = df["order_purchase_timestamp"].dt.to_period("M").dt.to_timestamp()
    in_window = df["order_purchase_timestamp"].between(
        pd.Timestamp(ANALYSIS_START), pd.Timestamp(ANALYSIS_END) + pd.Timedelta(days=1),
        inclusive="left",
    )
    log.add(t, "Orders in sparse edge months (2016, Sep-Oct 2018)", (~in_window).sum(),
            "Flagged; excluded from monthly trend KPIs")
    df["in_analysis_window"] = in_window
    return df.reset_index(drop=True)


def clean_customers(raw: pd.DataFrame, log: QualityLog) -> pd.DataFrame:
    t = "customers"
    df = _drop_exact_duplicates(raw.copy(), t, log)
    short_zip = df["customer_zip_code_prefix"].astype("string").str.len() < 5
    log.add(t, "ZIP prefix lost leading zero", short_zip.sum(), "Zero-padded to 5 digits")
    df["customer_zip_code_prefix"] = _normalise_zip(df["customer_zip_code_prefix"])
    df["customer_city"] = _normalise_city(df["customer_city"])
    df["customer_state"] = df["customer_state"].str.strip().str.upper()

    # customer_id is one per order; customer_unique_id identifies the person.
    multi = df.groupby("customer_unique_id")["customer_id"].transform("size") > 1
    log.add(t, "Same person under several customer_ids", multi.sum(),
            "Kept; use customer_unique_id for customer-level analysis")
    return df


def clean_sellers(raw: pd.DataFrame, log: QualityLog) -> pd.DataFrame:
    t = "sellers"
    df = _drop_exact_duplicates(raw.copy(), t, log)
    short_zip = df["seller_zip_code_prefix"].astype("string").str.len() < 5
    log.add(t, "ZIP prefix lost leading zero", short_zip.sum(), "Zero-padded to 5 digits")
    df["seller_zip_code_prefix"] = _normalise_zip(df["seller_zip_code_prefix"])
    df["seller_city"] = _normalise_city(df["seller_city"])
    df["seller_state"] = df["seller_state"].str.strip().str.upper()
    return df


def clean_items(raw: pd.DataFrame, log: QualityLog) -> pd.DataFrame:
    t = "items"
    df = _drop_exact_duplicates(raw.copy(), t, log)
    df["shipping_limit_date"] = pd.to_datetime(df["shipping_limit_date"], errors="coerce")

    bad_price = df["price"] <= 0
    log.add(t, "Non-positive price", bad_price.sum(), "Dropped" if bad_price.any() else "None found")
    df = df[~bad_price]

    log.add(t, "Zero freight value", (df["freight_value"] == 0).sum(),
            "Kept (free-shipping promotions are legitimate)")

    # Price outliers: flag with the IQR rule on log-price (prices are heavily
    # right-skewed, so a plain IQR would flag a third of the catalogue).
    log_price = np.log1p(df["price"])
    q1, q3 = log_price.quantile([0.25, 0.75])
    upper = q3 + 1.5 * (q3 - q1)
    df["is_price_outlier"] = log_price > upper
    log.add(t, f"Price outliers (> R${np.expm1(upper):,.0f}, log-IQR rule)",
            df["is_price_outlier"].sum(),
            "Flagged, not removed (real high-value items; medians used where it matters)")
    return df.reset_index(drop=True)


def clean_payments(raw: pd.DataFrame, log: QualityLog) -> pd.DataFrame:
    t = "payments"
    df = _drop_exact_duplicates(raw.copy(), t, log)

    undefined = (df["payment_type"] == "not_defined") & (df["payment_value"] == 0)
    log.add(t, "payment_type 'not_defined' with zero value", undefined.sum(), "Dropped")
    df = df[~undefined]

    zero_inst = df["payment_installments"] < 1
    log.add(t, "Installments = 0", zero_inst.sum(), "Set to 1 (a single payment)")
    df.loc[zero_inst, "payment_installments"] = 1
    return df.reset_index(drop=True)


def clean_reviews(raw: pd.DataFrame, log: QualityLog) -> pd.DataFrame:
    """One review per order: keep the most recently answered one."""
    t = "reviews"
    df = _drop_exact_duplicates(raw.copy(), t, log)
    for col in ["review_creation_date", "review_answer_timestamp"]:
        df[col] = pd.to_datetime(df[col], errors="coerce")

    bad_score = ~df["review_score"].between(1, 5)
    log.add(t, "review_score outside 1-5", bad_score.sum(), "Dropped" if bad_score.any() else "None found")
    df = df[~bad_score]

    reused = df["review_id"].duplicated(keep=False)
    log.add(t, "review_id shared by several orders", reused.sum(),
            "Kept (one review covering a multi-order purchase)")

    multi = df["order_id"].duplicated(keep=False)
    log.add(t, "Orders with more than one review", df.loc[multi, "order_id"].nunique(),
            "Kept latest answered review per order")
    df = (
        df.sort_values("review_answer_timestamp")
        .drop_duplicates("order_id", keep="last")
    )

    for col in ["review_comment_title", "review_comment_message"]:
        df[col] = df[col].fillna("").astype("string").str.strip()
    no_comment = df["review_comment_message"] == ""
    log.add(t, "Missing review comment text", no_comment.sum(),
            "Filled with empty string; added has_comment flag")
    df["has_comment"] = ~no_comment
    return df.reset_index(drop=True)


def clean_products(
    raw: pd.DataFrame, translation: pd.DataFrame, log: QualityLog
) -> pd.DataFrame:
    """Fix column typos, translate categories, impute missing dimensions."""
    t = "products"
    df = _drop_exact_duplicates(raw.copy(), t, log)

    # The source columns are misspelt ("lenght"); fix them once, here.
    renamed = {c: c.replace("lenght", "length") for c in df.columns if "lenght" in c}
    log.add(t, "Misspelt column names ('lenght'; count = columns)", len(renamed),
            "Renamed to 'length'")
    df = df.rename(columns=renamed)

    missing_cat = df["product_category_name"].isna()
    log.add(t, "Missing product category", missing_cat.sum(), "Set to 'unknown'")
    df["product_category_name"] = df["product_category_name"].fillna("unknown")

    mapping = dict(zip(translation["product_category_name"],
                       translation["product_category_name_english"]))
    mapping["unknown"] = "unknown"
    english = df["product_category_name"].map(mapping)
    untranslated = english.isna()
    log.add(t, "Categories without an English translation",
            df.loc[untranslated, "product_category_name"].nunique(),
            "Kept Portuguese name")
    df["category"] = english.fillna(df["product_category_name"]).str.replace("_", " ")

    # Physical attributes: fill gaps with the category median, then global median.
    numeric_cols = [
        "product_name_length", "product_description_length", "product_photos_qty",
        "product_weight_g", "product_length_cm", "product_height_cm", "product_width_cm",
    ]
    n_missing_rows = int(df[numeric_cols].isna().any(axis=1).sum())
    for col in numeric_cols:
        df[col] = df[col].fillna(df.groupby("product_category_name")[col].transform("median"))
        df[col] = df[col].fillna(df[col].median())
    log.add(t, "Missing product attributes (weight, size, text length)", n_missing_rows,
            "Imputed with category median, then global median")
    return df


# --------------------------------------------------------------------------- #
# Orchestrator
# --------------------------------------------------------------------------- #
def clean_all(raw: dict[str, pd.DataFrame]) -> tuple[dict[str, pd.DataFrame], QualityLog]:
    """Clean every table and return (clean_tables, quality_log)."""
    log = QualityLog()
    clean = {
        "orders": clean_orders(raw["orders"], log),
        "customers": clean_customers(raw["customers"], log),
        "sellers": clean_sellers(raw["sellers"], log),
        "items": clean_items(raw["items"], log),
        "payments": clean_payments(raw["payments"], log),
        "reviews": clean_reviews(raw["reviews"], log),
        "products": clean_products(raw["products"], raw["category_translation"], log),
    }

    # Referential integrity: child rows must point at an order we kept.
    order_ids = set(clean["orders"]["order_id"])
    for child in ["items", "payments", "reviews"]:
        orphan = ~clean[child]["order_id"].isin(order_ids)
        log.add(child, "Rows referencing an unknown order_id", orphan.sum(),
                "Dropped" if orphan.any() else "None found")
        clean[child] = clean[child][~orphan].reset_index(drop=True)

    return clean, log
