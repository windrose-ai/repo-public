"""Rebuild the books from the approved cuts, then from the inbox.

An empty inbox leaves the 05r, 05w, 2026.12.06.2, and 2026.12.06.6 rows in place. A document
folder that contains a CSV replaces every approved-cut line of that document
kind, on every face. The folder has to be the full corpus: bank history, open
invoices, or contract outstanding. A one-day file would drop the rest of
that kind. Statement lines are loaded after that and are not book lines.
"""

from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path

from finance_ledger.reconcile import (
    format_reconciliation,
    rebuild_reconciliation,
    required_ties,
)
from finance_ledger.schema import connect, reset
from finance_ledger.seed import SEED_DIR, load_seed
from finance_ledger.sources import SourceRejected, import_inbox
from finance_ledger.statements import STATEMENT_DIR, load_statements

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DB = ROOT / "data" / "ledger.sqlite"
DEFAULT_INBOX = ROOT / "sources" / "inbox"

LineKey = tuple[str, str, str, str, str]


def rebuild(
    db_path: Path = DEFAULT_DB,
    inbox: Path = DEFAULT_INBOX,
    seed_dir: Path = SEED_DIR,
    statements_dir: Path = STATEMENT_DIR,
) -> str:
    prior = _read_prior(db_path)
    tmp = db_path.with_name(db_path.name + ".tmp")
    if tmp.exists():
        tmp.unlink()
    conn = connect(tmp)
    try:
        reset(conn)
        load_seed(conn, seed_dir)
        import_inbox(conn, inbox)
        load_statements(conn, statements_dir)
        _restore_postings(conn, prior)
        rebuild_reconciliation(conn)
        report = format_reconciliation(conn)
        live = conn.execute(
            "SELECT COUNT(*) AS n FROM book_lines WHERE origin = 'live'"
        ).fetchone()["n"]
        gaps = required_ties(conn)
        conn.commit()
    except Exception:
        conn.close()
        if tmp.exists():
            tmp.unlink()
        raise
    conn.close()
    tmp.replace(db_path)
    if live == 0 and gaps:
        raise RuntimeError(
            "approved cut does not tie to its checksum for " + ", ".join(gaps) + "\n" + report
        )
    return report


def _read_prior(db_path: Path) -> dict[LineKey, tuple[str | None, int | None, int | None]]:
    if not db_path.exists():
        return {}
    conn = connect(db_path)
    try:
        found = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'book_lines'"
        ).fetchone()
        if found is None:
            return {}
        rows = conn.execute(
            """
            SELECT origin, document_kind, source_name, source_row, flow,
                   odoo_move_id, amount_cny_fen, company_id
            FROM book_lines
            WHERE odoo_move_id IS NOT NULL OR company_id IS NOT NULL
            """
        )
        prior = {}
        for row in rows:
            key = (
                row["origin"],
                row["document_kind"],
                row["source_name"],
                row["source_row"],
                row["flow"],
            )
            prior[key] = (row["odoo_move_id"], row["amount_cny_fen"], row["company_id"])
        return prior
    finally:
        conn.close()


def _restore_postings(
    conn: sqlite3.Connection,
    prior: dict[LineKey, tuple[str | None, int | None, int | None]],
) -> None:
    if not prior:
        return
    rows = conn.execute(
        """
        SELECT id, origin, document_kind, source_name, source_row, flow,
               amount_cny_fen, company_id
        FROM book_lines
        """
    ).fetchall()
    seen: set[LineKey] = set()
    for row in rows:
        key: LineKey = (
            row["origin"],
            row["document_kind"],
            row["source_name"],
            row["source_row"],
            row["flow"],
        )
        seen.add(key)
        if key not in prior:
            continue
        move_id, old_fen, old_company = prior[key]
        if row["amount_cny_fen"] != old_fen:
            if move_id:
                _exception(conn, key, "amount changed after the line was posted; move id cleared")
            continue
        if row["origin"] == "live" and row["company_id"] != old_company:
            if move_id:
                _exception(conn, key, "company changed after the line was posted; move id cleared")
            continue
        company = row["company_id"] if row["company_id"] is not None else old_company
        if move_id is None and company == row["company_id"]:
            continue
        conn.execute(
            "UPDATE book_lines SET company_id = ?, odoo_move_id = ? WHERE id = ?",
            (company, move_id, row["id"]),
        )
    for key, (move_id, _fen, _company) in prior.items():
        if move_id and key not in seen:
            _exception(conn, key, "posted line is no longer in the rebuilt books")


def _exception(conn: sqlite3.Connection, key: LineKey, reason: str) -> None:
    _origin, _kind, source_name, source_row, flow = key
    conn.execute(
        """
        INSERT INTO posting_exception (source_name, source_row, flow, reason)
        VALUES (?, ?, ?, ?)
        """,
        (source_name, source_row, flow, reason),
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Rebuild the paid/unpaid books")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--inbox", type=Path, default=DEFAULT_INBOX)
    parser.add_argument("--seed", type=Path, default=SEED_DIR)
    parser.add_argument("--statements", type=Path, default=STATEMENT_DIR)
    args = parser.parse_args(argv)
    try:
        report = rebuild(args.db, args.inbox, args.seed, args.statements)
    except SourceRejected as exc:
        print(exc)
        return 2
    except RuntimeError as exc:
        print(exc)
        return 1
    print(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
