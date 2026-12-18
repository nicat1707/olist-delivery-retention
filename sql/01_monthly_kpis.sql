-- Monthly business KPIs (full months only).
-- GMV = merchandise value + freight of all non-cancelled orders.
-- Delivery and review KPIs use delivered orders only.
SELECT
    substr(purchase_month, 1, 7)                                   AS month,
    COUNT(*)                                                       AS orders,
    COUNT(DISTINCT customer_unique_id)                             AS customers,
    ROUND(SUM(CASE WHEN order_status NOT IN ('canceled', 'unavailable')
                   THEN order_value END), 2)                       AS gmv,
    ROUND(AVG(CASE WHEN order_status NOT IN ('canceled', 'unavailable')
                   THEN order_value END), 2)                       AS avg_order_value,
    ROUND(AVG(CASE WHEN is_delivered = 1 THEN is_late END), 4)     AS late_rate,
    ROUND(AVG(CASE WHEN is_delivered = 1 THEN review_score END), 3) AS avg_review_score,
    ROUND(AVG(CASE WHEN is_delivered = 1 THEN is_negative_review END), 4) AS negative_review_rate
FROM fct_orders
WHERE in_analysis_window = 1
GROUP BY month
ORDER BY month;
