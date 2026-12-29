-- =============================================================================
-- 07_payment_method_and_cohort_risk.sql
-- Purpose: Authorization, Fraud bps & Chargeback Risk by Payment Method
-- Supports checkout payment-mix experiments & step-up optimization
-- =============================================================================

SELECT
    payment_method,
    COUNT(*) AS attempts,
    ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM transactions), 1) AS share_of_attempts_pct,
    ROUND(SUM(CASE WHEN auth_status = 'approved' THEN amount ELSE 0 END), 2) AS approved_gmv,
    ROUND(100.0 * SUM(CASE WHEN auth_status = 'approved' THEN 1 ELSE 0 END) / NULLIF(COUNT(*), 0), 2) AS approval_rate_pct,
    ROUND(SUM(CASE WHEN is_fraud_ground_truth = 1 AND auth_status = 'approved' THEN amount ELSE 0 END), 2) AS fraud_loss_usd,
    ROUND(
        10000.0 * SUM(CASE WHEN is_fraud_ground_truth = 1 AND auth_status = 'approved' THEN amount ELSE 0 END) /
        NULLIF(SUM(CASE WHEN auth_status = 'approved' THEN amount ELSE 0 END), 0),
        1
    ) AS fraud_loss_bps,
    SUM(is_chargeback) AS chargebacks,
    ROUND(
        100.0 * SUM(is_chargeback) /
        NULLIF(SUM(CASE WHEN auth_status = 'approved' THEN 1 ELSE 0 END), 0),
        3
    ) AS chargeback_rate_pct
FROM transactions
GROUP BY payment_method
ORDER BY approved_gmv DESC;
