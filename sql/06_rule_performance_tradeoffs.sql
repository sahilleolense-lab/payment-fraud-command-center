-- =============================================================================
-- 06_rule_performance_tradeoffs.sql
-- Purpose: Fraud Rule Profitability, Precision & False-Positive Tradeoff Audit
-- Business Lens: Assumes 22% marketplace gross take-rate margin on lost good GMV
-- =============================================================================

WITH rule_eval AS (
    SELECT
        r.rule_id,
        r.rule_name,
        r.action_type,
        r.status,
        COUNT(h.hit_id) AS total_hits,
        SUM(CASE WHEN h.was_true_fraud = 1 THEN 1 ELSE 0 END) AS true_fraud_hits,
        SUM(CASE WHEN h.was_true_fraud = 0 THEN 1 ELSE 0 END) AS false_positive_hits,
        ROUND(SUM(CASE WHEN h.was_true_fraud = 1 THEN t.amount ELSE 0 END), 2) AS fraud_flagged_usd,
        ROUND(SUM(CASE WHEN h.was_true_fraud = 0 THEN t.amount ELSE 0 END), 2) AS fp_good_gmv_usd
    FROM fraud_rules r
    LEFT JOIN rule_hits h ON h.rule_id = r.rule_id
    LEFT JOIN transactions t ON t.txn_id = h.txn_id
    GROUP BY r.rule_id, r.rule_name, r.action_type, r.status
)
SELECT
    rule_id,
    rule_name,
    action_type,
    total_hits,
    true_fraud_hits,
    false_positive_hits,
    ROUND(100.0 * true_fraud_hits / NULLIF(total_hits, 0), 1) AS precision_pct,
    ROUND(100.0 * false_positive_hits / NULLIF(total_hits, 0), 1) AS false_positive_rate_pct,
    fraud_flagged_usd,
    fp_good_gmv_usd,
    -- Net Value = Fraud prevented minus est. 22% lost contribution margin on false positives
    ROUND(fraud_flagged_usd - (fp_good_gmv_usd * 0.22), 2) AS net_economic_value_usd,
    CASE
        WHEN (100.0 * true_fraud_hits / NULLIF(total_hits, 0)) < 30 THEN 'RETIRE / REPLACE'
        WHEN (100.0 * true_fraud_hits / NULLIF(total_hits, 0)) < 60 THEN 'TUNE THRESHOLD'
        ELSE 'KEEP & MONITOR'
    END AS recommended_action
FROM rule_eval
ORDER BY net_economic_value_usd DESC;
