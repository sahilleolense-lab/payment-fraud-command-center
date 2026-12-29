-- =============================================================================
-- 02_card_testing_bin_attacks.sql
-- Purpose: Detect BIN / Card-Testing Micro-Authorization Bursts
-- Pattern: High-volume <= $5.00 attempts grouped by BIN + Device ID
-- Actionable Output: Feed directly to velocity rule tuning & BIN monitoring
-- =============================================================================

SELECT
    card_bin,
    issuer,
    card_network,
    device_id,
    city,
    MIN(txn_ts) AS first_seen_ts,
    MAX(txn_ts) AS last_seen_ts,
    COUNT(*) AS total_micro_attempts,
    SUM(CASE WHEN auth_status = 'approved' THEN 1 ELSE 0 END) AS sneaked_approved,
    SUM(CASE WHEN auth_status = 'declined' THEN 1 ELSE 0 END) AS blocked_attempts,
    ROUND(100.0 * SUM(CASE WHEN auth_status = 'declined' THEN 1 ELSE 0 END) / NULLIF(COUNT(*), 0), 1) AS block_rate_pct,
    ROUND(SUM(amount), 2) AS total_attempted_usd,
    SUM(is_chargeback) AS chargebacks_incurred
FROM transactions
WHERE amount <= 5.00
GROUP BY card_bin, issuer, card_network, device_id, city
HAVING COUNT(*) >= 10
ORDER BY total_micro_attempts DESC, sneaked_approved DESC
LIMIT 25;
