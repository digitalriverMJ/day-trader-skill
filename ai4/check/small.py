"""Small ones: a call without candles, a crashed test, a lesson, setuid in the box."""
import os,sys,shutil,io,contextlib,datetime as D
rec=os.environ["AI4_RECORD"]
if not os.path.basename(os.path.dirname(rec)).startswith("check"): sys.exit("AI4_RECORD must be check.../name: its parent folder is emptied")
shutil.rmtree(os.path.dirname(rec),ignore_errors=True); os.makedirs(os.path.dirname(rec)+"/ideas")
sys.path.insert(0,"ai4"); import calls as C,record as R,lock as L,box,importlib.util as U
sp=U.spec_from_file_location("runner","ai4/tests.py"); T=U.module_from_spec(sp); sp.loader.exec_module(T)
import exam; exam.of_manager=lambda p,b=False: '["2023-03-14"]' if 'sealed' in p else None
def ok(n,x): print("%-58s %s"%(n,"ok" if x else "WRONG"))
def said(f,*a):
    o=io.StringIO()
    with contextlib.redirect_stdout(o):
        try: f(*a)
        except SystemExit as e: print(e)
    return o.getvalue()
class Old(D.datetime):
    @classmethod
    def now(c,tz=None): return D.datetime.now(tz)-D.timedelta(hours=back)
back=5; R.D=type("M",(),dict(datetime=Old,timezone=D.timezone)); R.add("calls",symbol="QQQ",side="up",pct=.2,market="m",why="w",look=1); C.after=lambda *a:[(1,1,1,1)]*20
said(C.score); ok("20 candles: not scored, asked again",R.read("scores")==[]); back=80; os.remove(rec+"/calls.jsonl"); R.add("calls",symbol="QQQ",side="up",pct=.2,market="m",why="w",look=1); said(C.score); ok("after three days: written as no candles",R.read("scores")[0]["result"]=="no candles"); R.D=D
R.add("ideas",name="a",source="def decide(b,p,y):\n    return None\n",code="x",guess="g")
def boom(*a): raise ValueError("secret price 612.33")
T.play=boom; T.verdicts=lambda:{1:(True,"fine")}; said(T.go,1,False); r=R.read("results"); ok("a practice test that crashes writes its result",len(r)==1 and not r[0]["passed"]); ok("  and can't be run again","REFUSED" in said(T.go,1,False))
r0=R.read("results"); R.add("ideas",name="b",source="x",code="y",guess="g"); R.add("results",idea=2,kind="practice",passed=True); o=said(T.go,2,True); ok("a hidden test that crashes: written, no price shown",R.read("results")[-1]["kind"]=="final" and "612.33" not in o+str(R.read("results")[-1]))
R.add("runs",idea=1,trades=[]); p=os.path.dirname(rec)+"/ideas/z.py"; T.WEEK=9; open(p,"w").write("def decide(b,p,y):\n    return 1\n"); ok("a dead idea again without saying what differs: refused","REFUSED: this looks like dead idea" in said(T.idea,p,"n","I guess it works now because it has an edge. New in it: it looks at the whole first half hour of the day. From my manager: nothing","from 1: I made it better in every possible way that I could think of")); g="I guess this one fails because it has no edge at all. New in it: it looks at the whole first half hour of the day. From my manager: nothing"
ok("a card from window 2 without a change: refused","REFUSED" in said(T.idea,p,"n",g,"from 1: I made it better")); ok("a card with the change and the reason: saved","saved" in said(T.idea,p,"n",g,"from 1: stop at half the range instead of the band because most losers never came back unlike 1: the old one crashed before it gave any trade at all, this one gives real answers"))
g2=__import__("random").Random(3); days=[(D.date(2021,1,4)+D.timedelta(days=i)).isoformat() for i in range(400)]
old=[[d,30,1,.5,g2.choice([1.2,-1])] for d in days]; X=lambda f:T.compared([f(x) for x in old],old,.05)
r=X(lambda x:x[:4]+[x[4]+.5]); ok("same trades, stop a cent wider: not changed",not r["changed"] and not X(lambda x:[x[0],x[1],1,.501,x[4]+.5])["changed"])
r=X(lambda x:[x[0],45,1,.5,x[4]+.001]); ok("other trades, a cent wider or not: changed",r["changed"]); r2=X(lambda x:[x[0],45,1,.5,g2.choice([1.2,-1])]); ok("other trades, only luck: not better",r2["changed"] and not r2["better"])
r=X(lambda x:[x[0],45,1,.5,x[4]+g2.choice([.6,-.2])]); ok("other trades, clearly better: both",r["changed"] and r["better"])
import gate as GG; ok("the test and the gate have the same stops",(T.FLOOR,T.WIDEST)==(GG.FLOOR,GG.WIDEST))
import lesson as Q
W="the first pullback after a strong open often holds the average line, so I wait for it"
ok("lesson too short: refused","REFUSED" in said(Q.learned,"short")); said(Q.learned,W); ok("used without a look: refused","REFUSED" in said(Q.used,"1","QQQ",W)); R.add("looks",symbol="QQQ",price=1,picture="x",fingerprint="x"); ok("used after a look: saved","was used" in said(Q.used,"1","QQQ",W))
b=box.Box("import os\ndef decide(b,p,y):\n    return [bool(os.statvfs(p).f_flag & 2) for p in ('/usr','/usr/bin')]\n"); b.ask(["day",None]); ok("the box: setuid is off",b.ask(["bar",[1,1,1,1,1],None])==[True,True]); b.close()
