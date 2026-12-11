"""Purpose rules for booking a line into the official categories.

Purpose on the document decides the category. The approved map is used only
when the document does not say what the payment was for, and only when that
counterparty sits in a single category.
"""

from __future__ import annotations

from dataclasses import dataclass
import re

FORMER_HIRE = re.compile(r"\b(delville|wdt|gies)\b", re.IGNORECASE)

A_WORDS = (
    "模具",
    "nre",
    "开发费",
    "技术开发",
    "软件",
    "云平台",
    "tsp",
    "运维",
    "认证",
    "检测",
    "手册",
    "plm",
    "dms",
    "hil",
    "preevision",
    "工具链",
    "emc",
    "扫描仪",
)
C_WORDS = (
    "货款",
    "零部件",
    "物流",
    "进出口",
    "运费",
    "货运",
    "货代",
    "采购材料",
    "采购",
    "总成",
    "板卡",
    "记录仪",
    "dvr",
    "充电桩",
)
WAGE_WORDS = ("工资", "薪金", "社保", "公积金", "个税", "年终奖", "payroll", "代发工资", "salary")
B_WORDS = ("房租", "物业", "律师", "诉讼", "保险", "审计", "手续费", "利息", "咨询", "租赁")
D_WORDS = ("亲朋", "垫付", "亲属借款")
PRINCIPAL_WORDS = ("本金", "存单", "存款")


@dataclass(frozen=True)
class Decision:
    category_code: str
    purpose: str | None
    basis: str
    evidence: str


@dataclass(frozen=True)
class RuleSpec:
    priority: int
    code: str
    category_code: str | None
    purpose: str | None
    summary: str


# Same order as classify(). The last two steps are the fallbacks.
RULES: tuple[RuleSpec, ...] = (
    RuleSpec(10, "former_hire", "B", "工资", "Delville/WDT 与 Gies 等前雇员诉讼归 B 的工资"),
    RuleSpec(20, "xingwang", None, None, "星网按用途拆开：TSP/云平台/运维/开发归 A，记录仪/DVR 归 C，备注货款归其他待核"),
    RuleSpec(30, "principal", "P", "本金", "贷款和存款的本金单独记账，不进供应商费用；本金和利息写在同一行则待核"),
    RuleSpec(40, "wage", "B", "工资", "工资、薪金、salary、社保、公积金、个税、年终奖归 B"),
    RuleSpec(50, "dev_tooling", "A", "开发费", "模具、NRE、软件和云平台开发、TSP 开发与运维、认证检测归 A"),
    RuleSpec(60, "cogs_logistics", "C", "货款", "进出口、物流、零部件、整车货物和充电桩归 C"),
    RuleSpec(70, "sga", "B", None, "房租、律师、保险、审计、银行手续费和利息归 B"),
    RuleSpec(80, "advances", "D", "借款及垫付", "亲朋好友借款及垫付归 D"),
    RuleSpec(90, "approved_map", None, None, "单据没有用途时，沿用已批准切里该主体唯一的分类"),
    RuleSpec(100, "unclassified", "U", "待核", "用途不足，或同一主体跨多个分类，归其他待核"),
)


def _contains(text: str, words: tuple[str, ...]) -> bool:
    lowered = text.lower()
    return any(word.lower() in lowered for word in words)


def _xingwang(counterparty: str, text: str) -> Decision | None:
    if "星网" not in f"{counterparty} {text}":
        return None
    lowered = text.lower()
    if "记录仪" in lowered or "dvr" in lowered:
        return Decision("C", "货款", "rule", "星网：行驶记录仪/DVR 归货款")
    if "货款" in text:
        return Decision(
            "U",
            "待核",
            "rule",
            "星网：备注为货款、与 TSP 一期同额的那笔归其他待核，不补进星网净额",
        )
    if _contains(lowered, ("tsp", "云平台", "运维", "软件", "采购材料", "开发")):
        return Decision("A", "开发费", "rule", "星网：TSP、云平台、开发或运维归开发费")
    return None


def _principal(text: str) -> Decision | None:
    has_principal = _contains(text, PRINCIPAL_WORDS)
    has_interest = "利息" in text or "手续费" in text
    if has_principal and has_interest:
        return Decision("U", "待核", "rule", "同一行同时写了本金和利息，不拆分、不估")
    if has_principal:
        return Decision("P", "本金", "rule", "贷款或存款本金，不进供应商费用")
    return None


def classify(
    *,
    memo: str | None = None,
    purpose: str | None = None,
    counterparty: str | None = None,
    approved_categories: set[str] | None = None,
    approved_purpose: str | None = None,
    manual: tuple[str, str | None, str] | None = None,
) -> Decision:
    if manual is not None:
        category, manual_purpose, note = manual
        return Decision(category, manual_purpose, "manual", note)

    party = counterparty or ""
    text = " ".join(part for part in (purpose, memo) if part)
    blob = f"{party} {text}"

    if FORMER_HIRE.search(blob):
        return Decision("B", "工资", "rule", "前雇员诉讼（Delville/WDT、Gies）归工资")

    xingwang = _xingwang(party, text)
    if xingwang is not None:
        return xingwang

    principal = _principal(text)
    if principal is not None:
        return principal

    if _contains(text, WAGE_WORDS):
        return Decision("B", "工资", "rule", "工资及代扣项目归 B")
    if _contains(text, A_WORDS):
        return Decision("A", "开发费", "rule", "模具、开发、软件平台、TSP 或认证检测归 A")
    if _contains(text, C_WORDS):
        return Decision("C", "货款", "rule", "货物、进出口或物流归 C")
    if _contains(text, B_WORDS):
        return Decision("B", purpose or "SG&A", "rule", "房租、法务、保险、审计或银行费用归 B")
    if _contains(text, D_WORDS):
        return Decision("D", "借款及垫付", "rule", "亲朋好友借款或垫付归 D")

    approved = approved_categories or set()
    if len(approved) == 1:
        category = next(iter(approved))
        return Decision(
            category,
            approved_purpose,
            "approved_cut",
            "单据未写用途；沿用已批准切里该主体唯一分类",
        )
    return Decision(
        "U",
        "待核",
        "unclassified",
        "用途不足，或该主体在已批准切中跨多个分类，归其他待核",
    )
