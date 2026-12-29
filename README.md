# 🛡️ Payment Fraud Command Center
### 3-Sided Marketplace Risk Analytics, SQL Detection Pack & Executive Scorecard

[![Python](https://img.shields.io/badge/Python-3.9+-3776AB?logo=python&logoColor=white)](https://www.python.org)
[![SQL](https://img.shields.io/badge/SQL-SQLite%20%2F%20Snowflake--Ready-003B57?logo=sqlite&logoColor=white)](./sql)
[![Excel](https://img.shields.io/badge/Excel-Live_Formulas_(.xlsx)-217346?logo=microsoftexcel&logoColor=white)](./deliverables/Payment_Fraud_Executive_Scorecard.xlsx)
[![Zero Dependencies](https://img.shields.io/badge/Dependencies-Zero_(Stdlib)-10B981)](./server.py)
[![Docker](https://img.shields.io/badge/Docker-Ready-2496ED?logo=docker&logoColor=white)](./Dockerfile)

> **End-to-end Strategy & Operations (S&O) Payment Fraud portfolio project** modeled on a 3-sided delivery marketplace (**Consumers, Dashers & Merchants**).  
> Combines a **34,874-transaction synthetic dataset**, **8 production-style SQL analytics scripts**, a **live-formula 6-tab Excel executive scorecard**, an **interactive web command center with live case triage & SQL Lab**, and an **executive policy memo**.

---

## 🎯 Business Problem & Headline Insights

A 90-day audit across **$1.57M attempted GMV ($1.36M approved GMV)** uncovers both sides of the payment fraud tradeoff:

| Metric | 90-Day Result | Target / Benchmark | S&O Insight |
| :--- | ---: | :--- | :--- |
| **Payment Approval Rate** | **90.0%** | ≥ 92.0% | Legacy rule `R05` blocks **564 good orders ($47,693 GMV)** at **0.2% precision** |
| **Fraud Loss (bps)** | **762.6 bps** | < 50 bps | Driven by friendly fraud ($44.5k), collusion ($31.8k) & ATO ($23.8k) |
| **Chargeback Rate** | **1.908%** | < 0.65% Warn / < 0.90% Breach | **599 chargebacks** across 90 days — urgent mitigation required |
| **Rule `R01` BIN Leakage** | **98.2% precision** | Cut threshold 6 → 2 | 18 prepaid-virtual BIN bot waves slip 6 micro-auths before velocity triggers |
| **Payment Method Split** | Google Pay: **19.3 bps** | Steer to tokenized wallets | Google Pay achieves **93.7% approval** vs. gift-card mix at **2,305 bps** |
| **Ops Review SLA** | **87.4%** | ≥ 90.0% | 340 escalated cases, 49.0m AHT — targeted coaching & routing plan |

👉 Read the full executive recommendation and 30-60-90 rollout plan in [`docs/POLICY_MEMO.md`](./docs/POLICY_MEMO.md).

---

## 🏛️ Architecture

```mermaid
flowchart LR
    GEN["data/generate_data.py\n(34,874 txns · 90 days)"] --> DB[("SQLite Database\nmarketplace_fraud.db")]
    DB --> SQL["sql/ (8 Analytical Queries)\nCTEs · KPIs · Fraud Vectors"]
    DB --> XLSX["deliverables/\nPayment_Fraud_Executive_Scorecard.xlsx\n(6 Tabs · Live Excel Formulas)"]
    DB --> API["server.py\nZero-Dep HTTP API\n+ Read-Only SQL Lab"]
    SQL --> API
    XLSX --> API
    API --> UI["public/index.html\nExecutive Command Center\n(Dark/Light · SVG Charts · Live Triage)"]
```

---

## ⚡ Quick Start (1 Command — Zero `pip install` Needed)

Requires only **Python 3.9+** (standard library only):

```bash
git clone https://github.com/sahilleolense-lab/payment-fraud-command-center.git
cd payment-fraud-command-center
python3 server.py
```

Open **`http://localhost:8080`** in your browser.  
*(If `data/marketplace_fraud.db` isn’t present yet, `server.py` automatically generates the full 34,874-row dataset and builds the Excel workbook on first launch.)*

Or run with Docker:
```bash
docker compose up -d --build
```

---

## 📊 Key Features

### 1. Executive Scorecard Dashboard
- Live KPI cards: Approved GMV, Approval Rate, Fraud Loss (bps), Chargeback Rate (with Visa/MC threshold badges), FP Blocked Good GMV, and Ops Review SLA Compliance.
- Dual-series weekly trend chart (**Fraud bps vs. Approval Rate %**), Fraud Vector Loss breakdown, and Payment Method Authorization & Risk matrix.

### 2. Fraud Vector Hunter (`sql/02`–`05`)
- **BIN / Card-Testing Waves:** High-velocity micro-auth bursts (`≤ $5`) across prepaid virtual BINs.
- **ATO & Geo-Velocity:** New device + >250 mi distance jump + elevated ticket (`≥ $85`).
- **Friendly Fraud / Refund Abuse:** Repeat refund & chargeback abusers ranked by net disputed USD.
- **Dasher–Merchant Collusion Rings:** Late-night round-dollar pair clustering with 33–75% pair CB rates.
- Includes one-click **`Toggle SQL Query`** preview right in the UI.

### 3. Rule Performance & Economic Tradeoff Matrix (`sql/06`)
- Computes **Precision %**, **False-Positive Rate %**, **Fraud Flagged $**, **FP Good GMV Blocked $**, and **Net Economic Value** (`Fraud Caught − FP GMV × 22% Margin`), automatically tagging every rule `KEEP & MONITOR`, `TUNE THRESHOLD`, or `RETIRE / REPLACE`.

### 4. Ops Manual Review Queue & Live Triage (`sql/08`)
- Analyst SLA adherence leaderboard + live escalated-case queue filterable by Priority & Disposition.
- Click **`Fraud`**, **`Clear`**, or **`Escalate`** to persist case dispositions directly to SQLite and recalculate SLA/queue metrics instantly.

### 5. Interactive Read-Only SQL Lab
- Run any of the 8 `.sql` scripts or author your own `SELECT` / `WITH` queries directly against 34,874 rows in the browser (write/DDL statements are safely blocked).

### 6. Live-Formula Excel Executive Scorecard
- Directly download [`deliverables/Payment_Fraud_Executive_Scorecard.xlsx`](./deliverables/Payment_Fraud_Executive_Scorecard.xlsx) from GitHub or the dashboard header.
- 6 styled tabs with **live Excel formulas** (`SUM`, `IF`, cross-sheet references, editable 22% take-rate margin stress-test cell, and 10x FTE capacity planning model).

---

## 📁 Repository Structure

```text
payment-fraud-command-center/
├── data/
│   ├── generate_data.py                          # Deterministic 3-sided marketplace generator (seed=42)
│   └── exports/                                  # Sample CSV exports (rules, chargebacks, review cases)
├── sql/
│   ├── 01_executive_kpi_scorecard.sql            # Weekly GMV, approval %, fraud bps, CB % & thresholds
│   ├── 02_card_testing_bin_attacks.sql           # Micro-auth burst detection by BIN + device
│   ├── 03_ato_and_device_velocity.sql            # New device + geo-velocity anomalies
│   ├── 04_friendly_fraud_refund_abuse.sql        # Repeat first-party dispute/refund abusers
│   ├── 05_dasher_merchant_collusion.sql          # Colluding dasher-merchant pairs
│   ├── 06_rule_performance_tradeoffs.sql         # Precision, FP GMV & net economic value audit
│   ├── 07_payment_method_and_cohort_risk.sql     # Risk & approval economics by payment method
│   └── 08_ops_sla_and_queue_performance.sql      # Analyst SLA compliance, AHT & hit rates
├── scripts/
│   └── build_excel_workbook.py                   # Pure-Python OOXML generator (live Excel formulas)
├── deliverables/
│   └── Payment_Fraud_Executive_Scorecard.xlsx    # Pre-built 6-tab executive workbook
├── docs/
│   └── POLICY_MEMO.md                            # S&O incident readout & 30-60-90 action plan
├── public/
│   └── index.html                                # Executive Command Center SPA (zero CDN deps)
├── server.py                                     # Zero-dependency HTTP API & static server
├── Dockerfile
├── docker-compose.yml
└── README.md
```

---

## ⚠️ Data Disclaimer
All transactions, consumers, dashers, merchants, BINs, and case notes in this repository are **100% synthetic** and generated deterministically by `data/generate_data.py` (`SEED = 42`) for portfolio and analytical demonstration purposes. No real customer or employer data is included.

---

## 👤 Author
**Sahil Kargutkar** — Fraud Operations & Financial Risk Leader | SQL · Python · Risk Strategy  
[GitHub Portfolio](https://github.com/sahilleolense-lab)
