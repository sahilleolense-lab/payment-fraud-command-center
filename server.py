#!/usr/bin/env python3
"""
Payment Fraud Command Center — Zero-Dependency HTTP API & Static Server
Runs directly on Python 3.9+ stdlib (`http.server` + `sqlite3`).
Auto-generates the synthetic 3-sided marketplace database if missing.

Usage:
    python3 server.py
Open:
    http://localhost:8080
"""

import glob
import json
import os
import re
import sqlite3
import subprocess
import sys
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "data", "marketplace_fraud.db")
SQL_DIR = os.path.join(BASE_DIR, "sql")
PUBLIC_DIR = os.path.join(BASE_DIR, "public")
EXCEL_PATH = os.path.join(BASE_DIR, "deliverables", "Payment_Fraud_Executive_Scorecard.xlsx")

PORT = int(os.environ.get("PORT", "8080"))


def ensure_artifacts():
    if not os.path.exists(DB_PATH):
        print("[init] Database not found — generating synthetic marketplace dataset...")
        subprocess.check_call([sys.executable, os.path.join(BASE_DIR, "data", "generate_data.py")])
    if not os.path.exists(EXCEL_PATH):
        print("[init] Excel scorecard not found — building live-formula workbook...")
        subprocess.check_call([sys.executable, os.path.join(BASE_DIR, "scripts", "build_excel_workbook.py")])


def query_db(sql, params=(), db_path=DB_PATH):
    t0 = time.perf_counter()
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        cur = conn.execute(sql, params)
        rows = [dict(r) for r in cur.fetchall()]
        cols = [d[0] for d in cur.description] if cur.description else []
        elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)
        return {"columns": cols, "rows": rows, "row_count": len(rows), "elapsed_ms": elapsed_ms}
    finally:
        conn.close()


def read_sql_file(filename):
    safe = os.path.basename(filename)
    path = os.path.join(SQL_DIR, safe)
    if not safe.endswith(".sql") or not os.path.isfile(path):
        return None
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def is_safe_readonly_sql(sql):
    cleaned = re.sub(r"--.*?$", "", sql, flags=re.MULTILINE)
    cleaned = re.sub(r"/\*.*?\*/", "", cleaned, flags=re.DOTALL).strip()
    if not cleaned:
        return False, "Query is empty."
    if ";" in cleaned.rstrip(";"):
        return False, "Only a single read-only query is permitted."
    first_word = cleaned.split()[0].upper()
    if first_word not in ("SELECT", "WITH", "EXPLAIN", "PRAGMA"):
        return False, "Only read-only SELECT / WITH queries are permitted in the SQL Lab."
    banned = re.compile(r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|ATTACH|DETACH|REPLACE|VACUUM)\b", re.IGNORECASE)
    if banned.search(cleaned):
        return False, "Write/DDL statements are disabled in the interactive SQL Lab."
    return True, cleaned


def get_overview_payload():
    headline = query_db("""
        SELECT
            COUNT(*) AS total_attempts,
            SUM(CASE WHEN auth_status='approved' THEN 1 ELSE 0 END) AS approved_txns,
            ROUND(SUM(amount), 2) AS attempted_gmv,
            ROUND(SUM(CASE WHEN auth_status='approved' THEN amount ELSE 0 END), 2) AS approved_gmv,
            ROUND(100.0 * SUM(CASE WHEN auth_status='approved' THEN 1 ELSE 0 END) / COUNT(*), 2) AS approval_rate_pct,
            ROUND(SUM(CASE WHEN is_fraud_ground_truth=1 AND auth_status='approved' THEN amount ELSE 0 END), 2) AS fraud_loss_usd,
            ROUND(10000.0 * SUM(CASE WHEN is_fraud_ground_truth=1 AND auth_status='approved' THEN amount ELSE 0 END) /
                NULLIF(SUM(CASE WHEN auth_status='approved' THEN amount ELSE 0 END), 0), 1) AS fraud_loss_bps,
            SUM(is_chargeback) AS chargeback_count,
            ROUND(100.0 * SUM(is_chargeback) / NULLIF(SUM(CASE WHEN auth_status='approved' THEN 1 ELSE 0 END), 0), 3) AS chargeback_rate_pct,
            SUM(CASE WHEN is_fraud_ground_truth=0 AND auth_status='declined' AND decline_reason LIKE 'fraud_rule_%' THEN 1 ELSE 0 END) AS fp_blocked_txns,
            ROUND(SUM(CASE WHEN is_fraud_ground_truth=0 AND auth_status='declined' AND decline_reason LIKE 'fraud_rule_%' THEN amount ELSE 0 END), 2) AS fp_blocked_gmv,
            ROUND(100.0 * SUM(CASE WHEN is_fraud_ground_truth=0 AND auth_status='declined' AND decline_reason LIKE 'fraud_rule_%' THEN 1 ELSE 0 END) / COUNT(*), 2) AS fp_rate_pct,
            SUM(CASE WHEN is_fraud_ground_truth=1 AND auth_status='declined' THEN 1 ELSE 0 END) AS fraud_blocked_txns,
            ROUND(SUM(CASE WHEN is_fraud_ground_truth=1 AND auth_status='declined' THEN amount ELSE 0 END), 2) AS fraud_blocked_usd
        FROM transactions
    """)["rows"][0]

    sla = query_db("""
        SELECT
            COUNT(*) AS total_cases,
            SUM(CASE WHEN disposition='Pending' THEN 1 ELSE 0 END) AS pending_cases,
            ROUND(AVG(handle_time_mins), 1) AS avg_handle_time_mins,
            ROUND(100.0 * (COUNT(*) - SUM(sla_breached)) / NULLIF(COUNT(*), 0), 1) AS sla_compliance_pct
        FROM manual_review_cases
    """)["rows"][0]

    weekly = query_db(read_sql_file("01_executive_kpi_scorecard.sql"))["rows"]
    methods = query_db(read_sql_file("07_payment_method_and_cohort_risk.sql"))["rows"]
    rules = query_db(read_sql_file("06_rule_performance_tradeoffs.sql"))["rows"]
    analysts = query_db(read_sql_file("08_ops_sla_and_queue_performance.sql"))["rows"]

    vectors = query_db("""
        SELECT
            fraud_vector,
            COUNT(*) AS attempts,
            SUM(CASE WHEN auth_status='approved' THEN 1 ELSE 0 END) AS approved_fraud,
            SUM(CASE WHEN auth_status='declined' THEN 1 ELSE 0 END) AS blocked_fraud,
            ROUND(SUM(CASE WHEN auth_status='approved' THEN amount ELSE 0 END), 2) AS realized_loss_usd,
            ROUND(SUM(CASE WHEN auth_status='declined' THEN amount ELSE 0 END), 2) AS prevented_loss_usd,
            SUM(is_chargeback) AS chargebacks
        FROM transactions
        WHERE fraud_vector != 'legitimate'
        GROUP BY fraud_vector
        ORDER BY realized_loss_usd DESC
    """)["rows"]

    return {
        "headline": headline,
        "sla": sla,
        "weekly": weekly,
        "payment_methods": methods,
        "rules": rules,
        "analysts": analysts,
        "vectors": vectors,
    }


class FraudHandler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass  # Keep console output crisp

    def send_json(self, code, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def send_file(self, path, content_type, download_name=None):
        if not os.path.isfile(path):
            self.send_json(404, {"error": "File not found"})
            return
        with open(path, "rb") as f:
            data = f.read()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        if download_name:
            self.send_header("Content-Disposition", f'attachment; filename="{download_name}"')
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        qs = urllib.parse.parse_qs(parsed.query)

        if path == "/api/health":
            self.send_json(200, {"status": "ok", "db_exists": os.path.exists(DB_PATH)})
            return
        if path == "/api/overview":
            self.send_json(200, get_overview_payload())
            return
        if path == "/api/sql/list":
            files = sorted(os.path.basename(p) for p in glob.glob(os.path.join(SQL_DIR, "*.sql")))
            items = []
            for fn in files:
                txt = read_sql_file(fn) or ""
                purpose = ""
                for line in txt.splitlines():
                    if "Purpose:" in line:
                        purpose = line.split("Purpose:", 1)[1].strip()
                        break
                items.append({"file": fn, "purpose": purpose, "sql": txt})
            self.send_json(200, {"files": items})
            return
        if path == "/api/sql/run":
            fn = qs.get("file", [""])[0]
            sql = read_sql_file(fn)
            if not sql:
                self.send_json(404, {"error": f"SQL file not found: {fn}"})
                return
            result = query_db(sql)
            result["file"] = fn
            result["sql"] = sql
            self.send_json(200, result)
            return
        if path == "/api/cases":
            disp = qs.get("disposition", ["all"])[0]
            prio = qs.get("priority", ["all"])[0]
            clauses = []
            params = []
            if disp != "all":
                clauses.append("c.disposition = ?")
                params.append(disp)
            if prio != "all":
                clauses.append("c.priority = ?")
                params.append(prio)
            where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
            res = query_db(f"""
                SELECT
                    c.case_id, c.txn_id, c.created_ts, c.priority, c.sla_target_mins,
                    c.handle_time_mins, c.sla_breached, c.assigned_analyst,
                    c.fraud_vector, c.disposition, c.notes,
                    t.amount, t.risk_score, t.city, t.state, t.payment_method
                FROM manual_review_cases c
                JOIN transactions t ON t.txn_id = c.txn_id
                {where}
                ORDER BY
                    CASE c.disposition WHEN 'Pending' THEN 0 WHEN 'Escalated to Risk Lead' THEN 1 ELSE 2 END,
                    CASE c.priority WHEN 'Critical' THEN 0 WHEN 'High' THEN 1 ELSE 2 END,
                    t.risk_score DESC
                LIMIT 100
            """, tuple(params))
            self.send_json(200, res)
            return
        if path == "/api/download/excel":
            self.send_file(
                EXCEL_PATH,
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                download_name="Payment_Fraud_Executive_Scorecard.xlsx",
            )
            return
        if path in ("/", "/index.html"):
            self.send_file(os.path.join(PUBLIC_DIR, "index.html"), "text/html; charset=utf-8")
            return
        self.send_json(404, {"error": "Not found"})

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length) if length else b"{}"
        try:
            body = json.loads(raw.decode("utf-8"))
        except json.JSONDecodeError:
            self.send_json(400, {"error": "Invalid JSON"})
            return

        if parsed.path == "/api/sql/custom":
            sql = body.get("sql", "")
            ok, msg = is_safe_readonly_sql(sql)
            if not ok:
                self.send_json(400, {"error": msg})
                return
            try:
                res = query_db(msg)
                if len(res["rows"]) > 200:
                    res["rows"] = res["rows"][:200]
                    res["truncated"] = True
                self.send_json(200, res)
            except sqlite3.Error as exc:
                self.send_json(400, {"error": str(exc)})
            return

        if parsed.path == "/api/cases/update":
            case_id = body.get("case_id", "")
            disp = body.get("disposition", "")
            allowed = {"Pending", "Confirmed Fraud", "False Positive - Cleared", "Escalated to Risk Lead"}
            if not case_id or disp not in allowed:
                self.send_json(400, {"error": "Invalid case_id or disposition"})
                return
            conn = sqlite3.connect(DB_PATH)
            try:
                cur = conn.execute(
                    "UPDATE manual_review_cases SET disposition = ? WHERE case_id = ?",
                    (disp, case_id),
                )
                conn.commit()
                if cur.rowcount == 0:
                    self.send_json(404, {"error": "Case not found"})
                    return
                self.send_json(200, {"ok": True, "case_id": case_id, "disposition": disp})
            finally:
                conn.close()
            return

        self.send_json(404, {"error": "Not found"})


if __name__ == "__main__":
    ensure_artifacts()
    print(f"Payment Fraud Command Center running at http://localhost:{PORT}")
    print(f"Download Excel Scorecard: http://localhost:{PORT}/api/download/excel")
    server = ThreadingHTTPServer(("127.0.0.1", PORT), FraudHandler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down.")
        server.server_close()
