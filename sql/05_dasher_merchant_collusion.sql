-- =============================================================================
-- 05_dasher_merchant_collusion.sql
-- Purpose: 3-Sided Marketplace Collusion Detection (Dasher <-> Merchant Pairs)
-- Pattern: Concentrated late-night high-value round-dollar pairs w/ high CBs
-- =============================================================================

SELECT
    t.merchant_id,
    m.merchant_name,
    m.category,
    t.dasher_id,
    d.rating AS dasher_rating,
    t.city,
    COUNT(*) AS shared_orders,
    SUM(CASE WHEN CAST(substr(t.txn_ts, 12, 2) AS INTEGER) IN (22, 23, 0, 1, 2, 3) THEN 1 ELSE 0 END) AS late_night_orders,
    ROUND(AVG(t.amount), 2) AS avg_order_usd,
    ROUND(SUM(t.amount), 2) AS pair_gmv_usd,
    SUM(t.is_chargeback) AS pair_chargebacks,
    ROUND(
        100.0 * SUM(t.is_chargeback) /
        NULLIF(SUM(CASE WHEN t.auth_status = 'approved' THEN 1 ELSE 0 END), 0),
        1
    ) AS cb_rate_pct,
    ROUND(AVG(t.risk_score), 1) AS avg_risk_score
FROM transactions t
JOIN merchants m ON m.merchant_id = t.merchant_id
JOIN dashers d ON d.dasher_id = t.dasher_id
GROUP BY t.merchant_id, m.merchant_name, m.category, t.dasher_id, d.rating, t.city
HAVING COUNT(*) >= 5
   AND (AVG(t.amount) >= 80 OR SUM(t.is_chargeback) >= 2)
ORDER BY pair_chargebacks DESC, pair_gmv_usd DESC
LIMIT 25;
