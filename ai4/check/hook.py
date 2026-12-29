"""The hooks of settings.json, run the way the platform runs them: through a shell, with the window's id."""
import json,os,shutil,subprocess as sp,sys,tempfile
src=os.getcwd(); d=tempfile.mkdtemp()+"/day-trader-skill"; shutil.copytree(src,d,ignore=shutil.ignore_patterns(".git"))
H=json.load(open(d+"/.claude/settings.json"))["hooks"]; ai=[h["hooks"][0]["command"] for h in H["PreToolUse"] if "ai4/lock" in h["hooks"][0]["command"]][0]; own=H["UserPromptSubmit"][0]["hooks"][0]["command"]
def table(on):
    p=d+"/trader-desk/account_lock.py"; s=open(src+"/trader-desk/account_lock.py").read()
    if on: s=s.replace('AI4_ACCOUNT = "W4 AI4", "AI4\'s manager", "PA31UCWGG"\n','AI4_ACCOUNT = "W4 AI4", "AI4\'s manager", "PA31UCWGG"\nWINDOWS["NEWAI4"] = (AI4, AI4_ACCOUNT)\nWINDOWS["NEWMAN"] = (MANAGER, AI4_ACCOUNT)\n'); assert "NEWAI4" in s
    open(p,"w").write(s)
def run(cmd,sid,tool="Bash",say=None,**a):
    e={k:v for k,v in os.environ.items() if k not in("CLAUDE_CODE_REMOTE_SESSION_ID","AI4_RECORD")}; e["CLAUDE_PROJECT_DIR"]=d; e["AI4_RECORD"]=d+"/rec"
    if sid is not None: e["CLAUDE_CODE_REMOTE_SESSION_ID"]=sid
    r=sp.run(["sh","-c",cmd],input=json.dumps(dict(prompt=say) if say else dict(tool_name=tool,tool_input=a,cwd=d)),capture_output=True,text=True,env=e,cwd=d); return r
B=lambda sid,c:run(ai,sid,command=c).returncode
PULL="git pull origin claude/tender-ride-ld9ud0"; ok=lambda n,x:print("%-62s %s"%(n,"ok" if x else "WRONG"))
table(False)
ok("new window, not in the table: ls refused",B("cse_NEWAI4","ls")==2); ok("  gate refused",B("cse_NEWAI4","python3 ai4/gate.py flat")==2); ok("  its branch update allowed",B("cse_NEWAI4",PULL)==0)
ok("no id at all: refused",B(None,"ls")==2); ok("empty id: refused",B("","ls")==2)
for k in "0186L4fUBnjgMngiytDHwyrV 0186L4fU75iLVbnSYzxxWzpf 0186L4fQn3esXSjAx9jbRDZZ 0186L4fSMzqfJncMD9oowEBc 0186L4fQZiycQpeDhujFyXMY 0186L4fPuBkCeaJ7GiFTUTxR 0186L4fSVH9BA9tfqTXG6A9J".split(): ok("known window ..%s: this lock leaves it alone"%k[-5:],B("cse_"+k,"ls")==0)
ok("both old window 4s: refused now",B("cse_0186L4fPzjNJFVJdQMACx1sf","ls")==2 and B("cse_0186L4fPvZ5vV4BBVNGvV84N","ls")==2)
table(True)
ok("AI4 in the table: ls refused",B("cse_NEWAI4","ls")==2); ok("  gate.py flat allowed",B("cse_NEWAI4","python3 ai4/gate.py flat")==0); ok("  a broker order by connector refused",run(ai,"cse_NEWAI4","mcp__x__place_stock_order",symbol="QQQ").returncode==2)
ok("manager: check allowed or outside hours only",B("cse_NEWMAN","python3 ai4/save.py")==0); ok("  trade refused",B("cse_NEWMAN","python3 ai4/gate.py in QQQ up 1 1 x")==2)
ev=lambda sid,**k:run(ai,sid,"mcp__claude-code-remote__list_events",**{**dict(session_id="session_0186L4fU75iLVbnSYzxxWzpf",limit=20,kinds=["assistant"]),**k}).returncode
import datetime as D; from zoneinfo import ZoneInfo as Z; n=D.datetime.now(Z("America/New_York"))
if n.weekday()<5 and 9<=n.hour<19: ok("AI4 looks into window 2: only the cost limit can refuse","cost limit" in run(ai,"cse_NEWAI4","mcp__claude-code-remote__list_events",session_id="session_0186L4fU75iLVbnSYzxxWzpf",limit=20,kinds=["assistant"]).stderr or ev("cse_NEWAI4")==0)
ok("AI4 looks into window 5: refused",ev("cse_NEWAI4",session_id="session_0186L4fSMzqfJncMD9oowEBc")==2)
ok("AI4 restarted with a new id: refused again",B("cse_OTHER","python3 ai4/chart.py")==2)
run(own,"cse_NEWAI4",say="start"); run(own,"cse_NEWMAN",say="start"); run(own,"cse_0186L4fUBnjgMngiytDHwyrV",say="start"); run(own,"cse_NEWAI4",say="please start")
rows=[json.loads(x) for x in open(d+"/rec/owner.jsonl")]; ok("owner types start in AI4: recorded once, nowhere else",[r["word"] for r in rows]==["start"])
p=d+"/ai4/lock.py"; o=open(p).read()
for n,b in (("syntax error","def ("+o),("crash at the top","import nothing_here\n"+o),("crash in its helper",None),("hangs","import time\ntime.sleep(30)\n"+o)):
    if b: open(p,"w").write(b)
    else: open(p,"w").write(o); open(d+"/ai4/cost.py","w").write("raise SystemExit(0)")
    ok("lock broken, %s: refused"%n,B("cse_NEWAI4","python3 ai4/chart.py QQQ")==2)
open(p,"w").write(o); os.remove(d+"/trader-desk/account_lock.py"); ok("account table missing: refused",B("cse_NEWAI4",PULL)==2)
