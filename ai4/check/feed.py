import sys,json,datetime as D,urllib.request,urllib.parse,concurrent.futures as C,collections
sys.path.insert(0,"ai4"); import gate
H=gate.account_lock.HDR
F=[]
for d in ("2026-12-29","2026-12-28","2026-12-24","2026-12-23","2026-12-22","2026-12-21"): F+=gate.api("GET","/account/activities/FILL?date=%s&page_size=100"%d) or []
seen=set(); O=[]
for f in F:
    if f["symbol"]=="QQQ" and f["order_id"] not in seen: seen.add(f["order_id"]); O.append(f)
old=(D.datetime.now(D.timezone.utc)-D.timedelta(minutes=17)).isoformat()
O=[f for f in O if f["transaction_time"]<old][:70]
def q(f,feed):
    e=D.datetime.fromisoformat(f["transaction_time"].replace("Z","+00:00"))
    u="https://data.alpaca.markets/v2/stocks/QQQ/quotes?"+urllib.parse.urlencode(dict(feed=feed,sort="desc",limit=1,start=(e-D.timedelta(seconds=60)).isoformat(),end=e.isoformat()))
    for _ in range(3):
        try:
            r=json.load(urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=15))["quotes"]; return r[0] if r else None
        except Exception as x: err=x
    return None
with C.ThreadPoolExecutor(6) as X: R=list(X.map(lambda f:(f,q(f,"sip"),q(f,"iex")),O))
n=0; d={"sip":[],"iex":[]}; gap=[]
for f,s,i in R:
    if not s or not i or not s["bp"] or not s["ap"]: continue
    k="ap" if f["side"]=="buy" else "bp"; p=float(f["price"]); n+=1
    d["sip"].append(abs(p-s[k])); gap.append((s[k],i[k])); d["iex"].append(abs(p-i[k]) if i[k] else 9)
print("fills of window 1 checked:",n)
for k,v in d.items(): v2=sorted(v); print("%s: exact %d, within 1 cent %d, middle difference %.3f, 9 in 10 within %.3f"%(k,sum(x<.0005 for x in v),sum(x<.0105 for x in v),v2[len(v)//2],v2[int(len(v)*.9)]))
z=[(a,b) for a,b in zip(d["sip"],d["iex"]) if abs(a-b)>.0101]; print("where the two feeds differ by over a cent:",len(z),"| nearer whole market:",sum(a<b for a,b in z),"| nearer IEX:",sum(b<a for a,b in z))
