"""Read a full bank, invoice, or contract corpus.

The inbox is the whole extract for that document kind. U9, Yuki, U9C, and
Feishu are not sources. A counterparty named 飞书 is a vendor, and is allowed.
"""

from __future__ import annotations

import csv
import re
import sqlite3
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

from finance_ledger.categories import CATEGORY_CODES
from finance_ledger.classify import classify
from finance_ledger.money import CNY, as_decimal, convert_to_cny_fen, exact_text
from finance_ledger.vendors import resolve_vendor_id

FORBIDDEN_TOKENS = ("u9c", "u9", "yuki", "feishu", "飞书")
_SOURCE_TOKEN = re.compile(r"[^0-9a-z]+")


def text_names_forbidden_source(text: str) -> str | None:
    """Return U9, Yuki, U9C, or Feishu when text names that system.

    A token is a whole piece split on anything that is not a letter or digit.
    An opaque id that only contains the letters u9 is not a source name.
    """
    if not text:
        return None
    if "飞书" in text:
        return "飞书"
    parts = {part for part in _SOURCE_TOKEN.split(text.lower()) if part}
    for token in FORBIDDEN_TOKENS:
        if token == "飞书":
            continue
        if token in parts:
            return token
    return None

BANK_COLUMNS = (
    "source_row",
    "company_id",
    "counterparty",
    "date",
    "currency",
    "amount",
    "memo",
    "external_ref",
    "purpose",
)
INVOICE_COLUMNS = (
    "source_row",
    "company_id",
    "counterparty",
    "date",
    "currency",
    "amount",
    "open_amount",
    "invoice_no",
    "memo",
    "purpose",
)
CONTRACT_COLUMNS = (
    "source_row",
    "company_id",
    "counterparty",
    "date",
    "currency",
    "amount",
    "outstanding",
    "contract_no",
    "memo",
    "purpose",
)
OVERRIDE_COLUMNS = (
    "source_name",
    "source_row",
    "flow",
    "category_code",
    "purpose",
    "note",
)


class SourceRejected(Exception):
    pass


@dataclass(frozen=True)
class LiveLine:
    document_kind: str
    source_name: str
    source_row: str
    external_ref: str | None
    company_id: int | None
    counterparty: str
    category_code: str
    purpose: str | None
    memo: str | None
    document_date: str | None
    currency: str
    amount_original: Decimal
    fx_rate: str | None
    amount_cny_fen: int | None
    flow: str
    basis: str
    evidence: str


def import_inbox(conn: sqlite3.Connection, inbox: Path) -> list[LiveLine]:
    if not inbox.exists():
        return []
    overrides = _overrides(inbox)
    kinds = {
        "bank": (inbox / "bank", "bank", BANK_COLUMNS),
        "invoice": (inbox / "invoices", "invoice", INVOICE_COLUMNS),
        "contract": (inbox / "contracts", "contract", CONTRACT_COLUMNS),
    }
    loaded: list[LiveLine] = []
    for _name, (folder, kind, columns) in kinds.items():
        files = _files(folder)
        if not files:
            continue
        _retire_seed(conn, kind)
        conn.execute(
            "DELETE FROM book_lines WHERE origin = 'live' AND document_kind = ?",
            (kind,),
        )
        for path in files:
            loaded.extend(_read_file(conn, path, kind, columns, inbox, overrides))
    for line in loaded:
        _insert_live(conn, line)
    return loaded


def _files(folder: Path) -> list[Path]:
    if not folder.exists():
        return []
    found = []
    for path in sorted(folder.rglob("*")):
        if not path.is_file() or path.name == ".gitkeep":
            continue
        _reject_path(path)
        if path.suffix.lower() != ".csv":
            raise SourceRejected(f"{path} is not a csv extract")
        found.append(path)
    return found


def _reject_path(path: Path) -> None:
    for part in path.parts:
        if text_names_forbidden_source(part):
            raise SourceRejected(
                f"{path} is not a source. U9, Yuki, U9C, and Feishu are not sources"
            )


def _reject_headers(path: Path, fieldnames: list[str] | None) -> None:
    for name in fieldnames or []:
        if text_names_forbidden_source(name):
            raise SourceRejected(
                f"{path} header {name!r} is not a source. "
                "U9, Yuki, U9C, and Feishu are not sources"
            )


def _retire_seed(conn: sqlite3.Connection, kind: str) -> None:
    conn.execute(
        """
        DELETE FROM book_lines
        WHERE origin = 'approved_cut' AND document_kind = ?
        """,
        (kind,),
    )


def _overrides(inbox: Path) -> dict[tuple[str, str, str], tuple[str, str | None, str]]:
    path = inbox / "overrides.csv"
    if not path.exists():
        return {}
    _reject_path(path)
    result = {}
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        _reject_headers(path, reader.fieldnames)
        missing = [column for column in OVERRIDE_COLUMNS if column not in (reader.fieldnames or [])]
        if missing:
            raise SourceRejected(f"{path} is missing columns {missing}")
        for row in reader:
            category = row["category_code"].strip()
            if category not in CATEGORY_CODES:
                raise SourceRejected(f"override category {category!r} is not a booking category")
            flow = row["flow"].strip()
            if flow not in ("paid", "unpaid"):
                raise SourceRejected(f"override flow {flow!r} must be paid or unpaid")
            key = (row["source_name"].strip(), row["source_row"].strip(), flow)
            purpose = row["purpose"].strip() or None
            result[key] = (category, purpose, row["note"].strip() or "manual override")
    return result


def _read_file(
    conn: sqlite3.Connection,
    path: Path,
    kind: str,
    columns: tuple[str, ...],
    inbox: Path,
    overrides: dict[tuple[str, str, str], tuple[str, str | None, str]],
) -> list[LiveLine]:
    source_name = str(path.relative_to(inbox))
    lines: list[LiveLine] = []
    seen: set[str] = set()
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        _reject_headers(path, reader.fieldnames)
        missing = [column for column in columns if column not in (reader.fieldnames or [])]
        if missing:
            raise SourceRejected(f"{path} is missing columns {missing}")
        for row in reader:
            if (row.get("source_system") or "").strip():
                if text_names_forbidden_source(row["source_system"].strip()):
                    raise SourceRejected(
                        f"{path} row names source system {row['source_system']!r}. "
                        "U9, Yuki, U9C, and Feishu are not sources"
                    )
            source_row = row["source_row"].strip()
            if not source_row or source_row in seen:
                raise SourceRejected(f"{path} has a blank or duplicate source_row {source_row!r}")
            seen.add(source_row)
            lines.extend(_row_lines(conn, kind, source_name, source_row, row, overrides))
    return lines


def _row_lines(
    conn: sqlite3.Connection,
    kind: str,
    source_name: str,
    source_row: str,
    row: dict[str, str],
    overrides: dict[tuple[str, str, str], tuple[str, str | None, str]],
) -> list[LiveLine]:
    counterparty = (row.get("counterparty") or "").strip()
    memo = (row.get("memo") or "").strip() or None
    purpose = (row.get("purpose") or "").strip() or None
    currency = (row.get("currency") or "").strip().upper()
    if len(currency) != 3 or not currency.isalpha():
        raise SourceRejected(f"{source_name} {source_row} needs a three-letter currency")
    company = _company(row.get("company_id"))
    document_date = (row.get("date") or "").strip() or None
    vendor_id = resolve_vendor_id(conn, counterparty)
    approved, approved_purpose = _approved(conn, vendor_id)

    if kind == "bank":
        amount = as_decimal(row["amount"])
        if amount == 0:
            return []
        flow = "paid"
        manual = overrides.get((source_name, source_row, flow))
        decision = classify(
            memo=memo,
            purpose=purpose,
            counterparty=counterparty,
            approved_categories=approved,
            approved_purpose=approved_purpose,
            manual=manual,
        )
        return [
            _live(
                kind, source_name, source_row, row.get("external_ref"), company,
                counterparty, decision, memo, document_date, currency, amount, flow,
            )
        ]

    if kind == "invoice":
        open_amount = as_decimal(row["open_amount"])
        flow = "unpaid"
        manual = overrides.get((source_name, source_row, flow))
        decision = classify(
            memo=memo,
            purpose=purpose,
            counterparty=counterparty,
            approved_categories=approved,
            approved_purpose=approved_purpose,
            manual=manual,
        )
        if open_amount == 0:
            return []
        return [
            _live(
                kind, source_name, source_row, row.get("invoice_no"), company,
                counterparty, decision, memo, document_date, currency, open_amount, flow,
            )
        ]

    outstanding = as_decimal(row["outstanding"])
    flow = "unpaid"
    manual = overrides.get((source_name, source_row, flow))
    decision = classify(
        memo=memo,
        purpose=purpose or None,
        counterparty=counterparty,
        approved_categories=approved,
        approved_purpose=approved_purpose,
        manual=manual,
    )
    if outstanding == 0:
        return []
    return [
        _live(
            kind, source_name, source_row, row.get("contract_no"), company,
            counterparty, decision, memo, document_date, currency, outstanding, flow,
        )
    ]


def _approved(conn: sqlite3.Connection, vendor_id: int | None) -> tuple[set[str], str | None]:
    if vendor_id is None:
        return set(), None
    rows = conn.execute(
        """
        SELECT category_code, purpose FROM approved_classification
        WHERE vendor_id = ?
        """,
        (vendor_id,),
    ).fetchall()
    categories = {row["category_code"] for row in rows}
    purpose = None
    if len(rows) == 1:
        purpose = rows[0]["purpose"]
    return categories, purpose


def _company(value: str | None) -> int | None:
    if value is None or not str(value).strip():
        return None
    text = str(value).strip()
    if not text.lstrip("-").isdigit():
        raise SourceRejected(f"company_id {text!r} is not an integer")
    return int(text)


def _live(
    kind: str,
    source_name: str,
    source_row: str,
    external_ref: str | None,
    company: int | None,
    counterparty: str,
    decision,
    memo: str | None,
    document_date: str | None,
    currency: str,
    amount: Decimal,
    flow: str,
) -> LiveLine:
    fen, rate = convert_to_cny_fen(amount, currency)
    ref = (external_ref or "").strip() or None
    return LiveLine(
        document_kind=kind,
        source_name=source_name,
        source_row=source_row,
        external_ref=ref,
        company_id=company,
        counterparty=counterparty,
        category_code=decision.category_code,
        purpose=decision.purpose,
        memo=memo,
        document_date=document_date,
        currency=currency if currency != CNY else CNY,
        amount_original=amount,
        fx_rate=rate,
        amount_cny_fen=fen,
        flow=flow,
        basis=decision.basis,
        evidence=decision.evidence,
    )


def _insert_live(conn: sqlite3.Connection, line: LiveLine) -> None:
    conn.execute(
        """
        INSERT INTO book_lines (
          origin, cut_id, document_kind, source_name, source_row, external_ref,
          company_id, vendor_id, counterparty_raw, category_code, purpose,
          purpose_detail, memo, document_date, currency, amount_original,
          fx_rate, amount_cny_fen, flow, classification_basis, evidence, odoo_move_id
        ) VALUES (
          'live', NULL, ?, ?, ?, ?,
          ?, ?, ?, ?, ?,
          NULL, ?, ?, ?, ?,
          ?, ?, ?, ?, ?, NULL
        )
        """,
        (
            line.document_kind,
            line.source_name,
            line.source_row,
            line.external_ref,
            line.company_id,
            resolve_vendor_id(conn, line.counterparty),
            line.counterparty,
            line.category_code,
            line.purpose,
            line.memo,
            line.document_date,
            line.currency,
            exact_text(line.amount_original),
            line.fx_rate,
            line.amount_cny_fen,
            line.flow,
            line.basis,
            line.evidence,
        ),
    )
