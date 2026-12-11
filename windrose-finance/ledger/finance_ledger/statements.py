"""Load the 2026-12-06d bank-statement corpus beside the supplier face.

Statement lines stay in bank_statement_line. They are not book_lines, and
loading them does not replace the 05r, 05w, 2026.12.06.2, or 2026.12.06.6 paid
tiles. Debit and credit stay in the line currency. Personal and unsettled
accounts are stored and kept out of the company totals. The two 2026-11-10
court lines were already posted in Odoo; this load only puts them in the inbox.
"""

from __future__ import annotations

import csv
import gzip
import sqlite3
from decimal import Decimal
from pathlib import Path

from finance_ledger.money import add_same_currency
from finance_ledger.sources import SourceRejected, text_names_forbidden_source

ROOT = Path(__file__).resolve().parents[2]
STATEMENT_DIR = ROOT / "data" / "statements" / "2026-12-06d"
CUT_ID = "2026-12-06d"

# Published 2026-12-06d headline. 06c's 23,927 company lines plus two external
# court debits. ic_class "intergroup" is definite intergroup.
# company_physical_accounts is distinct (entity, bank, tail).
# company_currency_rows is one bank_account row per currency.
HEADLINE = {
    "company_physical_accounts": 56,
    "company_currency_rows": 63,
    "company_statement_lines": 23929,
    "intergroup": 1627,
    "possible_intergroup": 12,
    "self_reference": 637,
    "external": 21653,
    "company_lines_ex_definite_ic": 22302,
    "personal_unsettled_accounts": 9,
}

# The two lines added on top of 2026-12-06c. Already posted in Odoo on 2026-12-03.
COURT_LINES: tuple[dict, ...] = ()  # company-specific lines removed for the public release

IC_CLASSES = ("intergroup", "possible_intergroup", "self_reference", "external")
OWNERSHIP = ("company", "personal", "unsettled")


class StatementTieError(RuntimeError):
    pass


def load_statements(
    conn: sqlite3.Connection,
    root: Path = STATEMENT_DIR,
    *,
    expect_headline: bool = True,
) -> None:
    """Insert accounts and statement lines. Does not write book_lines."""
    accounts = _read_accounts(root / "bank_accounts.csv")
    lines = _read_lines(root / "bank_transactions.csv.gz", accounts)
    personals = _read_personals(root / "personal_accounts.csv")
    sources = _read_sources(root / "manifest_sources.csv")
    tieout = _read_tieout(root / "tieout.csv")
    _reject_forbidden_paths(root)

    conn.executemany(
        """
        INSERT INTO bank_account (
          account_id, legal_entity, bank, account_tail, currency, ownership, note,
          first_date, last_date, statement_lines, intergroup, possible_intergroup,
          self_reference, not_intergroup
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        accounts,
    )
    conn.executemany(
        """
        INSERT INTO bank_statement_line (
          txn_id, account_id, txn_date, legal_entity, bank, account_tail, currency,
          debit, credit, counterparty, memo, source, source_file, ic_class,
          ic_reason, ownership
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        lines,
    )
    conn.executemany(
        """
        INSERT INTO personal_account (
          person, bank_product, account_tail, currency, ownership, note
        ) VALUES (?, ?, ?, ?, ?, ?)
        """,
        personals,
    )
    conn.executemany(
        "INSERT INTO statement_source (source, line_count, note) VALUES (?, ?, ?)",
        sources,
    )
    conn.executemany(
        "INSERT INTO statement_tieout (metric, value, target, ok) VALUES (?, ?, ?, ?)",
        tieout,
    )
    _assert_account_coverage(conn)
    if expect_headline:
        _assert_headline(conn)
    conn.execute(
        "INSERT INTO meta (key, value) VALUES ('statements_cut', ?)",
        (CUT_ID,),
    )
    conn.execute(
        """
        INSERT INTO meta (key, value) VALUES (
          'statements_loaded',
          '2026-12-06d inbox, 23929 company lines. The two new bank lines were already posted in Odoo on 2026-12-03; this load only adds them to the official statement inbox. Not book_lines. Supplier lines are not posted here.'
        )
        """
    )


def debit_credit_by_currency(
    conn: sqlite3.Connection,
) -> dict[str, tuple[Decimal, Decimal]]:
    """Sum company debit and credit inside each currency."""
    grouped: dict[str, list[tuple[str, Decimal]]] = {}
    credited: dict[str, list[tuple[str, Decimal]]] = {}
    rows = conn.execute(
        """
        SELECT currency, debit, credit
        FROM bank_statement_line
        WHERE ownership = 'company'
        """
    )
    for row in rows:
        code = str(row["currency"]).strip().upper()
        grouped.setdefault(code, []).append((code, Decimal(row["debit"] or "0")))
        credited.setdefault(code, []).append((code, Decimal(row["credit"] or "0")))
    totals: dict[str, tuple[Decimal, Decimal]] = {}
    for code in grouped:
        _, debit = add_same_currency(grouped[code])
        _, credit = add_same_currency(credited[code])
        totals[code] = (debit, credit)
    return totals


def _read_accounts(path: Path) -> list[tuple]:
    rows = []
    for row in _csv_rows(path):
        ownership = row["ownership"].strip()
        if ownership not in OWNERSHIP:
            raise SourceRejected(f"{path} ownership {ownership!r} is not company, personal, or unsettled")
        rows.append(
            (
                int(row["account_id"]),
                row["legal_entity"].strip(),
                row["bank"].strip(),
                row["account_tail"].strip(),
                row["currency"].strip(),
                ownership,
                row["note"].strip() or None,
                row["first_date"].strip() or None,
                row["last_date"].strip() or None,
                int(row["statement_lines"] or 0),
                int(row["intergroup"] or 0),
                int(row["possible_intergroup"] or 0),
                int(row["self_reference"] or 0),
                int(row["not_intergroup"] or 0),
            )
        )
    return rows


def _read_lines(path: Path, accounts: list[tuple]) -> list[tuple]:
    index = {
        (legal_entity, bank, tail, currency): account_id
        for account_id, legal_entity, bank, tail, currency, *_rest in accounts
    }
    seen: set[str] = set()
    lines = []
    if path.suffix == ".gz":
        handle_cm = gzip.open(path, "rt", encoding="utf-8", newline="")
    else:
        handle_cm = path.open(encoding="utf-8", newline="")
    with handle_cm as handle:
        for row in csv.DictReader(handle):
            source = row["source"].strip()
            source_file = (row.get("source_file") or "").strip()
            _reject_source_text(path, source, source_file)
            txn_id = row["txn_id"].strip()
            if not txn_id or txn_id in seen:
                raise SourceRejected(f"{path} has a blank or duplicate txn_id {txn_id!r}")
            seen.add(txn_id)
            ic_class = row["ic_class"].strip()
            if ic_class not in IC_CLASSES:
                raise SourceRejected(f"{path} txn {txn_id} ic_class {ic_class!r} is not a statement class")
            ownership = row["ownership"].strip()
            if ownership not in OWNERSHIP:
                raise SourceRejected(f"{path} txn {txn_id} ownership {ownership!r} is not allowed")
            currency = row["currency"].strip().upper()
            if not currency or "/" in currency or " " in currency:
                raise SourceRejected(
                    f"{path} txn {txn_id} currency {row['currency']!r} is not one currency"
                )
            debit = row["debit"].strip()
            credit = row["credit"].strip()
            Decimal(debit or "0")
            Decimal(credit or "0")
            key = (
                row["legal_entity"].strip(),
                row["bank"].strip(),
                row["account_tail"].strip(),
                currency,
            )
            account_id = index.get(key)
            if account_id is None:
                raise SourceRejected(f"{path} txn {txn_id} has no account {key}")
            txn_date = row["date"].strip()
            if not txn_date:
                raise SourceRejected(f"{path} txn {txn_id} has no date")
            lines.append(
                (
                    txn_id,
                    account_id,
                    txn_date,
                    key[0],
                    key[1],
                    key[2],
                    currency,
                    debit or None,
                    credit or None,
                    row["counterparty"].strip() or None,
                    row["memo"].strip() or None,
                    source,
                    source_file or None,
                    ic_class,
                    row["ic_reason"].strip() or None,
                    ownership,
                )
            )
    return lines


def _read_personals(path: Path) -> list[tuple]:
    rows = []
    for row in _csv_rows(path):
        ownership = row["ownership"].strip()
        if ownership not in ("personal", "unsettled"):
            raise SourceRejected(f"{path} ownership {ownership!r} is not personal or unsettled")
        rows.append(
            (
                row["person"].strip(),
                row["bank_product"].strip(),
                row["account_tail"].strip(),
                row["currency"].strip(),
                ownership,
                row["note"].strip() or None,
            )
        )
    return rows


def _read_sources(path: Path) -> list[tuple]:
    rows = []
    for row in _csv_rows(path):
        source = row["source"].strip()
        _reject_source_text(path, source, "")
        rows.append((source, int(row["line_count"]), row.get("note", "").strip() or None))
    return rows


def _read_tieout(path: Path) -> list[tuple]:
    rows = []
    for row in _csv_rows(path):
        rows.append((row["metric"].strip(), int(row["value"]), int(row["target"]), int(row["ok"])))
    return rows


def _csv_rows(path: Path):
    _reject_forbidden_paths(path)
    with path.open(encoding="utf-8-sig", newline="") as handle:
        yield from csv.DictReader(handle)


def _reject_forbidden_paths(path: Path) -> None:
    for part in path.parts:
        _reject_source_text(path, part, "")


def _reject_source_text(path: Path, source: str, source_file: str) -> None:
    for text in (source, source_file):
        if text_names_forbidden_source(text):
            raise SourceRejected(
                f"{path} names source {text!r}. U9, Yuki, U9C, and Feishu are not sources"
            )


def _assert_account_coverage(conn: sqlite3.Connection) -> None:
    counted = {
        row["account_id"]: row
        for row in conn.execute(
            """
            SELECT account_id,
                   COUNT(*) AS n,
                   SUM(ic_class = 'intergroup') AS intergroup,
                   SUM(ic_class = 'possible_intergroup') AS possible_intergroup,
                   SUM(ic_class = 'self_reference') AS self_reference,
                   SUM(ic_class = 'external') AS external
            FROM bank_statement_line
            GROUP BY account_id
            """
        )
    }
    for account in conn.execute("SELECT * FROM bank_account"):
        stats = counted.get(account["account_id"])
        n = int(stats["n"]) if stats else 0
        intergroup = int(stats["intergroup"]) if stats else 0
        possible = int(stats["possible_intergroup"]) if stats else 0
        self_reference = int(stats["self_reference"]) if stats else 0
        external = int(stats["external"]) if stats else 0
        if n != account["statement_lines"]:
            raise StatementTieError(
                f"account {account['account_id']} has {n} lines, coverage says {account['statement_lines']}"
            )
        if (intergroup, possible, self_reference) != (
            account["intergroup"],
            account["possible_intergroup"],
            account["self_reference"],
        ):
            raise StatementTieError(f"account {account['account_id']} intergroup coverage does not match its lines")
        if account["not_intergroup"] != external + self_reference:
            raise StatementTieError(
                f"account {account['account_id']} not_intergroup is not external plus self_reference"
            )


def _assert_headline(conn: sqlite3.Connection) -> None:
    physical = conn.execute(
        """
        SELECT COUNT(*) AS n FROM (
          SELECT 1 FROM bank_account
          WHERE ownership = 'company'
          GROUP BY legal_entity, bank, account_tail
        )
        """
    ).fetchone()["n"]
    currency_rows = conn.execute(
        "SELECT COUNT(*) AS n FROM bank_account WHERE ownership = 'company'"
    ).fetchone()["n"]
    classes = {
        row["ic_class"]: row["n"]
        for row in conn.execute(
            """
            SELECT ic_class, COUNT(*) AS n
            FROM bank_statement_line
            WHERE ownership = 'company'
            GROUP BY ic_class
            """
        )
    }
    company_lines = sum(classes.values())
    ex_definite = company_lines - classes.get("intergroup", 0)
    personal = conn.execute("SELECT COUNT(*) AS n FROM personal_account").fetchone()["n"]
    non_company_accounts = conn.execute(
        "SELECT COUNT(*) AS n FROM bank_account WHERE ownership != 'company'"
    ).fetchone()["n"]
    personal_lines = conn.execute(
        """
        SELECT COUNT(*) AS n
        FROM bank_statement_line l
        JOIN bank_account a ON a.account_id = l.account_id
        WHERE a.ownership != 'company' OR l.ownership != 'company'
        """
    ).fetchone()["n"]
    actual = {
        "company_physical_accounts": physical,
        "company_currency_rows": currency_rows,
        "company_statement_lines": company_lines,
        "intergroup": classes.get("intergroup", 0),
        "possible_intergroup": classes.get("possible_intergroup", 0),
        "self_reference": classes.get("self_reference", 0),
        "external": classes.get("external", 0),
        "company_lines_ex_definite_ic": ex_definite,
        "personal_unsettled_accounts": personal,
    }
    if actual != HEADLINE or non_company_accounts != 9 or personal_lines != 0:
        raise StatementTieError(
            f"statement layer {actual} does not match the 2026-12-06d headline {HEADLINE}"
        )
    _assert_court_lines(conn)


def _assert_court_lines(conn: sqlite3.Connection) -> None:
    for expected in COURT_LINES:
        row = conn.execute(
            "SELECT * FROM bank_statement_line WHERE txn_id = ?",
            (expected["txn_id"],),
        ).fetchone()
        if row is None:
            raise StatementTieError(f"court txn {expected['txn_id']} is missing")
        for key, value in expected.items():
            if str(row[key]) != str(value):
                raise StatementTieError(
                    f"court txn {expected['txn_id']} {key} is {row[key]!r}, expected {value!r}"
                )
    citic = conn.execute(
        """
        SELECT last_date, statement_lines FROM bank_account
        WHERE legal_entity = '安徽苇渡控股有限公司' AND bank = '中信银行' AND account_tail = '7158'
        """
    ).fetchone()
    if citic is None or citic["last_date"] != "2026-11-23" or int(citic["statement_lines"]) != 99:
        raise StatementTieError("Anhui Holding CITIC 7158 was changed; November 2026 must not be re-imported")
