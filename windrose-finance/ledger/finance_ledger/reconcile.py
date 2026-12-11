"""Compare the supplier face with the published checksum of the current cut.

The checksum is the approved paid/unpaid page total. Source-book lines and
consolidation adjustments stay out of it. It is not a second ledger and it is
not posted. A category ties when that supplier face is within 1 CNY of the total.
"""

from __future__ import annotations

import sqlite3

TIE_FEN = 100  # 1 CNY, the workpaper's rounding bound


def _books(conn: sqlite3.Connection) -> dict[str, tuple[int, int]]:
    """Sum the published supplier cut and live lines. Historical cuts stay out."""
    rows = conn.execute(
        """
        SELECT category_code,
               COALESCE(SUM(CASE WHEN flow = 'paid' THEN amount_cny_fen END), 0) AS paid_fen,
               COALESCE(SUM(CASE WHEN flow = 'unpaid' THEN amount_cny_fen END), 0) AS unpaid_fen
        FROM book_lines
        WHERE amount_cny_fen IS NOT NULL
          AND book_layer = 'supplier'
          AND (
            origin = 'live'
            OR cut_id = (SELECT value FROM meta WHERE key = 'cut_id')
          )
        GROUP BY category_code
        """
    )
    return {row["category_code"]: (int(row["paid_fen"]), int(row["unpaid_fen"])) for row in rows}


def rebuild_reconciliation(conn: sqlite3.Connection) -> None:
    conn.execute("DELETE FROM reconciliation")
    books = _books(conn)
    controls = {
        row["category_code"]: (int(row["paid_yuan"]) * 100, int(row["unpaid_yuan"]) * 100)
        for row in conn.execute(
            """
            SELECT category_code, paid_yuan, unpaid_yuan
            FROM cut_control
            WHERE cut_id = (SELECT value FROM meta WHERE key = 'cut_id')
            """
        )
    }
    codes = [row["code"] for row in conn.execute("SELECT code FROM category ORDER BY sort_order")]
    total_books_paid = 0
    total_books_unpaid = 0
    for code in codes:
        paid, unpaid = books.get(code, (0, 0))
        total_books_paid += paid
        total_books_unpaid += unpaid
        control = controls.get(code)
        if control is None:
            conn.execute(
                """
                INSERT INTO reconciliation (
                  category_code, books_paid_fen, books_unpaid_fen,
                  control_paid_fen, control_unpaid_fen,
                  paid_delta_fen, unpaid_delta_fen, status
                ) VALUES (?, ?, ?, NULL, NULL, NULL, NULL, 'gap')
                """,
                (code, paid, unpaid),
            )
            continue
        paid_delta = paid - control[0]
        unpaid_delta = unpaid - control[1]
        status = "tie" if abs(paid_delta) <= TIE_FEN and abs(unpaid_delta) <= TIE_FEN else "gap"
        conn.execute(
            """
            INSERT INTO reconciliation (
              category_code, books_paid_fen, books_unpaid_fen,
              control_paid_fen, control_unpaid_fen,
              paid_delta_fen, unpaid_delta_fen, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (code, paid, unpaid, control[0], control[1], paid_delta, unpaid_delta, status),
        )

    total_paid = int(conn.execute("SELECT value FROM meta WHERE key = 'total_paid_yuan'").fetchone()["value"])
    total_unpaid = int(
        conn.execute("SELECT value FROM meta WHERE key = 'total_unpaid_yuan'").fetchone()["value"]
    )
    paid_delta = total_books_paid - total_paid * 100
    unpaid_delta = total_books_unpaid - total_unpaid * 100
    status = "tie" if abs(paid_delta) <= TIE_FEN and abs(unpaid_delta) <= TIE_FEN else "gap"
    conn.execute(
        """
        INSERT INTO reconciliation (
          category_code, books_paid_fen, books_unpaid_fen,
          control_paid_fen, control_unpaid_fen,
          paid_delta_fen, unpaid_delta_fen, status
        ) VALUES ('TOTAL', ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            total_books_paid,
            total_books_unpaid,
            total_paid * 100,
            total_unpaid * 100,
            paid_delta,
            unpaid_delta,
            status,
        ),
    )


def required_ties(conn: sqlite3.Connection) -> list[str]:
    """Categories that must tie on a seed-only load. The published face also ties B."""
    gaps = []
    for code in ("A", "C", "D", "U", "P"):
        row = conn.execute(
            "SELECT status FROM reconciliation WHERE category_code = ?",
            (code,),
        ).fetchone()
        if row is None or row["status"] != "tie":
            gaps.append(code)
    return gaps


def format_reconciliation(conn: sqlite3.Connection) -> str:
    lines = [
        "category  books_paid  control_paid  paid_delta  books_unpaid  control_unpaid  unpaid_delta  status"
    ]
    rows = conn.execute(
        """
        SELECT r.*
        FROM reconciliation r
        LEFT JOIN category c ON c.code = r.category_code
        ORDER BY COALESCE(c.sort_order, 99), r.category_code
        """
    )
    for row in rows:
        lines.append(
            "  ".join(
                [
                    f"{row['category_code']:<8}",
                    f"{row['books_paid_fen']:>12}",
                    f"{_cell(row['control_paid_fen']):>12}",
                    f"{_cell(row['paid_delta_fen']):>12}",
                    f"{row['books_unpaid_fen']:>12}",
                    f"{_cell(row['control_unpaid_fen']):>14}",
                    f"{_cell(row['unpaid_delta_fen']):>12}",
                    row["status"],
                ]
            )
        )
    return "\n".join(lines)


def _cell(value: int | None) -> str:
    if value is None:
        return "-"
    return str(value)
