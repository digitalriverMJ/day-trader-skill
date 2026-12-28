"""Chart practice (Jose, 28 Dec 2026: "Build chart practice"): a real past QQQ day, candle by candle, the future hidden.
Practice only: it reads old prices, places no order and touches no card, ledger or account.

  python3 chart_practice.py new                       pick a day (2016 to 2020) and a start time; the date stays hidden
  python3 chart_practice.py look OUT.png [1|3|5]      draw the chart as it stood at this minute
  python3 chart_practice.py call buy|sell --stop P [--target P] --why ".." --wrong ".."
  python3 chart_practice.py call wait --why ".." --wrong ".."
  python3 chart_practice.py next [N]                  let N one-minute candles pass (5), stops when a trade closes
  python3 chart_practice.py stop P                    move the stop closer (never further away)
  python3 chart_practice.py exit --why ".."           close at the next candle's open
  python3 chart_practice.py finish                    end the day: the date, each trade, and how the other side did
  python3 chart_practice.py score                     all finished days

Rules: a call needs a look at this same minute first (chart first), a reason, and what would prove it wrong. A buy or
sell fills at the NEXT candle's open. Costs: 1 real cent a share each way (a target is a limit order and pays none on
the way out). A candle that touches both stop and target counts as the stop. No entry after 15:30, flat at 15:54.
Prices are multiplied by a secret number so a remembered day can't help: levels are right against each other, not in
real dollars. Days from 2021 on are never used, so the check years and the sealed years stay unseen.
The hidden day sits packed in sealed.bin. Opening it by hand is cheating, and the score is then worth nothing.
Needs matplotlib for `look` (separate venv, never a runner's own Python). Files go to trader/desk/practice (out of git)
or to CHART_PRACTICE_DIR.
"""
import argparse
import base64
import datetime as D
import json
import os
import random
import sys
import types
import urllib.parse as P
import urllib.request as U
import zlib
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
DIR = os.environ.get("CHART_PRACTICE_DIR") or os.path.join(HERE, "..", "trader", "desk", "practice")
NY = ZoneInfo("America/New_York")
FIRST, LAST = D.date(2016, 1, 4), D.date(2020, 12, 31)
LAST_ENTRY, FLAT = 360, 384                            # minutes after 09:30: 15:30 and 15:54


def die(msg):
    raise SystemExit(msg)


def hhmm(i):
    return "%02d:%02d" % divmod(570 + i, 60)


def path(name):
    return os.path.join(DIR, name)


def save(name, data):
    os.makedirs(DIR, exist_ok=True)
    tmp = path(name + ".tmp")
    with open(tmp, "wb") as f:
        f.write(data)
    os.replace(tmp, path(name))


def seal(d):
    save("sealed.bin", base64.b64encode(zlib.compress(json.dumps(d).encode())))


def unseal():
    with open(path("sealed.bin"), "rb") as f:
        return json.loads(zlib.decompress(base64.b64decode(f.read())))


def load():
    if not os.path.exists(path("game.json")):
        die("no day open: run `new`")
    with open(path("game.json")) as f:
        return json.load(f)


def put(g):
    save("game.json", json.dumps(g, indent=1).encode())


def log_rows():
    if not os.path.exists(path("log.jsonl")):
        return []
    with open(path("log.jsonl")) as f:
        return [json.loads(x) for x in f if x.strip()]


def fetch(day):
    """The day's one-minute candles 09:30 to 15:59 as [o, h, l, c, v], or None if it isn't a full session."""
    a = D.datetime.combine(day, D.time(9, 30), NY).astimezone(D.timezone.utc)
    q = dict(timeframe="1Min", limit=1000, feed="sip", adjustment="raw",
             start=a.strftime("%Y-%m-%dT%H:%M:%SZ"), end=(a + D.timedelta(minutes=389)).strftime("%Y-%m-%dT%H:%M:%SZ"))
    h = {"APCA-API-KEY-ID": os.environ.get("APCA_API_KEY_ID", "placeholder"),
         "APCA-API-SECRET-KEY": os.environ.get("APCA_API_SECRET_KEY", "placeholder")}
    r = U.Request("https://data.alpaca.markets/v2/stocks/QQQ/bars?" + P.urlencode(q), headers=h)
    bars = json.load(U.urlopen(r, timeout=20)).get("bars") or []
    if len(bars) != 390:                               # holiday, early close or a hole: take another day
        return None
    return [[b["o"], b["h"], b["l"], b["c"], b["v"]] for b in bars]


def new(rng=random):
    if os.path.exists(path("game.json")):
        die("a day is still open: `finish` it first")
    used = {r["date"] for r in log_rows()}
    for _ in range(12):
        day = FIRST + D.timedelta(days=rng.randrange((LAST - FIRST).days + 1))
        if day.weekday() > 4 or day.isoformat() in used:
            continue
        bars = fetch(day)
        if bars:
            break
    else:
        die("no full day found in 12 tries: run `new` again")
    k = rng.uniform(300, 700) / bars[0][0]
    seal({"date": day.isoformat(), "k": k, "bars": [[x * k for x in b[:4]] + [b[4]] for b in bars]})
    at = rng.randrange(30, 241)                        # 10:00 to 13:30; minute `at` is the last finished candle
    put({"at": at, "cents": .01 * k, "looked": None, "trade": None, "done": [], "calls": []})
    print("a hidden day is open, it is now %s New York time. Look first: look OUT.png" % hhmm(at + 1))


def fill_exit(t, bar, cents):
    """(price, why) if this candle closes the trade, else None. The stop goes first."""
    o, h, lo = bar[:3]
    s = t["side"]
    if (lo if s > 0 else h) * s <= t["stop"] * s:
        p = min(o * s, t["stop"] * s) * s              # opened past the stop: the worse price
        return p - s * cents, "stop"
    if t.get("target") and (h if s > 0 else lo) * s > t["target"] * s:
        return t["target"], "target"
    return None


def r_of(t, price):
    return (price - t["fill"]) * t["side"] / abs(t["fill"] - t["stop0"])


def step(g, bars):
    """One candle passes. Returns a line when something happened."""
    g["at"] += 1
    i, t, c = g["at"], g["trade"], g["cents"]
    b, say = bars[i], ""
    if t and t.get("leave"):
        return close(g, b[0] - t["side"] * c, "own exit", i)
    if t and t["fill"] is None:
        s, p = t["side"], b[0] + t["side"] * c
        if (p - t["stop"]) * s <= 0 or (t["target"] and (t["target"] - p) * s <= 0):
            g["trade"] = None
            return "%s no fill: the open %.2f was already past the stop or target" % (hhmm(i), p)
        t.update(fill=p, bar=i)
        say = "%s filled at %.2f, stop %.2f" % (hhmm(i), p, t["stop"])
    if t:
        x = fill_exit(t, b, c)
        if x or i >= FLAT:
            p, why = x or (b[0] - t["side"] * c, "15:54 flat")
            return (say + "\n" if say else "") + close(g, p, why, i)
    return say


def close(g, price, why, i):
    t = g["trade"]
    t.update(exit=price, exit_bar=i, exit_why=why, r=round(r_of(t, price), 3))
    t.pop("leave", None)
    g["done"].append(t)
    g["trade"] = None
    return "%s closed at %.2f (%s): %+.2f R" % (hhmm(i), price, why, t["r"])


def planned(t, bars, cents, side):
    """R if the trade had been left alone from the same open with the same distances, on this side."""
    o = bars[t["bar"]][0]
    fill = o + side * cents
    d, x = abs(t["fill"] - t["stop0"]), abs(t["target"] - t["fill"]) if t["target"] else None
    u = dict(side=side, fill=fill, stop0=fill - side * d, stop=fill - side * d, target=fill + side * x if x else None)
    for i in range(t["bar"], FLAT + 1):
        e = fill_exit(u, bars[i], cents)
        if e:
            return r_of(u, e[0])
    return r_of(u, bars[FLAT][0] - side * cents)


def look(g, out, size):
    import live_chart as lc
    at = g["at"]                                       # the date below is made up, only the clock is real
    base = D.datetime(2000, 1, 3, 9, 30, tzinfo=NY).astimezone(D.timezone.utc)
    seen = unseal()["bars"][:at + 1]                   # nothing after this minute leaves this function
    B = [((base + D.timedelta(minutes=i)).strftime("%Y-%m-%dT%H:%M"),) + tuple(b) for i, b in enumerate(seen)]
    now = base + D.timedelta(minutes=at + 1)

    class Clock(D.datetime):
        @classmethod
        def now(cls, tz=None):
            return now

    lc.candles = lambda sym, minutes, now=None: (B, "9999")
    lc.D = types.SimpleNamespace(datetime=Clock, timezone=D.timezone, timedelta=D.timedelta)
    lc.draw_all(out, "PRACTICE", size)
    g["looked"] = at
    put(g)


def call(g, a):
    if g["looked"] != g["at"]:
        die("chart first: `look` at this minute before you call")
    if not a.why.strip() or not a.wrong.strip():
        die("a call needs --why and --wrong")
    row = dict(at=hhmm(g["at"] + 1), do=a.do, why=a.why, wrong=a.wrong)
    if a.do != "wait":
        s, last = (1 if a.do == "buy" else -1), unseal()["bars"][g["at"]][3]
        if g["trade"]:
            die("a trade is already open")
        if g["at"] + 1 > LAST_ENTRY:
            die("no entry after 15:30")
        if a.stop is None or (last - a.stop) * s <= 0:
            die("a %s needs a stop on the losing side of %.2f" % (a.do, last))
        if a.target is not None and (a.target - last) * s <= 0:
            die("the target is on the wrong side of %.2f" % last)
        g["trade"] = dict(side=s, stop=a.stop, stop0=a.stop, target=a.target, fill=None, call=len(g["calls"]))
        row.update(stop=a.stop, target=a.target)
    g["calls"].append(row)
    put(g)
    print("%s %s written down. Now: next" % (row["at"], a.do))


def go(g, n):
    if not g["calls"]:
        die("make a call first (buy, sell or wait)")
    bars = unseal()["bars"]
    for _ in range(max(1, n)):
        if g["at"] >= FLAT:
            print("15:54, the day is over: finish")
            break
        had = g["trade"]
        s = step(g, bars)
        if s:
            print(s)
        if had and not g["trade"]:
            break
    put(g)
    t = g["trade"]
    print("%s, last price %.2f%s" % (hhmm(g["at"] + 1), bars[g["at"]][3],
          ", open trade %+.2f R" % r_of(t, bars[g["at"]][3]) if t and t["fill"] else ", no open trade"))


def move(g, p):
    t = g["trade"]
    if not t or t["fill"] is None:
        die("no filled trade")
    last = unseal()["bars"][g["at"]][3]
    if (p - t["stop"]) * t["side"] <= 0 or (last - p) * t["side"] <= 0:
        die("the stop only moves closer, and stays on the losing side of %.2f" % last)
    t["stop"] = p
    put(g)
    print("stop now %.2f" % p)


def leave(g, why):
    t = g["trade"]
    if not t or t["fill"] is None:
        die("no filled trade")
    if not why.strip():
        die("an exit needs --why")
    t.update(leave=True, own_why=why)
    put(g)
    print("closing at the next open. Now: next 1")


def finish(g):
    if g["trade"]:
        die("a trade is still open: `exit` it, or `next` until it closes")
    d = unseal()
    for t in g["done"]:
        t["plan_r"] = round(planned(t, d["bars"], g["cents"], t["side"]), 3)
        t["other_r"] = round(planned(t, d["bars"], g["cents"], -t["side"]), 3)
    row = dict(date=d["date"], calls=g["calls"], trades=g["done"], ended=hhmm(g["at"] + 1))
    with open(path("log.jsonl"), "a") as f:
        f.write(json.dumps(row) + "\n")
    os.remove(path("game.json"))
    os.remove(path("sealed.bin"))
    print("the day was %s, %d calls, %d trades" % (d["date"], len(g["calls"]), len(g["done"])))
    for t in g["done"]:
        print("%s at %s: %+.2f R (%s). Left alone %+.2f R, the other side %+.2f R" % (
            "buy" if t["side"] > 0 else "sell", hhmm(t["bar"]), t["r"], t["exit_why"], t["plan_r"], t["other_r"]))


def score():
    rows = log_rows()
    T = [t for r in rows for t in r["trades"]]
    waits = sum(c["do"] == "wait" for r in rows for c in r["calls"])
    print("%d days, %d trades, %d waits" % (len(rows), len(T), waits))
    if not T:
        return
    n = len(T)
    r, plan, other = (sum(t[k] for t in T) / n for k in ("r", "plan_r", "other_r"))
    print("won %d of %d, average %+.2f R a trade" % (sum(t["r"] > 0 for t in T), n, r))
    print("direction: %+.2f R better than a coin flip at the same moments" % (plan - (plan + other) / 2))
    print("own exits and moved stops: %+.2f R against leaving the trade alone" % (r - plan))
    if n < 30:
        print("under 30 trades: too few to judge")


def main(argv=None):
    p = argparse.ArgumentParser(description="Practice on a hidden past day. No orders.")
    s = p.add_subparsers(dest="cmd", required=True)
    s.add_parser("new")
    q = s.add_parser("look")
    q.add_argument("out"), q.add_argument("size", nargs="?", type=int, choices=(1, 3, 5), default=1)
    q = s.add_parser("call")
    q.add_argument("do", choices=("buy", "sell", "wait"))
    q.add_argument("--stop", type=float), q.add_argument("--target", type=float)
    q.add_argument("--why", required=True), q.add_argument("--wrong", required=True)
    s.add_parser("next").add_argument("n", nargs="?", type=int, default=5)
    s.add_parser("stop").add_argument("price", type=float)
    s.add_parser("exit").add_argument("--why", required=True)
    s.add_parser("finish"), s.add_parser("score")
    a = p.parse_args(argv)
    if a.cmd == "new":
        return new()
    if a.cmd == "score":
        return score()
    g = load()
    {"look": lambda: look(g, a.out, a.size), "call": lambda: call(g, a), "next": lambda: go(g, a.n),
     "stop": lambda: move(g, a.price), "exit": lambda: leave(g, a.why), "finish": lambda: finish(g)}[a.cmd]()


if __name__ == "__main__":
    sys.path.insert(0, HERE)
    main()
