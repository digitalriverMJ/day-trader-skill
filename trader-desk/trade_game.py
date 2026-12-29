#!/usr/bin/env python3
"""LEVEL 5: decide, then manage. An old QQQ day opens a few 5-minute candles at a time. Practice only: old prices, no orders.

  trade_game.py new OUT.png                                          a day opens, stopped somewhere in the middle
  trade_game.py wait OUT.png --why ".." [--candles 1-6] [--above P] [--below P]
                                                                     uncover more; stops early on a CLOSE past P
  trade_game.py buy|short OUT.png --stop P --target P --why ".."     filled at the next candle's open, costs in
  In the trade, each uncovers more candles (3 unless --candles):
  trade_game.py hold OUT.png --why ".."
  trade_game.py move OUT.png [--stop P] [--target P] --why ".."      the stop only ever moves closer, never away
  trade_game.py out OUT.png --why ".."                               out at the next open
  trade_game.py pass OUT.png --why ".."                              no trade on this day, close the chart
  trade_game.py score

One trade a day at most, no entry after 15:30, out at 15:50. If one candle touches both the stop and the target, the stop
counts. An entry is cancelled if at the real open the target is nearer than the stop (too late). Dashed lines are
yesterday's high and low, dotted is yesterday's close.

THE DECISION is marked by what could be known then, never by how it ended. An entry needs all three:
  side    with the trend of the last 30 candles (chart_game's own rules: up means buy, down means short); in a box the
          entry price itself (the real next open) must be in the outer third, trading towards the inside: short in the top
          third, buy in the bottom third of the last 30 closed candles. A box named up to 5 candles ago still counts if
          no candle has closed past its edges since and no trend has started; in choppy, swing or unclear no entry
  stop    behind a real turn: a swing point, or the low (high) of the last 6 candles, lies between the entry and the stop,
          and the stop is at least 1 usual candle away
  room    the target is 1.5 times the risk or more at the real entry
Saying WAIT to everything does not pass: score shows on how many clear trend days you traded.
MANAGING is measured against leaving it alone: the same entry with its first stop and target untouched.
The result in R (1R = the first risk) is luck on one day. Prices are times a hidden number, days are 2016 to 2022, and the
hidden day sits packed in sealed5.bin: opening it is cheating. Needs matplotlib. Same folder as chart_game.py.
"""
import argparse
import base64
import json
import os
import random
import statistics as S
import zlib

import chart_game as g

LAST_ENTRY, FLAT, COST = 72, 76, .01     # the 15:30 candle, the 15:50 candle, dollars a share each way at real prices
SEALED = "sealed5.bin"


def load():
    if not os.path.exists(g.path(SEALED)):
        g.die("no day open: run `new`")
    with open(g.path(SEALED)) as f:
        return json.loads(zlib.decompress(base64.b64decode(f.read())))


def keep(d):
    g.save(SEALED, base64.b64encode(zlib.compress(json.dumps(d).encode())).decode())


def yesterday(day):
    y, m = int(day[:4]), int(day[5:7])
    old = [x for x in g.month(y, m).items() if x[0] < day]
    if not old and (y, m) != (2016, 1):
        old = list(g.month(y - (m == 1), (m - 2) % 12 + 1).items())
    return max(old) if old else None


def find(want, rng, used):
    for _ in range(60):
        days = g.month(rng.randrange(2016, 2023), rng.randrange(1, 13))
        ok = [d for d in days if g.allowed(d) and d not in used]
        rng.shuffle(ok)
        for day in ok:
            ends = [e for e in range(g.N, 61) if g.sure(days[day][e - g.N:e]) == want]
            old = yesterday(day) if ends else None
            if old and g.allowed(old[0]):
                return day, rng.choice(ends), days[day], old[1]
    g.die("no such day found: run it again")


def new(out, rng=random):
    if os.path.exists(g.path(SEALED)):
        g.die("a day is still open: finish it or `pass`")
    used = g.used_days() | {r["day"] for r in g.rows("trade_log.jsonl")}
    want = rng.choices(("up", "down", "box", "choppy"), (35, 35, 15, 15))[0]
    day, e, bars, old = find(want, rng, used)
    k = rng.uniform(100, 400) / bars[0][0]
    d = dict(day=day, now=e, kind=want, k=k, bars=g.scaled(bars, k), cost=COST * k, trade=None, notes=[],
             old=[max(b[1] for b in old) * k, min(b[2] for b in old) * k, old[-1][3] * k])
    keep(d)
    draw(out, d)
    print("a day is open at %s. LOOK at %s, then: wait, buy, short or pass" % (g.clock(e), out))


def draw(out, d, title=""):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    bars, t = d["bars"][:d["now"]], d["trade"]
    fig, (a, v) = plt.subplots(2, 1, figsize=(12, 7.5), gridspec_kw={"height_ratios": [4, 1]}, sharex=True)
    use = S.median(b[1] - b[2] for b in bars[-g.N:])
    for i, b in enumerate(bars):
        c = "#1a9850" if b[3] >= b[0] else "#d73027"
        a.plot([i, i], [b[2], b[1]], color=c, lw=1)
        a.bar(i, max(abs(b[3] - b[0]), use * .03), bottom=min(b[0], b[3]), color=c, width=.7)
        v.bar(i, b[4], color=c, width=.7)
    lo, hi = a.get_ylim()
    for p, s in zip(d["old"], ("--", "--", ":")):
        if lo - 3 * use < p < hi + 3 * use:
            a.axhline(p, color="navy", lw=1, ls=s)
    if t:
        for p, c, s in ((t["entry"], "black", "entry"), (t["stop"], "#d73027", "stop"), (t["target"], "#1a9850", "target")):
            a.axhline(p, color=c, lw=1.3)
            a.text(0, p, "%s %.2f" % (s, p), color=c, va="bottom", fontsize=9)
    ticks = list(range(0, len(bars), 6))
    v.set_xticks(ticks, [g.clock(i) for i in ticks])
    v.set_yticks([])
    v.set_xlim(-1, len(bars) + 3)
    for x in (a, v):
        x.grid(alpha=.3)
    a.yaxis.tick_right()
    a.locator_params(axis="y", nbins=18)
    a.set_title("%snow %s, last %.2f, usual candle %.2f" % (title, g.clock(d["now"]), bars[-1][3], use))
    fig.tight_layout()
    fig.savefig(out, dpi=90)
    plt.close(fig)


def at_edge(bars, s, entry):
    """Is this entry in the outer third of a box? The box may have been named up to 5 candles ago, if no candle has closed
    past its edges since: price reaching an edge moves the end away from the start, and that alone doesn't end a box."""
    for back in range(6):
        seen = bars[len(bars) - back - g.N:len(bars) - back]
        if len(seen) < g.N:
            return False
        kind, f = g.label(seen)
        if kind == "box" and all(f["bottom"] <= b[3] <= f["top"] for b in bars[len(bars) - back:]):
            place = (entry - f["bottom"]) / (f["top"] - f["bottom"])
            return 0 <= place <= 1 / 3 if s > 0 else 2 / 3 <= place <= 1
    return False


def judge(bars, side, entry, stop, target):
    """The three marks, from candles closed before the entry."""
    s = 1 if side == "buy" else -1
    seen = bars[-g.N:]
    kind, f = g.label(seen)
    use, risk = f["usual"], (entry - stop) * s
    good = kind == ("up" if s > 0 else "down") or kind not in ("up", "down") and at_edge(bars, s, entry)
    turns = [p for _, p, x in f["swings"] if x == ("L" if s > 0 else "H")]
    turns.append(min(b[2] for b in seen[-6:]) if s > 0 else max(b[1] for b in seen[-6:]))
    return dict(side=bool(good), stop=risk >= use and any((entry - p) * s >= 0 and (p - stop) * s >= 0 for p in turns),
                room=(target - entry) * s >= 1.5 * risk), kind or "unclear"


def leave(bars, i, side, stop, target, cost):
    """(price, reason) if this candle ends the trade, else None. The stop goes first."""
    s, b = 1 if side == "buy" else -1, bars[i]
    if i >= FLAT:
        return b[0] - s * cost, "15:50"
    if (b[0] - stop) * s <= 0:
        return b[0] - s * cost, "stop, jumped past"
    if (b[2 if s > 0 else 1] - stop) * s <= 0:
        return stop - s * cost, "stop"
    if (b[1 if s > 0 else 2] - target) * s >= 0:
        return (max(b[0], target) if s > 0 else min(b[0], target)) - s * cost, "target"
    return None


def alone(d):
    """R of the same entry with its first stop and target left untouched."""
    t = d["trade"]
    for i in range(t["at"], len(d["bars"])):
        x = leave(d["bars"], i, t["side"], t["stop0"], t["target0"], d["cost"])
        if x:
            return (x[0] - t["entry"]) * (1 if t["side"] == "buy" else -1) / t["risk"]
    return 0.0


def finish(d, out, price=None, reason="no trade"):
    t = d["trade"]
    row = dict(day=d["day"], kind=d["kind"], notes=d["notes"], traded=bool(t), end=reason)
    if t:
        s = 1 if t["side"] == "buy" else -1
        r, same = (price - t["entry"]) * s / t["risk"], alone(d)
        row.update(side=t["side"], seen=t["kind"], marks=t["marks"], r=round(r, 2), alone=round(same, 2),
                   usd=round(r * t["usd"]))
        print("OUT at %.2f (%s): %+.2fR, about $%+.0f. Left alone it was %+.2fR." % (price, reason, r, r * t["usd"], same))
        print("DECISION: " + ", ".join("%s %s" % (x, "ok" if y else "WRONG") for x, y in t["marks"].items())
              + ". The last 30 candles were %s at the entry." % t["kind"])
    else:
        print("NO TRADE. The day opened as %s." % d["kind"] + (
            " A clear trend, so say what kept you out." if d["kind"] in ("up", "down") else " Staying out was right."
            if d["kind"] == "choppy" else ""))
    g.add("trade_log.jsonl", row)
    os.remove(g.path(SEALED))
    d["now"] = min(len(d["bars"]), max(d["now"], FLAT))
    draw(out, d, "THE WHOLE DAY %s, " % d["day"])
    print("the whole day is in %s" % out)


def uncover(d, out, n, above=None, below=None):
    for _ in range(n):
        i, t = d["now"], d["trade"]
        b = d["bars"][i]
        d["now"] += 1
        print("  %s  O %.2f H %.2f L %.2f C %.2f" % ((g.clock(i),) + tuple(b[:4])))
        if t:
            x = leave(d["bars"], i, t["side"], t["stop"], t["target"], d["cost"])
            if x:
                return finish(d, out, *x)
        elif d["now"] > LAST_ENTRY:
            return finish(d, out, reason="15:30 passed")
        if above is not None and b[3] > above or below is not None and b[3] < below:
            print("  CLOSED past your price")
            break
    keep(d)
    draw(out, d)
    print("now %s: LOOK at %s" % (g.clock(d["now"]), out))


def act(cmd, out, why, stop=None, target=None, candles=3, above=None, below=None):
    if not (why or "").strip():
        g.die("say why in one line: --why")
    if not 1 <= candles <= 6:
        g.die("--candles is 1 to 6")
    d = load()
    t, i = d["trade"], d["now"]
    if (cmd in ("wait", "buy", "short", "pass")) == bool(t):
        g.die("in a trade: hold, move or out. Not in one: wait, buy, short or pass")
    note = "%s %s: %s" % (g.clock(i), cmd, why)
    if cmd in ("buy", "short"):
        if stop is None or target is None:
            g.die("an entry needs --stop and --target")
        s = 1 if cmd == "buy" else -1
        last = d["bars"][i - 1][3]
        if not (stop - last) * s < 0 < (target - last) * s:
            g.die("the stop or the target is on the wrong side of the price")
        entry = d["bars"][i][0] + s * d["cost"]
        risk, reward = (entry - stop) * s, (target - entry) * s
        d["notes"].append(note)
        if risk <= 0 or reward < risk:
            print("CANCELLED, too late: at the real open %.2f the target is nearer than the stop" % entry)
            return uncover(d, out, 1)
        marks, kind = judge(d["bars"][:i], cmd, entry, stop, target)
        usd = min(100.0, 50000 * risk / entry)          # rule 22: half the account at most
        d["trade"] = dict(side=cmd, at=i, entry=entry, stop=stop, target=target, stop0=stop, target0=target, risk=risk,
                          marks=marks, kind=kind, usd=usd)
        print("IN at %.2f, risk %.2f a share, target %.1f times that, about $%.0f at the stop" % (
            entry, risk, reward / risk, usd))
        return uncover(d, out, candles)
    if cmd == "move":
        s = 1 if t["side"] == "buy" else -1
        last = d["bars"][i - 1][3]
        if stop is None and target is None:
            g.die("move what? --stop P or --target P")
        if stop is not None and ((stop - t["stop"]) * s < 0 or (last - stop) * s <= 0):
            g.die("the stop only moves closer, and must stay behind the price")
        if target is not None and (target - last) * s <= 0:
            g.die("the target must be ahead of the price: use `out` to leave now")
        t["stop"], t["target"] = stop if stop is not None else t["stop"], target if target is not None else t["target"]
    d["notes"].append(note)
    if cmd == "pass":
        return finish(d, out)
    if cmd == "out":
        s = 1 if t["side"] == "buy" else -1
        d["now"] += 1
        return finish(d, out, d["bars"][i][0] - s * d["cost"], "your exit")
    uncover(d, out, candles, above, below)


def score():
    q = g.rows("trade_log.jsonl")
    tr = [r for r in q if r["traded"]]
    clear = [r for r in q if r["kind"] in ("up", "down")]
    good = sum(all(r["marks"].values()) for r in tr)
    print("%d days, %d trades (%d buys, %d shorts)" % (len(q), len(tr), sum(r["side"] == "buy" for r in tr),
                                                       sum(r["side"] == "short" for r in tr)))
    print("DECISION: %d of %d entries right on all three" % (good, len(tr)) + "".join(
        ", %s %d" % (x, sum(r["marks"][x] for r in tr)) for x in ("side", "stop", "room")))
    print("clear trend days: traded %d of %d. Choppy days: stayed out of %d of %d" % (
        sum(r["traded"] for r in clear), len(clear), sum(r["kind"] == "choppy" and not r["traded"] for r in q),
        sum(r["kind"] == "choppy" for r in q)))
    if tr:
        a, b = sum(r["r"] for r in tr), sum(r["alone"] for r in tr)
        print("RESULT, mostly luck on so few: %+.2fR in all. Left alone: %+.2fR. Your managing %s %.2fR" % (
            a, b, "added" if a >= b else "cost", abs(a - b)))


def main(argv=None):
    p = argparse.ArgumentParser(description="Decide and manage on an old day. No orders.")
    s = p.add_subparsers(dest="cmd", required=True)
    s.add_parser("new").add_argument("out")
    s.add_parser("score")
    for c in ("wait", "buy", "short", "hold", "move", "out", "pass"):
        a = s.add_parser(c)
        a.add_argument("picture")
        a.add_argument("--why", required=True)
        a.add_argument("--candles", type=int, default=3)
        if c in ("buy", "short", "move"):
            a.add_argument("--stop", type=float)
            a.add_argument("--target", type=float)
        if c == "wait":
            a.add_argument("--above", type=float)
            a.add_argument("--below", type=float)
    a = p.parse_args(argv)
    if a.cmd == "new":
        new(a.out)
    elif a.cmd == "score":
        score()
    else:
        act(a.cmd, a.picture, a.why, getattr(a, "stop", None), getattr(a, "target", None), a.candles,
            getattr(a, "above", None), getattr(a, "below", None))


if __name__ == "__main__":
    main()
