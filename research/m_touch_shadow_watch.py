# SHADOW ONLY, no orders. M short at the touch (quick study E1b): sell at 644.55 when a 1-min high reaches it
# before 14:00; stop 646.17; target 640.85 (neck); out at the 15:55 open. Logs to trader/desk/peak2_shadow.jsonl.
import json,time,datetime,urllib.request,os,sys
from zoneinfo import ZoneInfo
NY=ZoneInfo("America/New_York"); E,STOP,TGT=644.55,646.17,640.85
LOG="/home/user/day-trader-skill/trader/desk/peak2_shadow.jsonl"
H={"APCA-API-KEY-ID":"placeholder","APCA-API-SECRET-KEY":"placeholder"}
def bars(since):
    u=f"https://data.alpaca.markets/v2/stocks/QQQ/bars?timeframe=1Min&start={since}&feed=iex&limit=1000"
    return json.load(urllib.request.urlopen(urllib.request.Request(u,headers=H)))["bars"] or []
def log(r):
    r.update(date="2026-12-11",card="m-touch-short (quick study E1b)",label="shadow, not a trade",shares=74)
    open(LOG,"a").write(json.dumps(r)+"\n"); print(json.dumps(r),flush=True)
st=json.loads(sys.argv[1]) if len(sys.argv)>1 else {"pos":None,"since":"2026-12-11T17:14:00Z"}
pos=st["pos"]; since=st["since"]; print("M-touch shadow watch: sell 644.55, stop 646.17, target 640.85",flush=True)
while True:
    now=datetime.datetime.now(NY)
    try: b=bars(since)
    except Exception as e: print("data error",e,flush=True); time.sleep(30); continue
    for x in b:
        t=datetime.datetime.fromisoformat(x["t"].replace("Z","+00:00")).astimezone(NY); hm=t.hour*60+t.minute
        if hm*60 + 60 > now.hour*3600+now.minute*60+now.second: continue  # bar not finished
        since=(t+datetime.timedelta(minutes=1)).astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        if pos is None:
            if hm>=840: print("NO TOUCH by 14:00: no shadow M short today",flush=True); sys.exit()
            if x["h"]>=E:
                e=max(E,x["o"]); pos=e; log(dict(event="entry",side="short",time=t.strftime("%H:%M"),price=e,stop=STOP,target=TGT))
                if x["h"]>=STOP: log(dict(event="exit",why="stop same minute",time=t.strftime("%H:%M"),price=STOP,pnl=round((e-STOP)*74,2))); sys.exit()
        else:
            if hm>=955: log(dict(event="exit",why="15:55",time=t.strftime("%H:%M"),price=x["o"],pnl=round((pos-x["o"])*74,2))); sys.exit()
            if x["o"]>=STOP or x["h"]>=STOP:
                p=max(STOP,x["o"]); log(dict(event="exit",why="stop",time=t.strftime("%H:%M"),price=p,pnl=round((pos-p)*74,2))); sys.exit()
            if x["l"]<=TGT:
                p=min(TGT,x["o"]); log(dict(event="exit",why="target (neck)",time=t.strftime("%H:%M"),price=p,pnl=round((pos-p)*74,2))); sys.exit()
    print(json.dumps({"pos":pos,"since":since}),file=open("/tmp/claude-0/-home-user-day-trader-skill/05541b74-e0c0-560d-8eac-ecdef0010b25/scratchpad/mq/state.json","w"))
    time.sleep(20)
