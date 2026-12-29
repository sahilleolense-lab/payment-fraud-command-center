# Executive Policy Memo — Payment Fraud Mitigation & Approval-Rate Recovery

**To:** VP of Trust & Safety, Head of Payments Product, Finance & Risk Analytics  
**From:** Sahil Kargutkar, Fraud Operations & Risk Strategy  
**Date:** December 29, 2026  
**Subject:** 90-Day Marketplace Fraud Incident Readout — Reducing Chargebacks Below 0.65% While Recovering Blocked Good GMV

---

## 1. Executive Summary

Over the past 90 days across **34,874 payment attempts ($1.57M attempted GMV / $1.36M approved GMV)**, our 3-sided marketplace experienced two simultaneous failures:

1. **Elevated Fraud & Network Breach Risk:** Realized fraud loss reached **$103,655 (762.6 bps)** and our chargeback ratio hit **1.908% (599 chargebacks)** — well above the Visa/Mastercard monitoring band (**0.65% Warning / 0.90% Excessive**).
2. **Avoidable Customer Friction (False Positives):** Overall payment approval rate sits at **90.0%** (below our **92.0%** target), heavily dragged down by a single legacy static rule (`R05_LEGACY_NEW_ACCT_AMT_CAP`) that blocked **564 legitimate orders ($47,693 GMV)** while catching just **1 fraud order ($67.66)**.

Executing the three prioritized interventions below is projected to sharply reduce chargeback volume, reclaim **~1.6 pts of approval rate**, and bring ops SLA compliance from **87.4%** above **92%+**.

---

## 2. Root-Cause Findings (Data-Backed via `/sql`)

| Fraud Vector | Attempts | Approved Fraud | Realized Loss ($) | Chargebacks | Key Pattern |
| :--- | ---: | ---: | ---: | ---: | :--- |
| **Friendly Fraud / Refund Abuse** | 580 | 392 | **$44,513** | 163 | 75 repeat abuser accounts generating high refund + dispute ratios |
| **Dasher–Merchant Collusion** | 310 | 178 | **$31,835** | 103 | 5 Chicago merchants ↔ 8 dashers processing late-night round-dollar orders ($100–$250) w/ 33–75% pair CB rates |
| **Account Takeover (ATO)** | 420 | 122 | **$23,813** | 108 | New device + cross-city geo-jump (>250 mi) + ticket ≥ $85 |
| **BIN / Card-Testing Waves** | 1,064 | 108 | **$310** *(high CB count)* | 83 | 18 bot waves on prepaid virtual BINs (`485953`, `531188`, `434256`); **6 micro-auths sneak through** before velocity triggers |
| **Organic Card Fraud** | 87 | 82 | **$3,184** | 70 | Background CNP loss across standard card traffic |

### Rule Audit Finding — Over-Blocking Cost
| Rule | Hits | Precision | FP Good GMV Blocked | Net Economic Value* | Verdict |
| :--- | ---: | ---: | ---: | ---: | :--- |
| `R02_ATO_NEW_DEVICE_HIGH_AMT` | 364 | **81.9%** | $5,240 | **+$57,785** | **KEEP & MONITOR** |
| `R04_COLLUSION_RING_SIGNAL` | 226 | **84.5%** | $2,795 | **+$32,030** | **KEEP & MONITOR** |
| `R03_REPEAT_REFUND_ABUSER` | 383 | **75.5%** | $7,483 | **+$31,708** | **KEEP & MONITOR** |
| `R01_VELOCITY_MICRO_AUTH` | 974 | **98.2%** | $1,218 | **+$2,598** | **KEEP & TUNE** |
| `R06_GIFT_CARD_MIX_CHECK` | 18 | **0.0%** | $1,265 | **−$278** | **RETIRE / REPLACE** |
| `R05_LEGACY_NEW_ACCT_AMT_CAP` | 565 | **0.2%** | **$47,693** | **−$10,425** | **RETIRE IMMEDIATELY** |

*\*Assumes 22% marketplace contribution margin lost on false-positive blocked good GMV.*

### Payment Method Mix Insight
- **Google Pay** achieves **93.7% approval rate** with only **19.3 bps fraud** (0.454% CB rate) — tokenized device authentication dramatically outperforms raw PAN entry.
- **Gift-card mix** generates **2,305 bps fraud** (3.54% CB rate) — disproportionate risk relative to just 4.2% of attempts.

---

## 3. Recommended Policy Actions (30-60-90 Plan)

### Priority 0 — Days 1–14 (Immediate Containment)
1. **Retire `R05_LEGACY_NEW_ACCT_AMT_CAP` and replace with risk-tiered 3DS step-up:**
   - Remove the blanket block on accounts `<30d` / orders `≥$65`.
   - Route only *high-risk* new-account orders (new device + issuer risk + geo mismatch) through frictionless/challenge 3DS.
   - **Expected Impact:** Recover **~$47k / quarter in legitimate GMV**, lifting approval rate by **~1.6%**.
   - **Owners:** Payments Product + Risk Engineering.

2. **Tighten `R01` BIN Velocity Threshold on Prepaid Virtual BINs:**
   - Lower trigger threshold from `6 attempts` → **`2 attempts / 10 min`** on identified prepaid virtual BINs (`485953`, `531188`, `434256`), and add device-level cooldown.
   - **Expected Impact:** Cuts card-testing chargeback count by **~65–80%** (removes 55+ needless CBs/quarter).
   - **Owners:** Risk Engineering + Payments Acquirer Partner.

3. **Suspend & Audit Chicago Collusion Ring:**
   - Place instant payout holds and trigger Compliance/Investigations review on the 5 flagged merchants and 8 linked dashers exceeding 30% pair chargeback rate.
   - **Expected Impact:** Eliminates up to **$31.8k in realized loss** and **103 chargebacks/quarter**.
   - **Owners:** Trust & Safety Ops + Merchant Risk + Legal/Compliance.

### Priority 1 — Days 15–45 (Policy & Operations Optimization)
4. **Tiered Friendly-Fraud Friction & Auto-Evidence Representment:**
   - Introduce signature/photo delivery proof + progressive refund caps for accounts hitting `>=2 disputes` in 60 days; automate representment packs using delivery GPS/photo logs.
5. **Checkout Payment-Mix Experiment (Tokenized Wallets):**
   - Run an A/B test nudging Apple Pay / Google Pay as default checkout option on repeat mobile orders to capture higher approval rates and lower fraud bps.
6. **Ops Queue Coaching & SLA Recovery (87.4% → ≥92.0%):**
   - Rebalance Critical/High tickets using queue routing + structured QA coaching for analysts below 85% SLA compliance (mirrors proven 100+ person team governance workflows).

### Priority 2 — Days 45–90 (Preventive Architecture)
7. **Pre-Launch Risk Control Gate:** Require formal Risk S&O sign-off (threat model, automated caps, kill-switch thresholds, owner RACI) prior to launching new payment instruments, instant payouts, or promo programs.

---

## 4. Guardrails & Success Metrics

| Metric | Current (90d) | 30-Day Target | 90-Day Target |
| :--- | ---: | ---: | ---: |
| Payment Approval Rate | 90.0% | ≥ 91.5% | ≥ 92.5% |
| Chargeback Rate | 1.908% | < 0.90% | < 0.55% |
| Fraud Loss (bps of GMV) | 762.6 bps | < 250 bps | < 90 bps |
| Rule Precision (Portfolio) | ~68% | ≥ 80% | ≥ 85% |
| Manual Review SLA Compliance | 87.4% | ≥ 90.0% | ≥ 93.0% |

*Note: All transactions and entity identifiers in this repository are synthetically generated for portfolio demonstration.*
