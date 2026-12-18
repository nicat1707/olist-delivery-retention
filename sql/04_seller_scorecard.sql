-- Seller scorecard: who causes late deliveries, and how much volume they carry.
-- Uses each order's main seller (the highest-priced item's seller).
WITH seller_stats AS (
    SELECT
        f.main_seller_id                            AS seller_id,
        s.seller_state,
        COUNT(*)                                    AS delivered_orders,
        SUM(f.is_late)                              AS late_orders,
        AVG(f.is_late)                              AS late_rate,
        AVG(f.seller_missed_handoff)                AS missed_handoff_rate,
        AVG(f.seller_handling_days)                 AS avg_handling_days,
        AVG(f.review_score)                         AS avg_review_score,
        SUM(f.order_value)                          AS gmv
    FROM fct_orders AS f
    JOIN sellers    AS s ON s.seller_id = f.main_seller_id
    WHERE f.is_delivered = 1
      AND f.in_analysis_window = 1
    GROUP BY f.main_seller_id, s.seller_state
),
platform AS (
    SELECT AVG(is_late) AS platform_late_rate
    FROM fct_orders
    WHERE is_delivered = 1
      AND in_analysis_window = 1
)
SELECT
    seller_id,
    seller_state,
    delivered_orders,
    late_orders,
    ROUND(late_rate, 4)                             AS late_rate,
    ROUND(missed_handoff_rate, 4)                   AS missed_handoff_rate,
    ROUND(avg_handling_days, 2)                     AS avg_handling_days,
    ROUND(avg_review_score, 2)                      AS avg_review_score,
    ROUND(gmv, 2)                                   AS gmv,
    CASE WHEN late_rate >= 2 * platform_late_rate THEN 1 ELSE 0 END AS is_problem_seller,
    RANK() OVER (ORDER BY late_orders DESC)         AS late_orders_rank
FROM seller_stats, platform
WHERE delivered_orders >= :min_orders
ORDER BY late_orders DESC;
