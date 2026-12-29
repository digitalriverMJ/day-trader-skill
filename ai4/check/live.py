import sys,json,datetime as D,urllib.request,urllib.parse,concurrent.futures as C
from zoneinfo import ZoneInfo
sys.path.insert(0,"ai4"); import gate
NY=ZoneInfo("America/New_York"); H=gate.account_lock.HDR
def bars(day,feed):
    out={};tok=None
    while True:
        q=dict(feed=feed,timeframe="1Min",limit=1000,start=D.datetime(day.year,day.month,day.day,9,30,tzinfo=NY).isoformat(),end=D.datetime(day.year,day.month,day.day,15,59,tzinfo=NY).isoformat())
        if tok:q["page_token"]=tok
        r=json.load(urllib.request.urlopen(urllib.request.Request("https://data.alpaca.markets/v2/stocks/QQQ/bars?"+urllib.parse.urlencode(q),headers=H),timeout=20))
        for b in r["bars"] or []:
            t=D.datetime.fromisoformat(b["t"].replace("Z","+00:00")).astimezone(NY); out[t.hour*60+t.minute]=b
        tok=r.get("next_page_token")
        if not tok:return out
days=[d for d in (D.date(2026,12,28)-D.timedelta(days=i) for i in range(21)) if d.weekday()<5 and d!=D.date(2026,12,25) and d!=D.date(2026,12,24)][:12]
with C.ThreadPoolExecutor(4) as X: A=list(X.map(lambda a:bars(*a),[(d,f) for d in days for f in("sip","iex")]))
G=[("09:30-09:34",570,575),("09:50-15:29",590,930),("15:50-15:54",950,955)]
print("days",len(days),days[-1],"to",days[0])
for n,a,b in G:
    c=[];hl=[];miss=0;tot=0;sw=0;sw2=0
    for i in range(0,len(A),2):
        s,x=A[i],A[i+1]
        for m in range(a,b):
            if m not in s: continue
            tot+=1
            if m not in x: miss+=1; continue
            c.append(abs(s[m]["c"]-x[m]["c"])); hl.append(max(s[m]["h"]-x[m]["h"],x[m]["l"]-s[m]["l"]))
    c.sort();hl.sort(); q=lambda v,k:v[min(len(v)-1,int(len(v)*k))]
    print("%s: %d minutes, %d missing | close off: middle %.2f, 95 in 100 under %.2f, worst %.2f | high or low too short: middle %.2f, 95 in 100 under %.2f, worst %.2f"%(n,tot,miss,q(c,.5),q(c,.95),c[-1],q(hl,.5),q(hl,.95),hl[-1]))
