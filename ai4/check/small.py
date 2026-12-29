"""Small ones: no session files, a call without candles, a crashed test, a lesson, setuid in the box."""
import os,sys,shutil,io,contextlib,datetime as D
rec=os.environ["AI4_RECORD"]; shutil.rmtree(os.path.dirname(rec),ignore_errors=True); os.makedirs(os.path.dirname(rec)+"/ideas")
sys.path.insert(0,"ai4"); import cost,calls as C,record as R,lock as L,box,importlib.util as U
sp=U.spec_from_file_location("runner","ai4/tests.py"); T=U.module_from_spec(sp); sp.loader.exec_module(T)
def ok(n,x): print("%-58s %s"%(n,"ok" if x else "WRONG"))
def said(f,*a):
    o=io.StringIO()
    with contextlib.redirect_stdout(o):
        try: f(*a)
        except SystemExit as e: print(e)
    return o.getvalue()
F=cost.FILES; cost.FILES="/nowhere/*.jsonl"; ok("no session files: a look is refused",L.refuse(dict(tool_name="Bash",tool_input=dict(command="python3 ai4/chart.py QQQ"),cwd=L.PROJECT),now=D.datetime(2026,12,30,11,tzinfo=cost.NY)) is not None); cost.FILES=F; ok("with them: counted",cost.spent()>0)
class Old(D.datetime):
    @classmethod
    def now(c,tz=None): return D.datetime.now(tz)-D.timedelta(hours=back)
back=5; R.D=type("M",(),dict(datetime=Old,timezone=D.timezone)); R.add("calls",symbol="QQQ",side="up",pct=.2,market="m",why="w",look=1); C.after=lambda *a:[(1,1,1,1)]*20
said(C.score); ok("20 candles: not scored, asked again",R.read("scores")==[]); back=80; os.remove(rec+"/calls.jsonl"); R.add("calls",symbol="QQQ",side="up",pct=.2,market="m",why="w",look=1); said(C.score); ok("after three days: written as no candles",R.read("scores")[0]["result"]=="no candles"); R.D=D
R.add("ideas",name="a",source="def decide(b,p,y):\n    return None\n",code="x",guess="g")
def boom(*a): raise ValueError("secret price 612.33")
T.play=boom; said(T.go,1,False); r=R.read("results"); ok("a practice test that crashes writes its result",len(r)==1 and not r[0]["passed"]); ok("  and can't be run again","REFUSED" in said(T.go,1,False))
r0=R.read("results"); R.add("ideas",name="b",source="x",code="y",guess="g"); R.add("results",idea=2,kind="practice",passed=True); o=said(T.go,2,True); ok("a hidden test that crashes: written, no price shown",R.read("results")[-1]["kind"]=="final" and "612" not in o+str(R.read("results")[-1]))
R.add("runs",idea=1,trades=[]); p=os.path.dirname(rec)+"/ideas/z.py"; open(p,"w").write("def decide(b,p,y):\n    return 1\n"); g="I guess this one fails because it has no edge at all"
ok("a card from window 2 without a change: refused","REFUSED" in said(T.idea,p,"n",g,"from 1: I made it better")); ok("a card with the change and the reason: saved","saved" in said(T.idea,p,"n",g,"from 1: stop at half the range instead of the band because most losers never came back"))
g2=__import__("random").Random(3); days=[(D.date(2021,1,4)+D.timedelta(days=i)).isoformat() for i in range(400)]
old=[[d,30,1,.5,g2.choice([1.2,-1])] for d in days]; X=lambda f:T.compared([f(x) for x in old],old,.05)
r=X(lambda x:x[:4]+[x[4]+.5]); ok("same trades, stop a cent wider: not changed",not r["changed"] and not X(lambda x:[x[0],x[1],1,.501,x[4]+.5])["changed"])
r=X(lambda x:[x[0],45,1,.5,x[4]+.001]); ok("other trades, a cent wider or not: changed",r["changed"]); r2=X(lambda x:[x[0],45,1,.5,g2.choice([1.2,-1])]); ok("other trades, only luck: not better",r2["changed"] and not r2["better"])
r=X(lambda x:[x[0],45,1,.5,x[4]+g2.choice([.6,-.2])]); ok("other trades, clearly better: both",r["changed"] and r["better"])
import calls as C2,gate as G2
G2.minutes_left=lambda:200
class Noon(D.datetime):
    @classmethod
    def now(c,tz=None): return D.datetime(2026,12,30,16,0,tzinfo=D.timezone.utc)
R.D=type("M",(),dict(datetime=Noon,timezone=D.timezone)); R.add("peeks",window="w"); C2.D=type("M",(),dict(datetime=Noon,timezone=D.timezone,timedelta=D.timedelta))
pic=b"pic"; os.makedirs(rec+"/pictures",exist_ok=True); open(rec+"/pictures/p.png","wb").write(pic); import hashlib; R.add("looks",symbol="QQQ",price=1,picture="p.png",fingerprint=hashlib.sha256(pic).hexdigest())
ok("a call right after a look into a window: refused","another window" in said(C2.call,"QQQ","up",".2","down day","price holds above the average and buyers keep coming back")); R.D=C2.D=D
os.remove(rec+"/looks.jsonl")
import lesson as Q
W="the first pullback after a strong open often holds the average line, so I wait for it"
ok("lesson too short: refused","REFUSED" in said(Q.learned,"short")); said(Q.learned,W); ok("used without a look: refused","REFUSED" in said(Q.used,"1","QQQ",W)); R.add("looks",symbol="QQQ",price=1,picture="x",fingerprint="x"); ok("used after a look: saved","was used" in said(Q.used,"1","QQQ",W))
b=box.Box("import os\ndef decide(b,p,y):\n    return [bool(os.statvfs(p).f_flag & 2) for p in ('/usr','/usr/bin')]\n"); b.ask(["day",None]); ok("the box: setuid is off",b.ask(["bar",[1,1,1,1,1],None])==[True,True]); b.close()
