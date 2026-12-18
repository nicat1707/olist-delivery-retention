-- How review scores change with delivery delay (delivered orders with a review).
SELECT
    delay_bucket,
    MIN(delay_days)                                   AS min_delay_days,
    COUNT(*)                                          AS orders,
    ROUND(AVG(review_score), 3)                       AS avg_review_score,
    ROUND(AVG(is_negative_review), 4)                 AS negative_review_rate,
    ROUND(AVG(CASE WHEN review_score = 1 THEN 1.0 ELSE 0 END), 4) AS one_star_rate,
    ROUND(AVG(CASE WHEN review_score = 5 THEN 1.0 ELSE 0 END), 4) AS five_star_rate
FROM fct_orders
WHERE is_delivered = 1
  AND in_analysis_window = 1
  AND review_score IS NOT NULL
GROUP BY delay_bucket
ORDER BY min_delay_days;
