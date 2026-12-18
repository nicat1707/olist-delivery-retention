-- Revenue and delivery experience by product category (delivered orders, item level).
WITH item_level AS (
    SELECT
        p.category,
        i.order_id,
        i.price,
        i.freight_value,
        f.is_late,
        f.review_score
    FROM items      AS i
    JOIN products   AS p ON p.product_id = i.product_id
    JOIN fct_orders AS f ON f.order_id   = i.order_id
    WHERE f.is_delivered = 1
      AND f.in_analysis_window = 1
),
total AS (
    SELECT SUM(price) AS total_revenue FROM item_level
)
SELECT
    category,
    COUNT(DISTINCT order_id)                                  AS orders,
    ROUND(SUM(price), 2)                                      AS revenue,
    ROUND(SUM(price) / MAX(total.total_revenue), 4)           AS revenue_share,
    ROUND(AVG(price), 2)                                      AS avg_item_price,
    ROUND(SUM(freight_value) / SUM(price + freight_value), 3) AS freight_share,
    ROUND(AVG(is_late), 4)                                    AS late_rate,
    ROUND(AVG(review_score), 2)                               AS avg_review_score
FROM item_level, total
GROUP BY category
ORDER BY revenue DESC;
