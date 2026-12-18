"""Unit tests for the cleaning, feature and KPI logic, using tiny hand-made frames.

Run with:  pytest -q
"""
import math

import pandas as pd
import pytest

from src.cleaning import QualityLog, clean_customers, clean_orders, clean_payments, clean_reviews
from src.features import wilson_interval
from src.kpis import two_proportion_ztest


def _orders(**overrides):
    row = {
        "order_id": "o1",
        "customer_id": "c1",
        "order_status": "delivered",
        "order_purchase_timestamp": "2017-05-01 10:00:00",
        "order_approved_at": "2017-05-01 11:00:00",
        "order_delivered_carrier_date": "2017-05-03 09:00:00",
        "order_delivered_customer_date": "2017-05-10 15:00:00",
        "order_estimated_delivery_date": "2017-05-20 00:00:00",
    }
    row.update(overrides)
    return pd.DataFrame([row])


def test_clean_orders_parses_dates_and_flags_delivered():
    out = clean_orders(_orders(), QualityLog())
    assert pd.api.types.is_datetime64_any_dtype(out["order_purchase_timestamp"])
    assert bool(out.loc[0, "is_delivered"])
    assert bool(out.loc[0, "in_analysis_window"])


def test_clean_orders_removes_impossible_carrier_date():
    raw = _orders(order_delivered_carrier_date="2017-04-25 00:00:00")  # before purchase
    out = clean_orders(raw, QualityLog())
    assert pd.isna(out.loc[0, "order_delivered_carrier_date"])


def test_clean_orders_delivered_without_date_is_not_delivered():
    out = clean_orders(_orders(order_delivered_customer_date=None), QualityLog())
    assert not bool(out.loc[0, "is_delivered"])


def test_clean_orders_drops_duplicates_and_logs_them():
    log = QualityLog()
    out = clean_orders(pd.concat([_orders(), _orders()]), log)
    assert len(out) == 1
    assert log.to_frame().query("issue == 'Exact duplicate rows'")["rows_affected"].iloc[0] == 1


def test_clean_customers_restores_leading_zero_in_zip():
    raw = pd.DataFrame({
        "customer_id": ["c1"], "customer_unique_id": ["u1"],
        "customer_zip_code_prefix": ["1310"], "customer_city": ["  Sao  Paulo "],
        "customer_state": ["sp"],
    })
    out = clean_customers(raw, QualityLog())
    assert out.loc[0, "customer_zip_code_prefix"] == "01310"
    assert out.loc[0, "customer_city"] == "sao paulo"
    assert out.loc[0, "customer_state"] == "SP"


def test_clean_reviews_keeps_latest_review_per_order():
    raw = pd.DataFrame({
        "review_id": ["r1", "r2"], "order_id": ["o1", "o1"], "review_score": [1, 5],
        "review_comment_title": [None, None], "review_comment_message": [None, "great"],
        "review_creation_date": ["2017-05-11", "2017-05-12"],
        "review_answer_timestamp": ["2017-05-11 10:00", "2017-05-13 10:00"],
    })
    out = clean_reviews(raw, QualityLog())
    assert len(out) == 1
    assert out.loc[0, "review_score"] == 5
    assert bool(out.loc[0, "has_comment"])


def test_clean_payments_fixes_zero_installments():
    raw = pd.DataFrame({
        "order_id": ["o1", "o2"], "payment_sequential": [1, 1],
        "payment_type": ["credit_card", "not_defined"],
        "payment_installments": [0, 1], "payment_value": [50.0, 0.0],
    })
    out = clean_payments(raw, QualityLog())
    assert list(out["order_id"]) == ["o1"]
    assert out.loc[0, "payment_installments"] == 1


def test_wilson_interval_contains_rate():
    lo, hi = wilson_interval(30, 1000)
    assert lo < 0.03 < hi
    assert 0 <= lo and hi <= 1


def test_ztest_detects_large_difference_and_ignores_none():
    z, p = two_proportion_ztest(600, 1000, 100, 1000)
    assert p < 1e-6 and z > 0
    z, p = two_proportion_ztest(50, 1000, 50, 1000)
    assert z == pytest.approx(0) and math.isclose(p, 1.0)
