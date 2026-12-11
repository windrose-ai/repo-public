"""Load 05o tiles, apply the 05r cut, then 05w, then 2026.12.06.2, then 2026.12.06.6.

Vendor files supply the tiles. `cut_05r` applies the later bridges and replaces
the checksum with the 05r published totals. D, 其他待核, and 本金 have category
totals and no vendor list, so each is one unitemized book line. The SG&A
checksum still does not match the named lines; that residual is not a vendor.
"""

from __future__ import annotations

import csv
import json
import sqlite3
from decimal import Decimal
from pathlib import Path

from finance_ledger.books import seed_books
from finance_ledger.categories import CATEGORIES, CONTROL_KEYS, UNPAID_KIND
from finance_ledger.classify import RULES
from finance_ledger.companies import (
    FROZEN_COMPANIES,
    NEVER_BOOK_COMPANIES,
    WRITABLE_COMPANIES,
)
from finance_ledger.money import FX_AS_OF, FX_RATES, FX_SOURCE, as_decimal, exact_text, to_fen
from finance_ledger.vendors import add_alias

CUT_ID = "2026-12-05o"
CUT_DATE = "2026-12-05"
SEED_DIR = Path(__file__).resolve().parents[2] / "data" / "seed" / CUT_ID

TILE_FILES = {
    "A": "a-dev-tooling.json",
    "B": "b-sga-opex.json",
    "C": "c-cogs.json",
}
# Categories whose attached workpapers give a total and no vendor rows.
UNITEMIZED = ("D", "U", "P")


def read_json(path: Path) -> object:
    with path.open(encoding="utf-8") as handle:
        return json.load(handle, parse_float=Decimal)


def load_seed(conn: sqlite3.Connection, seed_dir: Path | None = None) -> None:
    root = seed_dir or SEED_DIR
    _reference(conn)
    vendors = _vendors(conn, root)
    _lines(conn, root, vendors)
    _wages(conn, root)
    _unitemized(conn, root)
    _evidence(conn, root)
    _controls(conn, root)



def _reference(conn: sqlite3.Connection) -> None:
    conn.executemany(
        "INSERT INTO meta (key, value) VALUES (?, ?)",
        [
            ("cut_id", CUT_ID),
            ("cut_date", CUT_DATE),
            ("fx_as_of", FX_AS_OF),
            ("fx_source", FX_SOURCE),
            (
                "role",
                "books and classification shared by the paid/unpaid pages and Odoo",
            ),
            (
                "data_flow",
                "bank statements, invoices, contracts -> these books -> pages as a view; Odoo posts the same lines",
            ),
            (
                "wigf_db",
                "historical derived warehouse, not a source and not these books",
            ),
            (
                "forbidden_sources",
                "U9, Yuki, U9C, Feishu",
            ),
        ],
    )
    conn.executemany(
        "INSERT INTO category (code, name_zh, page_name, default_unpaid_kind, sort_order) VALUES (?, ?, ?, ?, ?)",
        CATEGORIES,
    )
    conn.executemany(
        "INSERT INTO fx_rate (currency, cny_per_unit, as_of, source) VALUES (?, ?, ?, ?)",
        [(code, exact_text(rate), FX_AS_OF, FX_SOURCE) for code, rate in FX_RATES.items()],
    )
    companies = [(company, "writable") for company in WRITABLE_COMPANIES]
    companies += [(company, "frozen") for company in FROZEN_COMPANIES]
    companies += [(company, "never") for company in NEVER_BOOK_COMPANIES]
    conn.executemany(
        "INSERT INTO odoo_company (company_id, booking) VALUES (?, ?)",
        companies,
    )
    conn.executemany(
        """
        INSERT INTO classification_rule (priority, code, category_code, purpose, summary)
        VALUES (?, ?, ?, ?, ?)
        """,
        [(rule.priority, rule.code, rule.category_code, rule.purpose, rule.summary) for rule in RULES],
    )
    seed_books(conn)


def _vendors(conn: sqlite3.Connection, root: Path) -> dict[str, int]:
    """Return tile label → vendor id. One tile, even when it appears on several pages."""
    tiles: dict[str, set[str]] = {}
    tile_category: dict[str, set[str]] = {}
    tile_purpose: dict[tuple[str, str], str | None] = {}
    for code, filename in TILE_FILES.items():
        payload = read_json(root / filename)
        for vendor in payload["vendors"]:
            label = vendor["name"].strip()
            tiles.setdefault(label, set())
            for member in vendor.get("members") or []:
                tiles[label].add(member.strip())
            tile_category.setdefault(label, set()).add(code)
            purpose = (vendor.get("bucket") or "").strip() or None
            tile_purpose[(label, code)] = purpose

    name_map: dict[str, str] = read_json(root / "name-map.json")
    ids: dict[str, int] = {}
    for label, members in tiles.items():
        display = name_map.get(label, label)
        cursor = conn.execute(
            "INSERT INTO vendor (tile_label, display_name) VALUES (?, ?)",
            (label, display),
        )
        vendor_id = int(cursor.lastrowid)
        ids[label] = vendor_id
        for member in sorted(members):
            conn.execute(
                "INSERT INTO vendor_member (vendor_id, legal_name) VALUES (?, ?)",
                (vendor_id, member),
            )
        for code in tile_category[label]:
            conn.execute(
                """
                INSERT INTO approved_classification
                  (cut_id, vendor_id, category_code, purpose)
                VALUES (?, ?, ?, ?)
                """,
                (CUT_ID, vendor_id, code, tile_purpose[(label, code)]),
            )

    _aliases(conn, ids, tiles, name_map)
    return ids


def _aliases(
    conn: sqlite3.Connection,
    ids: dict[str, int],
    tiles: dict[str, set[str]],
    name_map: dict[str, str],
) -> None:
    member_owner: dict[str, int] = {}
    for label, members in tiles.items():
        for member in members:
            member_owner[member] = ids[label]

    displays: dict[str, list[int]] = {}
    for label, vendor_id in ids.items():
        row = conn.execute("SELECT display_name FROM vendor WHERE id = ?", (vendor_id,)).fetchone()
        displays.setdefault(row["display_name"], []).append(vendor_id)
        add_alias(conn, label, vendor_id, row["display_name"])
        for member in tiles[label]:
            add_alias(conn, member, vendor_id, row["display_name"])

    for source, display in name_map.items():
        if source in ids:
            continue
        if source in member_owner:
            vendor_id = member_owner[source]
            add_alias(conn, source, vendor_id, display)
            owners = displays.get(display, [])
            if display not in ids and len(owners) == 1 and owners[0] == vendor_id:
                add_alias(conn, display, vendor_id, display)
            continue
        if display in ids:
            add_alias(conn, source, ids[display], display)
            continue
        owners = displays.get(display, [])
        if len(owners) == 1:
            add_alias(conn, source, owners[0], display)
            continue
        add_alias(conn, source, None, display)


def _lines(conn: sqlite3.Connection, root: Path, vendors: dict[str, int]) -> None:
    for code, filename in TILE_FILES.items():
        payload = read_json(root / filename)
        for vendor in payload["vendors"]:
            label = vendor["name"].strip()
            vendor_id = vendors[label]
            purpose = (vendor.get("bucket") or "").strip() or None
            paid = as_decimal(vendor["paid"])
            unpaid = as_decimal(vendor["unpaid"])
            _insert_money(
                conn,
                vendor_id=vendor_id,
                counterparty=label,
                category=code,
                purpose=purpose,
                purpose_detail=None,
                paid=paid,
                unpaid=unpaid,
                unpaid_kind=UNPAID_KIND[code],
                source_name=filename,
                source_row=label,
                evidence=f"{CUT_ID} approved tile",
            )


def _wages(conn: sqlite3.Connection, root: Path) -> None:
    payload = read_json(root / "b-wages-regions.json")
    for region, data in payload["regions"].items():
        counterparty = f"工资·{region}"
        for part, amount in data["paid_parts"].items():
            _insert_money(
                conn,
                vendor_id=None,
                counterparty=counterparty,
                category="B",
                purpose="工资",
                purpose_detail=part,
                paid=as_decimal(amount),
                unpaid=Decimal(0),
                unpaid_kind="payroll",
                source_name="b-wages-regions.json",
                source_row=f"{region}|paid|{part}",
                evidence=f"{CUT_ID} wage region {region}; no person names",
            )
        for part, amount in data["owe_parts"].items():
            _insert_money(
                conn,
                vendor_id=None,
                counterparty=counterparty,
                category="B",
                purpose="工资",
                purpose_detail=part,
                paid=Decimal(0),
                unpaid=as_decimal(amount),
                unpaid_kind="payroll",
                source_name="b-wages-regions.json",
                source_row=f"{region}|unpaid|{part}",
                evidence=f"{CUT_ID} wage region {region}; no person names",
            )
    note = payload.get("omit_澳洲", {}).get("note")
    if note:
        conn.execute(
            """
            INSERT INTO classification_evidence (cut_id, vendor_label, narrative)
            VALUES (?, ?, ?)
            """,
            (CUT_ID, "工资·澳洲", f"澳洲工资未入账。{note}"),
        )


def _unitemized(conn: sqlite3.Connection, root: Path) -> None:
    totals = read_json(root / "totals.json")
    categories = totals["categories_05o"]
    names = {row[0]: row[1] for row in CATEGORIES}
    for code in UNITEMIZED:
        key = next(label for label, mapped in CONTROL_KEYS.items() if mapped == code)
        paid = as_decimal(categories[key]["paid"])
        unpaid = as_decimal(categories[key]["unpaid"])
        evidence = (
            f"{CUT_ID} published category total. "
            "The attached workpapers do not name the vendors, so this is one unitemized book line."
        )
        if code == "U":
            evidence += (
                ""
            )
        _insert_money(
            conn,
            vendor_id=None,
            counterparty=f"05o未分明细·{names[code]}",
            category=code,
            purpose=names[code],
            purpose_detail=None,
            paid=paid,
            unpaid=unpaid,
            unpaid_kind=UNPAID_KIND[code],
            source_name="totals.json",
            source_row=code,
            evidence=evidence,
        )


def _insert_money(
    conn: sqlite3.Connection,
    *,
    vendor_id: int | None,
    counterparty: str,
    category: str,
    purpose: str | None,
    purpose_detail: str | None,
    paid: Decimal,
    unpaid: Decimal,
    unpaid_kind: str,
    source_name: str,
    source_row: str,
    evidence: str,
) -> None:
    if to_fen(paid) != 0:
        _insert_line(
            conn,
            document_kind="bank",
            flow="paid",
            amount=paid,
            vendor_id=vendor_id,
            counterparty=counterparty,
            category=category,
            purpose=purpose,
            purpose_detail=purpose_detail,
            source_name=source_name,
            source_row=source_row,
            evidence=evidence,
        )
    if to_fen(unpaid) != 0:
        _insert_line(
            conn,
            document_kind=unpaid_kind,
            flow="unpaid",
            amount=unpaid,
            vendor_id=vendor_id,
            counterparty=counterparty,
            category=category,
            purpose=purpose,
            purpose_detail=purpose_detail,
            source_name=source_name,
            source_row=source_row,
            evidence=evidence,
        )


def _insert_line(
    conn: sqlite3.Connection,
    *,
    document_kind: str,
    flow: str,
    amount: Decimal,
    vendor_id: int | None,
    counterparty: str,
    category: str,
    purpose: str | None,
    purpose_detail: str | None,
    source_name: str,
    source_row: str,
    evidence: str,
    cut_id: str | None = None,
) -> None:
    conn.execute(
        """
        INSERT INTO book_lines (
          origin, cut_id, document_kind, source_name, source_row, external_ref,
          company_id, vendor_id, counterparty_raw, category_code, purpose,
          purpose_detail, memo, document_date, currency, amount_original,
          fx_rate, amount_cny_fen, flow, classification_basis, evidence, odoo_move_id
        ) VALUES (
          'approved_cut', ?, ?, ?, ?, ?,
          NULL, ?, ?, ?, ?,
          ?, NULL, ?, 'CNY', ?,
          NULL, ?, ?, 'approved_cut', ?, NULL
        )
        """,
        (
            cut_id or CUT_ID,
            document_kind,
            source_name,
            source_row,
            f"{cut_id or CUT_ID}:{source_name}:{source_row}:{flow}",
            vendor_id,
            counterparty,
            category,
            purpose,
            purpose_detail,
            CUT_DATE,
            exact_text(amount),
            to_fen(amount),
            flow,
            evidence,
        ),
    )


def _evidence(conn: sqlite3.Connection, root: Path) -> None:
    with (root / "bridge.csv").open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            narrative = (
                f"{row['step']} | {row['item']} | {row['from']} → {row['to']} | "
                f"paid move {row['paid_move_CNY']} | unpaid move {row['unpaid_move_CNY']} | "
                f"{row['evidence']}"
            )
            conn.execute(
                """
                INSERT INTO classification_evidence (cut_id, vendor_label, narrative)
                VALUES (?, ?, ?)
                """,
                (CUT_ID, row["item"], narrative),
            )
    conn.execute(
        """
        INSERT INTO classification_evidence (cut_id, vendor_label, narrative)
        VALUES (?, NULL, ?)
        """,
        (
            CUT_ID,
            "B 的已付/待付明细（经营费用各户加三个地区工资）与 totals.json 公布的 SG&A 总数不一致。"
            "账面只记明细，不补一个没有户名的差额。差额留在 reconciliation。",
        ),
    )


def _controls(conn: sqlite3.Connection, root: Path) -> None:
    totals = read_json(root / "totals.json")
    for label, amounts in totals["categories_05o"].items():
        code = CONTROL_KEYS[label]
        conn.execute(
            """
            INSERT INTO cut_control (cut_id, category_code, paid_yuan, unpaid_yuan)
            VALUES (?, ?, ?, ?)
            """,
            (CUT_ID, code, int(amounts["paid"]), int(amounts["unpaid"])),
        )
    conn.execute(
        "INSERT INTO meta (key, value) VALUES ('total_paid_yuan', ?)",
        (str(int(totals["总已付"])),),
    )
    conn.execute(
        "INSERT INTO meta (key, value) VALUES ('total_unpaid_yuan', ?)",
        (str(int(totals["总待付"])),),
    )
