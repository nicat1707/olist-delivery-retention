"""Download the Olist dataset into data/raw/.

Usage:
    python -m src.download_data            # skip files that already exist
    python -m src.download_data --force    # re-download everything

Source: Olist's public repository (github.com/olist/work-at-olist-data, MIT
licence). The same files are on Kaggle as `olistbr/brazilian-ecommerce`; if
you prefer Kaggle, download and unzip them into data/raw/ instead.
"""
from __future__ import annotations

import argparse
import logging
import urllib.request

from src.config import RAW_DIR, RAW_FILES, SOURCE_BASE_URL

logger = logging.getLogger(__name__)


def download_file(file_name: str, force: bool = False) -> None:
    """Download one CSV from the source repo unless it is already present."""
    target = RAW_DIR / file_name
    if target.exists() and not force:
        logger.info("Skip  %-45s (already downloaded)", file_name)
        return

    url = f"{SOURCE_BASE_URL}/{file_name}"
    tmp = target.with_suffix(".part")
    logger.info("Fetch %-45s", file_name)
    with urllib.request.urlopen(url, timeout=120) as response, open(tmp, "wb") as fh:
        while chunk := response.read(1 << 20):
            fh.write(chunk)
    tmp.replace(target)  # only appears under its real name once complete


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--force", action="store_true", help="re-download files")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(message)s")
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    for file_name in RAW_FILES.values():
        download_file(file_name, force=args.force)
    logger.info("Done. Files are in %s", RAW_DIR)


if __name__ == "__main__":
    main()
