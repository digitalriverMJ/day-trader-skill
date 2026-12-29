import sys,json,random,datetime as D
from zoneinfo import ZoneInfo
sys.path.insert(0,"ai4"); import calls
NY=ZoneInfo("America/New_York"); days={}
for y in (2022,2023):
    for b in json.load(open("../nas/qqq/QQQ-1min-%d.json"%y)):
        t=D.datetime.fromtimestamp(b[0],NY); m=t.hour*60+t.minute-570
        if 0<=m<390: days.setdefault(t.date(),{})[m]=tuple(b[1:5])
full=[d for d in days.values() if len(d)==390]; print(len(full),"full days")
random.seed(7)
def run(pick,n=40000,pct=None):
    c=dict(right=0,wrong=0,unclear=0)
    for _ in range(n):
        d=random.choice(full); m=random.randint(20,324); p=pct or random.choice((.1,.2,.3,.6))
        c[calls.judge([d[i] for i in range(m+1,m+61)],pick(d,m),p)]+=1
    r=c["right"]/(c["right"]+c["wrong"]); print("right %.2f%% of scored, unclear %.1f%%"%(100*r,100*c["unclear"]/n)); return r
print("coin flip, 1000:",end=" "); run(lambda d,m:random.choice(("up","down")),1000)
print("coin flip:",end=" "); run(lambda d,m:random.choice(("up","down")))
for p in (.1,.15,.2,.4,.6): print("coin, distance",p,end=": "); run(lambda d,m:random.choice(("up","down")),20000,p)
print("always up:",end=" "); run(lambda d,m:"up")
print("always down:",end=" "); run(lambda d,m:"down")
print("follow last 30 min:",end=" "); run(lambda d,m:"up" if d[m][3]>d[m-20][3] else "down")
print("against it:",end=" "); run(lambda d,m:"down" if d[m][3]>d[m-20][3] else "up")
print("CHEAT, sees 5 minutes ahead:",end=" "); run(lambda d,m:"up" if d[m+6][3]>d[m+1][0] else "down")
# candles against the broker's own, three past days
import live_chart as L
for day in ("2026-12-22","2026-12-23","2026-12-28"):
    a=D.datetime.fromisoformat(day+"T18:00").replace(tzinfo=D.timezone.utc)
    got=calls.after("QQQ",a-D.timedelta(minutes=1)); import chart
    M=L.candles("QQQ",240,a+D.timedelta(minutes=80))[0]
    mine={b[0]:b[1:5] for b in M}
    raw=L.get("QQQ","bars",feed="sip",timeframe="1Min",limit=1000,start=L.z(a),end=L.z(a+D.timedelta(minutes=59)))
    print(day,"60 candles, differences:",sum(mine[b["t"][:16]]!=(b["o"],b["h"],b["l"],b["c"]) for b in raw),"of",len(raw), "scorer:",sum(x!=(b["o"],b["h"],b["l"],b["c"]) for x,b in zip(got,raw)),"of",len(got))
