-- =============================================================================
-- 08_ops_sla_and_queue_performance.sql
-- Purpose: Fraud Operations Manual Review Queue, SLA Adherence & Analyst Load
-- Connects directly to operational team leadership & quality governance
-- =============================================================================

SELECT
    assigned_analyst,
    COUNT(*) AS total_cases,
    SUM(CASE WHEN disposition = 'Pending' THEN 1 ELSE 0 END) AS pending_cases,
    SUM(CASE WHEN disposition = 'Confirmed Fraud' THEN 1 ELSE 0 END) AS confirmed_fraud,
    SUM(CASE WHEN disposition = 'False Positive - Cleared' THEN 1 ELSE 0 END) AS cleared_fp,
    ROUND(AVG(handle_time_mins), 1) AS avg_handle_time_mins,
    SUM(sla_breached) AS sla_breaches,
    ROUND(100.0 * (COUNT(*) - SUM(sla_breached)) / NULLIF(COUNT(*), 0), 1) AS sla_compliance_pct,
    ROUND(
        100.0 * SUM(CASE WHEN disposition = 'Confirmed Fraud' THEN 1 ELSE 0 END) /
        NULLIF(SUM(CASE WHEN disposition IN ('Confirmed Fraud', 'False Positive - Cleared') THEN 1 ELSE 0 END), 0),
        1
    ) AS decision_hit_rate_pct
FROM manual_review_cases
GROUP BY assigned_analyst
ORDER BY sla_compliance_pct DESC, total_cases DESC;
