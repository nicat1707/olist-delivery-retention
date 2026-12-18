"""Read the raw Olist CSVs into pandas DataFrames.

Loading is deliberately "raw": no cleaning happens here, so the cleaning step
can measure and log every issue it fixes. The only decision made at load time
is to read ZIP-code prefixes as strings, because reading them as integers
silently drops leading zeros (e.g. "01310" -> 1310).
"""
from __future__ import annotations

import logging

import pandas as pd

from src.config import RAW_DIR, RAW_FILES

logger = logging.getLogger(__name__)

# Columns that must stay text even though they look numeric.
_STRING_COLUMNS = {
    "customers": {"customer_zip_code_prefix": "string"},
    "sellers": {"seller_zip_code_prefix": "string"},
}


def load_raw_tables() -> dict[str, pd.DataFrame]:
    """Return every raw table as {table_name: DataFrame}.

    Raises:
        FileNotFoundError: with a hint to run the downloader if a CSV is missing.
    """
    missing = [f for f in RAW_FILES.values() if not (RAW_DIR / f).exists()]
    if missing:
        raise FileNotFoundError(
            f"Missing raw files in {RAW_DIR}: {missing}. "
            "Run `python -m src.download_data` first."
        )

    tables: dict[str, pd.DataFrame] = {}
    for name, file_name in RAW_FILES.items():
        # utf-8-sig strips the byte-order mark found in the translation file.
        df = pd.read_csv(
            RAW_DIR / file_name,
            dtype=_STRING_COLUMNS.get(name),
            encoding="utf-8-sig",
        )
        tables[name] = df
        logger.info("Loaded %-22s %8s rows x %2d cols", name, f"{len(df):,}", df.shape[1])
    return tables
