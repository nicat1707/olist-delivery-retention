"""Headline KPIs and the statistical checks behind each business claim.

Every number quoted in the README, the insights report or the LinkedIn post
comes from `compute_kpis()`, which the pipeline saves to
`reports/kpis.json`. Nothing is typed in by hand.
"""
from __future__ import annotations

import math

import numpy as np
import pandas as pd

from src.config import MIN_SELLER_ORDERS, REPEAT_WINDOW_DAYS
from src.features import wilson_interval


def two_proportion_ztest(x1: int, n1: int, x2: int, n2: int) -> tuple[float, float]:
    """Two-sided z-test for the difference between two proportions.

    Returns (z, p_value). Implemented with math.erf to avoid a SciPy dependency.
    """
    p1, p2 = x1 / n1, x2 / n2
    pooled = (x1 + x2) / (n1 + n2)
    se = math.sqrt(pooled * (1 - pooled) * (1 / n1 + 1 / n2))
    z = (p1 - p2) / se
    p_value = 2 * (1 - 0.5 * (1 + math.erf(abs(z) / math.sqrt(2))))
    return z, p_value


def _rate_summary(flag: pd.Series) -> dict:
    """Rate, count and 95% Wilson interval for a boolean series."""
    flag = flag.dropna().astype(bool)
    n, x = len(flag), int(flag.sum())
    lo, hi = wilson_interval(x, n)
    return {"n": n, "successes": x, "rate": x / n if n else np.nan, "ci_low": lo, "ci_high": hi}


def repeat_purchase_by_experience(fct: pd.DataFrame) -> pd.DataFrame:
    """Repeat-purchase rate for first orders delivered on time vs late."""
    first = fct[fct["repeat_eligible"] & fct["is_delivered"]]
    rows = []
    for label, grp in first.groupby(first["is_late"].map({False: "On time", True: "Late"})):
        rows.append({"first_order": label, **_rate_summary(grp["repeat_within_window"])})
    return pd.DataFrame(rows).set_index("first_order").loc[["On time", "Late"]]


def handoff_effect(fct: pd.DataFrame) -> pd.DataFrame:
    """Late-delivery rate when the seller met vs missed the carrier hand-off deadline."""
    d = fct[fct["is_delivered"] & fct["seller_missed_handoff"].notna()]
    rows = []
    for label, grp in d.groupby(d["seller_missed_handoff"].map({False: "Met deadline", True: "Missed deadline"})):
        rows.append({"seller_handoff": label, **_rate_summary(grp["is_late"])})
    return pd.DataFrame(rows).set_index("seller_handoff").loc[["Met deadline", "Missed deadline"]]


def compute_kpis(fct: pd.DataFrame, sql: dict[str, pd.DataFrame]) -> dict:
    """Compute every headline number used in the write-ups."""
    win = fct[fct["in_analysis_window"]]
    sold = win[~win["order_status"].isin(["canceled", "unavailable"])]
    dlv = win[win["is_delivered"]]
    reviewed = dlv[dlv["review_score"].notna()]

    # --- business size ------------------------------------------------------ #
    k: dict = {
        "period": f"{win['purchase_month'].min():%b %Y} - {win['purchase_month'].max():%b %Y}",
        "orders": int(len(win)),
        "customers": int(win["customer_unique_id"].nunique()),
        "sellers": int(win["main_seller_id"].nunique()),
        "gmv_brl": float(sold["order_value"].sum()),
        "avg_order_value_brl": float(sold["order_value"].mean()),
        "delivered_orders": int(len(dlv)),
    }

    # --- delivery performance ---------------------------------------------- #
    k["late_rate"] = float(dlv["is_late"].mean())
    k["late_orders"] = int(dlv["is_late"].sum())
    k["median_promised_days"] = float(dlv["promised_days"].median())
    k["median_actual_days"] = float(dlv["actual_days"].median())
    k["median_buffer_days"] = float((-dlv["delay_days"]).median())
    k["late_median_days_late"] = float(dlv.loc[dlv["is_late"].astype(bool), "delay_days"].median())

    monthly = sql["01_monthly_kpis"].set_index("month")
    k["worst_months"] = (
        monthly["late_rate"].sort_values(ascending=False).head(3).round(4).to_dict()
    )
    k["best_month_late_rate"] = float(monthly["late_rate"].min())

    # What slowed down in the worst months: the seller or the carrier?
    peak = dlv["purchase_month"].dt.strftime("%Y-%m").isin(k["worst_months"].keys())
    for stage in ["seller_handling_days", "carrier_transit_days"]:
        k[f"{stage}_peak"] = float(dlv.loc[peak, stage].mean())
        k[f"{stage}_other"] = float(dlv.loc[~peak, stage].mean())
    k["late_rate_peak_months"] = float(dlv.loc[peak, "is_late"].mean())
    k["late_rate_other_months"] = float(dlv.loc[~peak, "is_late"].mean())

    # --- reviews vs delivery ------------------------------------------------ #
    is_late = reviewed["is_late"].astype(bool)
    neg_on_time = reviewed.loc[~is_late, "is_negative_review"].astype(bool)
    neg_late = reviewed.loc[is_late, "is_negative_review"].astype(bool)
    k["avg_review_score"] = float(reviewed["review_score"].mean())
    k["avg_review_on_time"] = float(reviewed.loc[~is_late, "review_score"].mean())
    k["avg_review_late"] = float(reviewed.loc[is_late, "review_score"].mean())
    k["negative_review_rate"] = float(reviewed["is_negative_review"].mean())
    k["negative_rate_on_time"] = float(neg_on_time.mean())
    k["negative_rate_late"] = float(neg_late.mean())
    k["negative_review_lift"] = k["negative_rate_late"] / k["negative_rate_on_time"]
    z, p = two_proportion_ztest(int(neg_late.sum()), len(neg_late), int(neg_on_time.sum()), len(neg_on_time))
    k["negative_review_ztest"] = {"z": z, "p_value": p}

    # Share of all negative reviews that follow a late delivery.
    k["share_negative_reviews_from_late"] = float(neg_late.sum() / (neg_late.sum() + neg_on_time.sum()))
    # Counterfactual: if late orders got on-time negative rates, how many fewer?
    k["avoidable_negative_reviews"] = int(round(neg_late.sum() - len(neg_late) * k["negative_rate_on_time"]))

    buckets = sql["02_delay_vs_review"].set_index("delay_bucket")
    k["one_star_rate_by_bucket"] = buckets["one_star_rate"].to_dict()

    # --- root cause: seller hand-off vs carrier ------------------------------ #
    h = handoff_effect(win)
    k["missed_handoff_rate"] = float(dlv["seller_missed_handoff"].mean())
    k["late_rate_handoff_met"] = float(h.loc["Met deadline", "rate"])
    k["late_rate_handoff_missed"] = float(h.loc["Missed deadline", "rate"])
    k["handoff_late_lift"] = k["late_rate_handoff_missed"] / k["late_rate_handoff_met"]
    late = dlv[dlv["is_late"].astype(bool)]
    k["share_late_with_missed_handoff"] = float(late["seller_missed_handoff"].mean())

    # --- seller concentration ----------------------------------------------- #
    sellers = sql["04_seller_scorecard"]
    problem = sellers[sellers["is_problem_seller"] == 1]
    k["ranked_sellers"] = int(len(sellers))
    k["problem_sellers"] = int(len(problem))
    k["problem_sellers_share_of_orders"] = float(problem["delivered_orders"].sum() / len(dlv))
    k["problem_sellers_share_of_late"] = float(problem["late_orders"].sum() / k["late_orders"])
    k["min_seller_orders"] = MIN_SELLER_ORDERS

    # --- geography ----------------------------------------------------------- #
    states = sql["03_state_scorecard"]
    k["worst_states"] = states.head(3).set_index("state")["late_rate"].to_dict()
    k["best_states"] = states.tail(3).set_index("state")["late_rate"].to_dict()

    # --- retention ----------------------------------------------------------- #
    rep = repeat_purchase_by_experience(fct)
    k["repeat_window_days"] = REPEAT_WINDOW_DAYS
    k["repeat_rate_overall"] = float(
        rep["successes"].sum() / rep["n"].sum()
    )
    k["repeat_rate_on_time"] = float(rep.loc["On time", "rate"])
    k["repeat_rate_late"] = float(rep.loc["Late", "rate"])
    z, p = two_proportion_ztest(
        int(rep.loc["Late", "successes"]), int(rep.loc["Late", "n"]),
        int(rep.loc["On time", "successes"]), int(rep.loc["On time", "n"]),
    )
    k["repeat_ztest"] = {"z": z, "p_value": p}
    k["one_time_customer_share"] = float(
        (win.groupby("customer_unique_id")["order_id"].nunique() == 1).mean()
    )

    # --- category ------------------------------------------------------------ #
    cats = sql["05_category_performance"]
    k["top_categories_revenue_share"] = cats.head(5).set_index("category")["revenue_share"].to_dict()
    return k
