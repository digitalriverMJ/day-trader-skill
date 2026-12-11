# Real-time check of the M-touch quick look (E1b). P1 = day high SO FAR (no knowledge of the 13:00 high).
import json,glob,datetime,math,sys
from zoneinfo import ZoneInfo
NY=ZoneInfo("America/New_York")
F=sys.argv[1]; SYM=sys.argv[2]; MODE=sys.argv[3]  # MODE: orig_p1 | realtime
THRU=float(sys.argv[4]) if len(sys.argv)>4 else 0.0   # cents a trade must go through the limit to fill
SH=74; COST=0.01*2+max(0.35,0.0035*SH)*2/SH
def days():
    for f in sorted(glob.glob(F+f"/{SYM}-1min-20*.json")):
        d={}
        for r in json.load(open(f)):
            t=datetime.datetime.fromtimestamp(r[0],NY);hm=t.hour*60+t.minute
            if 570<=hm<960: d.setdefault(t.date(),[]).append((hm,r[1],r[2],r[3],r[4],r[5]))
        for k in sorted(d):
            if len(d[k])>=370: yield k,d[k]
def five(b):
    out=[]
    for i in range(0,len(b)-4,5):
        s=b[i:i+5];out.append((s[0][0],s[0][1],max(x[2] for x in s),min(x[3] for x in s),s[-1][4],i))
    return out
def sim(b,i0,e,stop,tgt):
    for j in range(i0,len(b)):
        hm,o,h,l,c,v=b[j]
        if hm>=955: return e-o
        if o>=stop: return e-o
        if h>=stop: return e-stop
        if l<=tgt: return e-min(tgt,o)
    return e-b[-1][4]
res=[]
def trade(b,j,P1,neck,yr):
    L=P1*0.999; S=P1*1.0015
    hm,o,h,l,c,v=b[j]
    e=max(L,o)
    if h>=S: pnl=e-max(S,o)
    else: pnl=sim(b,j+1,e,S,neck)
    res.append(((pnl-COST),(pnl-COST)/(S-e),yr,hm))
for day,b in days():
    op=b[0][1]; f=five(b); yr=day.year
    if MODE=="orig_p1":
        hi=-1;p1=None
        for k,x in enumerate(f):
            if x[0]>=780: break
            if x[2]>hi: hi=x[2]; p1=k if x[0]>=600 else None
        if p1 is None or hi<op*1.004: continue
        cands=[(p1,hi)]
    # real-time walk
    hi=-1; p1=None; P1=None; neck=1e9; done=False
    for k,(hm,o,h,l,c,i0) in enumerate(f):
        if done or hm>=840: break
        # minute-by-minute inside the 5-min bar
        if p1 is not None and k>=p1+4:
            nk=neck
            for j in range(i0,i0+5):
                m=b[j]
                if m[2]>=P1*0.999+THRU and 0.004<=(P1-nk)/P1<=0.012:
                    trade(b,j,P1,nk,yr); done=True; break
                nk=min(nk,m[3])
            if done: break
        # end of bar: update state
        if MODE=="orig_p1":
            if k>p1 if p1 is not None else False: pass
        if h>hi:
            newhigh=h; hi=h
            if MODE=="realtime":
                if P1 is not None and h<=P1*1.001 and hm>=780:
                    pass  # small poke after 12:55 keeps P1 (as the original allowed)
                elif 600<=hm<780 and h>=op*1.004:
                    P1=h; p1=k; neck=1e9; continue
                else:
                    P1=None; p1=None; continue
        if MODE=="orig_p1":
            if k==cands[0][0]: P1=cands[0][1]; p1=k; neck=1e9; continue
            if p1 is not None and k>p1 and h>P1*1.001: break
        if p1 is not None and k>p1: neck=min(neck,l)
def st(v):
    n=len(v)
    if n<2: return n,0,0,0,0
    rs=[x[1] for x in v]; m=sum(rs)/n; s=math.sqrt(sum((x-m)**2 for x in rs)/(n-1)) or 1
    return n,100*sum(1 for x in v if x[0]>0)/n,sum(x[0] for x in v)*SH,m,m/s*math.sqrt(n)
def line(lab,v): n,w,d,m,t=st(v); print(f"  {lab:22} n {n:4}  win {w:5.1f}%  ${d:8.0f}  avgR {m:5.2f}  t {t:5.2f}")
print(SYM,MODE,"thru",THRU)
line("all",res); line("2016-2022",[x for x in res if x[2]<=2022]); line("2023+",[x for x in res if x[2]>=2023])
line("entry before 13:00",[x for x in res if x[3]<780]); line("entry 13:00-14:00",[x for x in res if x[3]>=780])
