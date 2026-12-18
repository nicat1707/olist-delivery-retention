-- Delivery scorecard by customer state, ranked by late-delivery rate.
-- :min_orders keeps tiny states from topping the ranking by chance.
WITH state_stats AS (
    SELECT
        customer_state                              AS state,
        COUNT(*)                                    AS delivered_orders,
        AVG(is_late)                                AS late_rate,
        AVG(promised_days)                          AS avg_promised_days,
        AVG(actual_days)                            AS avg_actual_days,
        AVG(review_score)                           AS avg_review_score,
        AVG(freight_ratio)                          AS avg_freight_ratio
    FROM fct_orders
    WHERE is_delivered = 1
      AND in_analysis_window = 1
    GROUP BY customer_state
)
SELECT
    state,
    delivered_orders,
    ROUND(late_rate, 4)                             AS late_rate,
    ROUND(avg_promised_days, 1)                     AS avg_promised_days,
    ROUND(avg_actual_days, 1)                       AS avg_actual_days,
    ROUND(avg_promised_days - avg_actual_days, 1)   AS avg_buffer_days,
    ROUND(avg_review_score, 2)                      AS avg_review_score,
    ROUND(avg_freight_ratio, 3)                     AS avg_freight_ratio,
    RANK() OVER (ORDER BY late_rate DESC)           AS late_rank
FROM state_stats
WHERE delivered_orders >= :min_orders
ORDER BY late_rank;
