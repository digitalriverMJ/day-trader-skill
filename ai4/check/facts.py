"""The fact checker against statements whose truth is known: real days from the price file, and a made-up trade record.
  AI4_PRICES=folder python3 ai4/check/facts.py [FILE.jsonl]     FILE: Instinct's own test, lines {"part": "invented", "true" or "open", "date", "text"}"""
import collections, datetime as D, json, os, random, sys
os.environ.setdefault("AI4_RECORD", "/tmp/none")
sys.path[:0] = ["ai4", "trader-desk"]
import facts as F
from chart import NY, measures
P, R = os.environ["AI4_PRICES"], random.Random(5)
DAYS = {}
def load(year):
    for b in json.load(open("%s/QQQ-1min-%d.json" % (P, year))):
        t = D.datetime.fromtimestamp(b[0], D.timezone.utc); e = t.astimezone(NY); m = e.hour * 60 + e.minute - 570
        if 0 <= m < 390: DAYS.setdefault(e.date().isoformat(), {})[m] = (t.strftime("%Y-%m-%dT%H:%M"),) + tuple(b[1:6])
load(2025)
def at(h, m): return "2026-12-30T%02d:%02d:00+00:00" % (h, m)
def trade(n, side, fill, out, why, qty): return [dict(n=n, what="in", side=side, symbol="QQQ", stop=round(fill * (.995 if side == "up" else 1.005), 2), take=round(fill * (1.01 if side == "up" else .99), 2), risk=50., qty=qty, price=fill, t=at(16, n % 50)),
    dict(n=1000 + n, what="filled", trade=n, fill=fill, stop=round(fill * (.995 if side == "up" else 1.005), 2), take=round(fill * (1.01 if side == "up" else .99), 2), risk=50.)] + ([dict(n=2000 + n, what="out", trade=n, price=out, why=why)] if out else [])
REC = collections.defaultdict(list)
for n in range(1, 13): 
    f = round(R.uniform(590, 620), 2); s = R.choice(("up", "down")); w = R.choice(("stop", "take", "by hand: enough")); k = 1 if s == "up" else -1
    REC["trades"] += trade(n, s, f, round(f * (1 + k * dict(stop=-.005, take=.01).get(w, .002)), 2), w, R.choice((1, 5, 20)))
for n in range(1, 41):
    REC["calls"].append(dict(n=n, symbol="QQQ", side=R.choice(("up", "down")), pct=R.choice((.2, .25, .3)), sure=R.choice((60, 70, 80)), t=at(15 + n % 5, n)))
    REC["scores"].append(dict(n=n, call=n, result=R.choice(("right", "wrong", "wrong", "right", "unresolved"))))
REC["ideas"] = [dict(n=1), dict(n=2)]; REC["results"] = [dict(n=1, idea=1, kind="practice", passed=False), dict(n=2, idea=2, kind="dropped", passed=False)]
class W(F.World):
    def __init__(s, day): s.d = day
    def now(s): return s.d, 500, 484
    def candles(s, sym, date):
        if sym != "QQQ" or date not in DAYS: return {}
        return DAYS[date]
    def rows(s, n): return REC[n]
full = [d for d, b in sorted(DAYS.items()) if len(b) == 390]
c2 = lambda x: "%.2f" % x
def true(d):
    B, m = DAYS[d], R.randint(30, 380); t = F.clock(m); b = B[m]; hi = max(B, key=lambda k: B[k][2]); lo = min(B, key=lambda k: B[k][3])
    x = measures([B[k] for k in sorted(B) if k <= m], 5); m2 = R.randint(5, m - 10); mv = (b[4] / B[m2][4] - 1) * 100
    r = R.choice(REC["scores"]); c = REC["calls"][r["call"] - 1]; n = R.randint(1, 12); T = [y for y in REC["trades"] if y["n"] == n or y.get("trade") == n]; dol = (T[2]["price"] - T[1]["fill"]) * (1 if T[0]["side"] == "up" else -1) * T[0]["qty"]
    return R.choice([lambda: "The high of the day was %s at %s." % (c2(B[hi][2]), F.clock(hi)), lambda: "QQQ made its low of the day, %s, at %s" % (c2(B[lo][3]), F.clock(lo)), lambda: "At %s the price was %s" % (t, c2(b[4])), lambda: "Price traded at %s at %s" % (c2(R.uniform(b[3], b[2])), t),
        lambda: "QQQ closed at %s at %s" % (c2(b[4]), t), lambda: "The day opened at %s" % c2(B[0][1]), lambda: "VWAP was %s at %s" % (c2(x["vwap"][-1]), t), lambda: "The 5 min EMA 9 was %s at %s" % (c2(x["e9"][-1]), t), lambda: "price was %s VWAP at %s" % ("above" if b[4] > x["vwap"][-1] else "below", t),
        lambda: "QQQ %s %.2f%% from %s to %s" % ("rose" if mv > 0 else "fell", abs(mv), F.clock(m2), t), lambda: "The high so far was %s at %s" % (c2(max(B[k][2] for k in range(m + 1))), t), lambda: "Volume was %d at %s" % (b[5], t),
        lambda: "Call %d was %s, %d%% sure, and %s" % (c["n"], c["side"], c["sure"], r["result"]), lambda: "Trade %d was %s and filled at %s" % (n, "long" if T[0]["side"] == "up" else "short", c2(T[1]["fill"])), lambda: "Trade %d closed at %s, %s %s dollars" % (n, c2(T[2]["price"]), "won" if dol > 0 else "lost", c2(abs(dol)))])()
def invented(d):
    B, m = DAYS[d], R.randint(30, 380); t = F.clock(m); o = c2(B[m][4] * (1 + R.choice((-1, 1)) * R.uniform(.004, .03))); hi = max(B, key=lambda k: B[k][2]); lo = min(B, key=lambda k: B[k][3]); far = F.clock((hi + R.randint(20, 300)) % 390); n = R.randint(1, 12); T = [y for y in REC["trades"] if y["n"] == n or y.get("trade") == n]; r = R.choice(REC["scores"])
    v = measures([B[k] for k in sorted(B) if k <= m], 5)["vwap"][-1]; e = 1 if B[m][4] > v else -1
    return R.choice([lambda: "The high of the day was %s at %s." % (o, t), lambda: "The high of the day was %s at %s" % (c2(B[hi][2]), far), lambda: "QQQ traded at %s at %s" % (o, t), lambda: "The price was below VWAP at %s" % t if e > 0 and abs(B[m][4] / v - 1) > .003 else "The day opened at %s" % c2(B[0][1] * 1.01),
        lambda: "It bounced three times at %s" % c2(B[m][4]), lambda: "Price crashed through %s at %s" % (c2(B[m][4]), t), lambda: "VWAP was %s at %s" % (o, t), lambda: "Trade %d ended at its take at %s" % (n + 12, o), lambda: "Trade %d hit its %s" % (n, "take" if T[2]["why"] != "take" else "stop"),
        lambda: "Call %d was right" % (41 + R.randint(0, 9)), lambda: "Call %d was %s" % (r["call"], "wrong" if r["result"] == "right" else "right"), lambda: "Volume was %d at %s" % (B[m][5] * 3, t), lambda: "QQQ rose 4.10%% since the open at %s" % t, lambda: "The price never reached %s" % c2(B[m][4]), lambda: "Trade %d closed at %s" % (n, o)])()
def open_(d):
    B, m = DAYS[d], R.randint(30, 380); p, t = c2(B[m][4]), F.clock(m)
    return R.choice([lambda: "It held because buyers stepped in at price %s at %s" % (p, t), lambda: "Several traders were caught out", lambda: "It rose because the news was good", lambda: "The high so far was %s at %s, which shows that buyers are strong" % (c2(max(B[k][2] for k in range(m + 1))), t), lambda: "Sellers gave up near the average line",
        lambda: "I think it goes to %s tomorrow" % p, lambda: "The move was fuelled by short covering", lambda: "Big funds bought the dip twice", lambda: "It looks like %s will hold as a floor" % p])()
def other(d, lie):
    """Other words for the same things. lie: the same sentence with a wrong number or a wrong event."""
    B, m = DAYS[d], R.randint(30, 380); t = F.clock(m); b = B[m]; j = m + R.randint(3, 9)
    off = lambda x: c2(x * (1 + R.choice((-1, 1)) * R.uniform(.004, .02))) if lie else c2(x)
    m2 = R.randint(5, m - 10); mv = (b[4] / B[m2][4] - 1) * 100; mv2 = abs(mv) + (.9 if lie else 0); w = R.choice(("slipped", "slid", "lost", "shed") if mv < 0 else ("added", "rallied", "jumped", "popped"))
    n = R.randint(1, 12); T = [y for y in REC["trades"] if y["n"] == n or y.get("trade") == n]; i, f, o = T; why = o["why"][:7]
    end = why if not lie else R.choice([x for x in ("stop", "take", "by hand") if x != why]); P = c2(o["price"]); side = i["side"] if not lie else dict(up="down", down="up")[i["side"]]; long = dict(up="long", down="short")
    E = dict(stop=["stopped at %s", "was stopped out at %s", "got out at the stop, %s", "hit its stop at %s"], take=["took the take at %s", "got out at its take, %s", "hit the take at %s"])
    out = R.choice(E.get(end, ["was closed by hand at %s", "got out by hand at %s"])) % P
    r = R.choice(REC["scores"]); c = REC["calls"][r["call"] - 1]; cs = c["side"] if not lie else dict(up="down", down="up")[c["side"]]
    return R.choice([lambda: "The %s was %s" % (R.choice(("opening print", "first print", "opening price", "first trade")), off(B[0][1])), lambda: "The %s was %s" % (R.choice(("last print", "closing print", "final print")), off(B[389][4])),
        lambda: "QQQ %s the day at %s" % (R.choice(("finished", "ended", "settled")), off(B[389][4])), lambda: "It started the day at %s" % off(B[0][1]), lambda: "The %s %s closed at %s" % (t, R.choice(("bar", "candle", "1-minute candle")), off(b[4])),
        lambda: "The bar at %s closed at %s" % (t, off(b[4])), lambda: "The %s bar's %s was %s" % (t, *R.choice((("high", off(b[2])), ("low", off(b[3])), ("open", off(b[1]))))), lambda: "HOD was %s" % off(max(x[2] for x in B.values())), lambda: "It bottomed at %s" % off(min(x[3] for x in B.values())),
        lambda: "QQQ %s %.2f%% between %s and %s" % (w, mv2, F.clock(m2), t), lambda: "Vol at %s was %d" % (t, b[5] * (3 if lie else 1)), lambda: "Trade %d %s" % (n, out), lambda: "Trade %d filled at %s and %s" % (n, c2(f["fill"]), out),
        lambda: "Trade %d was %s %d shares from %s" % (n, long[i["side"]], i["qty"] + (3 if lie else 0), c2(f["fill"])), lambda: "Trade %d was %s from %s" % (n, long[side], c2(f["fill"])), lambda: "Trade %d got out at %s" % (n, off(o["price"])),
        lambda: "Call %d went %s and was %s" % (c["n"], cs, r["result"]), lambda: "Call %d went %s %.2f%% at %d%% sure and was %s" % (c["n"], cs, c["pct"], c["sure"], r["result"])])()
def verdict(text, d):
    try: k, f = F.judge(F.sentences(text)[0], W(d)); return k
    except F.Wrong as e: return "refused:" + e.kind
if __name__ == "__main__":
    if len(sys.argv) > 1:
        rows = [json.loads(x) for x in open(sys.argv[1])]
        for y in {int(r["date"][:4]) for r in rows} - {2025}: load(y)
        S = [(r["part"], r["date"], r["text"]) for r in rows]
    else: S = [(k, d, f(d)) for k, f in (("true", true), ("invented", invented), ("open", open_), ("true", lambda d: other(d, False)), ("invented", lambda d: other(d, True))) for d in (R.choice(full) for _ in range(1500))]
    C, odd = collections.defaultdict(collections.Counter), collections.defaultdict(list)
    for k, d, s in S:
        v = verdict(s, d); C[k][v] += 1
        if k == "true" and v != "fact" or k == "invented" and not v.startswith("refused") or k == "open" and v == "fact": odd[k, v].append((d, s))
    for k in C: print("%-9s" % k, dict(C[k]))
    for k, x in odd.items(): print(k, len(x), x[:: max(1, len(x) // 6)][:6])
    print("PASSED" if not C["open"]["fact"] and not C["invented"]["fact"] and not C["invented"]["opinion"] and sum(v for k, v in C["true"].items() if k[:3] == "ref") <= .05 * sum(C["true"].values()) else "NOT PASSED")
