"""The gate against a made-up broker: nothing real is reached."""
import sys,os,io,json,datetime as D,shutil,contextlib
rec=os.environ["AI4_RECORD"]; shutil.rmtree(rec,ignore_errors=True)
sys.path.insert(0,"ai4"); import gate as G, record as R, calls as C, save as V
V.role=lambda:'ai4'
class B:
    left=120; eq=100000; orders={}; pos={}; fills=[]; lose=False; n=0; dead=0; patch=True; naked=0
def fill(o,p):
    o["status"]="filled"; o["filled_avg_price"]=str(p); q=1 if o["side"]=="buy" else -1
    if "-out-" in str(o.get("client_order_id")) and B.pos.get(o["symbol"],0)*q>=0: print("!!! A CLOSE OPENED THE OTHER WAY",o["client_order_id"])
    B.pos[o["symbol"]]=B.pos.get(o["symbol"],0)+q; B.pos={k:v for k,v in B.pos.items() if v}
    B.fills.append(dict(order_id=o["id"],side=o["side"],qty="1",price=str(p)))
def stops(sym): return [l for o in B.orders.values() for l in o.get("legs") or [] if l["type"]=="stop" and l["symbol"]==sym and l["status"] in ("new","held")]
def api(m,path,body=None):
    if B.dead and m!="GET": B.dead-=1; raise OSError("broker down")
    if m=="PATCH":
        if not B.patch: raise RuntimeError("the broker refused: cannot replace")
        old=B.orders[path[8:]]; old["status"]="replaced"; B.n+=1; o=dict(old,id="o%d"%B.n,status="new"); B.orders[o["id"]]=o
        par=next(x for x in B.orders.values() if any(l["id"]==old["id"] for l in x.get("legs") or [])); par["legs"].append(o)
        assert stops(o["symbol"]),"no stop while leaving"; fill(o,600)
        for l in par["legs"]:
            if l["type"]=="stop": l["status"]="canceled"
        return o
    if path=="/clock": return dict(is_open=B.left is not None,next_close=(G.now()+D.timedelta(minutes=B.left or 999)).isoformat())
    if path=="/account": return dict(account_number="PA3Z6NPEH",equity=B.eq,last_equity=100000)
    if m=="GET" and path=="/positions": return [dict(symbol=k,qty=v,current_price='600') for k,v in B.pos.items()]
    if m=="DELETE" and path.startswith("/positions"): B.pos={}; return []
    if m=="POST":
        if B.lose=="refuse": raise RuntimeError("the broker refused: test")
        B.n+=1; o=dict(body,id="o%d"%B.n,status="new",legs=[]); B.orders[o["id"]]=o
        if body.get("order_class"):
            a="sell" if body["side"]=="buy" else "buy"
            for t in ("limit","stop"):
                B.n+=1; l=dict(id="o%d"%B.n,type=t,status="new",side=a,symbol=body["symbol"],legs=[],client_order_id="x%d"%B.n); o["legs"].append(l); B.orders[l["id"]]=l
        if not body.get("order_class") and not stops(o["symbol"]): B.naked+=1
        fill(o,600)
        if B.lose=="answer": raise OSError("answer lost")
        return o
    if "by_client" in path:
        c=path.split("client_order_id=")[1].split("&")[0]; return next((o for o in B.orders.values() if o.get("client_order_id")==c),None)
    if path.startswith("/orders/"):
        o=B.orders[path[8:]]
        if m=="DELETE":
            if o["status"]=="filled": raise RuntimeError("already filled")
            o["status"]="canceled"
        return o
    if path.startswith("/orders?"): return list(B.orders.values())
    if "FILL" in path: return B.fills
    raise Exception(path)
G.api=api; G.time.sleep=lambda s:None; guard=[True]; G.guarding=lambda:guard[0]; G.account_lock.refuse=lambda *a:None; money=[0]; G.cost.spent=lambda *a:money[0]
clock=[D.datetime(2026,12,30,16,0,tzinfo=D.timezone.utc)]; G.now=lambda:clock[0]; class_=R.D
class F(D.datetime):
    @classmethod
    def now(c,tz=None): return clock[0]
R.D=type("M",(),dict(datetime=F,timezone=D.timezone)); G.cost.D=D
W="price holds above the average and buyers keep coming back at this level"
def t(name,f,*a):
    out=io.StringIO()
    with contextlib.redirect_stdout(out):
        try: f(*a)
        except SystemExit as e: print(e)
        except Exception as e: print("CRASH",repr(e))
    print("%-24s %s"%(name,out.getvalue().strip().replace("\n"," / ")[:230]))
def look(s="QQQ",p=600.): R.add("looks",symbol=s,price=p,picture="x",fingerprint="x",numbers=[])
def say(w): sys.stdin=io.StringIO(json.dumps(dict(prompt=w))); G.owner()
IN=lambda *a:G.enter(*(a or ("QQQ","up",".3",".6",W)))
look(); t("before start",IN); t("sentence with start",say,"please start now ok"); t("still no",IN)
t("owner types Start.",say,"Start."); t("guard off",lambda:(guard.__setitem__(0,False),IN())); guard[0]=True
t("SPY",IN,"SPY","up",".3",".6",W); t("no reason",IN,"QQQ","up",".3",".6","feels good"); t("no stop",IN,"QQQ","up","0",".6",W)
look("QQQ",6000.); t("risk 180 dollars",IN,"QQQ","up","3",".6",W); look()
B.left=30; t("30 min left",IN); B.left=None; t("market shut",IN); B.left=120
money[0]=8.5; t("cost 8.50",IN); money[0]=0; B.eq=99701; t("day -299",IN); B.eq=100000
clock[0]+=D.timedelta(minutes=6); t("old picture",IN); look(); t("wrong account",lambda:(setattr(G.account_lock,"refuse",lambda *a:"ACCOUNT LOCK: other"),IN())); G.account_lock.refuse=lambda *a:None
for k in (1,2,3,4): t("trade %d up"%k,IN)
t("other way",IN,"QQQ","down",".3",".6",W); look("TQQQ",80.); t("4th up on TQQQ",IN,"TQQQ","up",".3",".6",W); t("TQQQ down",IN,"TQQQ","down",".3",".6",W)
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
t("daily",G.daily); B.fills.append(dict(order_id="ghost",side="buy",qty="1",price="600")); t("daily, unknown fill",G.daily)

B.fills.pop(); B.left=120; look()
t("trade",IN); B.patch=False; t("take cannot be moved",G.leave,str(min(G.running())),"done"); print("positions",B.pos); B.patch=True
t("trade",IN); B.dead=7; seq=[6,6,6,6,None]; G.minutes_left=lambda:seq.pop(0) if len(seq)>1 else None
t("broker down at the close",G.guard); print("positions",B.pos,"open",len(G.running()))
G.minutes_left=lambda:120; look(); t("trade",IN); bad=[2]
def wrong(*a):
    if bad[0]: bad[0]-=1; return "ACCOUNT LOCK: other"
G.account_lock.refuse=wrong; seq=[6,6,6,None]; G.minutes_left=lambda:seq.pop(0) if len(seq)>1 else None
t("lock refuses, guard lives",G.guard); print("positions",B.pos)
outs=[x["trade"] for x in R.read("trades") if x["what"]=="out"]; print("one line per closed trade:",len(outs)==len(set(outs)))
V.role=lambda:None; n=len(R.read("owner")); say("start"); print("another window types start: recorded",len(R.read("owner"))-n)
