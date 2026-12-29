-- =============================================================================
-- 03_ato_and_device_velocity.sql
-- Purpose: Account Takeover (ATO) & Cross-City Geo-Velocity Anomaly Detection
-- Pattern: New device + >250 mile distance jump + elevated ticket (>= $85)
-- Actionable Output: Prioritize 3DS step-up vs. frictionless checkout routing
-- =============================================================================

SELECT
    t.txn_id,
    t.txn_ts,
    t.consumer_id,
    c.home_city || ', ' || c.home_state AS home_market,
    t.city || ', ' || t.state AS order_market,
    ROUND(t.geo_distance_miles, 1) AS geo_jump_miles,
    t.device_id,
    t.amount,
    t.payment_method,
    t.risk_score,
    t.auth_status,
    t.is_chargeback,
    t.fraud_vector
FROM transactions t
JOIN consumers c ON c.consumer_id = t.consumer_id
WHERE t.is_new_device = 1
  AND t.geo_distance_miles >= 250
  AND t.amount >= 85.00
ORDER BY t.risk_score DESC, t.amount DESC
LIMIT 30;
