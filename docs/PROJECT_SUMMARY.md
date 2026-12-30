# Payment Fraud Command Center — Page-by-Page Demo Guide (`PROJECT_SUMMARY.md`)

A complete, point-by-point walkthrough you can keep open while demoing **`payment-fraud-command-center`** to recruiters, hiring managers, or DoorDash **Manager, S&O Payment Fraud** interviewers.

---

## 1. Before You Start the Demo (30-Second Setup)

```bash
cd /Users/sahilkargutkar/Documents/payment-fraud-command-center
python3 server.py
```
Open **`http://localhost:8080`** in your browser.  
*(Optional: also have `deliverables/Payment_Fraud_Executive_Scorecard.xlsx` ready to open in Excel/Numbers/Google Sheets.)*

### 30-Second Opening Pitch (Say This First)
> *"This is a Payment Fraud Command Center I built to reflect how a 3-sided delivery marketplace—Consumers, Dashers, and Merchants—actually manages payment risk. It runs on 34,874 synthetic transactions over 90 days, backed by 8 production-style SQL scripts, a live-formula 6-tab Excel scorecard, and an interactive web dashboard where you can hunt fraud vectors, audit rule profitability, triage escalated cases live, and run custom SQL queries. My goal was to show both sides of the S&O job: cutting fraud and chargebacks without accidentally blocking good customers."*

---

## 2. Quick Cheat Sheet — Headline Numbers (Exact Figures)

Keep these in front of you during the demo:

| Metric | Exact Number | Meaning in Plain English |
| :--- | :--- | :--- |
| **Attempted / Approved GMV** | **$1.57M / $1.36M** | 34,874 attempts; 31,388 approved orders over 90 days |
| **Approval Rate** | **90.0%** | Below our **92.0%** target (opportunity to recover good orders) |
| **Fraud Loss** | **$103,655 (762.6 bps)** | Dollars lost to approved fraud orders (~7.6% of approved GMV) |
| **Chargeback Rate** | **1.908% (599 CBs)** | Above Visa/MC monitoring bands (**0.65% Warn / 0.90% Breach**) |
| **Fraud Blocked** | **$106,977 (1,579 txns)** | Fraud attempts stopped before approval |
| **False-Positive Good GMV** | **$47,693 (564 txns)** | Legitimate orders blocked by over-aggressive fraud rules |
| **Manual Review Queue** | **340 cases (28 pending)** | **49.0m** avg handle time; **87.4%** SLA compliance (**90%** target) |

---

## 3. Page-by-Page Walkthrough (5 Dashboard Tabs + Excel + Policy Memo)

### Page 1: Executive Scorecard *(Landing Page — `📊 Executive Scorecard`)*

**What this page does:**  
Gives leadership (VP Trust & Safety, Payments Product, Finance) a single-screen health check across revenue, fraud, chargebacks, customer friction, and operations SLAs.

**Point-by-point what to highlight:**
1. **Top Alert Banner (Red Callout):**
   - Points out immediately why we're having this meeting: chargeback rate is **above the 0.90% Visa/Mastercard monitoring band**, and names the **3 root causes** (Chicago collusion ring, prepaid virtual BIN waves, and legacy rule `R05`).
2. **6 Live KPI Cards:**
   - **Approved GMV ($1.36M)** — scale of the 90-day marketplace window.
   - **Payment Approval Rate (90.0%)** — amber flag with *“Tune R05”* badge; shows I care about **conversion/growth**, not just blocking fraud.
   - **Fraud Loss (762.6 bps / $103,655)** — standard fintech unit (basis points = dollars lost per $10,000 of GMV).
   - **Chargeback Rate (1.908%)** — red **`BREACH (>=0.90%)`** badge showing network compliance urgency.
   - **FP Blocked Good GMV ($47,693)** — quantifies **customer friction** (good hungry customers turned away).
   - **Review SLA Compliance (87.4%)** — connects payment fraud strategy directly to my **100+ person ops leadership** background.
3. **Weekly Fraud Loss (bps) vs. Approval Rate (%) Chart** *(left chart, powered by `sql/01_executive_kpi_scorecard.sql`):*
   - Hover over points to show exact weekly tooltips (bps, CB %, approval %).
   - Explain why you plot **both lines together**: if you only track fraud loss, you might celebrate while quietly crushing approval rates.
4. **Loss by Fraud Vector Bars** *(right panel):*
   - **Friendly Fraud / Refund Abuse:** **$44,513** (163 CBs) — #1 dollar loss.
   - **Dasher–Merchant Collusion:** **$31,835** (103 CBs) — #2 dollar loss.
   - **Account Takeover (ATO):** **$23,813** (108 CBs) — #3 dollar loss.
   - **Organic Fraud:** **$3,184** (70 CBs) — background card fraud.
   - **BIN / Card-Testing Waves:** **$310** (83 CBs!) — tiny dollar amount, **huge chargeback count** (dangerous for network ratios!).
5. **Payment Method Authorization & Risk Matrix** *(bottom table, powered by `sql/07_payment_method_and_cohort_risk.sql`):*
   - Point out the biggest contrast:
     - **`google_pay`:** **93.7% approval rate**, only **19.3 bps fraud**, **0.454% CB rate** *(best performer — tokenized!)*.
     - **`gift_card_mix`:** **2,305.1 bps fraud**, **3.536% CB rate** *(only 4.2% of attempts, disproportionate loss!)*.
     - **`credit_card`:** 45.3% of attempts, **86.9% approval**, 321 CBs (2.337%).

**What to say as your transition:**
> *"Now that leadership sees the problem in 30 seconds, let’s drill into the actual fraud rings and attack waves behind these numbers."*

---

### Page 2: Fraud Vector Hunter *(`🕵️ Fraud Vector Hunter`)*

**What this page does:**  
Runs **4 live SQL detection queries** against the database to expose specific bad actors across all 3 sides of the marketplace (**Consumers, Dashers, and Merchants**).

**Point-by-point what to click & explain:**
1. **`💳 BIN / Card-Testing` (`sql/02_card_testing_bin_attacks.sql`):**
   - **What it shows:** Bot bursts of micro-authorizations (`<= $5.00`) grouped by `card_bin + device_id`.
   - **Key finding:** **18 attack waves** on prepaid virtual BINs (`485953`, `531188`, `434256`). Block rate is ~90–93%, **but the first 6 attempts sneak through before the velocity rule fires** — generating 83 tiny chargebacks that inflate the CB ratio.
   - **Fix to mention:** *Tighten the velocity trigger from 6 → 2 attempts per 10 minutes on prepaid virtual BINs.*
2. **`🔐 ATO & Geo-Velocity` (`sql/03_ato_and_device_velocity.sql`):**
   - **What it shows:** Compromised accounts ordering from a **new device**, **>250 miles away** from their home city, with tickets **`>= $85`**.
   - **Fix to mention:** *Use targeted 3DS step-up authentication on these risky combinations instead of hurting normal local orders.*
3. **`🧾 Friendly Fraud / Refund Abuse` (`sql/04_friendly_fraud_refund_abuse.sql`):**
   - **What it shows:** Repeat first-party abusers ranked by net disputed USD (combining **refunds + chargebacks**).
   - **Key finding:** 75 watch-tier accounts generating 100% dispute ratios on approved orders (e.g., `C00072` with $1,537.72 disputed across 12 approved orders).
   - **Fix to mention:** *Progressive friction (photo/PIN delivery proof, refund caps) + automated representment evidence packs using GPS/delivery timestamps.*
4. **`🤝 Dasher–Merchant Collusion` (`sql/05_dasher_merchant_collusion.sql`):**
   - **What it shows:** Concentrated **merchant ↔ dasher pairs** executing late-night (`10 PM – 3 AM`) round-dollar high-ticket orders (`$100–$250`).
   - **Key finding:** Chicago ring (5 merchants + 8 dashers) — e.g., `Sunset Night Market #5 ↔ D0006` (14/16 late-night orders, **50% CB rate**) and `Fresh Night Cafe #3 ↔ D0002` (**75% CB rate**).
   - **Fix to mention:** *Instant payout holds + joint Merchant Risk / Compliance audit.*
5. **Click `👁 Toggle SQL Query`!**
   - **Why it impresses:** Proves the dashboard isn't fake hardcoded tables — every click executes the real `.sql` script (CTEs, joins, aggregations, `NULLIF` safety) directly against SQLite.

**What to say as your transition:**
> *"Finding fraud is only half the job—the harder part is making sure our fraud rules aren't costing us more in lost good orders than they save. That's what the Rule Tradeoffs tab audits."*

---

### Page 3: Rule Performance & Tradeoffs *(`⚖️ Rule Tradeoffs`)*

**What this page does:**  
Audits every active and legacy fraud rule on **both** fraud prevention and false-positive customer friction, using a real P&L formula:
> **Net Economic Value = Fraud Flagged ($) − (FP Good GMV × 22% Marketplace Take-Rate Margin)**

**Point-by-point what to highlight:**
1. **Top Visual Bar Chart (`Fraud Flagged $` in green vs. `FP Good GMV $` in amber):**
   - Instantly lets non-technical executives spot which rules earn their keep vs. destroy value.
2. **Rule-by-Rule Profitability Table (`sql/06_rule_performance_tradeoffs.sql`):**
   - **Star Performers (`KEEP & MONITOR`):**
     - `R02_ATO_NEW_DEVICE_HIGH_AMT`: **81.9% precision** | **+$57,785** net value.
     - `R04_COLLUSION_RING_SIGNAL`: **84.5% precision** | **+$32,030** net value.
     - `R03_REPEAT_REFUND_ABUSER`: **75.5% precision** | **+$31,708** net value.
     - `R01_VELOCITY_MICRO_AUTH`: **98.2% precision** | **+$2,598** net value *(low dollars, huge CB protection — tighten threshold!)*.
   - **The Smoking Gun (`RETIRE / REPLACE`):**
     - **`R05_LEGACY_NEW_ACCT_AMT_CAP`:** **565 hits — caught just 1 real fraud order ($67.66) and blocked 564 legitimate orders ($47,693.34 GMV)!** That’s **0.2% precision / 99.8% false-positive rate / −$10,424.87 net value**.
     - **`R06_GIFT_CARD_MIX_CHECK`:** **18 hits — 0 true frauds, $1,264.83 good GMV flagged, −$278.26 net value**.
3. **Why DoorDash loves this page:**
   - Directly demonstrates **commercial judgment**: retiring `R05` alone recovers **~$47.7k/quarter in good GMV** and lifts approval rate toward **92%+** without adding meaningful fraud!

**What to say as your transition:**
> *"Because I lead a 100+ person fraud ops team today, I also included the operational side—how cases actually flow through analysts and hit SLA targets."*

---

### Page 4: Ops Queue & SLA *(`🛡️ Ops Queue & SLA`)*

**What this page does:**  
Monitors manual-review analyst productivity, SLA adherence, and lets you **triage real escalated cases live** with persistence into SQLite.

**Point-by-point what to highlight:**
1. **Analyst SLA Compliance & Decision Hit Rate Table (`sql/08_ops_sla_and_queue_performance.sql`):**
   - SLA targets: **15 min (Critical)** · **45 min (High)** · **120 min (Medium)**.
   - Team average: **87.4% SLA compliance** (below 90% goal), **49.0 min AHT**, **43 breaches** across 340 cases.
   - Show how you compare **both** `SLA Compliance %` and `Decision Hit Rate %` — fast reviews don't help if accuracy drops!
   - Point out top performer (`Priya Nair`: **91.7% SLA, 84.2% hit rate**) vs. coaching opportunity (`Devon Brooks`: **54.0m AHT, 64.3% hit rate**).
2. **Escalated Manual Review Queue (Interactive Live Triage):**
   - Filter by **Disposition** (`Pending Only`) and **Priority** (`Critical`).
   - Click **`Fraud`**, **`Clear`**, or **`Escalate`** on **one pending case live during your demo!**
   - A green toast confirms the update, the database saves it, and the **`Pending` KPI count on the Scorecard & table updates live**.

**What to say as your transition:**
> *"If a recruiter or Data Science partner wants to verify or explore the data themselves, they can run any query right inside the browser in the SQL Lab."*

---

### Page 5: Interactive SQL Lab *(`💻 Interactive SQL Lab`)*

**What this page does:**  
A safe, read-only SQL workbench running live against all **34,874 rows** in `marketplace_fraud.db`.

**Point-by-point what to demo:**
1. Pick a query from the dropdown (e.g., `05_dasher_merchant_collusion.sql`) and click **`▶ Run Query`** — show it returning in just a few milliseconds!
2. Optional live flex — paste or edit a quick custom `SELECT` query, e.g.:
   ```sql
   SELECT city, COUNT(*) AS txns, SUM(is_chargeback) AS cbs
   FROM transactions
   GROUP BY city
   ORDER BY cbs DESC;
   ```
   *(Shows you actually know SQL cold and aren't just reading static screenshots!)*
3. Mention the **safety guardrails**: write/DDL statements (`DROP`, `DELETE`, `UPDATE`, `ALTER`) and multi-statement injection are explicitly blocked server-side.

---

### Bonus Deliverable 1: Live-Formula Excel Scorecard *(`⬇ Excel Scorecard (.xlsx)`)*

Click the red **`⬇ Excel Scorecard (.xlsx)`** button in the top-right header (or open `deliverables/Payment_Fraud_Executive_Scorecard.xlsx`).

**Walk through the 6 tabs quickly (1 minute max):**
1. **`Executive_Summary`:** All headline KPIs pulled via **live cross-sheet formulas** with automatic `BREACH` / `WARNING` / `ON TARGET` flags + Top 3 P0/P1 recommendations.
2. **`Weekly_Metrics`:** 14-week table with live formulas for Approval %, Fraud bps, Chargeback %, and Visa/MC threshold `IF()` check.
3. **`Rule_Performance`:** **Interactive cell `B2` (Take-Rate Margin = 22%)!** Change it to `15%` or `30%` live in Excel to stress-test rule profitability!
4. **`Payment_Method_Mix`:** GMV share, approval %, fraud bps, and CB % by payment method.
5. **`Ops_SLA_Capacity`:** Analyst workload **plus a 10x Scale FTE Capacity Model** (140 productive hrs/FTE/mo) — shows leadership planning!
6. **`Data_Dictionary`:** Clean formula definitions for Finance, Product, and Ops alignment.

---

### Bonus Deliverable 2: Executive Policy Memo *(`docs/POLICY_MEMO.md`)*

**How to position it (30 seconds):**
> *"Every analysis ends with a decision. I wrote a 2-page Policy Memo styled like an internal DoorDash readout: root-cause table, exact projected bps and approval-rate impact, a **30-60-90 rollout plan**, cross-functional owners across Product, Engineering, Finance, Compliance, and Trust & Safety Ops, and clear success guardrails."*

---

### Bonus Deliverable 3: Light/Dark Theme Toggle *(`🌗 Theme`)*
Quick toggle in the header — tiny touch, shows attention to UI polish and readability during screen-shared presentations.

---

## 4. Likely Interviewer Q&A (Prep These!)

| Question | Strong Answer |
| :--- | :--- |
| **"Is this real company data?"** | *"No — 100% synthetic data generated deterministically (`SEED = 42` in `data/generate_data.py`), designed with realistic fraud patterns from my payment/card fraud ops background. No employer or customer data is ever used."* |
| **"Why did you assume a 22% take-rate margin on false positives?"** | *"It's a conservative blended marketplace contribution-margin assumption for the demo — that's why I made it an editable blue input cell (`B2`) in the Excel model so Finance can plug in the exact unit economics and watch every rule's net value recalculate live."* |
| **"Isn't 1.908% chargebacks high?"** | *"Yes — intentionally! I modeled an active unmitigated incident (collusion ring + 18 BIN attack waves) so the dashboard exercises real Visa/MC breach monitoring bands (`>=0.90%`) and demonstrates prioritized P0 containment down below 0.55%."* |
| **"How would this scale at DoorDash (millions of orders/day)?"** | *"SQLite + stdlib Python keeps the portfolio repo zero-dependency for reviewers. In production at DoorDash scale, the exact same ANSI CTE SQL logic runs on Snowflake/Trino/ClickHouse with streaming Kafka/Flink velocity features, ML risk scoring instead of static thresholds, and dbt-managed metric tables feeding BI dashboards."* |
| **"What would you build next?"** | *"A threshold simulator & A/B experiment lab (Project 2) — letting us test new risk thresholds, 3DS step-up routing, and pre-launch risk controls before deploying them to live checkout traffic."* |

---

## 5. Recommended 5-Minute Demo Flow

1. **0:00–0:45** — Pitch + **Executive Scorecard** (Alert banner, 6 KPIs, dual-line chart, Google Pay vs. Gift Card Mix).
2. **0:45–2:00** — **Fraud Vector Hunter** (BIN waves slipping 6 attempts → Chicago collusion ring → toggle SQL preview).
3. **2:00–3:00** — **Rule Tradeoffs** (Highlight `R05` catching 1 fraud vs. blocking $47.7k good GMV).
4. **3:00–3:45** — **Ops Queue & SLA** (Triage 1 pending case live → show toast & SLA table).
5. **3:45–4:30** — **Interactive SQL Lab** (Run a preset or custom query in milliseconds).
6. **4:30–5:00** — Flash the **Excel Scorecard** (editable margin cell `B2` + FTE capacity model) & **`POLICY_MEMO.md`**.
