"""Official booking categories. The pages are filters of these codes."""

from __future__ import annotations

# code, Chinese name, page title, default document kind for unpaid, sort
CATEGORIES: tuple[tuple[str, str, str, str, int], ...] = (
    ("A", "开发费和模具费", "A 开发费和模具费", "contract", 1),
    ("B", "SG&A（含工资）", "B SG&A（含工资）", "invoice", 2),
    ("C", "货款/COGS", "C 货款/COGS", "invoice", 3),
    ("D", "亲朋好友借款及垫付", "D 亲朋好友借款及垫付", "contract", 4),
    ("U", "其他待核", "其他待核", "invoice", 5),
    ("P", "贷款/存款本金", "贷款/存款本金", "bank", 6),
)

CATEGORY_CODES = {row[0] for row in CATEGORIES}

# Keys in totals.json → category code. The published checksum of this cut.
CONTROL_KEYS = {
    "开发费和模具费": "A",
    "SG&A": "B",
    "货款(COGS)": "C",
    "D": "D",
    "其他待核": "U",
    "本金": "P",
}

# Unpaid document kind for itemized supplier tiles.
UNPAID_KIND = {
    "A": "contract",  # 开发费：合同未付全额
    "B": "invoice",
    "C": "invoice",
    "D": "contract",
    "U": "invoice",
    "P": "bank",
}
