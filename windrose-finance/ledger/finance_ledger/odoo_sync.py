"""Posting interface. This build does not open an Odoo connection.

The books already carry the category Odoo should post. A later driver can
take `plan_posting` and create the move. Until account codes and credentials
both exist, the plan stays unposted. Companies 14 and 15 are refused, and so
are the frozen companies 5, 6, 7, 8, and 13.
"""

from __future__ import annotations

import json
import os
import sqlite3
from dataclasses import dataclass
from pathlib import Path

from finance_ledger.companies import assert_bookable

ROOT = Path(__file__).resolve().parents[2]
ACCOUNT_MAP = ROOT / "config" / "odoo_account_map.json"
CREDENTIAL_KEYS = ("ODOO_URL", "ODOO_DATABASE", "ODOO_USERNAME", "ODOO_PASSWORD")


@dataclass(frozen=True)
class PostingPlan:
    company_id: int
    status: str
    reason: str
    line_ids: tuple[int, ...]
    skipped_unconverted: int


def plan_posting(conn: sqlite3.Connection, company_id: int) -> PostingPlan:
    """Describe the unposted lines for one writable company. Writes nothing."""
    assert_bookable(company_id)
    rows = conn.execute(
        """
        SELECT id, amount_cny_fen
        FROM book_lines
        WHERE company_id = ? AND odoo_move_id IS NULL
        ORDER BY id
        """,
        (company_id,),
    ).fetchall()
    ready = tuple(int(row["id"]) for row in rows if row["amount_cny_fen"] is not None)
    skipped = sum(1 for row in rows if row["amount_cny_fen"] is None)
    reasons = []
    if not ready:
        reasons.append("no converted lines waiting for this company")
    if not _credentials_present():
        reasons.append("no Odoo credentials in the environment; connection not opened")
    if not _account_map_ready():
        reasons.append("Odoo account map is unconfigured; account codes are not guessed")
    reasons.append("stub does not post")
    return PostingPlan(
        company_id=company_id,
        status="not_posted",
        reason="; ".join(reasons),
        line_ids=ready,
        skipped_unconverted=skipped,
    )


def _credentials_present() -> bool:
    return all(os.environ.get(key) for key in CREDENTIAL_KEYS)


def _account_map_ready() -> bool:
    if not ACCOUNT_MAP.exists():
        return False
    payload = json.loads(ACCOUNT_MAP.read_text(encoding="utf-8"))
    codes = payload.get("category_account_code") or {}
    if payload.get("status") != "configured":
        return False
    return bool(codes) and all(str(value).strip() for value in codes.values())
