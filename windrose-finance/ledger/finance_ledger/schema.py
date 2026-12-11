"""Apply and reset the ledger schema."""

from __future__ import annotations

import sqlite3
from pathlib import Path

SCHEMA_PATH = Path(__file__).resolve().parents[2] / "schema" / "ledger.sql"

_RESET = """
PRAGMA foreign_keys = OFF;
DROP VIEW IF EXISTS company_statement_ex_intergroup;
DROP VIEW IF EXISTS company_statement_line;
DROP VIEW IF EXISTS reporting_face_line;
DROP VIEW IF EXISTS source_book_line;
DROP VIEW IF EXISTS odoo_posting_queue;
DROP VIEW IF EXISTS paid_unpaid_category;
DROP VIEW IF EXISTS paid_unpaid_page;
DROP TRIGGER IF EXISTS book_lines_refuse_blocked_posting_insert;
DROP TRIGGER IF EXISTS book_lines_refuse_blocked_posting_update;
DROP TRIGGER IF EXISTS book_lines_source_needs_entity_insert;
DROP TRIGGER IF EXISTS book_lines_source_needs_entity_update;
DROP TRIGGER IF EXISTS book_lines_consolidation_rule_insert;
DROP TRIGGER IF EXISTS book_lines_consolidation_rule_update;
DROP TRIGGER IF EXISTS book_lines_supplier_no_adjustment_insert;
DROP TRIGGER IF EXISTS book_lines_supplier_no_adjustment_update;
DROP TABLE IF EXISTS statement_tieout;
DROP TABLE IF EXISTS statement_source;
DROP TABLE IF EXISTS bank_statement_line;
DROP TABLE IF EXISTS personal_account;
DROP TABLE IF EXISTS bank_account;
DROP TABLE IF EXISTS posting_exception;
DROP TABLE IF EXISTS reconciliation;
DROP TABLE IF EXISTS cut_control;
DROP TABLE IF EXISTS classification_evidence;
DROP TABLE IF EXISTS classification_rule;
DROP TABLE IF EXISTS approved_classification;
DROP TABLE IF EXISTS book_lines;
DROP TABLE IF EXISTS consolidation_member;
DROP TABLE IF EXISTS consolidation_scope;
DROP TABLE IF EXISTS reporting_entity;
DROP TABLE IF EXISTS book_rollforward;
DROP TABLE IF EXISTS book_rule;
DROP TABLE IF EXISTS reporting_face;
DROP TABLE IF EXISTS standard_role;
DROP TABLE IF EXISTS accounting_standard;
DROP TABLE IF EXISTS vendor_alias;
DROP TABLE IF EXISTS vendor_member;
DROP TABLE IF EXISTS vendor;
DROP TABLE IF EXISTS odoo_company;
DROP TABLE IF EXISTS fx_rate;
DROP TABLE IF EXISTS category;
DROP TABLE IF EXISTS meta;
PRAGMA foreign_keys = ON;
"""


def connect(path: Path) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def reset(conn: sqlite3.Connection) -> None:
    conn.executescript(_RESET)
    conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
