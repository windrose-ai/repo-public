#!/usr/bin/env python3
"""camt.053 / MT940 bank statement parser — KBC & Belfius (and any EU bank).

Parses machine-readable bank statement files into a normalized schema so the
Windrose GL pipeline (build_us_dataset.py / be_data.py) can ingest them.

Normalized output (per statement):
{
  "account": "BE00 0000 0000 0000",
  "currency": "EUR",
  "statement_ref": "...",
  "period_from": "YYYY-MM-DD",
  "period_to": "YYYY-MM-DD",
  "opening_balance": 1234.56,
  "closing_balance": 4567.89,
  "transactions": [
    {
      "booking_date": "YYYY-MM-DD",
      "value_date": "YYYY-MM-DD",
      "amount": -123.45,            # signed: negative = debit/outflow
      "dr_cr": "D",                 # D or C
      "currency": "EUR",
      "counterparty_name": "...",
      "counterparty_iban": "...",
      "counterparty_bic": "...",
      "remittance_info": "...",
      "reference": "...",
      "tx_type": "NTRF"
    }
  ]
}

Usage:
  python bank_statement_parser.py <file> -o out.json [--csv out.csv]
  python bank_statement_parser.py --self-test
"""
import argparse
import csv
import io
import json
import os
import re
import sys
import xml.etree.ElementTree as ET
from datetime import datetime


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

def _local_name(tag):
    """Strip XML namespace from an ElementTree tag."""
    return tag.rsplit("}", 1)[-1] if "}" in tag else tag


def _find_local(root, name):
    """Find first descendant element whose local name == name."""
    for el in root.iter():
        if _local_name(el.tag) == name:
            return el
    return None


def _findall_local(root, name):
    return [el for el in root.iter() if _local_name(el.tag) == name]


def _text(el):
    return (el.text or "").strip() if el is not None else ""


def _parse_date(s):
    """Accept ISO (YYYY-MM-DD), SWIFT (YYMMDD), or camt ISO datetime."""
    if not s:
        return None
    s = str(s).strip()
    if s.isdigit() and len(s) == 6:  # SWIFT YYMMDD (must precede %Y%m%d)
        try:
            return datetime.strptime(s, "%y%m%d").strftime("%Y-%m-%d")
        except ValueError:
            pass
    for fmt in ("%Y-%m-%d", "%Y-%m-%dT%H:%M:%S", "%Y%m%d", "%d-%m-%Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(s, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    return s[:10]


def _parse_amount(s):
    s = str(s).strip().replace(" ", "").replace(".", "")
    s = s.replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


# ---------------------------------------------------------------------------
# camt.053 parser (ISO 20022 XML)
# ---------------------------------------------------------------------------

def parse_camt053(xml_text):
    root = ET.fromstring(xml_text)

    # Locate the statement block: BkToCstmrStmt/Stmt or BkToCstmrAcctRpt/Rpt
    stmt = None
    for el in root.iter():
        if _local_name(el.tag) in ("Stmt", "Rpt"):
            stmt = el
            break
    if stmt is None:
        raise ValueError("no Stmt/Rpt block found in camt file")

    def f(root_, name, first=True):
        found = _findall_local(root_, name)
        return (found[0] if found else None) if first else found

    account = None
    iban_el = _find_local(stmt, "IBAN")
    if iban_el is None:
        iban_el = _find_local(stmt, "BBAN")
    if iban_el is not None:
        account = _text(iban_el)

    currency = None
    amt_el = _find_local(stmt, "Amt")
    if amt_el is not None:
        currency = amt_el.get("Ccy")

    statement_ref = _text(f(stmt, "Id"))
    period_from = period_to = None
    fr_el = f(stmt, "Fr")
    if fr_el is None:
        fr_el = f(stmt, "StartDt")
    to_el = f(stmt, "To")
    if to_el is None:
        to_el = f(stmt, "EndDt")
    period_from = _parse_date(_text(fr_el)) if fr_el is not None else None
    period_to = _parse_date(_text(to_el)) if to_el is not None else None

    balances = {}
    for bal in _findall_local(stmt, "Bal"):
        cd = _text(f(bal, "Cd"))
        amt = f(bal, "Amt")
        cdi_el = _find_local(bal, "CdtDbtInd")
        if cd and amt is not None:
            sign = 1.0 if _text(cdi_el).startswith("CRDT") else -1.0
            balances[cd] = round(_parse_amount(_text(amt)) * sign, 2)

    transactions = []
    for ntry in _findall_local(stmt, "Ntry"):
        amt = f(ntry, "Amt")
        amount = _parse_amount(_text(amt)) if amt is not None else None
        cdi = _text(f(ntry, "CdtDbtInd"))
        if amount is not None:
            amount = -abs(amount) if cdi.startswith("DBIT") else abs(amount)

        booking_date = None
        bd = f(ntry, "BookgDt")
        if bd is not None:
            booking_date = _parse_date(_text(_find_local(bd, "Dt")))
        if not booking_date:
            bd = f(ntry, "Dt")
            booking_date = _parse_date(_text(bd))

        value_date = None
        vd = f(ntry, "ValDt")
        if vd is not None:
            value_date = _parse_date(_text(_find_local(vd, "Dt")))

        ref = _text(f(ntry, "NtryRef")) or _text(f(ntry, "Ref"))
        tx_type = None
        btc = f(ntry, "BankTxnCd")
        if btc is None:
            btc = f(ntry, "Prtry")
        if btc is not None:
            tx_type = _text(f(btc, "Cd"))
            if not tx_type:
                tx_type = _text(f(btc, "Prtry"))

        # Try the richer TxDtls block (camt.053 usually has it)
        cp_name = cp_iban = cp_bic = remit = None
        txdtls = f(ntry, "TxDtls")
        if txdtls is not None:
            rltd = f(txdtls, "RltdPties")
            if rltd is not None:
                dbtr = f(rltd, "Dbtr")
                cdtr = f(rltd, "Cdtr")
                party = cdtr if cdtr is not None else dbtr
                if party is not None:
                    cp_name = _text(f(party, "Nm"))
                    p_id = f(party, "Id")
                    if p_id is not None:
                        cp_iban = _text(f(p_id, "IBAN"))
            agt = f(rltd, "CdtrAgt")
            if agt is None:
                agt = f(rltd, "DbtrAgt")
            if agt is not None:
                cp_bic = _text(f(agt, "BICFI"))
            remit = _text(f(txdtls, "Ustrd"))
            if not remit:
                remit = _text(f(txdtls, "RmtInf"))
            if not tx_type:
                btc2 = f(txdtls, "BankTxnCd")
                if btc2 is not None:
                    tx_type = _text(f(btc2, "Cd"))

        if not cp_name:
            # fall back to unstructured additional info
            cp_name = _text(f(ntry, "AddtlNtryInf"))
        if not remit:
            remit = _text(f(ntry, "AddtlNtryInf")) if cp_name else None

        transactions.append({
            "booking_date": booking_date,
            "value_date": value_date,
            "amount": amount,
            "dr_cr": "D" if (amount or 0) < 0 else "C",
            "currency": currency,
            "counterparty_name": cp_name,
            "counterparty_iban": cp_iban,
            "counterparty_bic": cp_bic,
            "remittance_info": remit,
            "reference": ref,
            "tx_type": tx_type,
        })

    return {
        "account": account,
        "currency": currency,
        "statement_ref": statement_ref,
        "period_from": period_from,
        "period_to": period_to,
        "opening_balance": balances.get("OpeningBalance"),
        "closing_balance": balances.get("ClosingBalance"),
        "transactions": transactions,
    }


# ---------------------------------------------------------------------------
# MT940 parser (SWIFT text)
# ---------------------------------------------------------------------------

def _split_swift_blocks(text):
    """Split a SWIFT message into blocks {n:...}."""
    blocks = {}
    for m in re.finditer(r"\{(\d+):([^}]*)\}", text):
        blocks[m.group(1)] = m.group(2)
    return blocks


def _parse_mt940_fields(block4):
    """Parse {4:...} into {XX: [lines...]} handling repeated fields and '-' continuations."""
    fields = {}
    current = None
    for raw_line in block4.splitlines():
        line = raw_line.rstrip("\r")
        if not line:
            continue
        # SWIFT continuation: line starts with '-' (space-dash)
        if current and (line.startswith("-") or line.startswith(" -")):
            fields[current][-1] += line.lstrip("- ")
            continue
        m = re.match(r":(\d{2}[A-Z]?):", line)
        if m:
            current = m.group(1)
            fields.setdefault(current, []).append(line[m.end():])
        else:
            # stray content after the last field
            if current:
                fields[current][-1] += line
    return {k: v for k, v in fields.items()}


# MT940 :61: layout: Value date (YYMMDD) + Entry date (MMDD, optional) + D/C
# + Amount + Type (3-4 chars) + optional '/<ref>'.
_FIELD61 = re.compile(
    r"^(?P<vdate>\d{6})"
    r"(?:(?P<edate>\d{4}))?"
    r"(?P<dc>[DC])"
    r"(?P<amt>[\d,]+)"
    r"(?P<type>[A-Z]{3,4})"
    r"(?:/(?P<ref>[^\n]*))?"
)


def _parse_field61(raw):
    m = _FIELD61.match(raw.strip())
    if not m:
        return None
    booking = _parse_date(m.group("vdate"))
    value = booking
    amount = _parse_amount(m.group("amt"))
    if amount is None:
        return None
    amount = -abs(amount) if m.group("dc") == "D" else abs(amount)
    ref = (m.group("ref") or "").strip().strip("/")
    return {
        "booking_date": booking,
        "value_date": value,
        "amount": amount,
        "dr_cr": m.group("dc"),
        "reference": ref,
        "tx_type": m.group("type"),
    }


def _clean_desc(s):
    # MT940 :86: uses '?00'...'?99' structured codes; strip them for a readable string
    s = re.sub(r"\?\d{2}", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def parse_mt940(text):
    blocks = _split_swift_blocks(text)
    fields = _parse_mt940_fields(blocks.get("4", ""))

    account = (fields.get("25") or [""])[0].strip()
    currency = None
    for tag in ("60F", "60M", "62F", "62M", "64"):
        vals = fields.get(tag)
        if vals:
            m = re.match(r"[DC]\d{6}([A-Z]{3})", vals[0].strip())
            if m:
                currency = m.group(1)
                break

    def balance_of(tag):
        vals = fields.get(tag)
        if not vals:
            return None
        m = re.match(r"(?P<dc>[DC])(?P<date>\d{6})(?P<ccy>[A-Z]{3})(?P<amt>[\d,]+)", vals[0].strip())
        if not m:
            return None
        amt = _parse_amount(m.group("amt"))
        if amt is None:
            return None
        return -abs(amt) if m.group("dc") == "D" else abs(amt)

    transactions = []
    for raw in fields.get("61", []):
        tx = _parse_field61(raw)
        if tx is None:
            continue
        tx["currency"] = currency
        tx["counterparty_name"] = None
        tx["counterparty_iban"] = None
        tx["counterparty_bic"] = None
        tx["remittance_info"] = None
        transactions.append(tx)

    # Attach :86: descriptions to transactions (they follow the corresponding :61:)
    descs = fields.get("86", [])
    for i, tx in enumerate(transactions):
        if i < len(descs):
            raw = descs[i]
            cleaned = _clean_desc(raw)
            tx["remittance_info"] = cleaned
            # Structured MT940 tags: ?20 = counterparty name, ?21 = account,
            # ?60-?64 = remittance info.
            m20 = re.search(r"\?20([^?]*)", raw)
            m60 = re.search(r"\?6[0-9]([^?]*)", raw)
            if m20:
                tx["counterparty_name"] = _clean_desc(m20.group(1))
            if m60:
                tx["remittance_info"] = _clean_desc(m60.group(1)) or cleaned
            if not tx.get("counterparty_name"):
                tx["counterparty_name"] = cleaned[:120]

    opening = balance_of("60F")
    if opening is None:
        opening = balance_of("60M")
    closing = balance_of("62F")
    if closing is None:
        closing = balance_of("62M")

    return {
        "account": account,
        "currency": currency,
        "statement_ref": (fields.get("20") or [""])[0].strip()
                          or (fields.get("28C") or [""])[0].strip(),
        "period_from": None,
        "period_to": None,
        "opening_balance": opening,
        "closing_balance": closing,
        "transactions": transactions,
    }


# ---------------------------------------------------------------------------
# entry point / CLI
# ---------------------------------------------------------------------------

def detect_format(path):
    with open(path, "rb") as f:
        head = f.read(4096)
    if head.lstrip().startswith(b"<"):
        return "camt"
    if b"{1:F" in head or b":20:" in head:
        return "mt940"
    return "unknown"


def parse_file(path):
    fmt = detect_format(path)
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        content = f.read()
    if fmt == "camt":
        return parse_camt053(content), fmt
    if fmt == "mt940":
        return parse_mt940(content), fmt
    raise ValueError(f"unsupported file format: {path}")


def to_csv_rows(statement):
    rows = []
    for tx in statement["transactions"]:
        amt = tx.get("amount") or 0.0
        rows.append({
            "Accounting date": tx.get("booking_date", ""),
            "Value date": tx.get("value_date", ""),
            "Counterparty Name": tx.get("counterparty_name", ""),
            "Counterparty IBAN": tx.get("counterparty_iban", ""),
            "Counterparty BIC": tx.get("counterparty_bic", ""),
            "Currency": tx.get("currency", ""),
            "Credit": abs(amt) if amt > 0 else "",
            "Debit": abs(amt) if amt < 0 else "",
            "Amount": round(amt, 2),
            "Description": tx.get("remittance_info", ""),
            "Reference": tx.get("reference", ""),
            "Tx Type": tx.get("tx_type", ""),
        })
    return rows


def main():
    ap = argparse.ArgumentParser(description="Parse camt.053 / MT940 bank statements")
    ap.add_argument("file", nargs="?", help="bank statement file (XML or MT940 text)")
    ap.add_argument("-o", "--output", help="write normalized JSON here")
    ap.add_argument("--csv", help="also write normalized CSV here")
    ap.add_argument("--self-test", action="store_true", help="run embedded sample parse and exit")
    args = ap.parse_args()

    if args.self_test:
        return self_test()

    stmt, fmt = parse_file(args.file)
    print(json.dumps(stmt, ensure_ascii=False, indent=1))
    if args.output:
        with open(args.output, "w") as f:
            json.dump(stmt, f, ensure_ascii=False, indent=1)
        print(f"\n[format={fmt}] written: {args.output}")
    if args.csv:
        rows = to_csv_rows(stmt)
        with open(args.csv, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()) if rows else [])
            if rows:
                w.writeheader()
                w.writerows(rows)
        print(f"[csv] written: {args.csv}")


# ---------------------------------------------------------------------------
# self-test
# ---------------------------------------------------------------------------

_SAMPLE_CAMT = """<?xml version="1.0" encoding="UTF-8"?>
<Document xmlns="urn:iso:std:iso:20022:tech:xsd:camt.053.001.08">
  <BkToCstmrStmt>
    <Stmt>
      <Id>KBC-2024-0001</Id>
      <Acct><Id><IBAN>BE00 0000 0000 0000</IBAN></Id></Acct>
      <Bal><Tp><CdOrPrtry><Cd>OpeningBalance</Cd></CdOrPrtry></Tp>
        <Amt Ccy="EUR">0,00</Amt><CdtDbtInd>CRDT</CdtDbtInd></Bal>
      <Bal><Tp><CdOrPrtry><Cd>ClosingBalance</Cd></CdOrPrtry></Tp>
        <Amt Ccy="EUR">12345,67</Amt><CdtDbtInd>CRDT</CdtDbtInd></Bal>
      <Ntry>
        <Amt Ccy="EUR">5000,00</Amt><CdtDbtInd>CRDT</CdtDbtInd>
        <BookgDt><Dt>2024-09-16</Dt></BookgDt>
        <ValDt><Dt>2024-09-16</Dt></ValDt>
        <Ref>ENTRY001</Ref>
        <NtryDtls><TxDtls>
          <RltdPties><Cdtr><Nm>Windrose Holdings Limited NV</Nm></Cdtr></RltdPties>
          <RltdAgts><CdtrAgt><FinInstnId><BICFI>KBCBBEBB</BICFI></FinInstnId></CdtrAgt></RltdAgts>
          <RmtInf><Ustrd>Capital injection</Ustrd></RmtInf>
          <Ref><EndToEndId>E2E-001</EndToEndId></Ref>
        </TxDtls></NtryDtls>
        <BankTxnCd><Domn><Cd>NTRF</Cd></Domn></BankTxnCd>
      </Ntry>
      <Ntry>
        <Amt Ccy="EUR">1500,00</Amt><CdtDbtInd>DBIT</CdtDbtInd>
        <BookgDt><Dt>2024-09-17</Dt></BookgDt>
        <Ref>ENTRY002</Ref>
        <NtryDtls><TxDtls>
          <RltdPties><Dbtr><Nm>ACME Consulting NV</Nm></Dbtr></RltdPties>
          <RmtInf><Ustrd>Consulting fee Sept</Ustrd></RmtInf>
        </TxDtls></NtryDtls>
      </Ntry>
    </Stmt>
  </BkToCstmrStmt>
</Document>
"""

_SAMPLE_MT940 = """{1:F01KBCBBEBBXXXX0000000000}{2:I940KBCBBEBBXXXXN}{4:
:20:KBC-2024-0001
:25:BE00 0000 0000 0000
:28C:001/001
:60F:C240916EUR0000000000,00
:61:2409160916C5000,00NTRF//E2E-001
:86:?20Windrose Holdings Limited NV?60Capital injection
:61:2409170917D1500,00NTRF//E2E-002
:86:?00NTRF?20ACME Consulting NV?21BE99999999999999?60Consulting fee Sept
:62F:C240917EUR0000035000,00
-}
"""


def self_test():
    ok = True
    print("== camt.053 sample ==")
    try:
        s = parse_camt053(_SAMPLE_CAMT)
        print(json.dumps(s, ensure_ascii=False, indent=1))
        assert s["account"] == "BE00 0000 0000 0000"
        assert len(s["transactions"]) == 2
        assert s["transactions"][0]["amount"] == 5000.00
        assert s["transactions"][1]["amount"] == -1500.00
        assert s["transactions"][0]["counterparty_name"] == "Windrose Holdings Limited NV"
        print("OK")
    except Exception as e:
        ok = False
        print("FAIL:", e)

    print("\n== MT940 sample ==")
    try:
        s = parse_mt940(_SAMPLE_MT940)
        print(json.dumps(s, ensure_ascii=False, indent=1))
        assert s["account"] == "BE00 0000 0000 0000"
        assert len(s["transactions"]) == 2
        assert s["transactions"][0]["amount"] == 5000.00
        assert s["transactions"][1]["amount"] == -1500.00
        assert s["opening_balance"] == 0.00
        assert s["closing_balance"] == 35000.00
        assert s["transactions"][0]["booking_date"] == "2024-09-16"
        assert s["transactions"][0]["counterparty_name"] == "Windrose Holdings Limited NV"
        assert "Capital injection" in s["transactions"][0]["remittance_info"]
        assert s["transactions"][1]["counterparty_name"] == "ACME Consulting NV"
        print("OK")
    except Exception as e:
        ok = False
        print("FAIL:", e)

    print("\nRESULT:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
