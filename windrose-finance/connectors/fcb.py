import json,os,re,uuid,subprocess,urllib.request,base64
cid,sec=os.environ['FCB_CLIENT_ID'],os.environ['FCB_CLIENT_SECRET']
H="https://api.svb.com"
def req(method,path,body=None,tok=None,form=None):
    hdr={"Accept":"application/json","x-svb-request-id":str(uuid.uuid4())}
    data=None
    if tok: hdr["Authorization"]="Bearer "+tok
    if form:
        hdr["Authorization"]="Basic "+base64.b64encode(f"{cid}:{sec}".encode()).decode()
        hdr["Content-Type"]="application/x-www-form-urlencoded"; data=form.encode()
    if body is not None: hdr["Content-Type"]="application/json"; data=json.dumps(body).encode()
    r=urllib.request.Request(H+path,data=data,headers=hdr,method=method)
    try:
        with urllib.request.urlopen(r,timeout=60) as resp: return resp.status,json.loads(resp.read() or b'{}')
    except urllib.error.HTTPError as e:
        t=e.read()
        try: return e.code,json.loads(t)
        except: return e.code,t[:300].decode(errors='ignore')
def mask(o):
    s=json.dumps(o,ensure_ascii=False)
    return re.sub(r'(?<![\d.])(\d{2,})(\d{4})(?![\d.])',lambda m:'****'+m.group(2),s)
st,t=req("POST","/v1/security/oauth/token",form="grant_type=client_credentials")
tok=t["access_token"]
