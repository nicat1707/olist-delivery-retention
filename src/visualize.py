"""Publication-quality charts for the analysis.

Design rules applied to every chart:
* The title states the finding; the subtitle states what is measured.
* One y-axis per chart (no dual axes); recessive grid; no chart junk.
* Colour carries meaning: blue = on time / baseline, orange = late / problem.
  Both colours are colour-blind distinguishable.
* Values are labelled directly where it helps, so the PNG reads without a table.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # render to files; no display needed

import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import LinearSegmentedColormap

from src.config import MIN_STATE_ORDERS, VISUALS_DIR

# --------------------------------------------------------------------------- #
# Palette & style
# --------------------------------------------------------------------------- #
BLUE = "#257de0"      # on time / baseline / single series
ORANGE = "#f47230"    # late / problem / highlight
INK = "#191919"
INK_2 = "#666666"
GRID = "#e7e7e7"
AXIS = "#c2c2c2"
SEQ_BLUES = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]

FIG_SIZE = (11, 6)
DPI = 150


def set_style() -> None:
    """Apply one consistent look to every chart."""
    plt.rcParams.update({
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "axes.edgecolor": AXIS,
        "axes.linewidth": 1,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.spines.left": False,
        "axes.grid": True,
        "axes.grid.axis": "y",
        "grid.color": GRID,
        "grid.linewidth": 1,
        "axes.axisbelow": True,
        "axes.labelcolor": INK_2,
        "axes.labelsize": 11,
        "xtick.color": INK_2,
        "ytick.color": INK_2,
        "xtick.labelsize": 10,
        "ytick.labelsize": 10,
        "ytick.left": False,
        "font.family": "DejaVu Sans",
        "legend.frameon": False,
        "legend.fontsize": 10,
        "savefig.bbox": "tight",
        "savefig.pad_inches": 0.3,
    })


def _titles(fig: plt.Figure, title: str, subtitle: str) -> None:
    """Title + subtitle at a fixed distance (in inches) above the plot."""
    h = fig.get_figheight()
    fig.suptitle(title, x=0.02, y=1 - 0.25 / h, ha="left", va="top",
                 fontsize=16, fontweight="bold", color=INK)
    fig.text(0.02, 1 - 0.68 / h, subtitle, ha="left", va="top", fontsize=11, color=INK_2)
    fig.subplots_adjust(top=1 - 1.25 / h)


def _source(fig: plt.Figure, note: str = "") -> None:
    text = "Source: Olist Brazilian E-Commerce public dataset"
    if note:
        text += f"  |  {note}"
    fig.text(0.02, -0.02, text, ha="left", fontsize=8.5, color=INK_2)


def _save(fig: plt.Figure, name: str, out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{name}.png"
    fig.savefig(path, dpi=DPI)
    plt.close(fig)
    return path


def _pct_axis(ax: plt.Axes, axis: str = "y", decimals: int = 0) -> None:
    fmt = mtick.PercentFormatter(1.0, decimals=decimals)
    (ax.yaxis if axis == "y" else ax.xaxis).set_major_formatter(fmt)


def _month_axis(ax: plt.Axes, months: pd.Series) -> None:
    ticks = months[::3]
    ax.set_xticks(ticks)
    ax.set_xticklabels([f"{m:%b}\n{m:%Y}" if m.month == 1 or i == 0 else f"{m:%b}"
                        for i, m in enumerate(ticks)])


def _ref_line(ax, value: float, label: str, horizontal: bool = True) -> None:
    """Dashed reference line in secondary ink, labelled with its name and value."""
    if horizontal:
        ax.axhline(value, color=INK_2, lw=1.5, ls=(0, (6, 4)), zorder=1)
        ax.annotate(label, xy=(1, value), xycoords=("axes fraction", "data"),
                    xytext=(-4, 5), textcoords="offset points",
                    ha="right", va="bottom", fontsize=9.5, color=INK_2)
    else:
        ax.axvline(value, color=INK_2, lw=1.5, ls=(0, (6, 4)), zorder=1)
        ax.annotate(label, xy=(value, 1), xycoords=("data", "axes fraction"),
                    xytext=(5, -4), textcoords="offset points",
                    ha="left", va="top", fontsize=9.5, color=INK_2)


# --------------------------------------------------------------------------- #
# Charts
# --------------------------------------------------------------------------- #
def plot_monthly_orders(monthly: pd.DataFrame, out_dir: Path) -> Path:
    m = monthly.assign(month=pd.to_datetime(monthly["month"]))
    fig, ax = plt.subplots(figsize=FIG_SIZE)
    ax.plot(m["month"], m["orders"], color=BLUE, lw=2, solid_capstyle="round")
    ax.fill_between(m["month"], m["orders"], color=BLUE, alpha=0.10, lw=0)

    peak = m.loc[m["orders"].idxmax()]
    ax.scatter(peak["month"], peak["orders"], s=60, color=BLUE, edgecolor="white", lw=2, zorder=3)
    ax.annotate(f"{peak['month']:%b %Y}: {peak['orders']:,.0f} orders\n(Black Friday)",
                xy=(peak["month"], peak["orders"]), xytext=(-12, 8), textcoords="offset points",
                ha="right", fontsize=10, color=INK)
    last = m.iloc[-1]
    ax.annotate(f"{last['orders']:,.0f}", xy=(last["month"], last["orders"]),
                xytext=(6, 0), textcoords="offset points", va="center", fontsize=10, color=INK)

    ax.set_ylim(0, m["orders"].max() * 1.18)
    ax.yaxis.set_major_formatter(mtick.StrMethodFormatter("{x:,.0f}"))
    ax.set_ylabel("Orders per month")
    _month_axis(ax, m["month"])
    first, last_full = m.iloc[0]["orders"], m.iloc[-1]["orders"]
    _titles(fig, f"Order volume grew {last_full / first:.0f}x in 20 months, then levelled off in 2018",
            "Orders placed per month, Jan 2017 - Aug 2018")
    _source(fig)
    return _save(fig, "01_monthly_orders", out_dir)


def plot_review_by_delay(buckets: pd.DataFrame, out_dir: Path) -> Path:
    b = buckets.copy()
    is_late = b["min_delay_days"] > 0
    colors = np.where(is_late, ORANGE, BLUE)

    fig, ax = plt.subplots(figsize=FIG_SIZE)
    bars = ax.bar(b["delay_bucket"], b["negative_review_rate"], color=colors, width=0.55)
    for bar, rate in zip(bars, b["negative_review_rate"]):
        ax.annotate(f"{rate:.0%}", xy=(bar.get_x() + bar.get_width() / 2, rate),
                    xytext=(0, 4), textcoords="offset points", ha="center",
                    fontsize=10.5, color=INK, fontweight="bold")
    # Divider between early and late deliveries.
    split = int(np.argmax(is_late.to_numpy())) - 0.5
    ax.axvline(split, color=AXIS, lw=1)
    ax.text(split - 0.1, 0.93, "Delivered by the promised date", ha="right",
            transform=ax.get_xaxis_transform(), fontsize=10, color=INK_2)
    ax.text(split + 0.1, 0.93, "Delivered late", ha="left",
            transform=ax.get_xaxis_transform(), fontsize=10, color=INK_2)

    ax.set_ylim(0, 1)
    _pct_axis(ax)
    ax.set_ylabel("Share of reviews with 1 or 2 stars")
    ax.set_xlabel("Delivery date vs. promised date")
    ax.tick_params(axis="x", length=0)
    _titles(fig, "Once an order is late, bad reviews jump from ~10% to as much as 80%",
            "Negative review rate (1-2 stars) by how early or late the order arrived")
    n = int(b["orders"].sum())
    _source(fig, f"{n:,} delivered orders with a review")
    return _save(fig, "02_negative_reviews_by_delay", out_dir)


def plot_monthly_late_rate(monthly: pd.DataFrame, overall: float, out_dir: Path) -> Path:
    m = monthly.assign(month=pd.to_datetime(monthly["month"]))
    fig, ax = plt.subplots(figsize=FIG_SIZE)
    ax.plot(m["month"], m["late_rate"], color=ORANGE, lw=2, marker="o", ms=6,
            mec="white", mew=2, solid_capstyle="round")
    _ref_line(ax, overall, f"Period average {overall:.1%}")

    top2 = m.nlargest(2, "late_rate").sort_values("month")
    for (_, row), (dx, ha) in zip(top2.iterrows(), [(-10, "right"), (10, "left")]):
        ax.annotate(f"{row['month']:%b %Y}: {row['late_rate']:.0%}",
                    xy=(row["month"], row["late_rate"]), xytext=(dx, 2),
                    textcoords="offset points", ha=ha, fontsize=10, color=INK)
    nov = m[m["month"] == "2017-11-01"].iloc[0]
    ax.annotate(f"Black Friday\n{nov['late_rate']:.0%}", xy=(nov["month"], nov["late_rate"]),
                xytext=(-10, 6), textcoords="offset points", ha="right", fontsize=10, color=INK)

    ax.set_ylim(0, m["late_rate"].max() * 1.2)
    _pct_axis(ax)
    ax.set_ylabel("Share of delivered orders that arrived late")
    _month_axis(ax, m["month"])
    _titles(fig, "Late deliveries jumped around Black Friday and hit 1 in 5 orders in March 2018",
            "Late-delivery rate by purchase month (delivered after the promised date)")
    _source(fig)
    return _save(fig, "03_late_rate_by_month", out_dir)


def plot_stage_durations(fct: pd.DataFrame, out_dir: Path) -> Path:
    d = fct[fct["is_delivered"] & fct["in_analysis_window"]]
    m = d.groupby("purchase_month")[["seller_handling_days", "carrier_transit_days"]].mean().reset_index()

    fig, ax = plt.subplots(figsize=FIG_SIZE)
    series = [("carrier_transit_days", "Carrier transit (pick-up to customer)", ORANGE),
              ("seller_handling_days", "Seller handling (approval to carrier pick-up)", BLUE)]
    for col, label, color in series:
        ax.plot(m["purchase_month"], m[col], color=color, lw=2, label=label, solid_capstyle="round")
        last = m.iloc[-1]
        ax.annotate(f"{last[col]:.1f} days", xy=(last["purchase_month"], last[col]),
                    xytext=(6, 0), textcoords="offset points", va="center", fontsize=10, color=INK)
    ax.axvspan(pd.Timestamp("2018-01-20"), pd.Timestamp("2018-03-12"), color=GRID, alpha=0.6, lw=0)
    ax.text(pd.Timestamp("2018-02-14"), 0.97, "Feb-Mar 2018\nspike", ha="center", va="top",
            transform=ax.get_xaxis_transform(), fontsize=9.5, color=INK_2)

    ax.set_ylim(0, m[["seller_handling_days", "carrier_transit_days"]].max().max() * 1.2)
    ax.set_ylabel("Average days")
    _month_axis(ax, m["purchase_month"])
    ax.legend(loc="upper left")
    _titles(fig, "The carrier leg, not seller handling, slowed down when late rates spiked",
            "Average days spent in each delivery stage, by purchase month")
    _source(fig, "Recent months may read low: slow parcels still in transit when the data was "
                 "extracted are not yet delivered")
    return _save(fig, "04_delivery_stage_days", out_dir)


def plot_state_month_heatmap(fct: pd.DataFrame, out_dir: Path, top_n: int = 10) -> Path:
    d = fct[fct["is_delivered"] & fct["in_analysis_window"]].copy()
    top_states = d["customer_state"].value_counts().head(top_n).index
    d = d[d["customer_state"].isin(top_states) & (d["purchase_month"] >= "2017-06-01")]
    pivot = (
        d.pivot_table(index="customer_state", columns="purchase_month", values="is_late",
                      aggfunc="mean")
        .astype(float)
        .reindex(top_states)
    )
    pivot.columns = [c.strftime("%b\n%y") for c in pivot.columns]

    cmap = LinearSegmentedColormap.from_list("seq_blue", SEQ_BLUES)
    fig, ax = plt.subplots(figsize=(12, 6.2))
    sns.heatmap(pivot, ax=ax, cmap=cmap, vmin=0, vmax=0.35, linewidths=2, linecolor="white",
                annot=True, fmt=".0%", annot_kws={"fontsize": 8.5},
                cbar_kws={"format": mtick.PercentFormatter(1.0, decimals=0),
                          "label": "Late-delivery rate", "shrink": 0.8})
    # Text colour by cell darkness so every label stays readable.
    for text, val in zip(ax.texts, pivot.to_numpy().ravel()):
        text.set_color("white" if val >= 0.18 else INK)
    ax.set_xlabel("")
    ax.set_ylabel("Customer state (top 10 by orders)")
    ax.tick_params(length=0)
    ax.grid(False)
    _titles(fig, "The spike hit every large state at once; Rio de Janeiro (RJ) was hit longest",
            "Late-delivery rate by customer state and purchase month (Jun 2017 - Aug 2018)")
    _source(fig)
    return _save(fig, "05_late_rate_state_month_heatmap", out_dir)


def plot_state_late_rate(states: pd.DataFrame, overall: float, out_dir: Path) -> Path:
    s = states.sort_values("late_rate")
    colors = np.where(s["late_rate"] >= 2 * overall, ORANGE, BLUE)
    fig, ax = plt.subplots(figsize=(11, 7.5))
    ax.barh(s["state"], s["late_rate"], color=colors, height=0.6)
    for y, (rate, n) in enumerate(zip(s["late_rate"], s["delivered_orders"])):
        ax.annotate(f"{rate:.1%}", xy=(rate, y), xytext=(4, 0), textcoords="offset points",
                    va="center", fontsize=9.5, color=INK, zorder=5,
                    bbox={"boxstyle": "square,pad=0.15", "fc": "white", "ec": "none"})
    _ref_line(ax, overall, f"National average {overall:.1%}", horizontal=False)
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", visible=True)
    _pct_axis(ax, axis="x")
    ax.set_xlim(0, s["late_rate"].max() * 1.15)
    ax.set_xlabel("Late-delivery rate")
    ax.tick_params(axis="y", length=0)
    worst = s.iloc[-1]
    sp_rate = float(s.loc[s["state"] == "SP", "late_rate"].iloc[0])
    _titles(fig, f"North-east customers wait longest: {worst['state']} gets late orders "
                 f"{worst['late_rate'] / sp_rate:.0f}x as often as SP",
            "Late-delivery rate by customer state (orange = at least double the national average)")
    _source(fig, f"States with at least {MIN_STATE_ORDERS} delivered orders")
    return _save(fig, "06_late_rate_by_state", out_dir)


def _two_bar_ci(table: pd.DataFrame, colors: list[str], ylabel: str, title: str,
                subtitle: str, name: str, out_dir: Path, note: str = "",
                footnote: str = "") -> Path:
    fig, ax = plt.subplots(figsize=(9, 6))
    x = np.arange(len(table))
    err = np.vstack([table["rate"] - table["ci_low"], table["ci_high"] - table["rate"]])
    ax.bar(x, table["rate"], color=colors, width=0.32)
    ax.errorbar(x, table["rate"], yerr=err, fmt="none", ecolor=INK_2, elinewidth=1.5, capsize=6)
    for xi, (rate, n, hi) in enumerate(zip(table["rate"], table["n"], table["ci_high"])):
        ax.annotate(f"{rate:.1%}", xy=(xi, hi), xytext=(0, 6), textcoords="offset points",
                    ha="center", fontsize=12, fontweight="bold", color=INK)
    ax.set_xticks(x)
    ax.set_xticklabels([f"{idx}\n(n = {n:,})" for idx, n in zip(table.index, table["n"])])
    ax.tick_params(axis="x", length=0)
    ymax = table["ci_high"].max() * 1.3
    ax.set_ylim(0, ymax)
    _pct_axis(ax, decimals=1 if ymax < 0.1 else 0)
    if ymax < 0.1:
        ax.yaxis.set_major_locator(mtick.MultipleLocator(0.01))
    ax.set_ylabel(ylabel)
    if note:
        ax.text(0.5, 0.95, note, transform=ax.transAxes, ha="center", va="top",
                fontsize=10.5, color=INK_2)
    _titles(fig, title, subtitle)
    _source(fig, footnote or "Error bars = 95% confidence interval")
    return _save(fig, name, out_dir)


def plot_handoff_effect(table: pd.DataFrame, out_dir: Path) -> Path:
    lift = table.loc["Missed deadline", "rate"] / table.loc["Met deadline", "rate"]
    return _two_bar_ci(
        table, [BLUE, ORANGE], "Share of orders delivered late",
        f"When sellers miss the hand-off deadline, orders are {lift:.1f}x more likely to arrive late",
        "Late-delivery rate by whether the seller handed the parcel to the carrier on time",
        "07_seller_handoff_effect", out_dir,
    )


def plot_repeat_by_experience(table: pd.DataFrame, p_value: float, window: int, out_dir: Path) -> Path:
    return _two_bar_ci(
        table, [BLUE, ORANGE], f"Customers who ordered again within {window} days",
        "Only ~3% of customers buy again, whether or not their first order was late",
        f"Repeat-purchase rate by first-order delivery experience",
        "08_repeat_purchase_by_first_order", out_dir,
        note=f"Difference not statistically significant (two-proportion z-test, p = {p_value:.2f})",
        footnote=f"First orders placed at least {window} days before the data ends  |  "
                 "error bars = 95% confidence interval",
    )


def plot_category_revenue(cats: pd.DataFrame, out_dir: Path, top_n: int = 10) -> Path:
    c = cats.head(top_n).iloc[::-1]
    fig, ax = plt.subplots(figsize=(11, 6.5))
    ax.barh(c["category"], c["revenue"], color=BLUE, height=0.6)
    for y, (rev, share) in enumerate(zip(c["revenue"], c["revenue_share"])):
        ax.annotate(f"R${rev / 1e6:.2f}M", xy=(rev, y), xytext=(4, 0),
                    textcoords="offset points", va="center", fontsize=9.5, color=INK)
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", visible=True)
    ax.xaxis.set_major_formatter(mtick.FuncFormatter(lambda v, _: "0" if v == 0 else f"R${v / 1e6:.1f}M"))
    ax.set_xlim(0, c["revenue"].max() * 1.15)
    ax.tick_params(axis="y", length=0)
    share = cats.head(top_n)["revenue_share"].sum()
    _titles(fig, f"Revenue is spread out: the top {top_n} categories make up {share:.0%} of sales",
            "Merchandise revenue by product category (excluding freight), delivered orders")
    _source(fig)
    return _save(fig, "09_revenue_by_category", out_dir)


def plot_delay_distribution(fct: pd.DataFrame, out_dir: Path) -> Path:
    d = fct[fct["is_delivered"] & fct["in_analysis_window"]]["delay_days"].clip(-45, 30)
    bins = np.arange(-45.5, 31.5, 1)
    counts, edges = np.histogram(d, bins=bins)
    centers = (edges[:-1] + edges[1:]) / 2

    fig, ax = plt.subplots(figsize=FIG_SIZE)
    ax.bar(centers, counts, width=0.85, color=np.where(centers > 0, ORANGE, BLUE))
    median = float(np.median(d))
    ax.set_ylim(0, counts.max() * 1.18)
    ax.axvline(median, color=INK_2, lw=1.5, ls=(0, (6, 4)), zorder=1)
    ax.annotate(f"Median: {abs(median):.0f} days early", xy=(median, 0.98),
                xycoords=("data", "axes fraction"), xytext=(-6, 0), textcoords="offset points",
                ha="right", va="top", fontsize=9.5, color=INK_2)
    ax.axvline(0, color=INK, lw=1)
    ax.annotate("Promised date", xy=(0, 0.6), xycoords=("data", "axes fraction"),
                xytext=(6, 0), textcoords="offset points", fontsize=10, color=INK)
    late_share = float((d > 0).mean())
    ax.annotate(f"Late: {late_share:.1%} of orders", xy=(8, counts[centers > 5].max()),
                xytext=(0, 30), textcoords="offset points", fontsize=10, color=INK)
    ax.yaxis.set_major_formatter(mtick.StrMethodFormatter("{x:,.0f}"))
    ax.set_ylabel("Delivered orders")
    ax.set_xlabel("Days delivered after the promised date (negative = early; clipped at -45 and +30)")
    _titles(fig, "Most orders arrive almost two weeks early: delivery promises are padded",
            "Distribution of delivery date minus promised date")
    _source(fig)
    return _save(fig, "10_delay_distribution", out_dir)


def make_all_charts(fct: pd.DataFrame, sql: dict, kpis: dict, tables: dict,
                    out_dir: Path = VISUALS_DIR) -> list[Path]:
    """Render every chart and return the file paths."""
    set_style()
    overall = kpis["late_rate"]
    return [
        plot_monthly_orders(sql["01_monthly_kpis"], out_dir),
        plot_review_by_delay(sql["02_delay_vs_review"], out_dir),
        plot_monthly_late_rate(sql["01_monthly_kpis"], overall, out_dir),
        plot_stage_durations(fct, out_dir),
        plot_state_month_heatmap(fct, out_dir),
        plot_state_late_rate(sql["03_state_scorecard"], overall, out_dir),
        plot_handoff_effect(tables["handoff"], out_dir),
        plot_repeat_by_experience(tables["repeat"], kpis["repeat_ztest"]["p_value"],
                                  kpis["repeat_window_days"], out_dir),
        plot_category_revenue(sql["05_category_performance"], out_dir),
        plot_delay_distribution(fct, out_dir),
    ]
