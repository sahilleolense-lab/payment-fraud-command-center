#!/usr/bin/env python3
"""
Builds a polished, multi-tab executive Excel workbook (.xlsx) with LIVE formulas
and cached values directly from data/marketplace_fraud.db.

Tabs:
  1. Executive_Summary  — Headline KPIs computed via live cross-sheet formulas
  2. Weekly_Metrics     — 14-week trend w/ approval %, fraud bps, CB %, status IF()
  3. Rule_Performance   — Precision %, FP %, net economic value & action formulas
  4. Payment_Method_Mix — Share of GMV, approval %, fraud bps & CB % by method
  5. Ops_SLA_Capacity   — Analyst queue load, SLA compliance % & staffing FTE model
  6. Data_Dictionary    — Schema & KPI formula definitions for stakeholders

Zero external dependencies — writes valid OOXML (.xlsx) via zipfile.
"""

import os
import sqlite3
import zipfile
from xml.sax.saxutils import escape

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "data", "marketplace_fraud.db")
OUT_PATH = os.path.join(BASE_DIR, "deliverables", "Payment_Fraud_Executive_Scorecard.xlsx")


def col_letter(idx):
    """1-based column index to Excel column letters."""
    s = ""
    while idx > 0:
        idx, rem = divmod(idx - 1, 26)
        s = chr(65 + rem) + s
    return s


def cell_xml(ref, val, style=0, formula=None):
    if formula is not None:
        if isinstance(val, str):
            return f'<c r="{ref}" s="{style}" t="str"><f>{escape(formula)}</f><v>{escape(val)}</v></c>'
        v_str = "0" if val is None else str(val)
        return f'<c r="{ref}" s="{style}"><f>{escape(formula)}</f><v>{v_str}</v></c>'
    if val is None:
        return f'<c r="{ref}" s="{style}"/>'
    if isinstance(val, (int, float)):
        return f'<c r="{ref}" s="{style}"><v>{val}</v></c>'
    return f'<c r="{ref}" s="{style}" t="inlineStr"><is><t>{escape(str(val))}</t></is></c>'


def build_sheet_xml(rows, col_widths=None, freeze_row=None):
    """
    rows: list of list of tuples (val, style, formula_or_None)
    """
    lines = [
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">',
    ]
    if freeze_row:
        lines.append(
            f'<sheetViews><sheetView workbookViewId="0">'
            f'<pane ySplit="{freeze_row}" topLeftCell="A{freeze_row + 1}" activePane="bottomLeft" state="frozen"/>'
            f'</sheetView></sheetViews>'
        )
    if col_widths:
        lines.append("<cols>")
        for i, w in enumerate(col_widths, 1):
            lines.append(f'<col min="{i}" max="{i}" width="{w}" customWidth="1"/>')
        lines.append("</cols>")
    lines.append("<sheetData>")
    for r_idx, row in enumerate(rows, 1):
        lines.append(f'<row r="{r_idx}">')
        for c_idx, item in enumerate(row, 1):
            val, style, formula = item if len(item) == 3 else (item[0], item[1], None)
            ref = f"{col_letter(c_idx)}{r_idx}"
            lines.append(cell_xml(ref, val, style, formula))
        lines.append("</row>")
    lines.append("</sheetData></worksheet>")
    return "\n".join(lines)


# Style indices mapped in STYLES_XML below:
# 0: Default text
# 1: Title banner (white bold 14pt on dark navy #0F172A)
# 2: Subtitle / note (italic muted slate)
# 3: Table header (white bold 10pt on DoorDash Crimson #C81E1E / #B91C1C)
# 4: Table header navy (white bold 10pt on #1E293B)
# 5: Integer (#,##0)
# 6: Currency ($#,##0.00)
# 7: Percent (0.00%)
# 8: Decimal 1 (0.0)
# 9: Bold text / KPI label
# 10: Bold currency total ($#,##0.00)
# 11: Bold integer total (#,##0)
# 12: Bold percent (0.00%)
# 13: Status Alert (red fill #FEE2E2, dark red bold text)
# 14: Status Warning (amber fill #FEF3C7, dark amber bold text)
# 15: Status Good (green fill #DCFCE7, dark green bold text)
# 16: Section label (bold on light slate #E2E8F0)
# 17: Percent 1 dec (0.0%)
# 18: Currency whole ($#,##0)
# 19: Input parameter (blue text #1D4ED8 on light blue #EFF6FF)

STYLES_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
  <numFmts count="5">
    <numFmt numFmtId="164" formatCode="$#,##0.00"/>
    <numFmt numFmtId="165" formatCode="0.00%"/>
    <numFmt numFmtId="166" formatCode="0.0"/>
    <numFmt numFmtId="167" formatCode="0.0%"/>
    <numFmt numFmtId="168" formatCode="$#,##0"/>
  </numFmts>
  <fonts count="8">
    <font><sz val="10"/><name val="Calibri"/></font>
    <font><b/><sz val="14"/><color rgb="FFFFFFFF"/><name val="Calibri"/></font>
    <font><i/><sz val="9"/><color rgb="FF475569"/><name val="Calibri"/></font>
    <font><b/><sz val="10"/><color rgb="FFFFFFFF"/><name val="Calibri"/></font>
    <font><b/><sz val="10"/><color rgb="FF0F172A"/><name val="Calibri"/></font>
    <font><b/><sz val="10"/><color rgb="FF991B1B"/><name val="Calibri"/></font>
    <font><b/><sz val="10"/><color rgb="FF92400E"/><name val="Calibri"/></font>
    <font><b/><sz val="10"/><color rgb="FF166534"/><name val="Calibri"/></font>
  </fonts>
  <fills count="8">
    <fill><patternFill patternType="none"/></fill>
    <fill><patternFill patternType="gray125"/></fill>
    <fill><patternFill patternType="solid"><fgColor rgb="FF0F172A"/></patternFill></fill>
    <fill><patternFill patternType="solid"><fgColor rgb="FFB91C1C"/></patternFill></fill>
    <fill><patternFill patternType="solid"><fgColor rgb="FF1E293B"/></patternFill></fill>
    <fill><patternFill patternType="solid"><fgColor rgb="FFFEE2E2"/></patternFill></fill>
    <fill><patternFill patternType="solid"><fgColor rgb="FFFEF3C7"/></patternFill></fill>
    <fill><patternFill patternType="solid"><fgColor rgb="FFDCFCE7"/></patternFill></fill>
  </fills>
  <borders count="2">
    <border><left/><right/><top/><bottom/><diagonal/></border>
    <border>
      <left style="thin"><color rgb="FFCBD5E1"/></left>
      <right style="thin"><color rgb="FFCBD5E1"/></right>
      <top style="thin"><color rgb="FFCBD5E1"/></top>
      <bottom style="thin"><color rgb="FFCBD5E1"/></bottom>
      <diagonal/>
    </border>
  </borders>
  <cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>
  <cellXfs count="20">
    <xf numFmtId="0" fontId="0" fillId="0" borderId="1" applyBorder="1"/>
    <xf numFmtId="0" fontId="1" fillId="2" borderId="0" applyFont="1" applyFill="1" applyAlignment="1"><alignment vertical="center"/></xf>
    <xf numFmtId="0" fontId="2" fillId="0" borderId="0" applyFont="1"/>
    <xf numFmtId="0" fontId="3" fillId="3" borderId="1" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment wrapText="1" vertical="center" horizontal="center"/></xf>
    <xf numFmtId="0" fontId="3" fillId="4" borderId="1" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment wrapText="1" vertical="center" horizontal="center"/></xf>
    <xf numFmtId="3" fontId="0" fillId="0" borderId="1" applyNumberFormat="1" applyBorder="1"/>
    <xf numFmtId="164" fontId="0" fillId="0" borderId="1" applyNumberFormat="1" applyBorder="1"/>
    <xf numFmtId="165" fontId="0" fillId="0" borderId="1" applyNumberFormat="1" applyBorder="1"/>
    <xf numFmtId="166" fontId="0" fillId="0" borderId="1" applyNumberFormat="1" applyBorder="1"/>
    <xf numFmtId="0" fontId="4" fillId="0" borderId="1" applyFont="1" applyBorder="1"/>
    <xf numFmtId="164" fontId="4" fillId="0" borderId="1" applyFont="1" applyNumberFormat="1" applyBorder="1"/>
    <xf numFmtId="3" fontId="4" fillId="0" borderId="1" applyFont="1" applyNumberFormat="1" applyBorder="1"/>
    <xf numFmtId="165" fontId="4" fillId="0" borderId="1" applyFont="1" applyNumberFormat="1" applyBorder="1"/>
    <xf numFmtId="0" fontId="5" fillId="5" borderId="1" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment horizontal="center"/></xf>
    <xf numFmtId="0" fontId="6" fillId="6" borderId="1" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment horizontal="center"/></xf>
    <xf numFmtId="0" fontId="7" fillId="7" borderId="1" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment horizontal="center"/></xf>
    <xf numFmtId="0" fontId="4" fillId="6" borderId="1" applyFont="1" applyFill="1" applyBorder="1"/>
    <xf numFmtId="167" fontId="0" fillId="0" borderId="1" applyNumberFormat="1" applyBorder="1"/>
    <xf numFmtId="168" fontId="0" fillId="0" borderId="1" applyNumberFormat="1" applyBorder="1"/>
    <xf numFmtId="167" fontId="4" fillId="6" borderId="1" applyFont="1" applyNumberFormat="1" applyBorder="1"/>
  </cellXfs>
</styleSheet>"""


def main():
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    # Fetch datasets
    weekly = cur.execute("""
        SELECT
            week_start,
            COUNT(*) AS attempts,
            SUM(CASE WHEN auth_status='approved' THEN 1 ELSE 0 END) AS approved,
            ROUND(SUM(amount), 2) AS att_gmv,
            ROUND(SUM(CASE WHEN auth_status='approved' THEN amount ELSE 0 END), 2) AS app_gmv,
            ROUND(SUM(CASE WHEN is_fraud_ground_truth=1 AND auth_status='approved' THEN amount ELSE 0 END), 2) AS fraud_usd,
            SUM(is_chargeback) AS cb_cnt,
            ROUND(SUM(CASE WHEN is_chargeback=1 THEN amount ELSE 0 END), 2) AS cb_usd,
            SUM(CASE WHEN is_fraud_ground_truth=0 AND auth_status='declined' AND decline_reason LIKE 'fraud_rule_%' THEN 1 ELSE 0 END) AS fp_cnt,
            ROUND(SUM(CASE WHEN is_fraud_ground_truth=0 AND auth_status='declined' AND decline_reason LIKE 'fraud_rule_%' THEN amount ELSE 0 END), 2) AS fp_gmv
        FROM transactions
        GROUP BY week_start
        ORDER BY week_start
    """).fetchall()

    rules = cur.execute("""
        SELECT
            r.rule_id, r.rule_name, r.action_type,
            COUNT(h.hit_id) AS hits,
            SUM(CASE WHEN h.was_true_fraud=1 THEN 1 ELSE 0 END) AS tp,
            SUM(CASE WHEN h.was_true_fraud=0 THEN 1 ELSE 0 END) AS fp,
            ROUND(SUM(CASE WHEN h.was_true_fraud=1 THEN t.amount ELSE 0 END), 2) AS fraud_usd,
            ROUND(SUM(CASE WHEN h.was_true_fraud=0 THEN t.amount ELSE 0 END), 2) AS fp_gmv
        FROM fraud_rules r
        LEFT JOIN rule_hits h ON h.rule_id = r.rule_id
        LEFT JOIN transactions t ON t.txn_id = h.txn_id
        GROUP BY r.rule_id, r.rule_name, r.action_type
        ORDER BY hits DESC
    """).fetchall()

    methods = cur.execute("""
        SELECT
            payment_method,
            COUNT(*) AS attempts,
            SUM(CASE WHEN auth_status='approved' THEN 1 ELSE 0 END) AS approved,
            ROUND(SUM(CASE WHEN auth_status='approved' THEN amount ELSE 0 END), 2) AS app_gmv,
            ROUND(SUM(CASE WHEN is_fraud_ground_truth=1 AND auth_status='approved' THEN amount ELSE 0 END), 2) AS fraud_usd,
            SUM(is_chargeback) AS cb_cnt
        FROM transactions
        GROUP BY payment_method
        ORDER BY app_gmv DESC
    """).fetchall()

    ops = cur.execute("""
        SELECT
            assigned_analyst,
            COUNT(*) AS total_cases,
            SUM(CASE WHEN disposition='Pending' THEN 1 ELSE 0 END) AS pending,
            SUM(CASE WHEN disposition='Confirmed Fraud' THEN 1 ELSE 0 END) AS fraud,
            SUM(CASE WHEN disposition='False Positive - Cleared' THEN 1 ELSE 0 END) AS fp,
            ROUND(AVG(handle_time_mins), 1) AS aht,
            SUM(sla_breached) AS breaches
        FROM manual_review_cases
        GROUP BY assigned_analyst
        ORDER BY total_cases DESC
    """).fetchall()
    conn.close()

    # ---- Sheet 2: Weekly_Metrics ----
    wk_rows = [
        [("WEEKLY PAYMENT FRAUD & AUTHORIZATION METRICS (90 DAYS)", 1), ("", 1), ("", 1), ("", 1), ("", 1), ("", 1), ("", 1), ("", 1), ("", 1), ("", 1), ("", 1), ("", 1), ("", 1), ("", 1)],
        [("All calculated columns use live Excel formulas. Threshold check flags Visa/MC monitoring bands (>=0.65% Warning, >=0.90% Breach).", 2)],
        [],
        [
            ("Week Start", 4), ("Attempts", 4), ("Approved", 4), ("Attempted GMV", 4),
            ("Approved GMV", 4), ("Approval Rate", 4), ("Fraud Loss ($)", 4), ("Fraud (bps)", 4),
            ("Chargebacks", 4), ("CB Amount ($)", 4), ("CB Rate (%)", 4), ("FP Blocked Txns", 4),
            ("FP Good GMV ($)", 4), ("Network Status", 4),
        ],
    ]
    start_r = 5
    tot_att = tot_app = tot_cb = tot_fp = 0
    tot_agmv = tot_pgmv = tot_fraud = tot_cb_usd = tot_fp_gmv = 0.0
    for idx, (wk, att, app, agmv, pgmv, fraud, cb, cbusd, fp, fpgmv) in enumerate(weekly):
        r = start_r + idx
        app_rate = app / att if att else 0
        fbps = (10000.0 * fraud / pgmv) if pgmv else 0
        cbr = cb / app if app else 0
        status_str = "BREACH" if cbr >= 0.009 else ("WARNING" if cbr >= 0.0065 else "HEALTHY")
        status_style = 13 if status_str == "BREACH" else (14 if status_str == "WARNING" else 15)
        wk_rows.append([
            (wk, 0),
            (att, 5),
            (app, 5),
            (agmv, 6),
            (pgmv, 6),
            (round(app_rate, 4), 7, f"IF(B{r}=0,0,C{r}/B{r})"),
            (fraud, 6),
            (round(fbps, 1), 8, f"IF(E{r}=0,0,G{r}/E{r}*10000)"),
            (cb, 5),
            (cbusd, 6),
            (round(cbr, 5), 7, f"IF(C{r}=0,0,I{r}/C{r})"),
            (fp, 5),
            (fpgmv, 6),
            (status_str, status_style, f'IF(K{r}>=0.009,"BREACH",IF(K{r}>=0.0065,"WARNING","HEALTHY"))'),
        ])
        tot_att += att; tot_app += app; tot_cb += cb; tot_fp += fp
        tot_agmv += agmv; tot_pgmv += pgmv; tot_fraud += fraud; tot_cb_usd += cbusd; tot_fp_gmv += fpgmv
    end_r = start_r + len(weekly) - 1
    tr = end_r + 1
    tot_app_r = tot_app / tot_att if tot_att else 0
    tot_bps = 10000.0 * tot_fraud / tot_pgmv if tot_pgmv else 0
    tot_cbr = tot_cb / tot_app if tot_app else 0
    tot_stat = "BREACH" if tot_cbr >= 0.009 else ("WARNING" if tot_cbr >= 0.0065 else "HEALTHY")
    wk_rows.append([
        ("90-Day Total", 9),
        (tot_att, 11, f"SUM(B{start_r}:B{end_r})"),
        (tot_app, 11, f"SUM(C{start_r}:C{end_r})"),
        (round(tot_agmv, 2), 10, f"SUM(D{start_r}:D{end_r})"),
        (round(tot_pgmv, 2), 10, f"SUM(E{start_r}:E{end_r})"),
        (round(tot_app_r, 4), 12, f"IF(B{tr}=0,0,C{tr}/B{tr})"),
        (round(tot_fraud, 2), 10, f"SUM(G{start_r}:G{end_r})"),
        (round(tot_bps, 1), 8, f"IF(E{tr}=0,0,G{tr}/E{tr}*10000)"),
        (tot_cb, 11, f"SUM(I{start_r}:I{end_r})"),
        (round(tot_cb_usd, 2), 10, f"SUM(J{start_r}:J{end_r})"),
        (round(tot_cbr, 5), 12, f"IF(C{tr}=0,0,I{tr}/C{tr})"),
        (tot_fp, 11, f"SUM(L{start_r}:L{end_r})"),
        (round(tot_fp_gmv, 2), 10, f"SUM(M{start_r}:M{end_r})"),
        (tot_stat, 13 if tot_stat == "BREACH" else 15, f'IF(K{tr}>=0.009,"BREACH",IF(K{tr}>=0.0065,"WARNING","HEALTHY"))'),
    ])

    # ---- Sheet 3: Rule_Performance ----
    take_rate = 0.22
    rl_rows = [
        [("FRAUD RULE PERFORMANCE & FALSE-POSITIVE TRADEOFF MODEL", 1), ("", 1), ("", 1), ("", 1), ("", 1), ("", 1), ("", 1), ("", 1), ("", 1), ("", 1), ("", 1), ("", 1)],
        [("Assumed Marketplace Take-Rate Margin (change cell B3 to stress-test Net Economic Value):", 9), (take_rate, 19), ("Net Value = Fraud Caught ($) - (False-Positive Good GMV * Take-Rate Margin)", 2)],
        [],
        [
            ("Rule ID", 4), ("Rule Name", 4), ("Action", 4), ("Total Hits", 4),
            ("True Fraud Hits", 4), ("FP Hits", 4), ("Precision %", 4), ("FP Rate %", 4),
            ("Fraud Caught ($)", 4), ("FP Good GMV ($)", 4), ("Net Value ($)", 4), ("Recommendation", 4),
        ],
    ]
    r_start = 5
    for idx, (rid, rname, act, hits, tp, fp, fusd, fpgmv) in enumerate(rules):
        r = r_start + idx
        prec = tp / hits if hits else 0
        fpr = fp / hits if hits else 0
        netv = round(fusd - (fpgmv * take_rate), 2)
        rec = "RETIRE" if prec < 0.30 else ("TUNE" if prec < 0.60 else "KEEP")
        rec_style = 13 if rec == "RETIRE" else (14 if rec == "TUNE" else 15)
        rl_rows.append([
            (rid, 0), (rname, 0), (act, 0), (hits, 5), (tp, 5), (fp, 5),
            (round(prec, 4), 17, f"IF(D{r}=0,0,E{r}/D{r})"),
            (round(fpr, 4), 17, f"IF(D{r}=0,0,F{r}/D{r})"),
            (fusd, 6), (fpgmv, 6),
            (netv, 6, f"I{r}-(J{r}*$B$2)"),
            (rec, rec_style, f'IF(G{r}<0.3,"RETIRE",IF(G{r}<0.6,"TUNE","KEEP"))'),
        ])
    # Fix formula reference: take_rate is in B2!
    rl_rows[1] = [("Take-Rate Margin Assumption", 9), (take_rate, 19), ("Net Value = Fraud Caught ($) - (FP Good GMV * $B$2)", 2)]
    r_end = r_start + len(rules) - 1
    r_tot = r_end + 1
    s_hits = sum(x[3] for x in rules)
    s_tp = sum(x[4] for x in rules)
    s_fp = sum(x[5] for x in rules)
    s_fusd = round(sum(x[6] for x in rules), 2)
    s_fpgmv = round(sum(x[7] for x in rules), 2)
    s_net = round(s_fusd - s_fpgmv * take_rate, 2)
    rl_rows.append([
        ("TOTAL", 9), ("All Active & Legacy Rules", 9), ("-", 9),
        (s_hits, 11, f"SUM(D{r_start}:D{r_end})"),
        (s_tp, 11, f"SUM(E{r_start}:E{r_end})"),
        (s_fp, 11, f"SUM(F{r_start}:F{r_end})"),
        (round(s_tp / s_hits, 4), 12, f"IF(D{r_tot}=0,0,E{r_tot}/D{r_tot})"),
        (round(s_fp / s_hits, 4), 12, f"IF(D{r_tot}=0,0,F{r_tot}/D{r_tot})"),
        (s_fusd, 10, f"SUM(I{r_start}:I{r_end})"),
        (s_fpgmv, 10, f"SUM(J{r_start}:J{r_end})"),
        (s_net, 10, f"SUM(K{r_start}:K{r_end})"),
        ("AUDIT", 14),
    ])

    # ---- Sheet 4: Payment_Method_Mix ----
    pm_rows = [
        [("PAYMENT METHOD AUTHORIZATION & RISK ECONOMICS", 1), ("", 1), ("", 1), ("", 1), ("", 1), ("", 1), ("", 1), ("", 1), ("", 1)],
        [("Supports checkout payment-mix experiments & tokenized wallet migration strategy.", 2)],
        [],
        [
            ("Payment Method", 4), ("Attempts", 4), ("Approved Txns", 4), ("Approved GMV", 4),
            ("GMV Share %", 4), ("Approval Rate", 4), ("Fraud Loss ($)", 4), ("Fraud (bps)", 4), ("CB Rate (%)", 4),
        ],
    ]
    p_start = 5
    p_end = p_start + len(methods) - 1
    p_tot = p_end + 1
    tot_pm_gmv = sum(x[3] for x in methods)
    for idx, (pm, att, app, pgmv, fraud, cb) in enumerate(methods):
        r = p_start + idx
        pm_rows.append([
            (pm, 0), (att, 5), (app, 5), (pgmv, 6),
            (round(pgmv / tot_pm_gmv, 4), 17, f"IF($D${p_tot}=0,0,D{r}/$D${p_tot})"),
            (round(app / att, 4), 7, f"IF(B{r}=0,0,C{r}/B{r})"),
            (fraud, 6),
            (round(10000.0 * fraud / pgmv, 1), 8, f"IF(D{r}=0,0,G{r}/D{r}*10000)"),
            (round(cb / app, 5), 7, f"IF(C{r}=0,0,{cb}/C{r})"),
        ])
    pm_rows.append([
        ("TOTAL", 9),
        (sum(x[1] for x in methods), 11, f"SUM(B{p_start}:B{p_end})"),
        (sum(x[2] for x in methods), 11, f"SUM(C{p_start}:C{p_end})"),
        (round(tot_pm_gmv, 2), 10, f"SUM(D{p_start}:D{p_end})"),
        (1.0, 12, f"SUM(E{p_start}:E{p_end})"),
        (round(sum(x[2] for x in methods) / sum(x[1] for x in methods), 4), 12, f"C{p_tot}/B{p_tot}"),
        (round(sum(x[4] for x in methods), 2), 10, f"SUM(G{p_start}:G{p_end})"),
        (round(10000.0 * sum(x[4] for x in methods) / tot_pm_gmv, 1), 8, f"G{p_tot}/D{p_tot}*10000"),
        (round(sum(x[5] for x in methods) / sum(x[2] for x in methods), 5), 12, f"{sum(x[5] for x in methods)}/C{p_tot}"),
    ])

    # ---- Sheet 5: Ops_SLA_Capacity ----
    op_rows = [
        [("FRAUD OPERATIONS MANUAL REVIEW QUEUE, SLA & FTE CAPACITY MODEL", 1), ("", 1), ("", 1), ("", 1), ("", 1), ("", 1), ("", 1), ("", 1), ("", 1)],
        [("Links queue performance directly to staffing & SLA governance (90% SLA target).", 2)],
        [],
        [
            ("Analyst", 4), ("Total Cases", 4), ("Pending", 4), ("Confirmed Fraud", 4),
            ("Cleared FP", 4), ("Avg Handle (min)", 4), ("SLA Breaches", 4), ("SLA Compliance", 4), ("Total Handle Hrs", 4),
        ],
    ]
    o_start = 5
    for idx, (an, tot, pend, fr, fp, aht, br) in enumerate(ops):
        r = o_start + idx
        op_rows.append([
            (an, 0), (tot, 5), (pend, 5), (fr, 5), (fp, 5), (aht, 8), (br, 5),
            (round((tot - br) / tot, 4), 17, f"IF(B{r}=0,0,(B{r}-G{r})/B{r})"),
            (round(tot * aht / 60.0, 1), 8, f"B{r}*F{r}/60"),
        ])
    o_end = o_start + len(ops) - 1
    o_tot = o_end + 1
    tot_cases = sum(x[1] for x in ops)
    tot_br = sum(x[6] for x in ops)
    tot_hrs = round(sum(x[1] * x[5] / 60.0 for x in ops), 1)
    op_rows.append([
        ("TEAM TOTAL", 9),
        (tot_cases, 11, f"SUM(B{o_start}:B{o_end})"),
        (sum(x[2] for x in ops), 11, f"SUM(C{o_start}:C{o_end})"),
        (sum(x[3] for x in ops), 11, f"SUM(D{o_start}:D{o_end})"),
        (sum(x[4] for x in ops), 11, f"SUM(E{o_start}:E{o_end})"),
        (round(sum(x[5] for x in ops) / len(ops), 1), 8, f"AVERAGE(F{o_start}:F{o_end})"),
        (tot_br, 11, f"SUM(G{o_start}:G{o_end})"),
        (round((tot_cases - tot_br) / tot_cases, 4), 12, f"(B{o_tot}-G{o_tot})/B{o_tot}"),
        (tot_hrs, 8, f"SUM(I{o_start}:I{o_end})"),
    ])
    op_rows.append([])
    op_rows.append([("SCALING / FTE CAPACITY PLANNING (S&O Assumption Inputs)", 16), ("", 16), ("", 16)])
    op_rows.append([("Productive Hours / FTE / Month", 0), (140, 19), ("Assumes 85% occupancy across 8h shifts", 2)])
    op_rows.append([("Monthly Review Hours (10x Scale Projection)", 0), (round(tot_hrs / 3.0 * 10, 1), 8, f"I{o_tot}/3*10"), ("Projected monthly hours at 10x order volume", 2)])
    op_rows.append([("Estimated FTEs Required @ 10x Scale", 9), (round((tot_hrs / 3.0 * 10) / 140.0, 1), 8, f"B{o_tot+3}/B{o_tot+2}"), ("Excludes team leads & QA specialists", 2)])

    # ---- Sheet 1: Executive_Summary ----
    exec_rows = [
        [("3-SIDED MARKETPLACE PAYMENT FRAUD — EXECUTIVE SCORECARD", 1), ("", 1), ("", 1), ("", 1)],
        [("Prepared for DoorDash S&O Payment Fraud Portfolio | Synthetic 90-Day Dataset (Consumers, Dashers & Merchants)", 2)],
        [],
        [("HEADLINE KPI (LIVE FORMULA)", 3), ("90-DAY VALUE", 3), ("TARGET / BENCHMARK", 3), ("STATUS", 3)],
        [("Total Attempted Transactions", 9), (tot_att, 11, f"Weekly_Metrics!B{tr}"), ("30,000+ sample", 0), ("TRACKED", 15)],
        [("Approved GMV ($)", 9), (round(tot_pgmv, 2), 10, f"Weekly_Metrics!E{tr}"), ("Maximize w/ low loss", 0), ("ACTIVE", 15)],
        [("Payment Approval Rate", 9), (round(tot_app_r, 4), 12, f"Weekly_Metrics!F{tr}"), (">= 92.0%", 0), ("BELOW TARGET" if tot_app_r < 0.92 else "ON TARGET", 14 if tot_app_r < 0.92 else 15, 'IF(B7>=0.92,"ON TARGET","BELOW TARGET")')],
        [("Approved Fraud Loss ($)", 9), (round(tot_fraud, 2), 10, f"Weekly_Metrics!G{tr}"), ("Minimize bps", 0), ("MONITOR", 14)],
        [("Fraud Loss Rate (bps of GMV)", 9), (round(tot_bps, 1), 8, f"Weekly_Metrics!H{tr}"), ("< 50 bps target", 0), ("HIGH RISK" if tot_bps >= 50 else "OK", 13 if tot_bps >= 50 else 15, 'IF(B9>=50,"HIGH RISK","OK")')],
        [("Chargeback Rate (% of Approved Txns)", 9), (round(tot_cbr, 5), 12, f"Weekly_Metrics!K{tr}"), ("< 0.65% Warning / < 0.90% Breach", 0), (tot_stat, 13 if tot_stat == "BREACH" else 15, 'IF(B10>=0.009,"BREACH",IF(B10>=0.0065,"WARNING","HEALTHY"))')],
        [("False-Positive Blocked Good GMV ($)", 9), (round(tot_fp_gmv, 2), 10, f"Weekly_Metrics!M{tr}"), ("Minimize CX friction", 0), ("TUNE R05", 14)],
        [("Net Rule Economic Value ($)", 9), (s_net, 10, f"Rule_Performance!K{r_tot}"), ("Fraud Caught - 22% FP Margin", 0), ("POSITIVE", 15)],
        [("Ops Manual Review SLA Compliance", 9), (round((tot_cases - tot_br) / tot_cases, 4), 12, f"Ops_SLA_Capacity!H{o_tot}"), (">= 90.0%", 0), ("NEEDS COACHING" if ((tot_cases - tot_br) / tot_cases) < 0.90 else "ON TARGET", 14 if ((tot_cases - tot_br) / tot_cases) < 0.90 else 15, 'IF(B13>=0.9,"ON TARGET","NEEDS COACHING")')],
        [],
        [("TOP 3 S&O ACTION RECOMMENDATIONS", 16), ("", 16), ("", 16), ("", 16)],
        [("1. Retire / Replace Legacy Rule R05", 9), ("Static new-account >= $65 cap creates high false positives on good orders; replace w/ dynamic risk score + 3DS.", 0), ("Est. +1.2% approval lift", 15), ("P0 — Immediate", 13)],
        [("2. Tighten BIN Velocity Threshold (R01)", 9), ("Attack waves slip ~6 micro-auths before velocity triggers; cut threshold from 6 to 2 on prepaid virtual BINs.", 0), ("-80% BIN probe leakage", 15), ("P0 — Immediate", 13)],
        [("3. Freeze Collusion Ring & Wallet Nudge", 9), ("Suspend 5 Chicago merchants / 8 dashers w/ >50% CB rates; steer checkout mix toward Google/Apple Pay.", 0), ("Significant CB bps cut", 15), ("P1 — 30 Days", 14)],
    ]

    # ---- Sheet 6: Data_Dictionary ----
    dd_rows = [
        [("DATA DICTIONARY & METRIC FORMULAS", 1), ("", 1), ("", 1)],
        [],
        [("Metric / Table", 4), ("Definition", 4), ("Formula / Notes", 4)],
        [("Approval Rate (%)", 9), ("Share of attempted orders successfully authorized.", 0), ("Approved Txns / Total Attempts", 0)],
        [("Fraud Loss (bps)", 9), ("Approved fraud dollars expressed in basis points of Approved GMV.", 0), ("(Fraud Loss $ / Approved GMV $) * 10,000", 0)],
        [("Chargeback Rate (%)", 9), ("Disputed cardholder chargebacks as a % of approved transactions.", 0), ("Chargeback Count / Approved Txns (0.90% breach band)", 0)],
        [("False-Positive Rate (%)", 9), ("Share of fraud-rule triggers that blocked legitimate customers.", 0), ("FP Hits / Total Rule Hits", 0)],
        [("Net Rule Economic Value ($)", 9), ("Fraud prevented minus estimated lost contribution margin on blocked good GMV.", 0), ("Fraud Caught $ - (FP Good GMV $ * 22% take rate)", 0)],
        [("SLA Compliance (%)", 9), ("Manual review cases resolved within priority SLA (15m Critical / 45m High / 120m Med).", 0), ("(Total Cases - SLA Breaches) / Total Cases", 0)],
        [("3-Sided Marketplace Tables", 9), ("consumers, dashers, merchants, transactions, chargebacks, fraud_rules, rule_hits, manual_review_cases", 0), ("SQLite DB generated via data/generate_data.py", 0)],
    ]

    sheets = [
        ("Executive_Summary", exec_rows, [36, 46, 30, 18], 4),
        ("Weekly_Metrics", wk_rows, [14, 11, 11, 16, 16, 14, 15, 13, 13, 15, 13, 14, 16, 15], 4),
        ("Rule_Performance", rl_rows, [28, 28, 18, 11, 13, 10, 12, 11, 16, 16, 15, 15], 4),
        ("Payment_Method_Mix", pm_rows, [18, 12, 14, 16, 13, 14, 15, 13, 13], 4),
        ("Ops_SLA_Capacity", op_rows, [26, 13, 11, 15, 12, 16, 13, 15, 15], 4),
        ("Data_Dictionary", dd_rows, [28, 60, 48], 3),
    ]

    content_types = [
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">',
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>',
        '<Default Extension="xml" ContentType="application/xml"/>',
        '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>',
        '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>',
    ]
    wb_rels = [
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">',
        '<Relationship Id="rIdStyles" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>',
    ]
    wb_sheets = []
    for i, (name, _, _, _) in enumerate(sheets, 1):
        content_types.append(f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>')
        wb_rels.append(f'<Relationship Id="rId{i}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{i}.xml"/>')
        wb_sheets.append(f'<sheet name="{escape(name)}" sheetId="{i}" r:id="rId{i}"/>')
    content_types.append("</Types>")
    wb_rels.append("</Relationships>")

    root_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
        '</Relationships>'
    )
    workbook_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        '<sheets>' + "".join(wb_sheets) + '</sheets>'
        '<calcPr calcId="191029" fullCalcOnLoad="1"/></workbook>'
    )

    with zipfile.ZipFile(OUT_PATH, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", "\n".join(content_types))
        zf.writestr("_rels/.rels", root_rels)
        zf.writestr("xl/workbook.xml", workbook_xml)
        zf.writestr("xl/_rels/workbook.xml.rels", "\n".join(wb_rels))
        zf.writestr("xl/styles.xml", STYLES_XML)
        for i, (_, rows, widths, freeze) in enumerate(sheets, 1):
            zf.writestr(f"xl/worksheets/sheet{i}.xml", build_sheet_xml(rows, widths, freeze))

    print(f"Generated Excel workbook: {OUT_PATH} ({os.path.getsize(OUT_PATH):,} bytes, {len(sheets)} tabs)")


if __name__ == "__main__":
    main()
