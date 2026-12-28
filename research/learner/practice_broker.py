"""PRACTICE BROKER for window 4's trader: the real trader code against an Alpaca-like broker made up in memory (netted
positions, held_for_orders, no crossing zero in one order, stop legs, slow cancels). Real past bars, a pretend clock. Every real
network call is blocked, and state goes to a temporary folder, never to the real ledger or account folder.
Used by rehearse.py. Not a test of whether a card makes money."""
import json, os, shutil, sys, tempfile, urllib.request, urllib.parse
import datetime as dt
S = os.environ.get("REHEARSE_DIR") or tempfile.mkdtemp(prefix="w4_rehearse_")
os.environ.update(APCA_API_KEY_ID="placeholder", APCA_API_SECRET_KEY="placeholder", ALPACA_KEYS_VIA_PROXY="1",
                  LEARNER_ACCOUNT_NUMBER="PA31UCWGG", LEARNER_DATA=os.environ.get("LEARNER_DATA") or os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "trader", "research", "learner", "data"))
sys.dont_write_bytecode = True
def _blocked(*a, **k): raise AssertionError("REAL NETWORK CALL BLOCKED")
urllib.request.urlopen = _blocked
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lab, trader as T
fsl = T.fsl; data = fsl.data; core = fsl.core
data.urllib.request.urlopen = _blocked
NY = fsl.NY
CARDS = [os.path.join(T.HERE, "cards", f) for f in ("w4_open_impulse.py", "w4_gap_confirm_0945.py")]
_year = {}
_ly = lab.load_year
def load_year(y):
    if y not in _year: _year[y] = _ly(y)
    return _year[y]
def near(day): return load_year(day.year - 1) + load_year(day.year)
lab.load_year = load_year

class Clock:
    t = 0.0
C = Clock()
class FT:
    @staticmethod
    def time(): return C.t
    @staticmethod
    def sleep(s): 
        B.advance(s)
fsl.time = FT; data.time = FT
fsl.now = lambda: dt.datetime.fromtimestamp(C.t, NY).replace(microsecond=0)
def ts(day, hms):
    h, m, s = map(int, hms.split(":")); return dt.datetime(day.year, day.month, day.day, h, m, s, tzinfo=NY).timestamp()

class Broker:
    """Alpaca-like: netted positions, held_for_orders, no crossing zero in one order, OTO legs."""
    def __init__(s, day, path, acct="PA31UCWGG"):
        s.day, s.path, s.acct, s.pos, s.orders, s.n = day, path, acct, {"QQQ": 0, "TQQQ": 0}, {}, 0
        s.faults, s.log, s.fill_delay, s.latency, s.cash, s.barlag = [], [], 0.2, 0.15, 0.0, 1.0
        s.missing = set(); s.cancel_delay = 0.0; s.datafault = None; s.kill = None; s.reject = None
    def px(s, t=None): return round(s.path(C.t if t is None else t), 2)
    def advance(s, x):
        end = C.t + x
        while C.t < end - 1e-9:
            C.t = min(end, C.t + 0.25); s.match()
            if s.kill and C.t >= s.kill: s.kill = None; raise Killed()
    def held(s, side):
        return sum(int(o["qty"]) for o in s.orders.values() if o["side"] == side and o["status"] in ("new", "accepted", "pending_cancel"))
    def match(s):
        p = s.px()
        for o in list(s.orders.values()):
            if o["status"] == "pending_cancel" and C.t >= o["cx"]: o["status"] = "canceled"
            if o["status"] == "accepted" and o["type"] == "market" and C.t >= o["at"] + s.fill_delay: s.fill(o, p)
            if o["status"] == "new" and o["type"] == "stop":
                sp = float(o["stop_price"])
                if (o["side"] == "sell" and p <= sp) or (o["side"] == "buy" and p >= sp): s.fill(o, p)
    def fill(s, o, p):
        q = int(o["qty"]); sg = 1 if o["side"] == "buy" else -1
        s.pos[o["symbol"]] += sg * q; s.cash -= sg * q * p
        o.update(status="filled", filled_qty=str(q), filled_avg_price=str(p))
        s.say("FILL %s %s %d @%.2f -> net %+d" % (o["type"], o["side"], q, p, s.pos[o["symbol"]]))
        for l in o.get("legs") or []: l["status"] = "new"
    def say(s, x):
        s.log.append(x); print("      [broker %s] %s" % (dt.datetime.fromtimestamp(C.t, NY).strftime("%H:%M:%S"), x))
    def http(s, method, url, body=None):
        assert url.startswith(fsl.PAPER) or url.startswith(fsl.DATA)
        s.advance(s.latency)
        for f in s.faults:
            r = f(method, url, body)
            if r is not None:
                if r == "ACCEPT_THEN_TIMEOUT":
                    s._http(method, url, body); s.advance(20); return 0, "network error: timed out"
                if isinstance(r, Exception): raise r
                if r[0] == 0: s.advance(20)
                return r
        return s._http(method, url, body)
    def _http(s, method, url, body=None):
        if "/quotes/latest" in url: return 200, {"quote": {"bp": s.px() - .01, "ap": s.px() + .01}}
        if "/trades/latest" in url: return 200, {"trades": {"QQQ": {"p": s.px()}, "TQQQ": {"p": 80.0}}}
        u = url[len(fsl.PAPER):]
        if "by_client_order_id" in u:
            c = u.split("=")[1]; o = next((o for o in s.orders.values() if o.get("client_order_id") == c), None)
            return (200, dict(o)) if o else (404, {"message": "not found"})
        if method == "POST" and body.get("client_order_id") and any(o.get("client_order_id") == body["client_order_id"] for o in s.orders.values()):
            s.say("REJECT duplicate client_order_id"); return 422, {"message": "client_order_id must be unique"}
        if u == "/account": return 200, {"account_number": s.acct}
        if u.startswith("/positions/"):
            q = s.pos[u.split("/")[-1]]
            return (200, {"qty": str(q)}) if q else (404, {"code": 40410000, "message": "position does not exist"})
        if method == "POST":
            q, sg, p = int(body["qty"]), 1 if body["side"] == "buy" else -1, s.pos[body["symbol"]]
            s.say("POST %s %s %s%s" % (body["type"], body["side"], body["qty"], " +stop " + body["stop_loss"]["stop_price"] if "stop_loss" in body else ""))
            if p * sg < 0:
                av = abs(p) - s.held(body["side"])
                if q > av:
                    s.say("REJECT insufficient qty"); return 403, {"code": 40310000, "message": "insufficient qty available for order (requested: %d, available: %d)" % (q, av)}
            s.n += 1; oid = "ord%05d-x" % s.n
            o = {"id": oid, "client_order_id": body.get("client_order_id"), "symbol": body["symbol"], "qty": body["qty"], "side": body["side"], "type": body["type"], "status": "accepted", "at": C.t, "filled_qty": "0", "filled_avg_price": None, "legs": None}
            if body["type"] == "stop": o.update(status="new", stop_price=body["stop_price"])
            s.orders[oid] = o
            if "stop_loss" in body:
                s.n += 1; l = {"id": "leg%05d-x" % s.n, "symbol": body["symbol"], "qty": body["qty"], "side": "sell" if sg > 0 else "buy", "type": "stop", "status": "held", "stop_price": body["stop_loss"]["stop_price"], "at": C.t, "filled_qty": "0", "legs": None}
                s.orders[l["id"]] = l; o["legs"] = [l]
            return 200, dict(o)
        if u.startswith("/orders?status=all"): return 200, json.loads(json.dumps(list(s.orders.values())))
        if u.startswith("/orders?"): return 200, [dict(o) for o in s.orders.values() if o["status"] in ("new", "accepted", "pending_cancel")]
        oid = u.split("/orders/")[1].split("?")[0]; o = s.orders[oid]
        if method == "DELETE":
            if o["status"] in ("filled", "canceled"): return 422, {"message": "order is already in \"%s\" state" % o["status"]}
            if o["status"] == "pending_cancel": return 422, {"message": "order is already in \"pending_cancel\" state"}
            o["status"] = "canceled" if not s.cancel_delay else "pending_cancel"; o["cx"] = C.t + s.cancel_delay; s.say("CANCEL %s %s" % (oid[:8], o["type"]))
            for l in o.get("legs") or []: l["status"] = "canceled"
            return 204, {}
        if method == "PATCH":
            o["stop_price"] = body["stop_price"]; return 200, dict(o)
        return 200, json.loads(json.dumps(o))
    # ---- market data through desk_data._get, so the real fetch code runs
    def get(s, url, headers):
        s.advance(s.latency)
        q = dict(urllib.parse.parse_qsl(url.split("?", 1)[1]))
        if s.datafault:
            r = s.datafault(q)
            if r: 
                raise core.DeskError(r)
        syms = q["symbols"].split(","); st, en = q["start"], q["end"]
        if q["timeframe"] == "1Day":
            if en[:10] >= s.day.isoformat(): raise core.DeskError("%s answered HTTP 403" % url.split("?")[0])
            return {"bars": {"QQQ": [{"t": d.date.isoformat() + "T05:00:00Z", "o": d.o[0], "h": d.h.max(), "l": d.l.min(), "c": d.c[-1], "v": 1} for d in near(s.day) if st[:10] <= d.date.isoformat() <= en[:10]]}}
        if st[:10] == s.day.isoformat():
            out = {}
            for y in syms:
                rows, t0 = [], ts(s.day, "09:30:00")
                k = 0
                while t0 + 60 * k + 60 + s.barlag <= C.t and k < 390:
                    a = t0 + 60 * k
                    if (y, k) not in s.missing:
                        P = [s.px(a + i) for i in range(0, 60, 5)] + [s.px(a + 59.9)]
                        rows.append({"t": dt.datetime.fromtimestamp(a, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "o": P[0], "h": max(P), "l": min(P), "c": P[-1], "v": 100})
                    k += 1
                out[y] = rows
            return {"bars": out}
        rows = []
        for d in near(s.day):
            if st[:10] <= d.date.isoformat() <= en[:10]:
                t0 = ts(d.date, "09:30:00")
                rows += [{"t": dt.datetime.fromtimestamp(t0 + 60 * k, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "o": d.o[k], "h": d.h[k], "l": d.l[k], "c": d.c[k], "v": 1} for k in range(390)]
        return {"bars": {"QQQ": rows}}
class Killed(BaseException): pass
B = None
FIXED = False
def setup(day, path, start="09:28:00", fresh=True, name="run", **kw):
    global B
    B = Broker(day, path); C.t = ts(day, start)
    for k, v in kw.items(): setattr(B, k, v)
    T._raw = B.http; data._get = B.get
    if fresh:
        shutil.rmtree(S + "/state_" + name, ignore_errors=True)
    os.makedirs(S + "/state_" + name + "/acct", exist_ok=True)
    fsl.BASE = S + "/state_" + name + "/acct"; lab.OUT = S + "/state_" + name; lab.LEDGER = lab.OUT + "/ledger.jsonl"
    if fresh:
        for p in CARDS:
            M, h = lab.load_card(p), lab.sha(p)
            lab.append({"kind": "test", "id": M.ID, "sha": h, "pass": True, "res": {"cells": {"ALL": {"n": 500, "mean": 0.0, "sd": 1.0}}, "dsr": 0.5, "trades": 1, "net": 0}})
            lab.append({"kind": "sealed", "id": M.ID, "sha": h, "pass": True, "res": {"trades": 1, "net": 0, "dsr": .5}})
            lab.append({"kind": "confirm", "id": M.ID, "sha": h, "pass": True, "by": "x", "evidence": "x"})
    reset()
    return B
def reset():
    fsl.fs._MEMO.clear(); fsl._daily_memo.clear()
def go(mode="live"):
    try: rc = fsl.run_clock(mode, "iex")
    except Killed: rc = "KILLED"; print("   *** process killed at", dt.datetime.fromtimestamp(C.t, NY).strftime("%H:%M:%S"))
    print("   => rc %s | broker net QQQ %+d at %s | open orders %s | true cash P&L if flat $%.2f" % (rc, B.pos["QQQ"], dt.datetime.fromtimestamp(C.t, NY).strftime("%H:%M:%S"),
          [(o["type"], o["side"], o["qty"], o["status"]) for o in B.orders.values() if o["status"] in ("new", "accepted", "held")], B.cash + B.pos["QQQ"] * B.px()))
    return rc
def led():
    L = json.load(open(fsl.BASE + "/ledger.json")); return L
_m = {}
def memo(mod, name):
    f = getattr(mod, name)
    def g(bars, *a):
        if len(bars) < 5000: return f(bars, *a)
        k = (name, id(bars), a)
        if k not in _m: _m[k] = (f(bars, *a), bars)
        return _m[k][0]
    setattr(mod, name, g)
memo(core, "days_in"); memo(fsl.fs.dix, "session_bars")
