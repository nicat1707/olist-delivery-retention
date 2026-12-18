# 📦 Late Deliveries & Customer Experience: Olist E-Commerce Analysis

> **When an order misses its promised date, the share of negative reviews jumps from 9% to 62%.** This project traces where those late deliveries come from (which months, which regions, which link in the delivery chain) and turns the findings into five concrete actions.

![Python](https://img.shields.io/badge/Python-3.11%2B-blue) ![pandas](https://img.shields.io/badge/pandas-2.2%2B-150458) ![SQLite](https://img.shields.io/badge/SQL-SQLite-003B57) ![Tests](https://img.shields.io/badge/tests-pytest-green)

---

## 🧭 Business problem

[Olist](https://olist.com) is a Brazilian marketplace that connects small sellers to customers across the country. Reviews drive seller ranking and new-customer trust, so a bad delivery experience hurts more than one sale. The analysis answers four questions:

1. How reliable is delivery, and how much does a late order change the review?
2. **When** do late deliveries happen?
3. **Where**, and **who** causes them: the seller or the carrier?
4. Do late first orders stop customers from coming back?

## 📊 Key insights

| | Finding |
|---|---|
| ⭐ | Late orders get **62.4% negative reviews vs 9.2%** for on-time orders (6.7x). They are 6.8% of deliveries but cause **33% of all negative reviews**. |
| 📅 | Late rates hit **19% in March 2018** (vs 4.5% in normal months). Carrier transit grew by 4 days while seller handling barely moved, which points to a **carrier capacity problem**. |
| 🗺️ | **Rio de Janeiro** has 13% of orders but **23% of late orders**. North-east states are late 3-5x as often as São Paulo, despite longer promised delivery times. |
| 🏪 | When a seller misses the carrier hand-off deadline, the order is **3.9x more likely to arrive late** (21.1% vs 5.4%). |
| 🔁 | Only ~3% of customers buy again, and a late first order makes **no statistically significant difference** (p = 0.17). Retention is a separate, structural problem. |

**Top recommendation:** enforce the seller hand-off deadline (alerts and ranking penalties). If missed hand-offs were late at the normal rate, that alone would mean **~1,350 fewer late orders (21% of all late orders) and ~700 fewer negative reviews**.

➡️ Full write-up with all 5 recommendations: [`reports/business_insights.md`](reports/business_insights.md)

## 🖼️ Visual preview

<!-- Swap in the charts you want on the front page; all 10 live in visuals/ -->
| | |
|---|---|
| ![Negative reviews by delay](visuals/02_negative_reviews_by_delay.png) | ![Late rate by month](visuals/03_late_rate_by_month.png) |
| ![Delivery stage days](visuals/04_delivery_stage_days.png) | ![State x month heatmap](visuals/05_late_rate_state_month_heatmap.png) |
| ![Seller hand-off effect](visuals/07_seller_handoff_effect.png) | ![Repeat purchase](visuals/08_repeat_purchase_by_first_order.png) |

## 🔬 Methodology

```
Raw CSVs (7 tables) ──► Cleaning + quality log ──► Feature engineering ──► SQLite ──► SQL KPIs ──► Stats tests ──► Charts & report
```

1. **Data cleaning** ([`src/cleaning.py`](src/cleaning.py)). Every fix is logged to [`reports/data_quality_report.md`](reports/data_quality_report.md):
   - restored ~24k ZIP codes that had lost their leading zero (`01310` read as `1310`)
   - repaired impossible timestamps (carrier pick-up before purchase, delivery before pick-up)
   - de-duplicated 547 orders with several reviews (kept the latest answered)
   - flagged price outliers with a log-IQR rule instead of deleting real high-value items
   - fixed misspelt source columns, translated categories, imputed product dimensions by category median
   - checked referential integrity across all tables
2. **Feature engineering** ([`src/features.py`](src/features.py)). An order-level fact table with promised vs actual delivery days, delay buckets, a late flag, a **seller hand-off deadline flag**, time per delivery stage (seller vs carrier), basket value, freight share, review outcome and purchase sequence per customer.
3. **SQL layer** ([`sql/`](sql)). KPIs are written as plain SQL against SQLite (CTEs, window functions such as `RANK() OVER`, conditional aggregation), so anyone can reproduce them.
4. **KPIs and statistics** ([`src/kpis.py`](src/kpis.py)). Two-proportion z-tests and 95% Wilson confidence intervals, so every claim is checked against chance. Repeat purchase uses a 180-day window and only counts customers who have had the full window (**right-censoring** handled).
5. **Storytelling** ([`notebooks/`](notebooks/olist_delivery_analysis.ipynb)). Every chart title states the finding, and the subtitle states the metric.

## 🛠️ Tech stack

**Python** (pandas, NumPy) · **SQL** (SQLite via `sqlite3`) · **matplotlib & seaborn** · **Jupyter** · **pytest**

## 📁 Project structure

```
olist-delivery-retention/
├── data/
│   ├── raw/                  # source CSVs (downloaded, git-ignored)
│   ├── processed/            # fct_orders.csv, dim_customers.csv (generated)
│   └── olist.db              # SQLite database (generated)
├── notebooks/
│   └── olist_delivery_analysis.ipynb   # the analysis story
├── sql/                      # KPI queries (monthly, delay vs review, state, seller, category)
├── src/
│   ├── config.py             # paths and analysis parameters
│   ├── download_data.py      # fetches the dataset
│   ├── load_data.py          # raw loading
│   ├── cleaning.py           # cleaning + data-quality log
│   ├── features.py           # order fact table, customer table
│   ├── database.py           # SQLite build + query runner
│   ├── kpis.py               # headline KPIs + statistical tests
│   ├── visualize.py          # all charts
│   └── run_pipeline.py       # end-to-end runner
├── tests/                    # pytest unit tests
├── visuals/                  # 10 charts (PNG)
├── reports/
│   ├── business_insights.md  # findings + recommendations
│   ├── data_quality_report.md
│   ├── kpis.json             # every headline number
│   └── sql_outputs/          # query results as CSV
├── requirements.txt
└── README.md
```

## 🚀 Setup & usage

```bash
# 1. Clone and enter the project
git clone https://github.com/<your-username>/olist-delivery-retention.git
cd olist-delivery-retention

# 2. Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Download the data (~64 MB, from Olist's public GitHub repo)
python -m src.download_data

# 5. Run the full pipeline (~15 seconds)
python -m src.run_pipeline

# 6. Explore the story notebook
jupyter lab notebooks/olist_delivery_analysis.ipynb

# Optional: run the tests
pytest -q
```

> Prefer Kaggle? Download [olistbr/brazilian-ecommerce](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) and unzip the CSVs into `data/raw/`.

## ⚠️ Limitations

- Findings are correlational. A next step is a regression that controls for region, category and price.
- "Late" means delivered after Olist's estimated date, compared by calendar day.
- The most recent months are right-censored (the slowest parcels may not have been delivered by the time the data was extracted).

## 🔭 Next steps

- NLP on the ~41k written review comments to measure delivery complaints
- A late-delivery prediction model at checkout
- Interactive dashboard (Streamlit or Power BI)

## 📄 Data & license

Data: [Olist Brazilian E-Commerce Public Dataset](https://github.com/olist/work-at-olist-data), published by Olist under the MIT License (also on [Kaggle](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)). Customer and seller identifiers in the source data are anonymized hashes.

## 👤 Author

**Your Name**: Computer Engineering student · [LinkedIn](https://linkedin.com/in/your-profile) · [GitHub](https://github.com/your-username)
