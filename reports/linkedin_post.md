📦 One late delivery = a 6.7x higher chance of a bad review.

I analyzed 99,000 real orders from Olist, a Brazilian e-commerce marketplace, to answer one question: what do late deliveries actually cost, and where do they come from?

What I found:
⭐ On-time orders get 9% negative reviews. Late orders get 62%. Late orders are just 6.8% of deliveries but cause 1 in 3 bad reviews.
📅 Late rates hit 19% in March 2018. Carrier transit grew by 4 days while sellers stayed on schedule, so the bottleneck was carrier capacity.
🗺️ Rio de Janeiro has 13% of orders but 23% of late ones.
🏪 When a seller misses the carrier hand-off deadline, the order is 3.9x more likely to arrive late.
🔁 The surprise: late deliveries did NOT measurably reduce repeat purchases (p = 0.17). Only ~3% of customers buy again either way, so retention needs its own strategy.

💡 Top recommendation: enforce the seller hand-off deadline. If missed hand-offs were late at the normal rate, that alone would mean ~1,350 fewer late orders and ~700 fewer negative reviews.

🛠️ How I built it:
• Python (pandas, NumPy) for cleaning 7 related tables, with every fix logged in a data-quality report
• SQL (SQLite) for KPIs: CTEs, window functions, seller and state scorecards
• Statistical tests (z-tests, confidence intervals) so every claim is checked against chance
• matplotlib and seaborn charts where each title states the finding

The lesson that stuck with me: a null result is still a result. Showing that delivery doesn't drive retention keeps a business from funding the wrong fix.

Full code, notebook and report 👇
🔗 [GitHub link]

#DataAnalytics #Python #SQL #DataScience #Ecommerce #DataVisualization #BusinessIntelligence #Pandas #PortfolioProject #ComputerEngineering
