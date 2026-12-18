"""Run the full analysis end to end.

    python -m src.run_pipeline

Steps:
    1. Load the raw CSVs                       (data/raw/)
    2. Clean every table + data-quality log    (reports/data_quality_report.md)
    3. Engineer features -> fct_orders         (data/processed/)
    4. Build the SQLite database               (data/olist.db)
    5. Run the SQL KPI queries                 (sql/*.sql -> reports/sql_outputs/)
    6. Compute headline KPIs + stat tests      (reports/kpis.json)
    7. Render charts                           (visuals/)
"""
from __future__ import annotations

import json
import logging
import time

import numpy as np

from src.cleaning import clean_all
from src.config import PROCESSED_DIR, REPORTS_DIR, VISUALS_DIR
from src.database import build_database, run_all_queries
from src.features import build_customer_table, build_order_fact
from src.kpis import compute_kpis, handoff_effect, repeat_purchase_by_experience
from src.load_data import load_raw_tables
from src.visualize import make_all_charts

logger = logging.getLogger("pipeline")


def _json_default(obj):
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.floating,)):
        return float(obj)
    return str(obj)


def main() -> dict:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s  %(message)s", datefmt="%H:%M:%S")
    start = time.perf_counter()
    for d in (PROCESSED_DIR, REPORTS_DIR, VISUALS_DIR, REPORTS_DIR / "sql_outputs"):
        d.mkdir(parents=True, exist_ok=True)

    logger.info("1/7  Loading raw data")
    raw = load_raw_tables()

    logger.info("2/7  Cleaning")
    clean, log = clean_all(raw)
    row_counts = {name: (len(raw[name]), len(df)) for name, df in clean.items()}
    log.to_markdown(REPORTS_DIR / "data_quality_report.md", row_counts)

    logger.info("3/7  Feature engineering")
    fct = build_order_fact(clean)
    customers = build_customer_table(fct)
    fct.to_csv(PROCESSED_DIR / "fct_orders.csv", index=False)
    customers.to_csv(PROCESSED_DIR / "dim_customers.csv", index=False)

    logger.info("4/7  Building SQLite database")
    build_database({**clean, "fct_orders": fct, "dim_customers": customers})

    logger.info("5/7  Running SQL KPI queries")
    sql = run_all_queries()
    for name, df in sql.items():
        df.to_csv(REPORTS_DIR / "sql_outputs" / f"{name}.csv", index=False)

    logger.info("6/7  Computing KPIs and statistical tests")
    kpis = compute_kpis(fct, sql)
    (REPORTS_DIR / "kpis.json").write_text(json.dumps(kpis, indent=2, default=_json_default))

    logger.info("7/7  Rendering charts")
    tables = {"handoff": handoff_effect(fct[fct["in_analysis_window"]]),
              "repeat": repeat_purchase_by_experience(fct)}
    charts = make_all_charts(fct, sql, kpis, tables)

    logger.info("Done in %.1fs: %d charts, %s orders analysed",
                time.perf_counter() - start, len(charts), f"{kpis['orders']:,}")
    logger.info("Headline: late rate %.1f%% | negative reviews %.1f%% on time vs %.1f%% late",
                100 * kpis["late_rate"], 100 * kpis["negative_rate_on_time"],
                100 * kpis["negative_rate_late"])
    return kpis


if __name__ == "__main__":
    main()
