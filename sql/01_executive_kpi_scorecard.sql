-- =============================================================================
-- 01_executive_kpi_scorecard.sql
-- Purpose: Executive Weekly Payment Fraud & Authorization Scorecard
-- Audience: VP Trust & Safety, Payments Product, Finance, S&O Leadership
-- Dialect: SQLite (ANSI-compatible CTEs — easily portable to Snowflake/Postgres)
-- =============================================================================

WITH weekly_agg AS (
    SELECT
        week_start,
        COUNT(*) AS total_attempts,
        SUM(CASE WHEN auth_status = 'approved' THEN 1 ELSE 0 END) AS approved_txns,
        SUM(CASE WHEN auth_status = 'declined' THEN 1 ELSE 0 END) AS declined_txns,
        ROUND(SUM(amount), 2) AS attempted_gmv,
        ROUND(SUM(CASE WHEN auth_status = 'approved' THEN amount ELSE 0 END), 2) AS approved_gmv,
        ROUND(SUM(CASE WHEN is_fraud_ground_truth = 1 AND auth_status = 'approved' THEN amount ELSE 0 END), 2) AS fraud_loss_usd,
        ROUND(SUM(CASE WHEN is_fraud_ground_truth = 0 AND auth_status = 'declined' AND decline_reason LIKE 'fraud_rule_%' THEN amount ELSE 0 END), 2) AS fp_blocked_gmv,
        SUM(CASE WHEN is_fraud_ground_truth = 0 AND auth_status = 'declined' AND decline_reason LIKE 'fraud_rule_%' THEN 1 ELSE 0 END) AS fp_blocked_txns,
        SUM(is_chargeback) AS chargeback_count,
        ROUND(SUM(CASE WHEN is_chargeback = 1 THEN amount ELSE 0 END), 2) AS chargeback_usd,
        SUM(is_refunded) AS refund_count,
        ROUND(SUM(CASE WHEN is_refunded = 1 THEN amount ELSE 0 END), 2) AS refund_usd
    FROM transactions
    GROUP BY week_start
)
SELECT
    week_start,
    total_attempts,
    approved_txns,
    attempted_gmv,
    approved_gmv,
    ROUND(100.0 * approved_txns / NULLIF(total_attempts, 0), 2) AS approval_rate_pct,
    fraud_loss_usd,
    ROUND(10000.0 * fraud_loss_usd / NULLIF(approved_gmv, 0), 1) AS fraud_loss_bps,
    chargeback_count,
    chargeback_usd,
    ROUND(100.0 * chargeback_count / NULLIF(approved_txns, 0), 3) AS chargeback_rate_pct,
    fp_blocked_txns,
    fp_blocked_gmv,
    ROUND(100.0 * fp_blocked_txns / NULLIF(total_attempts, 0), 2) AS fp_rate_pct,
    CASE
        WHEN (100.0 * chargeback_count / NULLIF(approved_txns, 0)) >= 0.90 THEN 'BREACH (>=0.90%)'
        WHEN (100.0 * chargeback_count / NULLIF(approved_txns, 0)) >= 0.65 THEN 'WARNING (>=0.65%)'
        ELSE 'HEALTHY'
    END AS network_threshold_status
FROM weekly_agg
ORDER BY week_start ASC;
