"""The gate against a made-up broker: nothing real is reached."""
import sys,os,io,json,datetime as D,shutil,contextlib
rec=os.environ["AI4_RECORD"]; shutil.rmtree(rec,ignore_errors=True)
sys.path.insert(0,"ai4"); import gate as G, record as R, calls as C, save as V
V.role=lambda:'ai4'
class B:
    left=120; eq=100000; orders={}; pos={}; fills=[]; lose=False; n=0; dead=0; patch=True; naked=0; price=600.; nest=True; ghost=False; slow=False; lost=0; idx=0; bp=200000; part=0; best=100000; old=60; start=100000
def fill(o,p,part=None):
    k=part or int(o["qty"])-int(o.get("filled_qty") or 0); o["filled_qty"]=str(int(o.get("filled_qty") or 0)+k); o["status"]="partially_filled" if part else "filled"; o["filled_avg_price"]=str(p); q=k if o["side"]=="buy" else -k
    if "-out-" in str(o.get("client_order_id")) and B.pos.get(o["symbol"],0)*q>=0: print("!!! A CLOSE OPENED THE OTHER WAY",o["client_order_id"])
    B.pos[o["symbol"]]=B.pos.get(o["symbol"],0)+q; B.pos={k:v for k,v in B.pos.items() if v}
    B.fills.append(dict(order_id=o["id"],side=o["side"],qty=str(k),price=str(p)))
def stops(sym): return [l for o in B.orders.values() for l in (o.get("legs") or [])+o.get("kids",[]) if l["type"]=="stop" and l["symbol"]==sym and l["status"] in ("new","held")]
def api(m,path,body=None):
    if B.dead and m!="GET": B.dead-=1; raise OSError("broker down")
    if m=="PATCH":
        if not B.patch: raise RuntimeError("the broker refused: cannot replace")
        k='limit_price' if 'limit_price' in body else 'stop_price'
        old=B.orders[path[8:]]; st_=[float(l['stop_price']) for l in stops(old['symbol']) if l.get('stop_price')]
        if k=='limit_price' and st_ and len(st_)==1 and ((float(body[k])<=st_[0]) if old['side']=='sell' else (float(body[k])>=st_[0])): raise RuntimeError('the broker refused: take beyond the stop')
        old["status"]="replaced"; B.n+=1; o=dict(old,id="o%d"%B.n,status="new",**{k:body[k]}); B.orders[o["id"]]=o
        par=next(x for x in B.orders.values() if any(l["id"]==old["id"] for l in (x.get("legs") or [])+x.get("kids",[]))); par["kids"]=par.get("kids",[])+[o]
        if B.nest: par["legs"].append(o)
        if k=="stop_price" or not (float(body[k])<=B.price if o["side"]=="sell" else float(body[k])>=B.price): return o
        assert stops(o["symbol"]),"no stop while leaving"; fill(o,B.price)
        for l in par["legs"]+par["kids"]:
            if l["type"]=="stop" and l["status"]=="new" and not B.ghost: l["status"]="canceled"
        return o
    if path=="/clock": return dict(is_open=B.left is not None,next_close=(G.now()+D.timedelta(minutes=B.left or 999)).isoformat())
    if path=="/account": return dict(account_number="PA3Z6NPEH",equity=B.eq,last_equity=B.start,buying_power=B.bp)
    if "portfolio/history" in path:
        n=int(G.now().timestamp()); return dict(timestamp=[n-90000,n-3600,n-B.old],equity=[999999,B.best,100000]) if B.best else dict(timestamp=[],equity=[])
    if m=="GET" and path=="/positions": return [dict(symbol=k,qty=v,current_price=str(B.price)) for k,v in B.pos.items()]
    if m=="DELETE" and path.startswith("/positions"): B.pos={}; return []
    if m=="POST":
        if B.lose=="refuse": raise RuntimeError("the broker refused: test")
        B.n+=1; o=dict(body,id="o%d"%B.n,status="new",legs=[]); B.orders[o["id"]]=o
        if body.get("order_class"):
            a="sell" if body["side"]=="buy" else "buy"
            for t in ("limit","stop"):
                B.n+=1; l=dict(id="o%d"%B.n,qty=body["qty"],type=t,status="new",side=a,symbol=body["symbol"],legs=[],client_order_id="x%d"%B.n,stop_price=(body.get("stop_loss") or {}).get("stop_price"),limit_price=(body.get("take_profit") or {}).get("limit_price")); o["legs"].append(l); B.orders[l["id"]]=l
        if not body.get("order_class") and not stops(o["symbol"]): B.naked+=1
        if B.slow: return o
        if B.part:
            for l in o["legs"]: l["status"]="held"
            fill(o,B.price,B.part); return o
        fill(o,B.price)
        if B.lose=="answer": raise OSError("answer lost")
        return o
    if "by_client" in path:
        if B.lost: B.lost-=1; return None
        c=path.split("client_order_id=")[1].split("&")[0]; return next((o for o in B.orders.values() if o.get("client_order_id")==c),None)
    if path.startswith("/orders/"):
        o=B.orders.get(path[8:])
        if m=="DELETE":
            if o["status"]=="filled": raise RuntimeError("already filled")
            o["status"]="canceled"
        return o
    if path.startswith("/orders?"): return list(B.orders.values())
    if "FILL" in path: return B.fills
    raise Exception(path)
LIVE=(G.PRACTICE,G.DAYS); G.PRACTICE,G.DAYS=20,10      # the old start phase, for the tests written for it; the live numbers have their own at the end
G.api=api; G.time.sleep=lambda s:None; guard=[True]; G.guarding=lambda:guard[0]; G.account_lock.refuse=lambda *a,**k:None
import eyes; eyes.SINCE=D.date(2099,1,1); G.SECOND="free"; eyes.under=lambda *a:None; OPEN=[True]; G.chart.opened=lambda r:OPEN[0]; FIT=eyes.fit; eyes.fit=lambda *a:(dict(n=1),"break")      # the shapes have their own test, eyes.py
clock=[D.datetime(2026,12,30,16,0,tzinfo=D.timezone.utc)]; G.now=lambda:clock[0]; class_=R.D
class F(D.datetime):
    @classmethod
    def now(c,tz=None): return clock[0]
R.D=type("M",(),dict(datetime=F,timezone=D.timezone,timedelta=D.timedelta))
W="price holds above the average and buyers keep coming back at this level"
def t(name,f,*a):
    out=io.StringIO()
    with contextlib.redirect_stdout(out):
        try: f(*a)
        except SystemExit as e: print(e)
        except Exception as e: print("CRASH",repr(e))
    print("%-24s %s"%(name,out.getvalue().strip().replace("\n"," / ")[:230]))
def say_call(side="up"): R.add("calls",symbol="QQQ",side=side,pct=.3)
def look(s="QQQ",p=600.):
    say_call(); R.add("looks",symbol=s,price=p,picture="x",fingerprint="x",numbers=[])
def say(w): sys.stdin=io.StringIO(json.dumps(dict(prompt=w))); G.owner()
IN=lambda *a:G.enter(*(a or ("QQQ","up",".3",".6","0",W)))
look(); t("before start",IN); t("sentence with start",say,"please start now ok"); t("still no",IN)
t("owner types Start.",say,"Start."); t("guard off",lambda:(guard.__setitem__(0,False),IN())); guard[0]=True
OPEN[0]=False; t("picture not opened",IN); OPEN[0]=True; eyes.fit=FIT; t("nothing named",IN); eyes.fit=lambda *a:(dict(n=1),"break")
t("idea that is not there",IN,"QQQ","up",".3",".6","7",W); t("SPY",IN,"SPY","up",".3",".6","0",W); t("no reason",IN,"QQQ","up",".3",".6","0","feels good"); t("no stop",IN,"QQQ","up","0",".6","0",W)
look("QQQ",6000.); t("risk 120 dollars",IN,"QQQ","up","2","6","0",W); t("stop 2.1 percent",IN,"QQQ","up","2.1","6","0",W); look()
B.left=30; t("30 min left",IN); B.left=None; t("market shut",IN); B.left=120
B.eq=99901; t("day -99",IN); B.eq=100000
acct_=lambda:G.api("GET","/account")
def day(n,want,risk,open_=0):      # the day's limit counts from the start of the day (the owner, 30 Dec 2026)
    k,G.to_stop=G.to_stop,lambda held:open_
    x=G.over_day(acct_(),risk); G.to_stop=k; print("DAY %s: %s"%(n,"OK" if bool(x)==want else "WRONG %s"%x)); return x
B.best=100400; B.eq=100301; day("was up 400, now up 301, a new 85: allowed",False,85)
B.eq=99780; x=day("down 220 and a new 85 is 305: refused",True,85); print("DAY the refusal gives the number:","OK" if x.startswith("the day is $220.00 below its start") else "WRONG")
B.eq=99790; day("down 210 and a new 85 is 295: allowed",False,85); B.eq=99785; day("down 215 and a new 85 is exactly 300: allowed",False,85)
B.eq=99950; day("down 50, two open at 85 each (170) and the NEW 85 is 305: refused. Without the new one it is 220",True,85,170); day("the same without the new trade's 85: 220, inside",False,0,170)
B.eq=100200; day("ahead by 200, open trade 285 above its stop, a new 85 is 170: allowed, a winner doesn't shut the door",False,85,285)
B.best=0; B.eq=100000; day("best point unseen: no matter any more",False,85); B.best=100000
for v in (None,"0",""): B.start=v; day("no value for the start of the day (%r): refused"%v,True,2)
B.start=100000; B.eq=100000
B.pos={"QQQ":10}; H={1:dict(symbol="QQQ",side="up",qty=10,stop=598.,risk=20)}; B.price=620.; print("ahead by 220, planned risk 20: to the stop", G.to_stop(H)); B.price=599.; print("behind: never under the planned risk", G.to_stop(H)); B.price=600.; B.pos={}
clock[0]+=D.timedelta(minutes=6); t("old picture",IN); look(); t("wrong account",lambda:(setattr(G.account_lock,"refuse",lambda *a,**k:"ACCOUNT LOCK: other"),IN())); G.account_lock.refuse=lambda *a,**k:None
for k in (1,2,3,4): t("trade %d up"%k,IN)
t("down against its call",IN,"QQQ","down",".3",".6","0",W); say_call("down"); t("other way",IN,"QQQ","down",".3",".6","0",W); look("TQQQ",80.); t("4th up on TQQQ",IN,"TQQQ","up",".9","1.8","0",W); t("TQQQ stop too close",IN,"TQQQ","up",".89","1.8","0",W); say_call("down"); t("TQQQ down",IN,"TQQQ","down",".9","1.8","0",W); say_call()
first=G.order(min(G.running())); fill(first["legs"][1],598.2); first["legs"][0]["status"]="canceled"; t("stop hit at broker",G.status)
t("out by hand",G.leave,str(min(G.running())),"done"); t("out twice",G.leave,"99","done"); print("positions",B.pos)
B.lose="answer"; t("answer lost",IN); B.lose="refuse"; t("broker refuses",IN); B.lose=False; t("status",G.status)
R_read=R.read; t("owner types stop",say,"stop"); G.hold=lambda:1
seq=iter([None]); 
def ml():
    if B.left is None: raise KeyboardInterrupt
    x=B.left; B.left=None; return x
G.minutes_left=ml
try: G.guard()
except KeyboardInterrupt: pass
print("after stop: positions",B.pos,"open",len(G.running())); B.left=120; t("after stop, new trade",IN)
say("start"); B.left=120; G.minutes_left=lambda:B.left; look(); t("trade again",IN); B.left=6; t("short day, 6 min left",G.guard); print("positions",B.pos,"open",len(G.running()))
t("daily",G.daily); real=G.now; keep=B.fills; B.fills=[]; clock[0]+=D.timedelta(days=1); t("a day without a trade",G.daily); R.add("notrade",why="the broker was down all day long"); t("  with a reason",G.daily); clock[0]-=D.timedelta(days=1); G.now=real; B.fills=keep; B.fills.append(dict(order_id="ghost",side="buy",qty="1",price="600")); t("daily, unknown fill",G.daily)

B.fills.pop(); B.left=120; look()
t("trade",IN); B.patch=False; t("take cannot be moved",G.leave,str(min(G.running())),"done"); print("positions",B.pos); B.patch=True
t("trade",IN); B.dead=7; seq=[6,6,6,6,None]; G.minutes_left=lambda:seq.pop(0) if len(seq)>1 else None
t("broker down at the close",G.guard); print("positions",B.pos,"open",len(G.running()))
G.minutes_left=lambda:120; look(); t("trade",IN); bad=[2]
def wrong(*a,**k):
    if bad[0]: bad[0]-=1; return "ACCOUNT LOCK: other"
G.account_lock.refuse=wrong; seq=[6,6,6,None]; G.minutes_left=lambda:seq.pop(0) if len(seq)>1 else None
t("lock refuses, guard lives",G.guard); print("positions",B.pos)
outs=[x["trade"] for x in R.read("trades") if x["what"]=="out"]; print("one line per closed trade:",len(outs)==len(set(outs)))

# ---- the list of thirty
G.account_lock.refuse=lambda *a,**k:None; G.minutes_left=lambda:120
def reset():
    G.leave and [G.closed(n,None,None,"test") for n in G.running()]; B.pos={}; B.orders={}; B.lost=0; B.price=600.; look()
def st(): r=list(G.running().values()); return [(x.get("fill"),x["stop"],x["take"],x["risk"]) for x in r],[(l["type"],l["stop_price"],l["limit_price"]) for o in B.orders.values() for l in (o.get("legs") or [])+o.get("kids",[]) if l["status"]=="new"][-2:]
for nest in (True,False):
    B.nest=nest; reset(); B.price=600.5; t("fill 50 cents off, nested %s"%nest,IN); print("   record and broker:",st())
    t("  leave it",G.leave,str(min(G.running())),"done"); print("   positions",B.pos,"stops left",len(stops("QQQ")))
    reset(); IN(); k=[l for o in B.orders.values() for l in o.get("kids",[]) if l["type"]=="stop"]; 
    B.price=600.5; reset_ids=None
    reset(); B.price=600.5; IN(); l=[x for x in stops("QQQ")][-1]; fill(l,598.7); t("  moved stop is hit",G.status)
B.nest=True; reset(); B.patch=False; B.price=600.5; t("stop can't be moved",IN); print("   record:",st()[0]); B.patch=True
reset(); IN(); B.lost=1; G.settle(); print("one lost answer: still watched",len(G.running())==1); B.lost=5; G.settle(); print("five lost answers, share held: still watched",len(G.running())==1)
reset(); B.lose="refuse"; B.lost=0; t("never sent",IN); B.lose=False; print("   open",len(G.running()))
reset(); IN(); f=os.path.join(rec,"trades.jsonl"); good=open(f).read(); open(f,"w").write(good.replace('"QQQ"','"QQX"',1)); seq=[6,6,None]; G.minutes_left=lambda:seq.pop(0) if len(seq)>1 else None
t("record broken at the close",G.guard); print("   positions",B.pos); B.pos={"QQQ":1}; G.minutes_left=lambda:(_ for _ in ()).throw(OSError("clock down")); clock[0]=D.datetime(2026,12,30,20,55,tzinfo=D.timezone.utc); G.time.sleep=lambda s:(_ for _ in ()).throw(KeyboardInterrupt) if s==15 else None
try: t("broker clock down at 15:55",G.guard)
except KeyboardInterrupt: pass
print("   positions",B.pos); g2=os.path.join(rec,"owner.jsonl"); og=open(g2).read(); open(g2,"w").write("x\n"); B.pos={"QQQ":1}; t("stop typed, record broken",say,"stop"); print("   positions",B.pos)
open(g2,"w").write(og); open(f,"w").write(good); G.time.sleep=lambda s:None; clock[0]=D.datetime(2026,12,31,14,40,tzinfo=D.timezone.utc); B.pos={"QQQ":1}; say("start"); seq=[389,389,None]; G.minutes_left=lambda:seq.pop(0) if len(seq)>1 else None
t("left open yesterday, guard starts",G.guard); print("   positions",B.pos,"open",len(G.running()))
B.pos={"QQQ":1}; V.role=lambda:"manager"; t("the manager runs flat",G.flat); print("   positions",B.pos); V.role=lambda:"ai4"
clock[0]=D.datetime(2026,12,31,16,0,tzinfo=D.timezone.utc); G.minutes_left=lambda:120; reset(); IN(); B.ghost=True; t("broker forgets to drop the stop",G.leave,str(min(G.running())),"done"); print("   stops left",len(stops("QQQ")),"positions",B.pos); B.ghost=False
reset(); B.slow=True; t("slow fill",IN); print("   record",st()[0]); o=[x for x in B.orders.values() if x.get("order_class")][-1]; fill(o,600.8); B.slow=False
def once(s):
    if s==15: raise KeyboardInterrupt
G.time.sleep=once; clock[0]+=D.timedelta(seconds=60)
try: G.guard()
except KeyboardInterrupt: pass
print("   after one round of the guard",st()[0]); G.time.sleep=lambda s:None
# ---- the size, the stop, the call
t("stop 0.29",IN,"QQQ","up",".29",".6","0",W); t("take 1.9 times the stop",IN,"QQQ","up",".3",".57","0",W)
clock[0]+=D.timedelta(minutes=61); R.add("looks",symbol="QQQ",price=600.,picture="x",fingerprint="x",numbers=[]); t("call 61 minutes old",IN)
print("SIZE after the faults above:",G.not_ready())
rec2=rec+"_size"; shutil.rmtree(rec2,ignore_errors=True); R.FOLDER=rec2; say("start"); fixed=[]; import lock as LK; LK.listed=lambda n:fixed
def one(end="take"):
    reset(); IN(); n=max(G.running()); o=G.order(n); q=o["qty"]
    l=next(x for x in G.legs(n,o) if x["type"]==("limit" if end=="take" else "stop") and x["status"]=="new"); fill(l,603.6 if end=="take" else 598.2)
    for x in G.legs(n,o):
        if x["status"]=="new": x["status"]="canceled"
    G.settle(); return q
with contextlib.redirect_stdout(io.StringIO()): qs=[one("stop" if i%2 else "take") for i in range(20)]
print("20 practice trades in one day, shares:",set(qs),"| then:",G.not_ready()); assert "1 of 10 different days" in (G.not_ready() or "")
real=R.read; first=sorted(r["n"] for r in real("trades") if r["what"]=="in")
def spread(k):                                             # the same record, its trades spread over k different days
    def read(name):
        rows=[dict(r) for r in real(name)]
        if name=="trades":
            for r in rows:
                if r["what"]=="in" and r["n"] in first: r["t"]=(D.datetime(2026,11,2,16,tzinfo=D.timezone.utc)+D.timedelta(days=first.index(r["n"])%k)).isoformat()
        return rows
    R.read=read; x=G.not_ready(); R.read=real; return x
assert "9 of 10 different days" in spread(9) and spread(10) is None; print("on 9 days:",spread(9),"| on 10 days:",spread(10)); G.DAYS=1      # from here on: the normal size
reset(); t("trade 21",IN); print("   shares",B.pos,"record",st()[0]); t("  status",G.status); t("  leave",G.leave,str(min(G.running())),"done"); print("   positions",B.pos,"stops left",len(stops("QQQ")))
B.bp=10000; reset(); t("too little money",IN); B.bp=200000
look("TQQQ",80.); t("TQQQ size",IN,"TQQQ","up",".9","1.8","0",W); reset()
reset(); IN(); n=min(G.running()); o=G.order(n); l=[x for x in G.legs(n,o) if x["type"]=="stop"][-1]; fill(l,598.2,10); B.patch=False; t("stop filled 10 of 27, leave",G.leave,str(n),"done"); print("   positions",B.pos,"| size now:",G.not_ready()); B.patch=True
def rounds(k):
    c=[0]
    def f(s):
        if s==15:
            c[0]+=1
            if c[0]>=k: raise KeyboardInterrupt
    G.time.sleep=f
    out=io.StringIO()
    with contextlib.redirect_stdout(out):
        try: G.guard()
        except KeyboardInterrupt: pass
    G.time.sleep=lambda s:None; return out.getvalue().strip().replace("\n"," / ")
nr=G.not_ready; G.not_ready=lambda:None
reset(); B.part=9; t("only 9 shares filled",IN); B.part=0; clock[0]+=D.timedelta(seconds=40); print("   guard:",rounds(4)[-190:]); print("   positions",B.pos,"open",len(G.running()))
reset(); IN(); IN(); a_,b_=sorted(G.running()); G.leave(a_,"done"); print("two open, one closed: shares held",B.pos,"= shares of the other",G.shares(G.running()[b_])); print("   mismatch over the shares:",[x for x in G.mismatch() if "holds" in x])
G.not_ready=nr; print("SIZE after a fault:",nr()); line=lambda:[r["n"] for r in R.read("trades") if r["what"] in ("fault","failed")]; G.fault(75,"a second fault on the same trade"); G.fault(3,"an old fault, never repaired")
print("   faults:",line()); fixed+=line()[:1]; print("   first repaired:",nr()); fixed+=line()[1:2]; print("   second too:",nr()); fixed+=line(); print("   all repaired:",nr()); reset(); t("  next trade",IN)
reset(); B.slow=True; IN(); B.slow=False; n=max(G.running()); o=G.order(n); fill(o,600.4); l=[x for x in o["legs"] if x["type"]=="stop"][0]; fill(l,598.2); [x.update(status="canceled") for x in o["legs"] if x["type"]=="limit"]
t("stopped before the fill was seen",G.settle); print("   its fill:",[(r["fill"],r["risk"],r["late"]) for r in R.read("trades") if r["what"]=="filled" and r["trade"]==n],"| size:",nr() or "stays up")
reset(); B.price=606.; B.patch=False; t("fill 1% worse, stop can't move",IN); print("   positions",B.pos,"open",len(G.running())); B.patch=True; fixed+=line()
reset(); sent=len(B.fills); B.price=1800.; t("fill three times the picture's price",IN); n=max(x["trade"] for x in R.read("trades") if x["what"]=="filled"); L_=[x for x in R.read("trades") if x.get("trade")==n]
q_=int(B.fills[sent]["qty"]); big=[x for x in L_ if x["what"]=="filled"][-1]; print("   shares",q_,"real risk",big["risk"]); assert q_>1 and big["risk"]>G.RISK,"the case did not reach the check"
assert B.pos=={} and n not in G.running() and any(x["what"]=="out" for x in L_) and not stops("QQQ"),"A TRADE OVER $100 WAS LEFT OPEN"; print("   over $100: closed, flat, no stop left  ok"); fixed+=line()
reset(); B.price=606.; t("fill 1% worse, stop moves",IN); reset(); IN(); G.leave(max(G.running()),"by hand: "+W); t("daily",G.daily); print("   ",{k:v for k,v in R.read("daily")[-1].items() if k in ("at_take","at_stop","by_hand","prices")}); R.FOLDER=rec; reset()
t("anchor on a closed trade",lambda:print(G.anchor(1,.3,.6))); R.add("ideas",name="y",source="",code="q",guess="g",base="copy of W2 card 46"); t("trade a yardstick",IN,"QQQ","up",".3",".6","1",W); t("status",G.status)
B.fills=[dict(id=str(i),order_id="z",side="buy",qty="1",price="1") for i in range(130)]; pg=G.api; G.api=lambda m,p,b=None:(B.fills[100:] if "page_token" in p else B.fills[:100]) if "FILL" in p else pg(m,p,b); print("130 fills read:",len(G.fills_of("x")))
V.role=lambda:None; n=len(R.read("owner")); say("start"); print("another window types start: recorded",len(R.read("owner"))-n)
# close and turn round: the up plan at once after the short, and it is marked as such
reset(); look(); say_call("down"); t("TURN: short in",IN,"QQQ","down",".3",".6","0",W); say_call(); t("TURN: up while short",IN); G.leave(max(G.running()),"by hand: "+W); n_=len(R.read("trades")); t("TURN: up at once, without its reason",IN); print("TURN shows its cost:","OK" if len(R.read("trades"))==n_ else "WRONG"); t("TURN: up at once",IN,"QQQ","up",".3",".6","0",W+". This turn is worth it because the floor held again")
a=[r for r in R.read("trades") if r["what"]=="in"]; print("TURN marked:", "OK" if a[-1].get("turned")==a[-2]["n"] and not a[-2].get("turned") else "WRONG"); reset()
G.TURN=30; reset(); look(); say_call("down"); IN("QQQ","down",".3",".6","0",W); say_call(); G.leave(max(G.running()),"by hand: "+W); n_=len(R.read("trades")); t("TURN with a wait: refused",IN); print("TURN waits:","OK" if len(R.read("trades"))==n_ else "WRONG"); clock[0]+=D.timedelta(minutes=31); look(); say_call(); t("  half an hour later",IN); print("TURN after the wait:","OK" if len(R.read("trades"))>n_ else "WRONG"); clock[0]-=D.timedelta(minutes=31); G.TURN=0; reset()
# the size since 30 December 2026, "Full size today": one share, and after one clean close the normal size
shutil.rmtree(R.FOLDER,ignore_errors=True); os.makedirs(R.FOLDER+"/pictures"); G.PRACTICE,G.DAYS=LIVE; B.price=600.; B.pos={}; B.eq=B.best=100000; B.left=120
import lock as L_; L_.listed=(lambda f:lambda k:[] if k=="repaired" else f(k))(L_.listed); V.role=lambda:"ai4"; say("start"); look(); t("SIZE first trade",IN); G.leave(max(G.running()),"by hand: "+W); look(); t("SIZE second trade",IN)
a=[r for r in R.read("trades") if r["what"]=="in"]; G.fault(a[-1]["n"],"test"); G.leave(max(G.running()),"by hand: "+W); look(); t("SIZE after a fault",IN); one=[r for r in R.read("trades") if r["what"]=="in"][-1]["qty"]; G.leave(max(G.running()),"by hand: "+W); look(); IN(); big=[r for r in R.read("trades") if r["what"]=="in"][-1]["qty"]; h_=G.healed(); print("SIZE names the fault it cleared:","ok" if any("test" in G.named(f) and f[1]==a[-1]["n"] for f,k in h_) and "UNNAMED" in G.named((1,1,"")) and any("test" in x[1] for x in [r for r in R.read("trades") if r["what"]=="in"][-1]["healed"]) else "WRONG",[G.named(f) for f,k in h_]); print("SIZE heals after one clean trade:","ok" if one==1<big else "WRONG",one,big)
look(); K=api; LATE=[6]
def slow(m,path,body=None):
    o=K(m,path,body)
    if m=="GET" and "by_client" in path and o and LATE[0]>0: LATE[0]-=1; return dict(o,legs=[])
    return o
G.leave(max(G.running()),"by hand: "+W); look(); G.api=slow; f0=sum(r["what"]=="fault" for r in R.read("trades")); t("legs seen late",IN); print("legs a moment late are no fault:","ok" if sum(r["what"]=="fault" for r in R.read("trades"))==f0 and not LATE[0] else "WRONG"); G.api=api
a=[r for r in R.read("trades") if r["what"]=="in"]; print("SIZE", "OK" if LIVE==(1,1) and [r["qty"] for r in a][0]==1 and a[1]["qty"]==47 and 80<=a[1]["risk"]<=85 and a[2]["qty"]==1 else "WRONG %s"%[(r["qty"],r["risk"]) for r in a])
