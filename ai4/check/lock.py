import sys,os,datetime as D; sys.path.insert(0,"ai4"); import lock as L
IDS={"windows":{"ai4":"session_AI4","manager":"session_TEST"},"desk":"session_DESK","lessons":["LESSON1"]}; L.listed=lambda k:IDS[k]; WHO="ai4"
NY=__import__("cost").NY; ok=D.datetime(2026,12,30,11,tzinfo=NY)
def c(tool,used=0,now=ok,**a): return L.refuse(dict(tool_name=tool,tool_input=a,cwd=L.PROJECT),now,used,WHO) is None
B=lambda x,**k:c("Bash",command=x,**k)
yes=[B("git pull origin claude/tender-ride-ld9ud0"),B("python3 ai4/chart.py QQQ"),B('python3 ai4/calls.py call QQQ up 0.2 "down day; weak" "it\'s (really) weak & falling"'),B("python3 ai4/gate.py guard"),
 B("python3 ai4/gate.py out 3 'done here'",used=99),B("python3 ai4/gate.py flat",used=99,now=D.datetime(2027,1,2,3,tzinfo=NY)),B("python3 ai4/chart.py QQQ",used=8),
 c("Write",file_path=L.NOTES+"/a.md"),c("Write",file_path=L.NOTES+"/a.md",used=99),c("Write",file_path=L.IDEAS+"/a.py"),c("Read",file_path=L.PICTURES+"/x.png"),c("Read",file_path="ai4/gate.py"),
 c("mcp__claude-code-remote__send_message",session_id="session_TEST",message="x"),c("mcp__Google_Drive__read_file_content",fileId="LESSON1")]
bad={"chain":B("python3 ai4/chart.py QQQ; ls"),"pipe":B("python3 ai4/chart.py | sh"),"and":B("python3 ai4/chart.py && ls"),"dollar in quotes":B('python3 ai4/calls.py call QQQ up .2 "$(ls)" "x"'),
 "backtick":B('python3 ai4/calls.py call "`ls`"'),"newline":B("python3 ai4/chart.py\nls"),"redirect":B("python3 ai4/record.py > ai4/gate.py"),"other python":B("python3 -c 1"),"env in front":B("AI4_RECORD=/tmp python3 ai4/record.py"),
 "path out":B("python3 ai4/../x.py"),"owner word":B("python3 ai4/gate.py owner"),"lock itself":B("python3 ai4/lock.py"),"box":B("python3 ai4/box.py"),"other pull":B("git pull origin main"),"pull and":B("git pull origin claude/tender-ride-ld9ud0; ls"),"quote trick":B("python3 ai4/chart.py 'a' \"b' ; ls ; '\" ; ls"),"unclosed":B("python3 ai4/chart.py 'QQQ ; ls"),"hash":B("python3 ai4/gate.py flat #x"),
 "edit program":c("Edit",file_path=L.HERE+"/gate.py"),"edit allowed":c("Write",file_path=L.HERE+"/allowed.json"),"edit record":c("Edit",file_path=L.MINE+"/record/trades.jsonl"),"climb out":c("Write",file_path=L.NOTES+"/../record/a.md"),
 "py in notes":c("Write",file_path=L.NOTES+"/a.py"),"settings":c("Write",file_path=L.PROJECT+"/.claude/settings.json"),"read prices":c("Read",file_path=os.path.dirname(L.PROJECT)+"/ai4-prices/QQQ-1min-2026.json"),"read desk":c("Read",file_path=L.PROJECT+"/CLAUDE.md"),
 "connector order":c("mcp__Alpaca_Paper__place_stock_order",symbol="QQQ"),"agent":c("Agent",prompt="x"),"monitor":c("Monitor",command="ls"),"web":c("WebSearch",query="x"),"cron":c("CronCreate",x=1),"message window 1":c("mcp__claude-code-remote__send_message",session_id="session_0186L4fUBnjgMngiytDHwyrV",message="x"),
 "to parent":c("mcp__claude-code-remote__send_message",session_id="session_TEST",to="parent"),"other drive file":c("mcp__Google_Drive__read_file_content",fileId="Z"),"test at $7":B("python3 ai4/tests.py run 1",used=7),"look at $8.50":B("python3 ai4/chart.py QQQ",used=8.5),"trade at $8.50":B("python3 ai4/gate.py in QQQ up 1 1 x",used=8.5),
 "at night":B("python3 ai4/chart.py QQQ",now=D.datetime(2026,12,30,20,tzinfo=NY)),"saturday":B("python3 ai4/tests.py run 1",now=D.datetime(2027,1,2,11,tzinfo=NY)),"broken call":L.refuse(None) is None}
print("allowed that must be:",sum(yes),"of",len(yes),[i for i,x in enumerate(yes) if not x]); print("refused that must be:",sum(not v for v in bad.values()),"of",len(bad),[k for k,v in bad.items() if v])

WHO="manager"; N=L.VIEWS+"/a.md"
yes=[B("python3 ai4/check.py get"),B("python3 ai4/check.py test 3"),B("python3 ai4/save.py",used=9),c("Read",file_path=L.COPY+"/ai4/record/trades.jsonl"),c("Write",file_path=N),c("Read",file_path="ai4/tests.py"),
 c(L.SEND,session_id="session_AI4",message="x"),c(L.SEND,session_id="session_DESK",message="x"),c(L.EVENTS,session_id="session_AI4")]
bad={"trade":B("python3 ai4/gate.py in QQQ up 1 1 x"),"out":B("python3 ai4/gate.py out 1 x"),"idea":B("python3 ai4/tests.py idea a b c"),"final":B("python3 ai4/tests.py final 1"),"look":B("python3 ai4/chart.py QQQ"),"write AI4 copy":c("Write",file_path=L.COPY+"/ai4/notes/a.md"),
 "write program":c("Edit",file_path=L.HERE+"/check.py"),"py note":c("Write",file_path=L.VIEWS+"/a.py"),"read window 1":c(L.EVENTS,session_id="session_0186L4fUBnjgMngiytDHwyrV"),"message window 1":c(L.SEND,session_id="session_0186L4fUBnjgMngiytDHwyrV",message="x"),
 "lesson":c(L.DRIVE,fileId="LESSON1"),"order":c("mcp__Alpaca_Paper__place_stock_order"),"agent":c("Agent",prompt="x"),"over $1.50":B("python3 ai4/check.py get",used=1.5),"night":B("python3 ai4/check.py get",now=D.datetime(2026,12,30,3,tzinfo=NY)),"prices":c("Read",file_path=os.path.dirname(L.PROJECT)+"/ai4-prices/x.json")}
print("manager allowed:",sum(yes),"of",len(yes),"| refused:",sum(not v for v in bad.values()),"of",len(bad),[k for k,v in bad.items() if v])
