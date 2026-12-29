#!/usr/bin/env python3
"""
Synthetic 3-Sided Marketplace Payment Fraud Dataset Generator
Models a DoorDash-style delivery marketplace: Consumers, Dashers, and Merchants.
Generates 35,000+ transactions across 90 days with realistic embedded fraud vectors:
  1. Card-testing / BIN attacks (micro-auth bursts)
  2. Account Takeover (ATO) & geo-velocity anomalies
  3. Friendly fraud / repeat refund & chargeback abuse
  4. Dasher-Merchant collusion ring (late-night high-value round-dollar orders)
  5. Over-aggressive legacy rule false positives (good GMV friction)

Zero external dependencies — uses Python standard library + sqlite3.
"""

import csv
import datetime as dt
import os
import random
import sqlite3

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "data", "marketplace_fraud.db")
EXPORT_DIR = os.path.join(BASE_DIR, "data", "exports")

SEED = 42
DAYS = 90
END_DATE = dt.datetime(2026, 12, 28, 23, 59, 0)
START_DATE = END_DATE - dt.timedelta(days=DAYS - 1)

CITIES = [
    ("Chicago", "IL", 41.8781, -87.6298),
    ("San Francisco", "CA", 37.7749, -122.4194),
    ("New York", "NY", 40.7128, -74.0060),
    ("Austin", "TX", 30.2672, -97.7431),
    ("Seattle", "WA", 47.6062, -122.3321),
    ("Atlanta", "GA", 33.7490, -84.3880),
    ("Denver", "CO", 39.7392, -104.9903),
    ("Miami", "FL", 25.7617, -80.1918),
]

PAYMENT_METHODS = [
    ("credit_card", 0.44),
    ("debit_card", 0.28),
    ("apple_pay", 0.16),
    ("google_pay", 0.08),
    ("gift_card_mix", 0.04),
]

GOOD_BINS = [
    ("414720", "Chase", "Visa"),
    ("424631", "Capital One", "Visa"),
    ("453201", "Bank of America", "Visa"),
    ("542418", "Citi", "Mastercard"),
    ("517805", "Capital One", "Mastercard"),
    ("371449", "Amex", "Amex"),
    ("400022", "Wells Fargo", "Visa"),
    ("520082", "Synchrony", "Mastercard"),
]

ATTACK_BINS = [
    ("485953", "Prepaid Virtual A", "Visa"),
    ("531188", "Prepaid Virtual B", "Mastercard"),
    ("434256", "Fintech Virtual C", "Visa"),
]

MERCHANT_CATEGORIES = [
    "Fast Casual", "Pizza & Italian", "Asian Cuisine", "Grocery Express",
    "Convenience & Liquor", "Coffee & Bakery", "Fine Dining", "Pharmacy & Retail"
]

RULES = [
    ("R01_VELOCITY_MICRO_AUTH", "BIN/Card-Testing Velocity", "Decline", "Blocks >=4 micro-auth attempts ($<=$5) on same device/BIN within 10 min", 0.90),
    ("R02_ATO_NEW_DEVICE_HIGH_AMT", "ATO & Geo-Velocity", "Step-Up 3DS / Hold", "Flags new device + geo mismatch + order >= $85", 0.65),
    ("R03_REPEAT_REFUND_ABUSER", "Friendly Fraud / Refund Abuse", "Manual Review", "Flags consumers with >=2 prior disputes or >35% refund ratio", 0.58),
    ("R04_COLLUSION_RING_SIGNAL", "Dasher-Merchant Collusion", "Hold Payout", "Flags repeated merchant-dasher pairs with >=$95 late-night round orders", 0.72),
    ("R05_LEGACY_NEW_ACCT_AMT_CAP", "Legacy High-Value Cap", "Hard Decline", "Legacy static rule blocking any account <30d old on orders >= $65 (high FP!)", 0.25),
    ("R06_GIFT_CARD_MIX_CHECK", "Promo / Gift Card Risk", "Manual Review", "Flags gift-card mix orders with new payment instruments >= $55", 0.42),
]

ANALYSTS = [
    "Maya Chen", "Jordan Patel", "Devon Brooks", "Elena Morales",
    "Liam O'Connor", "Priya Nair", "Marcus Reed", "Sofia Alvarez"
]


def weighted_choice(rng, options):
    total = sum(w for _, w in options)
    r = rng.uniform(0, total)
    upto = 0.0
    for val, w in options:
        if upto + w >= r:
            return val
        upto += w
    return options[-1][0]


def create_schema(conn):
    cur = conn.cursor()
    cur.executescript("""
    DROP TABLE IF EXISTS manual_review_cases;
    DROP TABLE IF EXISTS rule_hits;
    DROP TABLE IF EXISTS chargebacks;
    DROP TABLE IF EXISTS transactions;
    DROP TABLE IF EXISTS fraud_rules;
    DROP TABLE IF EXISTS merchants;
    DROP TABLE IF EXISTS dashers;
    DROP TABLE IF EXISTS consumers;

    CREATE TABLE consumers (
        consumer_id TEXT PRIMARY KEY,
        home_city TEXT NOT NULL,
        home_state TEXT NOT NULL,
        signup_date TEXT NOT NULL,
        account_tenure_days INTEGER NOT NULL,
        trust_tier TEXT NOT NULL,
        prior_refund_count INTEGER NOT NULL,
        is_synthetic_abuser INTEGER NOT NULL
    );

    CREATE TABLE dashers (
        dasher_id TEXT PRIMARY KEY,
        city TEXT NOT NULL,
        state TEXT NOT NULL,
        onboarded_date TEXT NOT NULL,
        completed_deliveries INTEGER NOT NULL,
        rating REAL NOT NULL,
        in_collusion_ring INTEGER NOT NULL
    );

    CREATE TABLE merchants (
        merchant_id TEXT PRIMARY KEY,
        merchant_name TEXT NOT NULL,
        category TEXT NOT NULL,
        city TEXT NOT NULL,
        state TEXT NOT NULL,
        avg_ticket REAL NOT NULL,
        in_collusion_ring INTEGER NOT NULL
    );

    CREATE TABLE fraud_rules (
        rule_id TEXT PRIMARY KEY,
        rule_name TEXT NOT NULL,
        action_type TEXT NOT NULL,
        description TEXT NOT NULL,
        target_precision REAL NOT NULL,
        status TEXT NOT NULL
    );

    CREATE TABLE transactions (
        txn_id TEXT PRIMARY KEY,
        txn_ts TEXT NOT NULL,
        txn_date TEXT NOT NULL,
        week_start TEXT NOT NULL,
        consumer_id TEXT NOT NULL,
        dasher_id TEXT NOT NULL,
        merchant_id TEXT NOT NULL,
        city TEXT NOT NULL,
        state TEXT NOT NULL,
        payment_method TEXT NOT NULL,
        card_bin TEXT NOT NULL,
        issuer TEXT NOT NULL,
        card_network TEXT NOT NULL,
        device_id TEXT NOT NULL,
        is_new_device INTEGER NOT NULL,
        geo_distance_miles REAL NOT NULL,
        amount REAL NOT NULL,
        promo_discount REAL NOT NULL,
        risk_score INTEGER NOT NULL,
        auth_status TEXT NOT NULL,
        decline_reason TEXT,
        fraud_vector TEXT NOT NULL,
        is_fraud_ground_truth INTEGER NOT NULL,
        is_refunded INTEGER NOT NULL,
        refund_reason TEXT,
        is_chargeback INTEGER NOT NULL,
        FOREIGN KEY (consumer_id) REFERENCES consumers(consumer_id),
        FOREIGN KEY (dasher_id) REFERENCES dashers(dasher_id),
        FOREIGN KEY (merchant_id) REFERENCES merchants(merchant_id)
    );

    CREATE TABLE chargebacks (
        chargeback_id TEXT PRIMARY KEY,
        txn_id TEXT NOT NULL,
        filed_date TEXT NOT NULL,
        reason_code TEXT NOT NULL,
        network TEXT NOT NULL,
        amount REAL NOT NULL,
        representment_status TEXT NOT NULL,
        recovered_amount REAL NOT NULL,
        FOREIGN KEY (txn_id) REFERENCES transactions(txn_id)
    );

    CREATE TABLE rule_hits (
        hit_id INTEGER PRIMARY KEY AUTOINCREMENT,
        txn_id TEXT NOT NULL,
        rule_id TEXT NOT NULL,
        action_taken TEXT NOT NULL,
        was_true_fraud INTEGER NOT NULL,
        FOREIGN KEY (txn_id) REFERENCES transactions(txn_id),
        FOREIGN KEY (rule_id) REFERENCES fraud_rules(rule_id)
    );

    CREATE TABLE manual_review_cases (
        case_id TEXT PRIMARY KEY,
        txn_id TEXT NOT NULL,
        created_ts TEXT NOT NULL,
        priority TEXT NOT NULL,
        sla_target_mins INTEGER NOT NULL,
        handle_time_mins INTEGER NOT NULL,
        sla_breached INTEGER NOT NULL,
        assigned_analyst TEXT NOT NULL,
        fraud_vector TEXT NOT NULL,
        disposition TEXT NOT NULL,
        notes TEXT NOT NULL,
        FOREIGN KEY (txn_id) REFERENCES transactions(txn_id)
    );

    CREATE INDEX idx_txn_date ON transactions(txn_date);
    CREATE INDEX idx_txn_week ON transactions(week_start);
    CREATE INDEX idx_txn_vector ON transactions(fraud_vector);
    CREATE INDEX idx_txn_bin_dev ON transactions(card_bin, device_id);
    CREATE INDEX idx_txn_pair ON transactions(merchant_id, dasher_id);
    CREATE INDEX idx_hits_rule ON rule_hits(rule_id);
    CREATE INDEX idx_cases_disp ON manual_review_cases(disposition);
    """)
    conn.commit()


def week_start_str(d):
    monday = d.date() - dt.timedelta(days=d.weekday())
    return monday.isoformat()


def generate():
    rng = random.Random(SEED)
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    os.makedirs(EXPORT_DIR, exist_ok=True)

    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)

    conn = sqlite3.connect(DB_PATH)
    create_schema(conn)
    cur = conn.cursor()

    # 1. Seed rules
    for r_id, r_name, action, desc, prec in RULES:
        status = "Review / Tune" if r_id in ("R05_LEGACY_NEW_ACCT_AMT_CAP", "R06_GIFT_CARD_MIX_CHECK") else "Active"
        cur.execute("INSERT INTO fraud_rules VALUES (?,?,?,?,?,?)", (r_id, r_name, action, desc, prec, status))

    # 2. Seed consumers (6,000)
    consumers = []
    abuser_ids = set()
    for i in range(1, 6001):
        cid = f"C{i:05d}"
        city, state, _, _ = rng.choice(CITIES)
        if i <= 75:
            tenure = rng.randint(20, 400)
            tier = "Watch"
            prior_ref = rng.randint(2, 6)
            is_abuser = 1
            abuser_ids.add(cid)
        else:
            roll = rng.random()
            if roll < 0.16:
                tenure = rng.randint(1, 29)
                tier = "New"
            elif roll < 0.55:
                tenure = rng.randint(30, 365)
                tier = "Standard"
            else:
                tenure = rng.randint(366, 1200)
                tier = "Trusted"
            prior_ref = 0 if rng.random() < 0.88 else rng.randint(1, 2)
            is_abuser = 0
        signup = (END_DATE - dt.timedelta(days=tenure)).date().isoformat()
        consumers.append((cid, city, state, signup, tenure, tier, prior_ref, is_abuser))
    cur.executemany("INSERT INTO consumers VALUES (?,?,?,?,?,?,?,?)", consumers)

    # 3. Seed dashers (400; first 8 form collusion ring in Chicago)
    dashers = []
    ring_dashers = []
    for i in range(1, 401):
        did = f"D{i:04d}"
        if i <= 8:
            city, state = "Chicago", "IL"
            in_ring = 1
            ring_dashers.append(did)
            deliveries = rng.randint(40, 260)
            rating = round(rng.uniform(4.2, 4.9), 2)
        else:
            city, state, _, _ = rng.choice(CITIES)
            in_ring = 0
            deliveries = rng.randint(25, 1800)
            rating = round(rng.uniform(4.45, 5.0), 2)
        onb = (END_DATE - dt.timedelta(days=rng.randint(30, 900))).date().isoformat()
        dashers.append((did, city, state, onb, deliveries, rating, in_ring))
    cur.executemany("INSERT INTO dashers VALUES (?,?,?,?,?,?,?)", dashers)

    # 4. Seed merchants (300; first 5 form collusion ring in Chicago)
    merchants = []
    ring_merchants = []
    merchant_prefixes = ["Golden", "Urban", "Harbor", "Metro", "Spice", "Fresh", "Corner", "Prime", "Sunset", "Oak"]
    merchant_suffixes = ["Bistro", "Kitchen", "Pizzeria", "Market", "Grill", "Noodles", "Tacos", "Express", "Cafe", "Deli"]
    for i in range(1, 301):
        mid = f"M{i:04d}"
        if i <= 5:
            city, state = "Chicago", "IL"
            in_ring = 1
            ring_merchants.append(mid)
            cat = rng.choice(["Convenience & Liquor", "Fine Dining", "Pharmacy & Retail"])
            avg_tkt = round(rng.uniform(85, 145), 2)
            name = f"{rng.choice(merchant_prefixes)} Night {rng.choice(merchant_suffixes)} #{i}"
        else:
            city, state, _, _ = rng.choice(CITIES)
            in_ring = 0
            cat = rng.choice(MERCHANT_CATEGORIES)
            avg_tkt = round(rng.uniform(18, 62), 2)
            name = f"{rng.choice(merchant_prefixes)} {rng.choice(merchant_suffixes)} #{i}"
        merchants.append((mid, name, cat, city, state, avg_tkt, in_ring))
    cur.executemany("INSERT INTO merchants VALUES (?,?,?,?,?,?,?)", merchants)

    # Map helpers
    consumer_map = {c[0]: c for c in consumers}
    city_dashers = {}
    for d in dashers:
        city_dashers.setdefault(d[1], []).append(d[0])
    city_merchants = {}
    for m in merchants:
        city_merchants.setdefault(m[3], []).append(m)

    txns = []
    chargebacks = []
    rule_hits = []
    cases = []
    txn_counter = 1
    cb_counter = 1
    case_counter = 1

    # --- A. Generate 32,500 baseline organic transactions ---
    for _ in range(32500):
        c = rng.choice(consumers[75:])  # non-abuser base
        cid, c_city, c_state, _, tenure, tier, prior_ref, _ = c
        m = rng.choice(city_merchants[c_city])
        mid, _, m_cat, _, _, m_avg, _ = m
        did = rng.choice(city_dashers[c_city])

        day_offset = rng.randint(0, DAYS - 1)
        hour = weighted_choice(rng, [(h, 1.0 if h < 7 else (2.5 if 11 <= h <= 14 else (4.2 if 17 <= h <= 21 else 1.4))) for h in range(24)])
        ts = START_DATE + dt.timedelta(days=day_offset, hours=hour, minutes=rng.randint(0, 59), seconds=rng.randint(0, 59))
        pm = weighted_choice(rng, PAYMENT_METHODS)
        c_bin, issuer, network = rng.choice(GOOD_BINS)
        dev_id = f"DEV-{cid}-{rng.randint(1, 2)}"
        is_new_dev = 1 if rng.random() < (0.35 if tenure < 30 else 0.06) else 0
        geo_dist = round(abs(rng.gauss(3.2, 2.8)), 1)
        if rng.random() < 0.025:
            geo_dist = round(rng.uniform(180, 1400), 1)  # legitimate travel

        amt = round(max(8.5, rng.gauss(m_avg, m_avg * 0.35)), 2)
        promo = round(rng.choice([0, 0, 0, 0, 3.0, 5.0, 8.0, 10.0]), 2)
        if promo >= amt:
            promo = 0.0

        # Tiny organic fraud background (~0.35%)
        is_fraud = 1 if rng.random() < 0.0032 else 0
        vector = "organic_fraud" if is_fraud else "legitimate"
        risk_score = int(max(1, min(99, rng.gauss(74 if is_fraud else 18, 12 if is_fraud else 11))))

        # Rule evaluation
        auth_status = "approved"
        decline_reason = None
        tid = f"TXN-{txn_counter:07d}"
        txn_counter += 1

        # Legacy aggressive rule R05 catches many GOOD new-account orders >= $65
        if tenure < 30 and amt >= 65.0 and rng.random() < 0.72:
            rule_hits.append((tid, "R05_LEGACY_NEW_ACCT_AMT_CAP", "hard_decline", is_fraud))
            auth_status = "declined"
            decline_reason = "fraud_rule_legacy_cap"
            risk_score = max(risk_score, 68)
        elif pm == "gift_card_mix" and is_new_dev and amt >= 55.0:
            rule_hits.append((tid, "R06_GIFT_CARD_MIX_CHECK", "manual_review", is_fraud))
            risk_score = max(risk_score, 62)
            auth_status = "approved" if rng.random() < 0.85 else "declined"
            if auth_status == "declined":
                decline_reason = "manual_review_reject"
        elif is_new_dev and geo_dist > 250 and amt >= 85.0:
            rule_hits.append((tid, "R02_ATO_NEW_DEVICE_HIGH_AMT", "step_up_3ds", is_fraud))
            risk_score = max(risk_score, 71)
            auth_status = "approved" if rng.random() < 0.78 else "declined"
            if auth_status == "declined":
                decline_reason = "3ds_abandoned_or_failed"
        elif rng.random() < 0.042:
            # Issuer soft/hard bank declines (insufficient funds, do not honor, etc.)
            auth_status = "declined"
            decline_reason = rng.choice(["insufficient_funds", "issuer_do_not_honor", "expired_card", "avs_mismatch"])

        is_ref = 0
        ref_reason = None
        is_cb = 0
        if auth_status == "approved":
            if is_fraud and rng.random() < 0.82:
                is_cb = 1
            elif not is_fraud and rng.random() < 0.0020:
                is_cb = 1
            if not is_cb and rng.random() < 0.024:
                is_ref = 1
                ref_reason = rng.choice(["missing_item", "late_delivery", "wrong_order", "quality_issue"])

        txns.append((
            tid, ts.isoformat(sep=" "), ts.date().isoformat(), week_start_str(ts),
            cid, did, mid, c_city, c_state, pm, c_bin, issuer, network,
            dev_id, is_new_dev, geo_dist, amt, promo, risk_score,
            auth_status, decline_reason, vector, is_fraud, is_ref, ref_reason, is_cb
        ))

        if is_cb:
            filed = (ts + dt.timedelta(days=rng.randint(3, 21))).date().isoformat()
            rc = rng.choice(["10.4 - Other Fraud CNP", "13.1 - Merchandise Not Received", "4837 - No Cardholder Auth"])
            rep_status = weighted_choice(rng, [("lost", 0.55), ("won", 0.28), ("pending", 0.17)])
            rec = round(amt if rep_status == "won" else 0.0, 2)
            chargebacks.append((f"CB-{cb_counter:06d}", tid, filed, rc, network, amt, rep_status, rec))
            cb_counter += 1

    # --- B. Inject Card-Testing / BIN Attack Bursts (~1,150 attempts across 18 waves) ---
    for wave in range(18):
        wave_day = rng.randint(2, DAYS - 2)
        wave_hour = rng.randint(0, 23)
        base_ts = START_DATE + dt.timedelta(days=wave_day, hours=wave_hour, minutes=rng.randint(0, 45))
        c_bin, issuer, network = rng.choice(ATTACK_BINS)
        dev_id = f"DEV-BOT-{wave:03d}"
        city, state, _, _ = rng.choice(CITIES)
        burst_size = rng.randint(45, 85)
        for j in range(burst_size):
            cid = rng.choice(consumers[:1200])[0]
            mid = rng.choice(city_merchants[city])[0]
            did = rng.choice(city_dashers[city])
            ts = base_ts + dt.timedelta(seconds=j * rng.randint(4, 18))
            amt = round(rng.uniform(1.00, 4.95), 2)
            is_fraud = 1
            risk_score = rng.randint(84, 99)
            tid = f"TXN-{txn_counter:07d}"
            txn_counter += 1
            # First 6 attempts sneak through before velocity rule kicks in
            if j >= 6:
                rule_hits.append((tid, "R01_VELOCITY_MICRO_AUTH", "decline", 1))
                auth_status = "declined"
                decline_reason = "fraud_rule_velocity_bin"
                is_cb = 0
            else:
                auth_status = "approved"
                decline_reason = None
                is_cb = 1 if rng.random() < 0.75 else 0
            txns.append((
                tid, ts.isoformat(sep=" "), ts.date().isoformat(), week_start_str(ts),
                cid, did, mid, city, state, "credit_card", c_bin, issuer, network,
                dev_id, 1, round(rng.uniform(350, 2100), 1), amt, 0.0, risk_score,
                auth_status, decline_reason, "bin_card_testing", is_fraud, 0, None, is_cb
            ))
            if is_cb:
                filed = (ts + dt.timedelta(days=rng.randint(4, 14))).date().isoformat()
                chargebacks.append((f"CB-{cb_counter:06d}", tid, filed, "10.4 - Other Fraud CNP", network, amt, "lost", 0.0))
                cb_counter += 1

    # --- C. Inject Account Takeover (ATO) Attacks (~420 attempts) ---
    for _ in range(420):
        c = rng.choice(consumers[1000:5000])
        cid, c_city, c_state, _, _, _, _, _ = c
        alt_city, alt_state, _, _ = rng.choice([x for x in CITIES if x[0] != c_city])
        mid = rng.choice(city_merchants[alt_city])[0]
        did = rng.choice(city_dashers[alt_city])
        ts = START_DATE + dt.timedelta(days=rng.randint(0, DAYS - 1), hours=rng.randint(0, 23), minutes=rng.randint(0, 59))
        amt = round(rng.uniform(90, 310), 2)
        c_bin, issuer, network = rng.choice(GOOD_BINS)
        dev_id = f"DEV-ATO-{rng.randint(100, 999)}"
        geo_dist = round(rng.uniform(420, 2600), 1)
        risk_score = rng.randint(76, 98)
        tid = f"TXN-{txn_counter:07d}"
        txn_counter += 1

        caught = rng.random() < 0.72
        if caught:
            rule_hits.append((tid, "R02_ATO_NEW_DEVICE_HIGH_AMT", "step_up_3ds", 1))
            auth_status = "declined"
            decline_reason = "ato_blocked_3ds_fail"
            is_cb = 0
        else:
            auth_status = "approved"
            decline_reason = None
            is_cb = 1 if rng.random() < 0.88 else 0

        txns.append((
            tid, ts.isoformat(sep=" "), ts.date().isoformat(), week_start_str(ts),
            cid, did, mid, alt_city, alt_state, rng.choice(["credit_card", "debit_card"]),
            c_bin, issuer, network, dev_id, 1, geo_dist, amt, 0.0, risk_score,
            auth_status, decline_reason, "account_takeover", 1, 0, None, is_cb
        ))
        if is_cb:
            filed = (ts + dt.timedelta(days=rng.randint(5, 19))).date().isoformat()
            chargebacks.append((f"CB-{cb_counter:06d}", tid, filed, "4837 - No Cardholder Auth", network, amt, "lost", 0.0))
            cb_counter += 1

    # --- D. Inject Friendly Fraud / Repeat Refund Abuse (~580 orders by 75 abuser accounts) ---
    for _ in range(580):
        c = rng.choice(consumers[:75])
        cid, c_city, c_state, _, _, _, _, _ = c
        m = rng.choice(city_merchants[c_city])
        mid = m[0]
        did = rng.choice(city_dashers[c_city])
        ts = START_DATE + dt.timedelta(days=rng.randint(0, DAYS - 1), hours=rng.randint(11, 23), minutes=rng.randint(0, 59))
        amt = round(rng.uniform(45, 185), 2)
        c_bin, issuer, network = rng.choice(GOOD_BINS)
        dev_id = f"DEV-{cid}-1"
        risk_score = rng.randint(55, 88)
        tid = f"TXN-{txn_counter:07d}"
        txn_counter += 1

        reviewed = rng.random() < 0.56
        if reviewed:
            rule_hits.append((tid, "R03_REPEAT_REFUND_ABUSER", "manual_review", 1))
            auth_status = "declined" if rng.random() < 0.62 else "approved"
            decline_reason = "manual_review_reject" if auth_status == "declined" else None
        else:
            auth_status = "approved"
            decline_reason = None

        is_ref = 0
        ref_reason = None
        is_cb = 0
        if auth_status == "approved":
            if rng.random() < 0.42:
                is_cb = 1
            else:
                is_ref = 1
                ref_reason = rng.choice(["item_not_received", "never_delivered", "wrong_order"])

        txns.append((
            tid, ts.isoformat(sep=" "), ts.date().isoformat(), week_start_str(ts),
            cid, did, mid, c_city, c_state, rng.choice(["credit_card", "debit_card", "apple_pay"]),
            c_bin, issuer, network, dev_id, 0, round(rng.uniform(0.8, 7.5), 1), amt,
            round(rng.choice([0, 5.0, 10.0, 15.0]), 2), risk_score,
            auth_status, decline_reason, "friendly_fraud_abuse", 1, is_ref, ref_reason, is_cb
        ))
        if is_cb:
            filed = (ts + dt.timedelta(days=rng.randint(3, 24))).date().isoformat()
            chargebacks.append((f"CB-{cb_counter:06d}", tid, filed, "13.1 - Merchandise Not Received", network, amt,
                                weighted_choice(rng, [("lost", 0.68), ("won", 0.22), ("pending", 0.10)]), 0.0))
            cb_counter += 1

    # --- E. Inject Dasher-Merchant Collusion Ring (~310 orders) ---
    for _ in range(310):
        mid = rng.choice(ring_merchants)
        did = rng.choice(ring_dashers)
        cid = rng.choice(consumers[200:800])[0]
        day_offset = rng.randint(15, DAYS - 1)
        hour = rng.choice([22, 23, 0, 1, 2, 3])
        ts = START_DATE + dt.timedelta(days=day_offset, hours=hour, minutes=rng.randint(0, 59))
        amt = float(rng.choice([100, 120, 150, 180, 200, 225, 250]))
        c_bin, issuer, network = rng.choice(ATTACK_BINS + GOOD_BINS[:2])
        dev_id = f"DEV-RING-{rng.randint(1, 6)}"
        risk_score = rng.randint(72, 97)
        tid = f"TXN-{txn_counter:07d}"
        txn_counter += 1

        caught = rng.random() < 0.64
        if caught:
            rule_hits.append((tid, "R04_COLLUSION_RING_SIGNAL", "hold_payout", 1))
            auth_status = "declined" if rng.random() < 0.72 else "approved"
            decline_reason = "collusion_payout_hold" if auth_status == "declined" else None
        else:
            auth_status = "approved"
            decline_reason = None

        is_cb = 1 if (auth_status == "approved" and rng.random() < 0.58) else 0
        txns.append((
            tid, ts.isoformat(sep=" "), ts.date().isoformat(), week_start_str(ts),
            cid, did, mid, "Chicago", "IL", rng.choice(["credit_card", "gift_card_mix"]),
            c_bin, issuer, network, dev_id, 1, round(rng.uniform(0.1, 1.5), 1), amt, 0.0, risk_score,
            auth_status, decline_reason, "dasher_merchant_collusion", 1, 0, None, is_cb
        ))
        if is_cb:
            filed = (ts + dt.timedelta(days=rng.randint(4, 18))).date().isoformat()
            chargebacks.append((f"CB-{cb_counter:06d}", tid, filed, "10.4 - Other Fraud CNP", network, amt, "lost", 0.0))
            cb_counter += 1

    # --- F. Also inject a few legitimate hits on R03/R04/R01 for realistic rule precision ---
    sample_legit = [t for t in txns if t[22] == 0 and t[19] == "approved" and t[16] >= 60]
    rng.shuffle(sample_legit)
    for t in sample_legit[:210]:
        rule_id = weighted_choice(rng, [
            ("R03_REPEAT_REFUND_ABUSER", 0.42),
            ("R02_ATO_NEW_DEVICE_HIGH_AMT", 0.30),
            ("R04_COLLUSION_RING_SIGNAL", 0.16),
            ("R01_VELOCITY_MICRO_AUTH", 0.12),
        ])
        rule_hits.append((t[0], rule_id, "manual_review", 0))

    # --- G. Build Manual Review Queue & SLA Cases (~340 escalated cases) ---
    flagged_txn_map = {}
    for tid, r_id, act, was_fraud in rule_hits:
        if act in ("manual_review", "step_up_3ds", "hold_payout") and tid not in flagged_txn_map:
            flagged_txn_map[tid] = (r_id, was_fraud)
    txn_lookup = {t[0]: t for t in txns}
    case_candidates = list(flagged_txn_map.keys())
    rng.shuffle(case_candidates)

    for idx, tid in enumerate(case_candidates[:340]):
        t = txn_lookup[tid]
        r_id, was_fraud = flagged_txn_map[tid]
        risk_score = t[18]
        priority = "Critical" if risk_score >= 88 else ("High" if risk_score >= 72 else "Medium")
        sla_target = 15 if priority == "Critical" else (45 if priority == "High" else 120)
        if rng.random() < 0.87:
            handle = rng.randint(max(4, sla_target // 4), sla_target)
            breached = 0
        else:
            handle = rng.randint(sla_target + 3, sla_target + 65)
            breached = 1
        analyst = rng.choice(ANALYSTS)
        vector = t[21]
        if idx < 28:
            disp = "Pending"
            note = "Awaiting analyst verification of device fingerprint & issuer AVS response."
        elif was_fraud:
            disp = "Confirmed Fraud" if rng.random() < 0.90 else "Escalated to Risk Lead"
            note = f"Triggered {r_id}; corroborating anomaly confirmed across order & velocity logs."
        else:
            disp = "False Positive - Cleared"
            note = f"Customer verified via history; cleared order & logged rule-tuning feedback for {r_id}."
        cases.append((
            f"CASE-{case_counter:05d}", tid, t[1], priority, sla_target,
            handle, breached, analyst, vector, disp, note
        ))
        case_counter += 1

    # Bulk insert
    cur.executemany("INSERT INTO transactions VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", txns)
    cur.executemany("INSERT INTO chargebacks VALUES (?,?,?,?,?,?,?,?)", chargebacks)
    cur.executemany("INSERT INTO rule_hits (txn_id, rule_id, action_taken, was_true_fraud) VALUES (?,?,?,?)", rule_hits)
    cur.executemany("INSERT INTO manual_review_cases VALUES (?,?,?,?,?,?,?,?,?,?,?)", cases)
    conn.commit()

    # Export lightweight CSV samples for Excel/BI reviewers
    sample_tables = ["fraud_rules", "chargebacks", "manual_review_cases"]
    for tbl in sample_tables:
        rows = cur.execute(f"SELECT * FROM {tbl}").fetchall()
        cols = [d[0] for d in cur.description]
        with open(os.path.join(EXPORT_DIR, f"{tbl}.csv"), "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(cols)
            writer.writerows(rows)

    # Print executive summary stats
    stats = cur.execute("""
        SELECT
            COUNT(*) AS total_attempts,
            ROUND(SUM(amount), 2) AS attempted_gmv,
            ROUND(SUM(CASE WHEN auth_status='approved' THEN amount ELSE 0 END), 2) AS approved_gmv,
            ROUND(100.0 * SUM(CASE WHEN auth_status='approved' THEN 1 ELSE 0 END) / COUNT(*), 2) AS approval_rate_pct,
            SUM(is_chargeback) AS chargebacks,
            ROUND(100.0 * SUM(is_chargeback) / NULLIF(SUM(CASE WHEN auth_status='approved' THEN 1 ELSE 0 END), 0), 3) AS cb_rate_pct,
            ROUND(SUM(CASE WHEN is_fraud_ground_truth=1 AND auth_status='approved' THEN amount ELSE 0 END), 2) AS fraud_loss_usd,
            ROUND(SUM(CASE WHEN is_fraud_ground_truth=0 AND auth_status='declined' AND decline_reason LIKE 'fraud_rule_%' THEN amount ELSE 0 END), 2) AS fp_blocked_good_gmv
        FROM transactions
    """).fetchone()

    print("=== Generated marketplace_fraud.db ===")
    print(f"DB Size: {os.path.getsize(DB_PATH) / (1024*1024):.2f} MB")
    print(f"Transactions: {stats[0]:,}")
    print(f"Attempted GMV: ${stats[1]:,.2f} | Approved GMV: ${stats[2]:,.2f}")
    print(f"Approval Rate: {stats[3]}%")
    print(f"Chargebacks: {stats[4]:,} ({stats[5]}% of approved txns)")
    print(f"Approved Fraud Loss: ${stats[6]:,.2f}")
    print(f"False-Positive Blocked Good GMV (fraud rules): ${stats[7]:,.2f}")
    print(f"Rule Hits: {len(rule_hits):,} | Manual Review Cases: {len(cases):,}")
    conn.close()


if __name__ == "__main__":
    generate()
