"""One trade all the way: the picture is drawn, opened through the real lock, a line, a plan, the go price, the gate, the order. Only the broker is a stand-in.
Runs in a copy of the two folders of its window, side by side below a folder named check*; prices are today's real ones."""
import contextlib,datetime as D,io,json,os,subprocess as sp,sys
sys.path[:0]=["ai4","trader-desk"]
import account_lock as A,record as R
assert "check" in R.FOLDER
import calls as C,chart as H,eyes as E,facts as F,gate as G
bad=[]
def ok(n,x):
    print("%-74s %s"%(n,"ok" if x else "WRONG")); x or bad.append(n)
def said(f,*a):
    o=io.StringIO()
    with contextlib.redirect_stdout(o):
        try: f(*a)
        except SystemExit as e: print(e)
    return " ".join(o.getvalue().split())
AI4=next(s for s,(n,_) in A.WINDOWS.items() if n==A.AI4)
def hook(path):                                            # the lock as the platform runs it, in its own process, with AI4's window id
    e={**os.environ,"CLAUDE_CODE_REMOTE_SESSION_ID":"cse_"+AI4,"CLAUDE_PROJECT_DIR":os.getcwd()}
    return sp.run([sys.executable,"ai4/lock.py"],input=json.dumps(dict(tool_name="Read",tool_input=dict(file_path=path),cwd=os.getcwd())),capture_output=True,text=True,env=e)
sent=[]
def api(m,path,body=None):
    if path=="/account": return dict(equity="100000",last_equity="100000",buying_power="200000",cash="100000")
    if m=="POST": sent.append(body); return dict(id="x")
    return []
G.api=api; G.minutes_left=lambda:200; G.guarding=lambda:True; G.settle=lambda **k:None; G.over_day=lambda *a:None; G.not_ready=lambda:"test"; G.account_lock.refuse=lambda *a,**k:None; G.anchor=lambda n,s,t:G.running().get(n)
(M0,first),day=H.day("QQQ"),H.day; add=[]
def later(sym="QQQ",now=None): return M0+add,first
H.day=later; G.last_price=E.last_price=lambda s:(M0+add)[-1][4]; p=M0[-1][4]
def look():
    said(H.look,"QQQ"); return R.read("looks")[-1]
IN=lambda why:said(G.enter,"QQQ","down","0.40","0.80","0",why); W="price slides under its averages and every push up is given back at once"
r=look(); path=os.path.join(R.FOLDER,"pictures",r["picture"])
ok("before the picture is opened the gate refuses",  "not opened the picture" in IN(W))
v=len(R.read("views")); h=hook(path); ok("the lock lets AI4 open its picture and writes it down (exit %d)"%h.returncode, h.returncode==0 and len(R.read("views"))==v+1 and H.opened(r))
B=E.fives(M0); m=H.measures(M0,5); lo,hi=m["band"][-1]; x=(p-lo)/(hi-lo); where="below the band" if x<0 else "above the band" if x>1 else "in the lower half of the band" if x<.5 else "in the upper half of the band"
ok("no line: saved", "saved" in said(E.noline,"QQQ","the turns of the last hour lie too close together"))
[R.add("passes",shape=s_.r["n"],rule=7,why="x") for s_ in E.owed("QQQ")]                  # what the real record still owes is not this test
o=said(E.name,"6","QQQ","down","%.2f"%(p-.15),"%.2f"%(p+1.5),"0.40","0.80","price stands %s and each push up is smaller than the one before. Against my reading: this plan is only for the case that the floor breaks first"%where); ok("a plan with its two prices: saved","My eyes" in o); print("  ",o[-260:])
n=R.read("shapes")[-1]["n"]
t=M0[-1]; stamp=D.datetime.now(D.timezone.utc)
R_=R.read; shift=lambda name:[dict(r,t=(D.datetime.fromisoformat(r["t"])-D.timedelta(minutes=2)).isoformat()) if name=="shapes" else r for r in R_(name)]; R.read=lambda name:shift(name)
nb=[stamp.isoformat().replace("+00:00","Z") if isinstance(t[0],str) else stamp if isinstance(t[0],D.datetime) else t[0]]; add.append(type(t)(nb+[p,p,p-.2,p-.2]+list(t[5:])))
s=[s for s in E.states("QQQ") if s.r["n"]==n][0]; ok("the price falls through the go price: the plan is live",s.broke)
o=IN(W); print("  ",o[:220])
fresh=C.when(sorted(R_("calls")+R_("changes"),key=C.when)[-1])>stamp-D.timedelta(minutes=60)
if not fresh: ok("an old view: refused, and it says so","less than an hour old" in o)
if not fresh or sorted(R_("calls")+R_("changes"),key=C.when)[-1]["side"]!="down": R.add("changes",kind="change",symbol="QQQ",side="down",pct=.25,sure=60,why="test",market="test",uses=[1],against=1,look=r["n"],price=p,hour=0,left=200,facts=[],opinions=1)
held=[k for k,t_ in G.running().items() if t_["side"]=="down"]; print("   open the same way in this record:",held)
if held:
    ok("its open trade: a new plan the same way is its own trade, nothing stands in its way", G.same_bet(held[:1],W) is None and not E.true(8,s))
other=[k for k,t_ in G.running().items() if t_["side"]=="up"]
if other: ok("a trade the other way is open: close that one first","Close that one first" in IN(W) and not sent); [R.add("trades",what="out",trade=k,price=p,why="test") for k in other]
sent.clear(); [R.add("trades",what="out",trade=k,price=p,why="test") for k in list(G.running())]; G.turns=lambda:(0,0); o=IN(W+". This turn is worth it because it is a test"); ok("A REAL CALL, ALL THE WAY: THE ORDER GOES OUT",len(sent)==1 and "trade" in o); print("  ",o); print("  ",sent)
ok("the day's limit is 300 and three may stand one way", (G.DAY,G.SAME,G.SECOND)==(300,3,"free"))
ok("one share, with its stop and its take at the broker",sent and sent[0]["qty"]=="1" and sent[0]["stop_loss"] and sent[0]["take_profit"] and sent[0]["side"]=="sell")
print("ALL OK" if not bad else "WRONG: %d"%len(bad)); sys.exit(bool(bad))
