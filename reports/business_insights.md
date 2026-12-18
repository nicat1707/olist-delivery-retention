# Business Insights: Late Deliveries & Customer Experience at Olist

**Scope:** 99,092 orders from 95,774 customers, Jan 2017 - Aug 2018 (R$15.7M GMV, average order R$160).
**Data:** Olist Brazilian E-Commerce public dataset (7 related tables).
**Every number below comes from `reports/kpis.json` and `reports/sql_outputs/`, which the pipeline regenerates.**

---

## Executive summary

Olist delivers most orders well ahead of its promise: the median order is promised in 24 days, arrives in 10, and lands 12 days early. But **6.8% of delivered orders (6,531) arrive late, and those orders cause one third of all negative reviews.** The late orders are concentrated, which makes them fixable. They cluster in three peak months, in Rio de Janeiro and the North-east, and in orders where the seller missed the carrier hand-off deadline.

Late deliveries do **not** measurably reduce repeat purchases. Retention is low across the board (97% of customers buy only once). So the cost of late delivery shows up in **reviews**, which drive seller ranking and new-customer trust, and that is where the business case lies.

| KPI | Value |
|---|---|
| Late-delivery rate | **6.8%** (median late order: 7 days late) |
| Negative reviews (1-2 stars), on-time orders | **9.2%** |
| Negative reviews, late orders | **62.4%** (6.7x higher) |
| Share of all negative reviews caused by late orders | **33%** |
| Late rate when the seller misses the hand-off deadline | **21.1%** vs 5.4% when met (3.9x) |
| Late rate in the 3 worst months vs the rest | **15.1%** vs 4.5% |
| 180-day repeat-purchase rate | **3.2%** (on time) vs **2.8%** (late), difference not significant (p = 0.17) |

---

## Key findings

### 1. Customers judge the promise, not the speed
How early an on-time order arrives barely matters: 9% of reviews are negative for orders 10+ days early and 11% for orders 0-4 days early. **Once the promised date passes, negative reviews triple (32% at 1-3 days late) and pass two thirds after 4 days late (68-80%).** Average review falls from 4.29 to 2.27 stars.

*Business meaning:* the delivery date shown at checkout is a contract with the customer. Missing it costs more than shaving days off an on-time delivery gains.

### 2. Late deliveries spike in a few months, and the carrier is the bottleneck
Late rates were 15.1% in Nov 2017, Feb 2018 and Mar 2018, against 4.5% in the other months. The peak was **19% in March 2018**. In those months **carrier transit grew from 8.5 to 12.4 days, while seller handling moved only from 2.6 to 3.3 days.** Order volume in Feb-Mar 2018 was in line with surrounding months, which points to a carrier capacity or backlog problem rather than a demand surge. These three months alone account for about **2,200 excess late orders (34% of all late orders).**

### 3. Geography: Rio de Janeiro and the North-east carry most of the risk
* **Rio de Janeiro (RJ)** has 12.8% of delivered orders but **22.9% of late orders**. Its late rate stayed in double digits from Nov 2017 to Mar 2018 and peaked at 34%.
* North-east states are late 3-5x as often as SP, MG and PR (AL 21.5%, MA 17.5%, SE 15.4% vs SP 4.5%), **even though they are already promised 6-11 more days.** Their buffer between promise and actual delivery is also the thinnest (about 9-11 days vs 13 in MG and PR).

### 4. Sellers: the hand-off deadline is a strong, controllable signal
8.9% of orders were handed to the carrier after Olist's shipping deadline. Those orders are late **21.1% of the time, versus 5.4%** when the deadline is met. Missed hand-offs explain **28% of late orders**. A small group of 27 "problem sellers" (late at least 2x the platform rate, with 50+ orders) take 4.7 days to hand off versus 2.6 for other sellers. They average 3.79 stars versus 4.19.

### 5. Retention is a separate problem
Only 3.2% of customers whose first order arrived on time bought again within 180 days, against 2.8% after a late first order. **The difference is not statistically significant** (two-proportion z-test, p = 0.17, n = 56,167 first orders). With 97% of customers buying once, Olist's retention problem is structural (marketplace, one-off purchases) and cannot be blamed on delivery.

---

## Recommendations

| # | Action | Why | Estimated impact | Owner | KPI to track |
|---|---|---|---|---|---|
| 1 | **Enforce the seller hand-off SLA.** Send an automated alert 24h before the shipping deadline. Downrank sellers with repeated misses and coach the 27 problem sellers. | Missing the deadline means 3.9x the late rate | If missed hand-offs were late at the normal rate: **~1,350 fewer late orders (21% of all late) and ~700 fewer negative reviews** over the period | Seller ops | Hand-off miss rate (8.9% now) |
| 2 | **Book carrier capacity ahead of known peaks** (Black Friday, Jan-Mar backlog), and add a backup carrier for RJ. | Carrier transit +4 days in peak months; RJ = 23% of late orders | Bringing peak months to the normal rate removes up to **~2,200 late orders (34%)** | Logistics | Peak-month late rate (15.1% now); RJ late rate |
| 3 | **Set delivery promises by route** instead of one blanket buffer. Keep or widen the buffer for North-east routes; test tighter promises where delivery is reliable (SP and the South). | NE is late up to 5x as often despite longer promises; SP orders land 11 days early on average | Fewer broken promises in the NE; a faster promise in SP may lift conversion (**validate with an A/B test**) | Product / Data | Late rate by state; checkout conversion |
| 4 | **Message customers before a delay hits.** When tracking shows an order will miss its date, send a heads-up and a small voucher. | Negative reviews jump from 9% to 62% once late; the surprise is what customers punish | Hypothesis: cuts negative reviews on late orders. **Test against a control group** | CX | Negative review rate on late orders (62.4% now) |
| 5 | **Treat retention as its own project** (loyalty, cross-sell, re-engagement), not as a delivery fix. | 97% buy once; delivery has no significant effect on repeat buying | Prevents spending on "win-back the late customers" campaigns the data doesn't support | Marketing | 180-day repeat rate (3.2% now) |

---

## Caveats & next steps
* **Correlation, not causation.** Late orders may differ in other ways (product type, region) that also affect reviews. A next step is a logistic regression of negative reviews on lateness, controlling for state, category, price and freight share.
* **"Late" is measured by calendar day** against Olist's estimate. Customer expectations might be set by other cues as well.
* **Recent months are right-censored:** the slowest Aug 2018 parcels may not have been delivered by the time the data was extracted.
* **Repeat purchase** uses `customer_unique_id`. Customers who returned with a different email would be undercounted.
* **Next analysis ideas:** NLP on the 41k written review comments to quantify delivery complaints; a model that predicts late orders at checkout; seller-level survival analysis.
