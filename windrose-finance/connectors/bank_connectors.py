#!/usr/bin/env python3
"""Bank & card data connectors — normalize every Windrose money source to one row schema.

Sources covered:
  Ramp card   → REST API (OAuth2 client-credentials)   [automatic]
  Brex card   → REST API (OAuth2 client-credentials)   [automatic, needs app approval]
  SVB/FCB     → CSV exports (existing pipeline files)  [semi; API skeleton]
  AMEX card   → Data-Export CSV file                   [manual export]
  ICBC Sydney → statement CSV/Excel (PDF hook)         [manual export]

Normalized row:
  {
    "date": "YYYY-MM-DD", "counterparty": "...", "description": "...",
    "amount": <signed native>, "currency": "USD|AUD|EUR", "account": "...",
    "source": "ramp-api|brex-api|svb-csv|amex-file|icbc-file",
    "merchant_category": "...", "reference": "...", "state": "...",
    "spent_by_user": "...", "card_platform": "Ramp|Brex|AMEX|None",
  }

Usage:
  python bank_connectors.py --self-test
  python bank_connectors.py --pull ramp --json out.json        # needs RAMP_CLIENT_ID/SECRET
  python bank_connectors.py --pull brex --json out.json        # needs BREX_CLIENT_ID/SECRET
  python bank_connectors.py --svb data/finance/*.csv --json out.json
  python bank_connectors.py --amex amex-export.csv --json out.json
  python bank_connectors.py --icbc icbc-statement.csv --json out.json
"""
import argparse
import csv
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime


# ---------------------------------------------------------------------------
# OAuth2 helpers (stdlib only)
# ---------------------------------------------------------------------------

def _post_form(url, data):
    req = urllib.request.Request(url, data=urllib.parse.urlencode(data).encode())
    with urllib.request.urlopen(req) as r:
        return json.loads(r.read().decode())


def _get_json(url, token):
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"})
    with urllib.request.urlopen(req) as r:
        return json.loads(r.read().decode())


def _oauth_client_token(token_url, client_id, client_secret):
    """Client-credentials OAuth2 → access token."""
    data = _post_form(token_url, {
        "grant_type": "client_credentials",
        "client_id": client_id,
        "client_secret": client_secret,
    })
    return data["access_token"]


# ---------------------------------------------------------------------------
# Ramp
# ---------------------------------------------------------------------------

RAMP_TOKEN_URL = "https://api.ramp.com/v1/token"
RAMP_TX_URL = "https://api.ramp.com/v1/transactions"

_RAMP_STATE_MAP = {
    "COMPLETE": "CLEARED", "CLEARED": "CLEARED", "PENDING": "PENDING",
    "SETTLED": "CLEARED", "BLOCKED": "BLOCKED", "DECLINED": "DECLINED",
}


def pull_ramp(client_id=None, client_secret=None):
    """Pull Ramp transactions → normalized rows."""
    client_id = client_id or os.environ.get("RAMP_CLIENT_ID")
    client_secret = client_secret or os.environ.get("RAMP_CLIENT_SECRET")
    if not (client_id and client_secret):
        raise ValueError("RAMP_CLIENT_ID / RAMP_CLIENT_SECRET not set")

    token = _oauth_client_token(RAMP_TOKEN_URL, client_id, client_secret)
    rows, offset, limit = [], 0, 200
    while True:
        data = _get_json(f"{RAMP_TX_URL}?limit={limit}&offset={offset}", token)
        items = data.get("data") or []
        for tx in items:
            amt = (tx.get("amount") or {}).get("amount")
            rows.append({
                "date": (tx.get("posted_date") or tx.get("user_transactions") or [{}])[0].get("posted_date", "")[:10] if tx.get("posted_date") else "",
                "counterparty": tx.get("merchant_name") or "",
                "description": tx.get("merchant_name") or "",
                "amount": round(float(amt), 2) if amt is not None else None,
                "currency": (tx.get("amount") or {}).get("currency", "USD"),
                "account": "Ramp Corporate Card",
                "source": "ramp-api",
                "merchant_category": tx.get("merchant_category") or "",
                "reference": tx.get("id") or "",
                "state": _RAMP_STATE_MAP.get((tx.get("transaction_state") or "").upper(), tx.get("transaction_state")),
                "spent_by_user": (tx.get("user_transactions") or [{}])[0].get("user") if tx.get("user_transactions") else None,
                "card_platform": "Ramp",
            })
        if len(items) < limit:
            break
        offset += limit
    return rows


# ---------------------------------------------------------------------------
# Brex
# ---------------------------------------------------------------------------

BREX_TOKEN_URL = "https://api.brex.com/v2/oauth2/token"
BREX_CARD_TX_URL = "https://api.brex.com/v2/transactions/card/primary"
BREX_CASH_TX_URL = "https://api.brex.com/v1/transactions/cash/primary"


def _normalize_brex_tx(tx):
    """Normalize one raw Brex API card-transaction object (verified structure)."""
    amt = tx.get("amount") or {}
    raw_amt = amt.get("amount")
    if raw_amt is None:
        return None
    merchant = tx.get("merchant") or {}
    return {
        "date": (tx.get("posted_at_date") or tx.get("initiated_at_date") or "")[:10],
        "counterparty": merchant.get("raw_descriptor") or tx.get("description") or "",
        "description": tx.get("description") or "",
        "amount": round(float(raw_amt) / 100.0, 2),  # minor → major units
        "currency": amt.get("currency", "USD"),
        "account": "Brex Corporate Card",
        "source": "brex-api",
        "merchant_category": merchant.get("mcc") or "",
        "reference": tx.get("id") or "",
        "state": tx.get("type") or "",   # PURCHASE/REFUND/COLLECTION
        "spent_by_user": None,
        "card_platform": "Brex",
    }


def pull_brex(client_id=None, client_secret=None):
    """Pull Brex card transactions → normalized rows.

    Verified against Windrose-RAW-CC-LookThrough-Global.json (2,111 Brex rows):
      - response amounts are in MINOR UNITS (cents): 16625 == $166.25
      - date fields are posted_at_date / initiated_at_date
      - merchant name lives in merchant.raw_descriptor, category in merchant.mcc
      - type is PURCHASE / REFUND / COLLECTION (COLLECTION = card settlement cash
        movement; downstream loader dedupes against the SVB Brex settlement rows)
    """
    client_id = client_id or os.environ.get("BREX_CLIENT_ID")
    client_secret = client_secret or os.environ.get("BREX_CLIENT_SECRET")
    if not (client_id and client_secret):
        raise ValueError("BREX_CLIENT_ID / BREX_CLIENT_SECRET not set")

    token = _oauth_client_token(BREX_TOKEN_URL, client_id, client_secret)
    rows, cursor = [], None
    for url in (BREX_CARD_TX_URL, BREX_CASH_TX_URL):
        while True:
            u = f"{url}?limit=200" + (f"&cursor={cursor}" if cursor else "")
            try:
                data = _get_json(u, token)
            except urllib.error.HTTPError as e:
                if e.code == 404:  # cash endpoint may not exist on some plans
                    break
                raise
            items = data.get("items") or []
            for tx in items:
                row = _normalize_brex_tx(tx)
                if row is not None:
                    rows.append(row)
            cursor = data.get("next_cursor")
            if not items or not cursor:
                break
    return rows


# ---------------------------------------------------------------------------
# SVB / First Citizens (file-based; API skeleton)
# ---------------------------------------------------------------------------

SVB_CSV_DEFAULTS = [
    "Windrose-RAW-SVB-Balances-Transactions-2025.csv",
    "Windrose-RAW-SVB-Balances-Transactions-2026.csv",
]


def parse_svb_csv(path):
    """Parse an SVB/First Citizens transaction export CSV → normalized rows.

    SVB exports carry a metadata line ('From: ..., To: ...') above the real
    header, so we scan forward until a row that looks like the header.
    """
    rows = []
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        raw = list(csv.reader(f))
    if not raw:
        return rows
    header_idx = 0
    for i, line in enumerate(raw):
        flat = " ".join(x for x in line if x).lower()
        if "date" in flat and ("credit amount" in flat or "debit amount" in flat):
            header_idx = i
            break
    header = raw[header_idx]
    for line in raw[header_idx + 1:]:
        if not line or not line[0]:
            continue
        row = dict(zip(header, line))
        if not row.get("Date"):
            continue
        date = _to_iso(row["Date"])
        credit = _num(row.get("Credit Amount"))
        debit = _num(row.get("Debit Amount"))
        amount = credit if credit else (-debit if debit else 0.0)
        rows.append({
            "date": date,
            "counterparty": _extract_svb_payee(row.get("Description") or ""),
            "description": row.get("Description") or "",
            "amount": round(amount, 2),
            "currency": row.get("Currency") or "USD",
            "account": f"SVB **{str(row.get('Account Number') or '')[-4:]}",
            "source": "svb-csv",
            "merchant_category": "",
            "reference": row.get("Bank Ref #") or "",
            "state": "CLEARED",
            "spent_by_user": None,
            "card_platform": None,
        })
    return rows


def _extract_svb_payee(desc):
    """Pull the BNF payee out of an SVB wire description."""
    m = re.search(r";BNF\s+([^;]+)", desc)
    if m:
        return m.group(1).strip()
    return desc


def pull_svb_csv(paths=None):
    """Parse all SVB CSV exports (default: the two raw pipeline files)."""
    base = os.path.dirname(os.path.abspath(__file__))
    paths = paths or [os.path.join(base, p) for p in SVB_CSV_DEFAULTS if os.path.exists(os.path.join(base, p))]
    out = []
    for p in paths:
        out.extend(parse_svb_csv(p))
    return out


# First Citizens API skeleton — requires a signed cash-management API contract.
# SVB_API_URL = "https://api.firstcitizens.com/..."  # TODO: fill from FCB developer portal
# def pull_svb_api(token): ...  # once contract in place


# ---------------------------------------------------------------------------
# AMEX Data Export (file)
# ---------------------------------------------------------------------------

def parse_amex_csv(path):
    """Parse an AMEX Data Export CSV (column-name autodetect) → normalized rows."""
    with open(path, "r", encoding="utf-8-sig") as f:
        sample = f.read(2048)
        f.seek(0)
        reader = csv.DictReader(f)
        if not reader.fieldnames:
            return []
        cols = [c.strip().lower() for c in reader.fieldnames]
    # column autodetect
    def pick(*names):
        for n in names:
            for i, c in enumerate(cols):
                if n in c:
                    return reader.fieldnames[i]
        return None

    c_date = pick("date", "transaction date", "posted date")
    c_desc = pick("description", "merchant", "narrative")
    c_amt = pick("amount")
    c_ccy = pick("currency", "ccy")
    c_cat = pick("category", "mcc")
    c_ref = pick("reference", "extended", "ref number")
    if not (c_date and c_amt):
        raise ValueError(f"AMEX CSV columns not recognized: {reader.fieldnames}")

    rows = []
    with open(path, "r", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            amt = _num(row.get(c_amt))
            if amt is None:
                continue
            date = _to_iso(row.get(c_date))
            if not date:
                continue
            desc = (row.get(c_desc) or "").strip()
            rows.append({
                "date": date,
                "counterparty": desc,
                "description": desc,
                "amount": round(amt, 2),
                "currency": (row.get(c_ccy) if c_ccy else None) or "USD",
                "account": "AMEX Corporate Card",
                "source": "amex-file",
                "merchant_category": (row.get(c_cat) if c_cat else "") or "",
                "reference": (row.get(c_ref) if c_ref else "") or "",
                "state": "CLEARED",
                "spent_by_user": None,
                "card_platform": "AMEX",
            })
    return rows


# ---------------------------------------------------------------------------
# ICBC Sydney (file)
# ---------------------------------------------------------------------------

def parse_icbc_statement(path):
    """Parse an ICBC Sydney statement CSV/Excel-export → normalized rows.

    Autodetects DR/CR columns (or signed amount) and the date column.
    PDF hook: if the path ends in .pdf, try `pdftotext -layout` (if installed).
    """
    ext = os.path.splitext(path)[1].lower()
    text = None
    if ext == ".pdf":
        import subprocess
        try:
            out = subprocess.run(["pdftotext", "-layout", path, "-"],
                                 capture_output=True, text=True)
            text = out.stdout or ""
        except FileNotFoundError:
            raise ValueError("ICBC PDF: install poppler (pdftotext) first, or export CSV from ICBC portal")
        rows = _parse_icbc_text(text)
    else:
        with open(path, "r", encoding="utf-8-sig", errors="replace") as f:
            rows = _parse_icbc_csv(f)
    return rows


def _parse_icbc_csv(f):
    rows = []
    for row in csv.DictReader(f):
        cols = {k.strip().lower(): v for k, v in row.items() if k}
        if not any(k in cols for k in ("date", "transaction date", "value date", "记账日期", "日期")):
            continue
        date = _to_iso(_first(cols, ("date", "transaction date", "value date", "记账日期", "日期")))
        if not date:
            continue
        desc = _first(cols, ("description", "narrative", "摘要", "交易摘要", "details")) or ""
        dr = _num(_first(cols, ("debit", "dr", "支出", "借方", "withdrawal")))
        cr = _num(_first(cols, ("credit", "cr", "收入", "贷方", "deposit")))
        amount = cr if cr else (-dr if dr else _num(_first(cols, ("amount", "金额", "balance", "交易金额"))))
        ccy = _first(cols, ("currency", "币种", "ccy")) or "AUD"
        rows.append({
            "date": date, "counterparty": desc, "description": desc,
            "amount": round(amount or 0.0, 2), "currency": ccy,
            "account": "ICBC Sydney **000000000", "source": "icbc-file",
            "merchant_category": "", "reference": _first(cols, ("reference", "参考号", "交易流水号")) or "",
            "state": "CLEARED", "spent_by_user": None, "card_platform": None,
        })
    return rows


def _parse_icbc_text(text):
    rows = []
    for line in text.splitlines():
        m = re.match(r"\s*(\d{2}/\d{2}/\d{4}|\d{4}-\d{2}-\d{2})\s+(.+?)\s+(-?[\d,]+\.\d{2})\s*$", line)
        if not m:
            continue
        date = _to_iso(m.group(1))
        desc = m.group(2).strip()
        amt = _num(m.group(3))
        rows.append({
            "date": date, "counterparty": desc, "description": desc,
            "amount": round(amt or 0.0, 2), "currency": "AUD",
            "account": "ICBC Sydney **000000000", "source": "icbc-file",
            "merchant_category": "", "reference": "", "state": "CLEARED",
            "spent_by_user": None, "card_platform": None,
        })
    return rows


# ---------------------------------------------------------------------------
# shared helpers
# ---------------------------------------------------------------------------

def _to_iso(s):
    if not s:
        return None
    s = str(s).strip()
    for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%d/%m/%Y", "%d-%m-%Y", "%Y%m%d"):
        try:
            return datetime.strptime(s, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    return s[:10]


def _num(s):
    if s is None or str(s).strip() in ("", "-"):
        return None
    try:
        return float(str(s).replace(",", "").replace(" ", ""))
    except ValueError:
        return None


def _first(d, keys):
    for k in keys:
        if k in d and d[k]:
            return d[k].strip()
    return None


# ---------------------------------------------------------------------------
# orchestrator / CLI
# ---------------------------------------------------------------------------

def refresh(pull_ramp_=False, pull_brex_=False, svb_paths=None, amex_path=None, icbc_path=None):
    """Run the requested sources and return {source: rows} plus totals."""
    result = {}
    if pull_ramp_:
        result["ramp-api"] = pull_ramp()
    if pull_brex_:
        result["brex-api"] = pull_brex()
    if svb_paths:
        result["svb-csv"] = pull_svb_csv(svb_paths)
    if amex_path:
        result["amex-file"] = parse_amex_csv(amex_path)
    if icbc_path:
        result["icbc-file"] = parse_icbc_statement(icbc_path)
    return result


def main():
    ap = argparse.ArgumentParser(description="Windrose bank & card data connectors")
    ap.add_argument("--pull", choices=["ramp", "brex"], help="pull via API (needs env credentials)")
    ap.add_argument("--svb", nargs="*", help="parse SVB CSV export file(s)")
    ap.add_argument("--amex", help="parse AMEX Data Export CSV file")
    ap.add_argument("--icbc", help="parse ICBC Sydney statement file (csv/xlsx/pdf)")
    ap.add_argument("--json", help="write normalized rows to JSON (one array per source)")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()

    if args.self_test:
        return self_test()

    result = refresh(
        pull_ramp_=args.pull == "ramp",
        pull_brex_=args.pull == "brex",
        svb_paths=args.svb,
        amex_path=args.amex,
        icbc_path=args.icbc,
    )
    if args.json:
        with open(args.json, "w") as f:
            json.dump(result, f, ensure_ascii=False, indent=1)
        print(f"written: {args.json}")
    for src, rows in result.items():
        total = sum(r["amount"] or 0 for r in rows)
        print(f"{src}: {len(rows)} rows, net {total:,.2f}")
    return 0


# ---------------------------------------------------------------------------
# self-test with embedded samples
# ---------------------------------------------------------------------------

_AMEX_SAMPLE = """Date,Description,Card Member,Account #,Amount,Category
2026-06-02,AMZN MKTP US,John Doe,10001,-123.45,Shopping
2026-06-03,DELTA AIR LINES,John Doe,10001,-890.00,Airfare
2026-06-10,PAYMENT RECEIVED,John Doe,10001,5000.00,Payment
"""

_ICBC_CSV_SAMPLE = """Transaction Date,Value Date,Description,Debit,Credit,Currency,Reference
2026-05-07,2026-05-07,OSKO REF:Salary Qilong Wei,10340.00,,AUD,REF001
2026-05-13,2026-05-13,REM to Windrose Australia Pty Ltd,9686.10,,AUD,REF002
2026-06-20,2026-06-20,INTEREST RECEIVED,,45.67,AUD,REF003
"""


def self_test():
    ok = True
    try:
        # Brex raw structure as verified in Windrose-RAW-CC-LookThrough-Global.json
        brex_raw = {
            "id": "bitr_example000000000000000",
            "card_id": "ncard_example00000000000000",
            "description": "Slack",
            "amount": {"amount": 16625, "currency": "USD"},   # minor units!
            "initiated_at_date": "2026-08-10",
            "posted_at_date": "2026-08-10",
            "type": "PURCHASE",
            "merchant": {"raw_descriptor": "SLACK T0BHH9DEA2C", "mcc": "5734", "country": "USA"},
        }
        row = _normalize_brex_tx(brex_raw)
        print("BREX normalize:", row)
        assert row["amount"] == 166.25, f"minor-unit bug: {row['amount']}"
        assert row["date"] == "2026-08-10"
        assert row["counterparty"] == "SLACK T0BHH9DEA2C"
        assert row["merchant_category"] == "5734"
        assert row["state"] == "PURCHASE"
        print("  OK")
    except Exception as e:
        ok = False
        print("  FAIL:", e)

    try:
        amex = parse_amex_csv(_write_tmp(_AMEX_SAMPLE))
        print("AMEX:", len(amex), "rows")
        assert len(amex) == 3
        assert amex[0]["amount"] == -123.45
        assert amex[2]["amount"] == 5000.00
        assert amex[0]["counterparty"] == "AMZN MKTP US"
        assert amex[0]["date"] == "2026-06-02"
        print("  OK")
    except Exception as e:
        ok = False
        print("  FAIL:", e)

    try:
        icbc = parse_icbc_statement(_write_tmp(_ICBC_CSV_SAMPLE, ".csv"))
        print("ICBC:", len(icbc), "rows")
        assert len(icbc) == 3
        assert icbc[0]["amount"] == -10340.00
        assert icbc[1]["amount"] == -9686.10
        assert icbc[2]["amount"] == 45.67
        assert icbc[0]["currency"] == "AUD"
        print("  OK")
    except Exception as e:
        ok = False
        print("  FAIL:", e)

    try:
        svb = pull_svb_csv()
        print("SVB:", len(svb), "rows (from existing pipeline exports)")
        assert len(svb) > 0
        print("  OK")
    except Exception as e:
        ok = False
        print("  FAIL:", e)

    print("\nRESULT:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


def _write_tmp(content, ext=".csv"):
    import tempfile
    fd, path = tempfile.mkstemp(suffix=ext)
    with os.fdopen(fd, "w") as f:
        f.write(content)
    return path


if __name__ == "__main__":
    sys.exit(main())
