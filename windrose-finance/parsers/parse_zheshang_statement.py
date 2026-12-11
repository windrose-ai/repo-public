import pypdf, re, sys, json, os
DATE=re.compile(r'^(\d+)\s+(\d{4}-\d{2}-\d{2})\s*$')
TXN=re.compile(r'^(\d{2}:\d{2})\s+(\S+?)\s+(?:(?:普通凭证|\d+)\s+)?([+-]?[\d,]+\.\d{2})\s+([\d,]+\.\d{2})\s*(.*)$')
def parse(path):
    r=pypdf.PdfReader(path); rows=[]
    lines=[]
    for pi,p in enumerate(r.pages):
        lines += [(pi,l) for l in (p.extract_text() or "").split("\n")]
    if True:
        for i in range(len(lines)-1):
            pi,l0=lines[i]; _,l1=lines[i+1]
            m=DATE.match(l0.strip())
            if not m: continue
            t=TXN.match(l1.strip())
            if not t: continue
            amt=float(t.group(3).replace(",",""))
            rows.append(dict(seq=int(m.group(1)), date=m.group(2), time=t.group(1),
                summary=t.group(2), amt=amt, bal=float(t.group(4).replace(",","")),
                rest=t.group(5).strip(), page=pi))
    # de-dup by seq (a seq appears once per statement)
    out={}
    for r_ in rows: out.setdefault(r_["seq"], r_)
    return list(out.values())
if __name__=="__main__":
    allrows=[]
    for f in sys.argv[1:]:
        rows=parse(f); rows.sort(key=lambda r:r["seq"])
        for r in rows: r["file"]=os.path.basename(f)
        allrows+=rows
        seqs=[r["seq"] for r in rows]
        mn,mx=min(seqs),max(seqs)
        miss=[i for i in range(mn,mx+1) if i not in set(seqs)]
        out=sum(abs(r["amt"]) for r in rows if r["amt"]<0 or r["summary"] in("转出","e转出","e费用","e提现","税费","代扣","工资代发","购汇","手续费"))
        inn=sum(abs(r["amt"]) for r in rows if r["summary"] in("转入","收息"))
        print(f"{os.path.basename(f)[:58]:58s} {len(rows):4d} 笔  序号 {mn}-{mx}  缺 {len(miss)}  付出 {out:>16,.2f}  收入 {inn:>16,.2f}")
        if miss: print(f"      缺失序号: {miss[:20]}")
    json.dump(allrows, open("parsed_zs.json","w"), ensure_ascii=False)
