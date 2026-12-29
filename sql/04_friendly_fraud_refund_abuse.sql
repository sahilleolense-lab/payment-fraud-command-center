-- =============================================================================
-- 04_friendly_fraud_refund_abuse.sql
-- Purpose: Repeat Friendly Fraud, Refund Abuse & First-Party Dispute Detection
-- Audience: Consumer Risk Policy & Credits/Refunds Operations
-- =============================================================================

SELECT
    t.consumer_id,
    c.home_city || ', ' || c.home_state AS market,
    c.account_tenure_days,
    c.trust_tier,
    COUNT(*) AS total_orders,
    SUM(CASE WHEN t.auth_status = 'approved' THEN 1 ELSE 0 END) AS approved_orders,
    SUM(t.is_refunded) AS refund_count,
    SUM(t.is_chargeback) AS chargeback_count,
    ROUND(
        100.0 * (SUM(t.is_refunded) + SUM(t.is_chargeback)) /
        NULLIF(SUM(CASE WHEN t.auth_status = 'approved' THEN 1 ELSE 0 END), 0),
        1
    ) AS dispute_ratio_pct,
    ROUND(SUM(CASE WHEN t.is_refunded = 1 OR t.is_chargeback = 1 THEN t.amount ELSE 0 END), 2) AS net_disputed_usd,
    ROUND(SUM(CASE WHEN t.auth_status = 'approved' THEN t.amount ELSE 0 END), 2) AS approved_gmv_usd
FROM transactions t
JOIN consumers c ON c.consumer_id = t.consumer_id
GROUP BY t.consumer_id, c.home_city, c.home_state, c.account_tenure_days, c.trust_tier
HAVING (SUM(t.is_refunded) + SUM(t.is_chargeback)) >= 3
ORDER BY net_disputed_usd DESC, dispute_ratio_pct DESC
LIMIT 25;
