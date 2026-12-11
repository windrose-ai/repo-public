#!/usr/bin/env python3
"""解析安徽苇渡科技（中国银行 999999999999）2022.04-2023.03 银行流水。
方法：对 xlsx 对账单用"余额差分法"还原每笔交易的借贷方向与金额；
      对 csv/xls 查询格式直接按列解析。
输出：标准化交易 CSV（日期,对方,摘要,币种,借贷,金额,余额,来源文件）
"""
import openpyxl, xlrd, csv, io, re, sys, os

ACCOUNT = "999999999999"
BANK = "中国银行"
ENTITY = "安徽苇渡科技有限公司"

def clean_amount(s):
    if s is None: return None
    s = str(s).replace(",", "").replace(" ", "").replace("\t", "")
    if s in ("", "-", "--"): return None
    try:
        return float(s)
    except ValueError:
        return None

def split_lines(v):
    if v is None: return []
    return [x.strip() for x in str(v).split("\n")]

def parse_date_yyyymmdd(s):
    s = str(s).strip()
    m = re.search(r"(20\d{2})(\d{2})(\d{2})", s)
    if m:
        y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if 2000 <= y <= 2030 and 1 <= mo <= 12 and 1 <= d <= 31:
            return f"{y:04d}-{mo:02d}-{d:02d}"
    return None

def parse_date_yymmdd(s):
    s = str(s).strip()
    m = re.search(r"(?<!\d)(\d{2})(\d{2})(\d{2})(?!\d)", s)
    if m:
        y, mo, d = 2000 + int(m.group(1)), int(m.group(2)), int(m.group(3))
        if 2000 <= y <= 2030 and 1 <= mo <= 12 and 1 <= d <= 31:
            return f"{y:04d}-{mo:02d}-{d:02d}"
    return None

def parse_xlsx_statement(fn):
    """中国银行明细对账单 xlsx。行级自适应：
      日期 = 表头之前区域里第一个 6 位数字；余额 = 余额列附近最右的数值；
      金额 = 余额差分。对列偏移/合并列健壮。"""
    wb = openpyxl.load_workbook(fn, read_only=True, data_only=True)
    ws = wb.worksheets[0]
    rows = list(ws.iter_rows(values_only=True))
    hdr = None
    for i, r in enumerate(rows):
        s = " ".join(str(x) for x in r if x is not None)
        if "序号" in s and ("记账日" in s or "记 账 日" in s or "Bk.D" in s):
            hdr = i
            break
    if hdr is None:
        print(f"  !! {fn}: 未找到表头", file=sys.stderr)
        return []
    # 从表头定位余额列（含 余额/Balance）
    hdr_cells = [str(x).replace("\n", " ") if x is not None else "" for x in rows[hdr]]
    bal_col = None
    for c, h in enumerate(hdr_cells):
        if "余额" in h or "Balance" in h:
            bal_col = c
            break
    if bal_col is None:
        bal_col = len(hdr_cells) - 1  # 兜底：最右列
    # 期初余额（承前页余额 / Previous Page Balance）
    opening = None
    for r in rows[:hdr]:
        s = " ".join(str(x) for x in r if x is not None)
        m = re.search(r"承前页余额\s*([\d,\.]+)", s)
        if m:
            opening = clean_amount(m.group(1))
            break
    if opening is None:
        for r in rows[:hdr]:
            s = " ".join(str(x) for x in r if x is not None)
            m = re.search(r"Previous Page Bal\w*\s*([\d,\.]+)", s)
            if m:
                opening = clean_amount(m.group(1))
                break

    def collect(r, lo, hi, pred):
        """扫描列区间，拆多行单元格，返回 (col, line_idx, value) 列表。"""
        out = []
        for c in range(lo, min(hi, len(r))):
            v = r[c]
            if v is None:
                continue
            for li, line in enumerate(str(v).split("\n")):
                s = line.strip()
                if s and pred(s):
                    out.append((c, li, s))
        return out

    def best_col(items, prefer_rightmost=False):
        """选行数最多的列；平局取最右。"""
        by_col = {}
        for c, li, s in items:
            by_col.setdefault(c, []).append((li, s))
        if not by_col:
            return None, []
        best = max(by_col.keys(), key=lambda c: (len(by_col[c]), c if prefer_rightmost else -c))
        return best, sorted(by_col[best])

    def is_num(s):
        return bool(re.fullmatch(r"[-+]?[\d,]+\.?\d*", s.replace(",", ""))) and len(s) > 2

    txns = []
    prev_bal = opening
    for r in rows[hdr + 1:]:
        c0 = str(r[0] or "").strip()
        if any(k in c0 for k in ("合计", "本页", "本对账", "转下页", "承前", "余额", "Debit", "Credit")):
            continue
        # 日期候选：余额列左侧区域
        date_items = []
        for c in range(0, min(bal_col - 2, len(r))):
            v = r[c]
            if v is None:
                continue
            for li, line in enumerate(str(v).split("\n")):
                d = parse_date_yymmdd(line) or parse_date_yyyymmdd(line)
                if d:
                    date_items.append((c, li, d))
        if not date_items:
            continue
        _, dlines = best_col(date_items)
        # 余额候选：紧贴表头余额列 [bal_col-1, bal_col+3]（容忍合并偏移）
        bal_items = collect(r, max(0, bal_col - 1), bal_col + 4, is_num)
        if not bal_items:
            whole = " ".join(str(x) for x in r if x is not None)
            cands = re.findall(r"[\d,]+\.\d{2}", whole)
            if cands:
                last = clean_amount(cands[-1])
                if last is not None:
                    bal_items = [(bal_col, 0, last)]
        if not bal_items:
            continue
        _, blines = best_col(bal_items, prefer_rightmost=True)
        # 摘要/对方：全行扫描中文文本（跳过表头/参考号），按行对齐
        memo_items = []
        for c in range(0, len(r)):
            v = r[c]
            if v is None:
                continue
            for li, line in enumerate(str(v).split("\n")):
                s = line.strip()
                if not re.search(r"[\u4e00-\u9fff]", s):
                    continue
                if any(k in s for k in ("凭证号码", "业务编号", "摘要", "序号", "记账日", "起息日",
                                        "交易类型", "机构", "柜员", "流水", "Reference", "No.",
                                        "余额", "Balance", "借方", "贷方", "Debit", "Credit",
                                        "账号", "账户", "币种", "Currency", "开户行", "户名")):
                    continue
                if re.fullmatch(r"[0-9/\.\s\-—]+", s):
                    continue
                if len(s) < 2:
                    continue
                memo_items.append((c, li, s))
        _, mlines = best_col(memo_items) if memo_items else (None, [])
        n = max(len(dlines), len(blines))
        for i in range(n):
            date = dlines[i][1] if i < len(dlines) else (dlines[-1][1] if dlines else None)
            bal = clean_amount(blines[i][1] if i < len(blines) else None)
            memo = mlines[i][1] if i < len(mlines) else ""
            if bal is None:
                continue
            if prev_bal is None:
                prev_bal = bal
                continue
            amount = round(bal - prev_bal, 2)
            direction = "credit" if amount > 0 else ("debit" if amount < 0 else "zero")
            prev_bal = bal
            txns.append({
                "date": date, "type": "", "counterparty": memo, "memo": memo,
                "ccy": "CNY", "direction": direction,
                "amount": abs(amount), "balance": bal, "src": fn,
            })
    return txns, opening

def parse_query(fn, fmt):
    """中国银行查询格式（csv GBK / xls）。"""
    txns = []
    if fmt == "csv":
        data = open(fn, "rb").read().decode("gbk", errors="replace")
        rows = list(csv.reader(io.StringIO(data)))
    else:  # xls
        wb = xlrd.open_workbook(fn)
        ws = wb.sheet_by_index(0)
        rows = []
        for r in range(ws.nrows):
            rows.append([ws.cell_value(r, c) for c in range(ws.ncols)])
    hdr = None
    for i, r in enumerate(rows):
        if "交易类型" in "".join(str(x) for x in r):
            hdr = i
            break
    if hdr is None:
        print(f"  !! {fn}: 未找到查询表头", file=sys.stderr)
        return []
    for r in rows[hdr + 1:]:
        ttype = str(r[0]).strip() if len(r) > 0 else ""
        if ttype not in ("来账", "往账"):
            continue
        date = parse_date_yyyymmdd(str(r[10]) if len(r) > 10 else "")
        ccy = str(r[12]).strip() if len(r) > 12 else "CNY"
        amt_raw = str(r[13]).strip() if len(r) > 13 else ""
        balance = str(r[14]).strip() if len(r) > 14 else ""
        memo = str(r[23]).strip() if len(r) > 23 else ""
        purpose = str(r[24]).strip() if len(r) > 24 else ""
        # 收款人/付款人
        payer_name = str(r[5]).strip() if len(r) > 5 else ""
        payee_name = str(r[9]).strip() if len(r) > 9 else ""
        if ttype == "来账":
            counterparty = payer_name
        else:
            counterparty = payee_name
        amt = clean_amount(amt_raw)
        bal = clean_amount(balance)
        if amt is None:
            continue
        txns.append({
            "date": date, "type": ttype, "counterparty": counterparty,
            "memo": (memo or purpose or counterparty), "ccy": ccy,
            "direction": "credit" if ttype == "来账" else "debit",
            "amount": abs(amt), "balance": bal, "src": fn,
        })
    return txns

def stated_totals(fn):
    """从文件读出借方/贷方合计（用于验证）。"""
    try:
        if fn.endswith(".xlsx"):
            wb = openpyxl.load_workbook(fn, read_only=True, data_only=True)
            ws = wb.worksheets[0]
            rows = list(ws.iter_rows(values_only=True))
        elif fn.endswith(".xls"):
            wb = xlrd.open_workbook(fn)
            ws = wb.sheet_by_index(0)
            rows = [[ws.cell_value(r, c) for c in range(ws.ncols)] for r in range(ws.nrows)]
        else:
            data = open(fn, "rb").read().decode("gbk", errors="replace")
            rows = list(csv.reader(io.StringIO(data)))
        out = {}
        for r in rows:
            s = " ".join(str(x) for x in r)
            m = re.search(r"借方发生总额\[[^\]]*\]\s*([\d,\.]+)", s) or \
                re.search(r"借方合计\s*([\d,\.]+)", s)
            if m:
                out["debit"] = clean_amount(m.group(1))
            m = re.search(r"贷方发生总额\[[^\]]*\]\s*([\d,\.]+)", s) or \
                re.search(r"贷方合计\s*([\d,\.]+)", s)
            if m:
                out["credit"] = clean_amount(m.group(1))
        return out
    except Exception as e:
        return {"err": str(e)[:60]}


def main():
    out = []
    for fn in ["2022.04.xlsx", "2022.05.xlsx", "2022.06.xlsx", "2022.07.xlsx",
               "2022.08.xlsx", "2022.09.xlsx", "2022.10.xlsx"]:
        t, opening = parse_xlsx_statement(fn)
        d = sum(x["amount"] for x in t if x["direction"] == "debit")
        c = sum(x["amount"] for x in t if x["direction"] == "credit")
        cons = "?"
        if opening is not None and t:
            fin = t[-1]["balance"]
            calc = opening + c - d
            cons = "OK" if abs(calc - fin) < 1 else f"✗(期初{opening:,.2f}+贷{c:,.2f}-借{d:,.2f}={calc:,.2f}≠期末{fin:,.2f})"
        print(f"{fn}: {len(t)} 笔 | 借 {d:,.2f} / 贷 {c:,.2f} | 守恒 {cons}")
        out += t
    t = parse_query("2022.11-12.csv", "csv")
    d = sum(x["amount"] for x in t if x["direction"] == "debit")
    c = sum(x["amount"] for x in t if x["direction"] == "credit")
    print(f"2022.11-12.csv: {len(t)} 笔 | 解析借方 {d:,.2f} / 贷方 {c:,.2f}")
    out += t
    t = parse_query("2023.01-03.xls", "xls")
    d = sum(x["amount"] for x in t if x["direction"] == "debit")
    c = sum(x["amount"] for x in t if x["direction"] == "credit")
    print(f"2023.01-03.xls: {len(t)} 笔 | 解析借方 {d:,.2f} / 贷方 {c:,.2f}")
    out += t
    # 汇总
    total_debit = sum(x["amount"] for x in out if x["direction"] == "debit")
    total_credit = sum(x["amount"] for x in out if x["direction"] == "credit")
    print(f"\n合计: {len(out)} 笔 | 借方(支出) {total_debit:,.2f} | 贷方(收入) {total_credit:,.2f}")
    # 不去重：余额差分法每笔都是真实交易，去重会误删同日同额真实交易
    uniq = out
    print(f"总笔数: {len(uniq)}")
    # 输出 CSV
    with open("wdtech_transactions.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["date", "counterparty", "memo", "ccy", "direction", "amount", "balance", "src"])
        for x in sorted(uniq, key=lambda t: (t["date"] or "")):
            w.writerow([x["date"], x["counterparty"], x["memo"], x["ccy"],
                        x["direction"], f"{x['amount']:.2f}",
                        f"{x['balance']:.2f}" if x["balance"] is not None else "",
                        x["src"]])
    print("输出: wdtech_transactions.csv")

if __name__ == "__main__":
    main()
