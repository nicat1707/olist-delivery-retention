"""SQLite layer: store the clean tables and run the KPI queries in sql/.

Keeping KPI logic in plain .sql files means the same numbers can be
reproduced by anyone with a SQL client, and shows the analysis works
against a database, not only against in-memory DataFrames.
"""
from __future__ import annotations

import logging
import sqlite3
from contextlib import closing
from pathlib import Path

import pandas as pd

from src.config import DB_PATH, MIN_SELLER_ORDERS, MIN_STATE_ORDERS, SQL_DIR

logger = logging.getLogger(__name__)

INDEXES = {
    "fct_orders": ["order_id", "customer_unique_id", "main_seller_id", "customer_state", "purchase_month"],
    "items": ["order_id", "seller_id", "product_id"],
    "reviews": ["order_id"],
}


def _to_sql_ready(df: pd.DataFrame) -> pd.DataFrame:
    """SQLite has no datetime/category types: store dates as ISO text."""
    out = df.copy()
    for col in out.columns:
        if pd.api.types.is_datetime64_any_dtype(out[col]):
            out[col] = out[col].dt.strftime("%Y-%m-%d %H:%M:%S")
        elif isinstance(out[col].dtype, pd.CategoricalDtype):
            out[col] = out[col].astype("string")
        elif pd.api.types.is_bool_dtype(out[col]):
            out[col] = out[col].astype("Int64")  # True/False/NA -> 1/0/NULL
    return out


def build_database(tables: dict[str, pd.DataFrame], db_path: Path = DB_PATH) -> None:
    """(Re)create the SQLite database from a dict of DataFrames."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    db_path.unlink(missing_ok=True)
    with closing(sqlite3.connect(db_path)) as conn:
        for name, df in tables.items():
            _to_sql_ready(df).to_sql(name, conn, index=False)
            for col in INDEXES.get(name, []):
                conn.execute(f"CREATE INDEX idx_{name}_{col} ON {name}({col})")
        conn.commit()
    logger.info("SQLite database written to %s (%d tables)", db_path, len(tables))


def run_query(name: str, db_path: Path = DB_PATH, params: dict | None = None) -> pd.DataFrame:
    """Run sql/<name>.sql and return the result as a DataFrame."""
    sql = (SQL_DIR / f"{name}.sql").read_text(encoding="utf-8")
    with closing(sqlite3.connect(db_path)) as conn:
        return pd.read_sql_query(sql, conn, params=params or {})


# Named parameters for queries that take them (":min_orders" in the SQL).
QUERY_PARAMS = {
    "03_state_scorecard": {"min_orders": MIN_STATE_ORDERS},
    "04_seller_scorecard": {"min_orders": MIN_SELLER_ORDERS},
}


def run_all_queries(db_path: Path = DB_PATH) -> dict[str, pd.DataFrame]:
    """Run every .sql file in sql/ (sorted by name) with its parameters."""
    return {
        p.stem: run_query(p.stem, db_path, QUERY_PARAMS.get(p.stem))
        for p in sorted(SQL_DIR.glob("*.sql"))
    }
