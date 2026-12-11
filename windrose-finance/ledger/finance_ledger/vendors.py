"""Vendor tiles, members, and name matching.

A tile is one legal entity, or one same-brand group already merged in the
approved cut. Display names follow the 05o name map: 省+市+简称, and for a
foreign name 国家+城市+简称, when that map has an entry. A new counterparty
with no map entry keeps its source name and is not given a guessed city.
"""

from __future__ import annotations

import re
import sqlite3

_PUNCT = re.compile(r"[\s\u3000,，.。()（）\[\]【】\-—_·•/／]+")
_SUFFIXES = (
    "股份有限公司",
    "有限责任公司",
    "有限公司",
    "特殊普通合伙",
    "普通合伙",
)


class AliasConflict(Exception):
    pass


def match_key(value: str) -> str:
    text = _PUNCT.sub("", value.strip().lower())
    for suffix in _SUFFIXES:
        if text.endswith(suffix) and len(text) > len(suffix) + 1:
            text = text[: -len(suffix)]
            break
    return text


def add_alias(
    conn: sqlite3.Connection,
    alias: str,
    vendor_id: int | None,
    display_name: str | None,
) -> None:
    cleaned = alias.strip()
    if not cleaned:
        return
    existing = conn.execute(
        "SELECT vendor_id FROM vendor_alias WHERE alias = ?",
        (cleaned,),
    ).fetchone()
    if existing is not None:
        if existing["vendor_id"] != vendor_id:
            raise AliasConflict(
                f"alias {cleaned!r} already points at vendor {existing['vendor_id']}"
            )
        return
    conn.execute(
        """
        INSERT INTO vendor_alias (alias, match_key, vendor_id, display_name)
        VALUES (?, ?, ?, ?)
        """,
        (cleaned, match_key(cleaned), vendor_id, display_name),
    )


def resolve_vendor_id(conn: sqlite3.Connection, counterparty: str | None) -> int | None:
    if not counterparty or not counterparty.strip():
        return None
    raw = counterparty.strip()
    exact = conn.execute(
        """
        SELECT vendor_id FROM vendor_alias
        WHERE alias = ? AND vendor_id IS NOT NULL
        """,
        (raw,),
    ).fetchone()
    if exact is not None:
        return int(exact["vendor_id"])
    rows = conn.execute(
        """
        SELECT DISTINCT vendor_id FROM vendor_alias
        WHERE match_key = ? AND vendor_id IS NOT NULL
        """,
        (match_key(raw),),
    ).fetchall()
    if len(rows) == 1:
        return int(rows[0]["vendor_id"])
    return None
