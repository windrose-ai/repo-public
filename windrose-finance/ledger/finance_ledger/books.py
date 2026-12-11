"""Entity source books, group consolidation, and reporting faces.

The supplier paid/unpaid lines stay on book_lines with book_layer 'supplier'.
A statutory source line and a consolidation adjustment can share that table.
This module loads the rules and the entity map. It loads no trial balance,
no opening, and no rate beyond the three already in force.
"""

from __future__ import annotations

import sqlite3
from decimal import Decimal

from finance_ledger.money import add_same_currency

# code, English name, Chinese name
STANDARDS: tuple[tuple[str, str, str], ...] = (
    ("IFRS", "IFRS", "国际财务报告准则"),
    ("US-GAAP", "US GAAP", "美国公认会计原则"),
    ("BE-GAAP", "Belgian GAAP", "比利时会计准则"),
    ("CN-GAAP", "China GAAP", "中国会计准则"),
    ("NL-GAAP", "Dutch GAAP", "荷兰会计准则"),
    ("AU-GAAP", "Australian GAAP", "澳大利亚会计准则"),
    ("HK-GAAP", "Hong Kong GAAP", "香港会计准则"),
)

# standard, role. group is the consolidation policy. reporting is a face.
STANDARD_ROLES: tuple[tuple[str, str], ...] = (
    ("IFRS", "group"),
    ("IFRS", "reporting"),
    ("US-GAAP", "local"),
    ("US-GAAP", "reporting"),
    ("BE-GAAP", "local"),
    ("BE-GAAP", "reporting"),
    ("CN-GAAP", "local"),
    ("CN-GAAP", "reporting"),
    ("NL-GAAP", "local"),
    ("AU-GAAP", "local"),
    ("HK-GAAP", "local"),
)

# code, standard, English name, Chinese name, what the face reads
FACES: tuple[tuple[str, str, str, str, str], ...] = (
    (
        "IFRS",
        "IFRS",
        "IFRS",
        "国际财务报告准则",
        "集团报告面。读各主体原账和合并调整，金额留在行自己的货币里。",
    ),
    (
        "US-GAAP",
        "US-GAAP",
        "US GAAP",
        "美国公认会计原则",
        "报告面。读同一批原账和合并调整，不另开一套美国账。",
    ),
    (
        "BE-GAAP",
        "BE-GAAP",
        "Belgian GAAP",
        "比利时会计准则",
        "报告面。比利时主体的法定原账仍在 source 层；这个面只是列示。",
    ),
    (
        "CN-GAAP",
        "CN-GAAP",
        "China GAAP",
        "中国会计准则",
        "报告面。国内主体的法定原账仍在 source 层；这个面只是列示。",
    ),
)

# code, layer, kind, loads_amount, sort, decided, summary
RULES: tuple[tuple[str, str, str, int, int, str, str], ...] = (
    (
        "source_once",
        "source",
        "policy",
        0,
        10,
        "Wen 2026-10-12",
        "银行流水、发票、合同只在该主体的原账记一次，用该主体所在地准则和记账本位币。",
    ),
    (
        "supplier_face",
        "reporting",
        "face",
        0,
        20,
        "Wen 2026-12-06",
        "已付/待付是 book_layer = supplier 的行。页面和 Odoo 读这些行。它不是法定试算平衡。",
    ),
    (
        "consolidation_difference",
        "consolidation",
        "policy",
        0,
        30,
        "Wen 2026-10-12",
        "集团合并是原账加上只记差异的调整：内部抵销、重分类、计量。调整行不覆盖原账行。",
    ),
    (
        "face_reads_lines",
        "reporting",
        "face",
        0,
        40,
        "Wen 2026-10-12",
        "IFRS、美国 GAAP、比利时 GAAP、中国 GAAP 是报告面，对应列示菜单 ifrs、us、be、cn。报告面不另存余额。",
    ),
    (
        "one_currency",
        "currency",
        "policy",
        0,
        50,
        "Wen 2026-12-06",
        "一个合计只加一种货币。现行汇率是 2026-12-04 中间价 USD 6.7050、EUR 7.2255、AUD 4.4241。没有汇率的行不折算。",
    ),
    (
        "no_opening",
        "source",
        "policy",
        0,
        60,
        "Wen 2026-12-06",
        "本增量只装结构和规则，不装法定科目余额，不装期初。",
    ),
    (
        "document_sources",
        "source",
        "policy",
        0,
        70,
        "Wen 2026-12-06",
        "入账来源是银行流水、发票、合同。U9、Yuki、U9C、飞书不是来源。收款人北京飞书仍可入账。",
    ),
    (
        "posting_policy",
        "posting",
        "policy",
        0,
        80,
        "Wen 2026-12-06",
        "可过账 1、2、4、9、10、11、12、16、17、18、19。冻结不过账 5、6、7、8、13。从不过账 14、15。其他公司包括 3 拒绝。plan_posting 不写 Odoo。",
    ),
    (
        "u9_not_statutory",
        "source",
        "scope",
        0,
        90,
        "Wen 2026-10-22",
        "公司 14 是香港 U9 美元账，公司 15 是控股 U9 美元账。法定原账是公司 12 的港币账和公司 2 的欧元账。银行行仍可记下 14 或 15。",
    ),
    (
        "scope_bv",
        "consolidation",
        "scope",
        0,
        100,
        "Wen 2026-10-11",
        "Windrose Technology B.V. 留在已经决定的合并年度之外。这里不另开 2026 合并列，也不装余额。",
    ),
    (
        "scope_anhui_tech",
        "consolidation",
        "scope",
        0,
        110,
        "Wen 2026-10-22",
        "安徽苇渡科技在中国合并范围之外。它可以有当地原账。公司冻结，不过账。",
    ),
    (
        "scope_au_loan",
        "consolidation",
        "elimination",
        0,
        120,
        "Wen 2026-10-11",
        "澳洲关联方借款留在原账，不做抵销分录。本规则不带金额。",
    ),
    (
        "scope_source_stays",
        "consolidation",
        "elimination",
        0,
        130,
        "Wen 2026-10-11",
        "香港期初投资和上海其他期初资本留在原账。抵销成立时记在合并层，不删除原账行。本规则不带金额。",
    ),
    (
        "scope_no_impairment",
        "consolidation",
        "measurement",
        0,
        140,
        "Wen 2026-10-11",
        "不计提减值，模具不减值。在建工程保持原账。本规则不带金额。",
    ),
    (
        "scope_ifrs2",
        "consolidation",
        "measurement",
        0,
        150,
        "Wen 2026-10-11",
        "没有授予日公允价值，就不做股份支付费用分录。",
    ),
    (
        "scope_ias32",
        "consolidation",
        "reclassification",
        0,
        160,
        "Wen 2026-10-11",
        "投资人款项在分位对上之前留在负债。这里不做重分类，也不装金额。",
    ),
    (
        "scope_leases",
        "consolidation",
        "measurement",
        0,
        170,
        "Wen 2026-10-11",
        "两笔安特卫普租赁不入账。4.50% 是占位，不是已证实的欧元增量借款利率。",
    ),
    (
        "scope_2600",
        "consolidation",
        "elimination",
        0,
        180,
        "Wen 2026-10-11",
        "科目 2600 不对抵，也不记到公司 1 或公司 2。本规则不带金额。",
    ),
)

# step, from_layer, to_layer, summary
ROLLFORWARD: tuple[tuple[int, str, str, str], ...] = (
    (
        1,
        "supplier",
        "supplier",
        "已付/待付行留在 supplier。页面和 Odoo 读这些行。05r 金额留在这里。",
    ),
    (
        2,
        "source",
        "consolidation",
        "各主体原账按当地准则记在 source，记账本位币不变。并入合并时原行保留。",
    ),
    (
        3,
        "consolidation",
        "consolidation",
        "差异记在 consolidation，必须引用一条 layer = consolidation 的规则。",
    ),
    (
        4,
        "source",
        "reporting",
        "报告面读 source 和 consolidation。按面、按货币分列。报告面没有金额表。",
    ),
)

# code, name, jurisdiction, currency, currency_basis, local standard, company, note
ENTITIES: tuple[tuple[str, str, str, str, str, str, int, str], ...] = (
    (
        "BE-ANT",
        "Windrose Technology Antwerp N.V.",
        "BE",
        "EUR",
        "法定账欧元。公司 1。",
        "BE-GAAP",
        1,
        "比利时原账。",
    ),
    (
        "BE-HOLD",
        "Windrose Holdings Limited",
        "BE",
        "EUR",
        "法定账欧元。公司 2。",
        "BE-GAAP",
        2,
        "比利时控股原账。公司 15 的 U9 美元账不是这套原账。",
    ),
    (
        "NL-BV",
        "Windrose Technology B.V.",
        "NL",
        "EUR",
        "荷兰主体。已记载的未过账发票是欧元。不装余额。",
        "NL-GAAP",
        4,
        "留在已经决定的合并年度之外。",
    ),
    (
        "CN-AH-HOLD",
        "安徽苇渡控股",
        "CN",
        "CNY",
        "中国原账人民币。公司 5。",
        "CN-GAAP",
        5,
        "冻结，不过账。原账主体仍在。",
    ),
    (
        "CN-SH",
        "上海苇渡",
        "CN",
        "CNY",
        "中国原账人民币。公司 6。",
        "CN-GAAP",
        6,
        "冻结，不过账。原账主体仍在。",
    ),
    (
        "CN-JS",
        "江苏思苇",
        "CN",
        "CNY",
        "中国原账人民币。公司 7。",
        "CN-GAAP",
        7,
        "冻结，不过账。原账主体仍在。",
    ),
    (
        "CN-AH-TECH",
        "安徽苇渡科技",
        "CN",
        "CNY",
        "中国原账人民币。公司 8。",
        "CN-GAAP",
        8,
        "在中国合并范围之外。冻结，不过账。",
    ),
    (
        "US-INC",
        "Windrose Technology Inc",
        "US",
        "USD",
        "法定账美元。公司 10。",
        "US-GAAP",
        10,
        "美国原账。美国 GAAP 报告面不另做一套账。",
    ),
    (
        "AU-PTY",
        "Windrose Australia Pty Ltd",
        "AU",
        "AUD",
        "公司 11，澳元。韩文 2026-10-19。",
        "AU-GAAP",
        11,
        "按澳洲准则记原账。关联方借款不抵销。",
    ),
    (
        "HK-HOLD",
        "Windrose HK Holdings Limited",
        "HK",
        "HKD",
        "法定账港币。公司 12。",
        "HK-GAAP",
        12,
        "香港法定原账。公司 14 的 U9 美元账不是这套原账。港币没有现行汇率，不折算。",
    ),
)

# company id, book_kind, note. Companies omitted here stay unassigned.
COMPANY_BOOKS: tuple[tuple[int, str, str], ...] = (
    (1, "statutory", "安特卫普法定原账。"),
    (2, "statutory", "控股法定原账，欧元。"),
    (4, "statutory", "荷兰 B.V. 法定原账。合并年度之外。"),
    (5, "statutory", "安徽苇渡控股法定原账。冻结。"),
    (6, "statutory", "上海苇渡法定原账。冻结。"),
    (7, "statutory", "江苏思苇法定原账。冻结。"),
    (8, "statutory", "安徽苇渡科技法定原账。合并范围之外。冻结。"),
    (9, "unassigned", "可过账。法律主体未在本增量登记。"),
    (10, "statutory", "美国公司法定原账，美元。"),
    (11, "statutory", "澳洲公司法定原账，澳元。"),
    (12, "statutory", "香港法定原账，港币。"),
    (13, "unassigned", "冻结。法律主体未在本增量登记。"),
    (14, "u9_historical", "香港 U9 美元账。不是法定原账。银行行可以记下这个公司号。从不过账。"),
    (15, "u9_historical", "控股 U9 美元账。不是法定原账。从不过账。"),
    (16, "unassigned", "可过账。法律主体未在本增量登记。"),
    (17, "unassigned", "可过账。法律主体未在本增量登记。"),
    (18, "unassigned", "可过账。法律主体未在本增量登记。"),
    (19, "unassigned", "可过账。法律主体未在本增量登记。"),
)

# entity code, membership, summary
MEMBERS: tuple[tuple[str, str, str], ...] = (
    ("BE-ANT", "in", "原账进入集团合并。"),
    ("BE-HOLD", "in", "控股原账进入集团合并。调整不覆盖原账行。"),
    ("NL-BV", "out", "留在已经决定的合并年度之外。"),
    ("CN-AH-HOLD", "in", "中国原账进入集团合并。公司冻结，不过账。"),
    ("CN-SH", "in", "中国原账进入集团合并。公司冻结，不过账。"),
    ("CN-JS", "in", "中国原账进入集团合并。公司冻结，不过账。"),
    ("CN-AH-TECH", "out", "在中国合并范围之外。"),
    ("US-INC", "in", "美国原账进入集团合并。"),
    ("AU-PTY", "in", "韩文 2026-10-11 并入。关联方借款不抵销。"),
    ("HK-HOLD", "in", "香港港币法定原账进入集团合并。公司 14 不另设原账。"),
)


def seed_books(conn: sqlite3.Connection) -> None:
    """Load standards, entities, and rules. Inserts no book_lines."""
    conn.executemany(
        "INSERT INTO accounting_standard (code, name, name_zh) VALUES (?, ?, ?)",
        STANDARDS,
    )
    conn.executemany(
        "INSERT INTO standard_role (standard_code, role) VALUES (?, ?)",
        STANDARD_ROLES,
    )
    conn.executemany(
        """
        INSERT INTO reporting_face (code, standard_code, name, name_zh, summary)
        VALUES (?, ?, ?, ?, ?)
        """,
        FACES,
    )
    conn.executemany(
        """
        INSERT INTO book_rule (
          code, layer, kind, loads_amount, sort_order, decided, summary
        ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        RULES,
    )
    conn.executemany(
        "INSERT INTO book_rollforward (step, from_layer, to_layer, summary) VALUES (?, ?, ?, ?)",
        ROLLFORWARD,
    )
    for company_id, book_kind, note in COMPANY_BOOKS:
        found = conn.execute(
            "SELECT 1 FROM odoo_company WHERE company_id = ?",
            (company_id,),
        ).fetchone()
        if found is None:
            raise RuntimeError(f"odoo company {company_id} is missing from the posting table")
        conn.execute(
            "UPDATE odoo_company SET book_kind = ?, note = ? WHERE company_id = ?",
            (book_kind, note, company_id),
        )
    conn.executemany(
        """
        INSERT INTO reporting_entity (
          code, name, jurisdiction, functional_currency, currency_basis,
          local_standard_code, odoo_company_id, note
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        ENTITIES,
    )
    conn.execute(
        """
        INSERT INTO consolidation_scope (code, name, group_standard_code, summary)
        VALUES ('GROUP', 'Windrose group', 'IFRS', ?)
        """,
        (
            "集团合并口径是 IFRS：各主体原账加上差异调整。报告面不另做合并范围。",
        ),
    )
    entity_ids = {
        row["code"]: int(row["id"])
        for row in conn.execute("SELECT id, code FROM reporting_entity")
    }
    conn.executemany(
        """
        INSERT INTO consolidation_member (scope_code, entity_id, membership, summary)
        VALUES ('GROUP', ?, ?, ?)
        """,
        [(entity_ids[code], membership, summary) for code, membership, summary in MEMBERS],
    )
    conn.executemany(
        "INSERT INTO meta (key, value) VALUES (?, ?)",
        [
            (
                "books",
                "supplier paid/unpaid lines, then each entity source book, then group consolidation, then reporting faces",
            ),
            ("books_policy_decided", "2026-10-12"),
            ("books_structure_approved", "2026-12-06"),
            (
                "books_loaded",
                "rules and entity map only; no statutory trial balance and no opening",
            ),
            ("group_standard", "IFRS"),
        ],
    )


def amounts_by_currency(conn: sqlite3.Connection, book_layer: str) -> dict[str, Decimal]:
    """Sum amount_original inside one layer, one currency at a time."""
    rows = conn.execute(
        """
        SELECT currency, amount_original
        FROM book_lines
        WHERE book_layer = ?
        """,
        (book_layer,),
    ).fetchall()
    grouped: dict[str, list[tuple[str, Decimal]]] = {}
    for row in rows:
        code = str(row["currency"]).strip().upper()
        grouped.setdefault(code, []).append((code, Decimal(str(row["amount_original"]))))
    totals: dict[str, Decimal] = {}
    for code, parts in grouped.items():
        currency, total = add_same_currency(parts)
        totals[currency] = total
    return totals
