"""The QQQ gap between buy and sell price at set minutes, by year (cost check for the lab, which counts 1 cent a side). Run after 15:56 only."""
import sys,time,json,urllib.request,datetime as dt,collections,concurrent.futures as cf
import bulk, lab, numpy as np
bulk.guard()
D=[d.date for y in (2019,2023,2025,2026) for d in lab.load_year(y)][::9]
T=["09:32:02","09:35:02","10:00:02","10:01:02","11:00:02","12:30:02","14:00:02","15:53:58"]
def one(a):
    d,t=a
    t0=dt.datetime.combine(d,dt.time.fromisoformat(t),lab.NY).astimezone(dt.timezone.utc)
    f=lambda x:x.strftime("%Y-%m-%dT%H:%M:%SZ")
    u="https://data.alpaca.markets/v2/stocks/QQQ/quotes?feed=sip&limit=400&start=%s&end=%s"%(f(t0),f(t0+dt.timedelta(seconds=2)))
    for w in (3,10,30,61):
        try:
            with urllib.request.urlopen(urllib.request.Request(u,headers={"APCA-API-KEY-ID":"placeholder","APCA-API-SECRET-KEY":"placeholder"}),timeout=20) as r: Q=json.load(r).get("quotes") or []
            break
        except Exception as e: Q=None; time.sleep(w)
    if Q is None: raise SystemExit('an answer is missing: no numbers from a holed sample')
    g=[q["ap"]-q["bp"] for q in Q if q["ap"]>q["bp"]>0]
    return d.year,t,(np.median(g)*100 if g else None),(np.median([q["bp"] for q in Q]) if g else None)
R=collections.defaultdict(list)
with cf.ThreadPoolExecutor(3) as ex:
    for y,t,g,p in ex.map(one,[(d,t) for d in D for t in T]):
        if g is not None: R[y,t].append((g,g/100/p*1e4))
print("cents between buy and sell price: middle day, worst of ten days; and in hundredths of a percent")
for t in T:
    print(t," | ".join("%d: %.1f, %.1f (%.2f) n%d"%(y,np.median([x[0] for x in R[y,t]]),np.percentile([x[0] for x in R[y,t]],90),np.median([x[1] for x in R[y,t]]),len(R[y,t])) for y in (2019,2023,2025,2026) if R[y,t]))
