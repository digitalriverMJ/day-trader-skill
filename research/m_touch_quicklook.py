# Quick look (not a pre-registered batch): today's M shape on QQQ 1-min 2016-2026.
import json,glob,datetime,math,sys
from zoneinfo import ZoneInfo
NY=ZoneInfo("America/New_York")
F=sys.argv[1]; SH=74; COST=0.01*2+max(0.35,0.0035*SH)*2/SH
def days():
    for f in sorted(glob.glob(F+"/QQQ-1min-20*.json")):
        d={}
        for r in json.load(open(f)):
            t=datetime.datetime.fromtimestamp(r[0],NY);hm=t.hour*60+t.minute
            if 570<=hm<960: d.setdefault(t.date(),[]).append((hm,r[1],r[2],r[3],r[4],r[5]))
        for k in sorted(d):
            if len(d[k])>=370: yield k,d[k]
def five(b):
    out=[]
    for i in range(0,len(b)-4,5):
        s=b[i:i+5];out.append((s[0][0],s[0][1],max(x[2] for x in s),min(x[3] for x in s),s[-1][4],i+4))
    return out
def sim(b,i0,e,stop,tgt):
    for j in range(i0,len(b)):
        hm,o,h,l,c,v=b[j]
        if hm>=955: return (e-o)
        if o>=stop: return e-o
        if h>=stop: return e-stop
        if l<=tgt: return e-min(tgt,o) if o<tgt else e-tgt
    return e-b[-1][4]
R={}
def add(k,pnl,risk,yr):
    R.setdefault(k,[]).append((pnl-COST, (pnl-COST)/risk, yr))
for day,b in days():
    op=b[0][1]; f=five(b)
    # P1: 5-min day high set 10:00-13:00, day up >=0.4% at P1
    hi=-1;p1=None
    for k,(hm,o,h,l,c,ie) in enumerate(f):
        if hm>=780: break
        if h>hi: hi=h; p1=k if hm>=600 else None
    if p1 is None or hi<op*1.004: continue
    P1=hi; neck=1e9; touch=None
    for k in range(p1+1,len(f)):
        hm,o,h,l,c,ie=f[k]
        if hm>=840: break
        if h>=P1*0.999 and k>=p1+4 and 0.004<=(P1-min(neck,l))/P1<=0.012:
            # honest E1 on 1-min: first minute reaching P1*0.999, stop counts in that minute
            nk1=min(neck,l)
            for j in range(f[k][5]-4,f[k][5]+1):
                if b[j][2]>=P1*0.999:
                    e=max(P1*0.999,b[j][1]);
                    if b[j][2]>=P1*1.0015: pnl=e-max(P1*1.0015,b[j][1])
                    else: pnl=sim(b,j+1,e,P1*1.0015,nk1)
                    add("E1b short at touch (1-min honest)",pnl,P1*1.0015-e,day.year);break
        if h>P1*1.001: break
        neck=min(neck,l)
        dd=(P1-neck)/P1
        if k>=p1+4 and dd>=0.004 and dd<=0.012 and h>=P1*0.999: touch=k;break
    if touch is None: continue
    nk=min(x[3] for x in f[p1+1:touch]); yr=day.year
    # follow from touch: track peak2, void if > P1*1.001
    pk=f[touch][2]; ent={}
    ema=None; a=2/10
    for x in b[:f[touch][5]+1]: ema=x[4] if ema is None else ema+a*(x[4]-ema)
    # E1 short at touch price P1*0.999
    e=P1*0.999; add("E1 short at the touch",sim(b,f[touch][5]+1,e,P1*1.0015,nk),P1*1.0015-e,yr)
    # upper BB touch on 5-min at touch bar
    cl=[x[4] for x in f[max(0,touch-19):touch+1]]
    m=sum(cl)/len(cl); sd=math.sqrt(sum((x-m)**2 for x in cl)/len(cl)); bbu=m+2*sd
    for k in range(touch+1,len(f)):
        hm,o,h,l,c,ie=f[k]
        if h>P1*1.001 or hm>=900: break
        pk=max(pk,h)
        prev=f[k-1]
        if "E2" not in ent and c<o and c<prev[3]: ent["E2"]=k
        if "E3" not in ent and c<o and prev[4]<prev[1] and k-1>=touch: ent["E3"]=k
        if "E6" not in ent and c<nk: ent["E6"]=k; break
    for key,lab in (("E2","E2 red 5m close below prior low"),("E3","E3 two red 5m bars"),("E6","E6 5m close below neck")):
        if key in ent:
            k=ent[key]; i=f[k][5]+1
            if i>=len(b): continue
            e=b[i][1]; pkk=max(x[2] for x in f[touch:k+1]); stop=pkk*1.0005
            tg=nk if key!="E6" else nk-(P1-nk)
            if e<=tg or stop<=e: continue
            add(lab,sim(b,i,e,stop,tg),stop-e,yr)
            if key=="E2":
                add("E2 + touch hit 5m upper BB" if f[touch][2]>=bbu*0.999 else "E2 no BB touch",sim(b,i,e,stop,tg),stop-e,yr)
                gap=(P1-nk)/P1
                add("E2 + pullback 0.4-0.7%" if gap<0.007 else "E2 + pullback 0.7-1.2%",sim(b,i,e,stop,tg),stop-e,yr)
    # E4: 1-min close below EMA9 after touch
    for j in range(f[touch][5]+1,len(b)-1):
        hm,o,h,l,c,v=b[j]; ema=ema+a*(c-ema)
        if h>P1*1.001 or hm>=900: break
        if c<ema and c<b[j-1][3]:
            e=b[j+1][1];pkk=max(x[2] for x in b[f[touch][5]-4:j+1]);stop=pkk*1.0005
            if nk<e<stop: add("E4 1m close below EMA9 and prior low",sim(b,j+1,e,stop,nk),stop-e,yr)
            break
def st(v):
    n=len(v); 
    if n<2: return n,0,0,0,0
    rs=[x[1] for x in v]; m=sum(rs)/n; s=math.sqrt(sum((x-m)**2 for x in rs)/(n-1)) or 1
    return n,100*sum(1 for x in v if x[0]>0)/n,sum(x[0] for x in v)*SH,m,m/s*math.sqrt(n)
print(f"{'entry':40} {'n':>4} {'win%':>5} {'$ 74sh':>8} {'avgR':>6} {'t':>5} | 2023+ n, $, t")
for k in sorted(R):
    v=R[k]; n,w,d,m,t=st(v); n2,w2,d2,m2,t2=st([x for x in v if x[2]>=2023])
    print(f"{k:40} {n:4} {w:5.1f} {d:8.0f} {m:6.2f} {t:5.2f} | {n2} {d2:.0f} {t2:.2f}")
