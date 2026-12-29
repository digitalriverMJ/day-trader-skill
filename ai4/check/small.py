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
p=os.path.dirname(rec)+"/ideas/z.py"; open(p,"w").write("def decide(b,p,y):\n    return 1\n"); g="I guess this one fails because it has no edge at all"
ok("a card from window 2 without a change: refused","REFUSED" in said(T.idea,p,"n",g,"W2 card 46")); ok("a card with the change and the reason: saved","saved" in said(T.idea,p,"n",g,"W2 card 46: stop at half the range instead of the band because most losers never came back"))
import lesson as Q
W="the first pullback after a strong open often holds the average line, so I wait for it"
ok("lesson too short: refused","REFUSED" in said(Q.learned,"short")); said(Q.learned,W); ok("used without a look: refused","REFUSED" in said(Q.used,"1","QQQ",W)); R.add("looks",symbol="QQQ",price=1,picture="x",fingerprint="x"); ok("used after a look: saved","was used" in said(Q.used,"1","QQQ",W))
b=box.Box("import os\ndef decide(b,p,y):\n    return [bool(os.statvfs(p).f_flag & 2) for p in ('/usr','/usr/bin')]\n"); b.ask(["day",None]); ok("the box: setuid is off",b.ask(["bar",[1,1,1,1,1],None])==[True,True]); b.close()
