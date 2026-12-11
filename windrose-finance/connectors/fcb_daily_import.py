#!/usr/bin/env python3
"""FCB (First Citizens / SVB) API -> Odoo bank statement line import. Idempotent.
Reads FCB keys from ~/.config/fcb/env and Odoo creds from ~/.config/odoo/env.
Never prints secrets; account numbers are shown as last 4 only.
Usage: python3 fcb_daily_import.py [--dry-run] [--from YYYY-MM-DD] [--to YYYY-MM-DD] [--lookback 10]
"""
import json, os, re, sys, uuid, base64, shlex, argparse, datetime as dt, urllib.request, urllib.error, xmlrpc.client
from decimal import Decimal as D

BASE = "https://api.svb.com"
ACCTS = {  # last4 -> (journal_id, company_id)
    "1652": (155, 2),   # Windrose Holdings Limited
    "2768": (76, 10),   # Windrose Technology Inc
    "1713": (156, 12),  # Windrose HK Holdings Limited
}
FORBIDDEN_COMPANIES = {14, 15}
UID_PREFIX = "fcb-api-"
HERE = os.path.dirname(os.path.abspath(__file__))

def load_env(path):
    env = {}
    for line in open(path):
        line = line.strip()
        if not line or line.startswith("#"): continue
        if line.startswith("export "): line = line[7:]
        if "=" not in line: continue
        k, v = line.split("=", 1)
        v = shlex.split(v)[0] if v.strip() else ""
        env[k.strip()] = v
    return env

def mask(s):
    return re.sub(r'(?<![\d.])(\d{2,})(\d{4})(?![\d.])', lambda m: '****' + m.group(2), str(s))

q = lambda v: D(str(v)).quantize(D("0.01"))

class FCB:
    def __init__(self, cid, sec):
        self.cid, self.sec = cid, sec
        self.tok = None
    def _req(self, method, path, body=None, form=None):
        hdr = {"Accept": "application/json", "x-svb-request-id": str(uuid.uuid4())}
        data = None
        if form is not None:
            hdr["Authorization"] = "Basic " + base64.b64encode(f"{self.cid}:{self.sec}".encode()).decode()
            hdr["Content-Type"] = "application/x-www-form-urlencoded"; data = form.encode()
        else:
            hdr["Authorization"] = "Bearer " + self.tok
        if body is not None:
            hdr["Content-Type"] = "application/json"; data = json.dumps(body).encode()
        r = urllib.request.Request(BASE + path, data=data, headers=hdr, method=method)
        try:
            with urllib.request.urlopen(r, timeout=90) as resp:
                return resp.status, json.loads(resp.read() or b"{}")
        except urllib.error.HTTPError as e:
            t = e.read()
            try: return e.code, json.loads(t)
            except Exception: return e.code, {"raw": t[:300].decode(errors="ignore")}
    def login(self):
        st, r = self._req("POST", "/v1/security/oauth/token", form="grant_type=client_credentials")
        if st != 200 or "access_token" not in r:
            sys.exit(f"FCB token failed: HTTP {st} {r.get('error','')} {r.get('error_description','')}")
        self.tok = r["access_token"]
    def accounts(self):
        st, r = self._req("GET", "/v1/accounts/details?limit=50&offset=1")
        if st != 200: sys.exit(f"FCB accounts failed: HTTP {st} {mask(r)[:300]}")
        return [i["deposit_account"]["account_number"] for i in r["items"]]
    def search(self, path, accts, d0, d1):
        out = []; s = d0
        while s <= d1:
            e = min(s + dt.timedelta(days=34), d1)   # API max 35-day range
            off = 1
            while True:
                body = {"account_number": accts, "from_date": str(s), "to_date": str(e),
                        "sort_params": [{"sort_field": "as_of_date", "sort_order": "ASC"}],
                        "pagination_details": {"offset": off, "limit": 10000}}
                st, r = self._req("POST", path, body=body)
                if st != 200: sys.exit(f"FCB {path} failed {s}..{e}: HTTP {st} {mask(r)[:300]}")
                out.extend(i["deposit_account"] for i in r.get("items", []))
                if off >= int(r.get("total_pages", 1) or 1): break
                off += 1
            s = e + dt.timedelta(days=1)
        return out

class Odoo:
    def __init__(self, env):
        self.db, self.key = env["ODOO_DB"], env["ODOO_KEY"]
        self.uid = xmlrpc.client.ServerProxy(env["ODOO_URL"] + "/xmlrpc/2/common").authenticate(self.db, env["ODOO_USER"], self.key, {})
        if not self.uid: sys.exit("Odoo login failed")
        self.m = xmlrpc.client.ServerProxy(env["ODOO_URL"] + "/xmlrpc/2/object", allow_none=True)
    def x(self, model, method, args, co, **kw):
        if co in FORBIDDEN_COMPANIES: sys.exit("refusing to touch co.14/15")
        kw.setdefault("context", {})["allowed_company_ids"] = [co]
        return self.m.execute_kw(self.db, self.uid, self.key, model, method, args, kw)

def signed(t): return D(t["amount"]) * (1 if t["direction"] == "CREDIT" else -1)

def label(t):
    s = t.get("description", "").strip()
    memo = (t.get("memo") or "").strip()
    if memo and memo.lower() not in s.lower(): s += " | " + memo
    return s[:500]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--from", dest="d0"); ap.add_argument("--to", dest="d1")
    ap.add_argument("--lookback", type=int, default=10, help="days re-checked before last Odoo line")
    a = ap.parse_args()
    fe = load_env("~/.config/fcb/env"); oe = load_env("~/.config/odoo/env")
    fcb = FCB(fe["FCB_CLIENT_ID"], fe["FCB_CLIENT_SECRET"]); fcb.login()
    full = {n[-4:]: n for n in fcb.accounts() if n[-4:] in ACCTS}
    odoo = Odoo(oe)
    today = dt.date.today()
    log = {"run": dt.datetime.now().isoformat(timespec="seconds"), "dry_run": a.dry_run, "accounts": {}}
    # last Odoo date per journal
    last = {}
    for l4, (j, co) in ACCTS.items():
        r = odoo.x("account.bank.statement.line", "search_read", [[("journal_id", "=", j)]], co, fields=["date"], order="date desc", limit=1)
        last[l4] = dt.date.fromisoformat(r[0]["date"]) if r else dt.date(2026, 1, 1)
    d0 = dt.date.fromisoformat(a.d0) if a.d0 else min(last.values()) - dt.timedelta(days=a.lookback)
    hard_to = dt.date.fromisoformat(a.d1) if a.d1 else today - dt.timedelta(days=1)
    accts = list(full.values())
    bal = fcb.search("/v1/reporting/balances", accts, d0, hard_to)
    closed = {}
    for b in bal:
        bi = b["balance_information"]
        if "closing_ledger" in bi:  # closed day only (intraday has current_ledger)
            closed[(b["account_number"][-4:], b["as_of_date"])] = (q(bi["opening_ledger"]), q(bi["closing_ledger"]))
    txs = fcb.search("/v1/reporting/transactions", accts, d0, hard_to)
    for l4, (j, co) in ACCTS.items():
        days = sorted(d for (x, d) in closed if x == l4)
        if not days: continue
        to = days[-1]
        bank = sorted([t for t in txs if t["account_number"][-4:] == l4 and t["as_of_date"] <= to],
                      key=lambda t: (t["as_of_date"], t["id"]))
        lo = (d0 - dt.timedelta(days=5)).isoformat(); hi = (dt.date.fromisoformat(to) + dt.timedelta(days=5)).isoformat()
        ol = odoo.x("account.bank.statement.line", "search_read",
                    [[("journal_id", "=", j), ("date", ">=", lo), ("date", "<=", hi)]], co,
                    fields=["date", "amount", "unique_import_id", "payment_ref"])
        byuid = {l["unique_import_id"]: l for l in ol if l["unique_import_id"]}
        used = set(); new = []; matched_other = 0; already = 0
        pending = []
        for t in bank:
            u = UID_PREFIX + t["id"]
            if u in byuid: used.add(byuid[u]["id"]); already += 1
            else: pending.append(t)
        free = [l for l in ol if l["id"] not in used and not (l["unique_import_id"] or "").startswith(UID_PREFIX)]
        # exact date+amount first, then +-4 days (Plaid/manual imports may shift dates)
        for rng in (0, 4):
            rest = []
            for t in pending:
                td = dt.date.fromisoformat(t["as_of_date"])
                c = [l for l in free if l["id"] not in used and q(l["amount"]) == q(signed(t))
                     and abs((dt.date.fromisoformat(l["date"]) - td).days) <= rng]
                if c:
                    c.sort(key=lambda l: abs((dt.date.fromisoformat(l["date"]) - td).days)); used.add(c[0]["id"]); matched_other += 1
                else: rest.append(t)
            pending = rest
        new = pending
        acc = {"journal": j, "to": to, "bank_lines": len(bank), "already_fcb": already,
               "matched_existing": matched_other, "new": len(new), "new_net": str(sum((signed(t) for t in new), D(0))),
               "new_lines": [[t["as_of_date"], str(signed(t)), mask(label(t))[:80]] for t in new]}
        if new and not a.dry_run:
            ids = []
            for t in new:
                vals = {"journal_id": j, "date": t["as_of_date"], "amount": float(signed(t)),
                        "payment_ref": label(t), "unique_import_id": UID_PREFIX + t["id"],
                        "narration": f"FCB API {t.get('category','')}/{t.get('sub_category','')} bank_ref {t.get('bank_reference','')} cust_ref {t.get('customer_reference','')}"}
                fa, fc = t.get("foreign_amount"), t.get("foreign_currency")
                if fc and fc != "USD" and fa and D(fa) != 0:
                    cur = odoo.x("res.currency", "search", [[("name", "=", fc)]], co, limit=1)
                    if cur:
                        vals["foreign_currency_id"] = cur[0]
                        vals["amount_currency"] = float(D(fa) * (1 if t["direction"] == "CREDIT" else -1))
                ids.append(odoo.x("account.bank.statement.line", "create", [vals], co))
            # statement: real balances when the new lines are the complete set of bank txns from first new date to `to`
            first = min(t["as_of_date"] for t in new)
            span = [t for t in bank if t["as_of_date"] >= first]
            prev_days = [d for d in days if d < first]
            if len(span) == len(new):
                newd = [t for t in new]
                # split off isolated older gaps (lines before the contiguous tail) into their own statement-less import
                bstart = closed[(l4, prev_days[-1])][1] if prev_days else closed[(l4, first)][0]
                stmt_ids, sname = ids, f"FCB API {l4} {first}..{to}"
            else:
                # find contiguous tail of new lines
                tail_first = None
                for d in sorted(set(t["as_of_date"] for t in new), reverse=True):
                    if all(UID_PREFIX + t["id"] in [UID_PREFIX + n["id"] for n in new] for t in bank if t["as_of_date"] == d) and \
                       all(t in new for t in bank if t["as_of_date"] >= d):
                        tail_first = d
                    else: break
                if tail_first:
                    stmt_ids = [i for i, t in zip(ids, new) if t["as_of_date"] >= tail_first]
                    pd = [d for d in days if d < tail_first]
                    bstart = closed[(l4, pd[-1])][1] if pd else closed[(l4, tail_first)][0]
                    sname = f"FCB API {l4} {tail_first}..{to}"
                    acc["outside_statement"] = [[t["as_of_date"], str(signed(t))] for t in new if t["as_of_date"] < tail_first]
                else:
                    stmt_ids = []; acc["outside_statement"] = "all (gap-fill lines, no statement)"
            if stmt_ids:
                sid = odoo.x("account.bank.statement", "create", [{"name": sname, "journal_id": j, "line_ids": [(6, 0, stmt_ids)]}], co)
                odoo.x("account.bank.statement", "write", [[sid], {"balance_start": float(bstart), "balance_end_real": float(closed[(l4, to)][1])}], co)
                st = odoo.x("account.bank.statement", "read", [[sid]], co, fields=["balance_start", "balance_end", "balance_end_real", "is_complete"])[0]
                acc["statement"] = {"id": sid, "name": sname, **{k: st[k] for k in ("balance_start", "balance_end", "balance_end_real", "is_complete")}}
            acc["created_ids"] = ids
        # read-back: journal GL balance in USD vs API closing
        jr = odoo.x("account.journal", "read", [[j]], co, fields=["default_account_id"])[0]
        mls = odoo.x("account.move.line", "search_read", [[("account_id", "=", jr["default_account_id"][0]), ("parent_state", "=", "posted")]], co, fields=["amount_currency", "balance", "currency_id"])
        gl = sum((q(x["amount_currency"]) if x["currency_id"] and x["currency_id"][1] == "USD" else q(x["balance"])) for x in mls)
        sl = odoo.x("account.bank.statement.line", "search_read", [[("journal_id", "=", j)]], co, fields=["amount"])
        acc["odoo_gl_usd"] = str(gl); acc["odoo_stmt_line_sum"] = str(sum(q(x["amount"]) for x in sl))
        acc["bank_closing"] = str(closed[(l4, to)][1]); acc["gl_minus_bank"] = str(gl - closed[(l4, to)][1])
        log["accounts"][l4] = acc
    os.makedirs(os.path.join(HERE, "logs"), exist_ok=True)
    fn = os.path.join(HERE, "logs", f"import-{dt.datetime.now():%Y%m%d-%H%M%S}{'-dry' if a.dry_run else ''}.json")
    json.dump(log, open(fn, "w"), indent=1, ensure_ascii=False, default=str)
    for l4, acc in log["accounts"].items():
        print(f"****{l4} j{acc['journal']} to {acc['to']}: bank {acc['bank_lines']} | already {acc['already_fcb']} | matched existing {acc['matched_existing']} | NEW {acc['new']} net {acc['new_net']} | GL {acc['odoo_gl_usd']} vs bank {acc['bank_closing']} (diff {acc['gl_minus_bank']})")
        for nl in acc["new_lines"]: print("    +", *nl)
        if "statement" in acc: print("    statement", acc["statement"])
        if "outside_statement" in acc: print("    outside statement:", acc["outside_statement"])
    print("log:", fn)

if __name__ == "__main__":
    main()
