"""Batch 84: two-year test of the TQQQ floors-and-ceilings paper cards (tqqq_levels.py).

Rules fixed BEFORE this run (10 Dec 2026 evening; Jose: "go ahead with the TQQQ test").
They are the live cards' rules from tqqq_levels.py, unchanged, imported from that file:
  v1  (v-tqqq-levels-v1)               LONG at floors.
  S2  (v-tqqq-strong-ceilings-short-v2) SHORT at STRONG ceilings (confluence within 0.15%
       of another level, or a second test of the day's high set at least 10 minutes earlier).
Levels: prior day high, close, low; today's open; opening range 09:30-09:44 high and low
(from 09:45); today's VWAP up to the bar before. Touch, close and previous-bar conditions,
stop 0.50% beyond the level, target the nearest level at least 1.5R away else 2R: exactly
floor_touch / ceiling_entry / plan / plan_short / levels_at from tqqq_levels.py.
Backtest mechanics (the only parts not in the live script):
  Data      TQQQ 1-minute SIP bars, split-adjusted, regular session 09:30-15:59 only.
            (Live runs on IEX bars, so levels and VWAP differ a little.) Prior day high, low
            and close come from the prior regular session's 1-minute bars.
  Signal    a completed bar from 10:00 to 15:30 (the live window).
  Entry     300 shares at the NEXT bar's open; skipped if that open is already at or
            beyond the stop or the target (the live script skips the same way).
  Exit      bracket: stop or target on later bars; if one bar reaches both, the stop counts;
            a bar opening beyond the stop fills at its open. Flat at the 15:54 bar's open.
  Limits    one position at a time per card, at most 3 entries a day per card, no new entry
            within 10 minutes after an exit. The account-level $750 limit is not modelled.
  Costs     1 cent a share each side; 2 cents a side as a check.
  Lines     v1 alone, S2 alone, and BOTH (one TQQQ position at a time across the two cards,
            first signal wins), as run live.
Sample: signal days 2024-12-03 to 2026-12-02; Y1 to 2025-12-02, Y2 after.
Gates (all needed, per line): G1 t >= 2 at 1 cent; G2 both years positive; G3 positive at
2 cents. No 2016-2024 check in this batch (data not loaded). A pass is a candidate only.
Output: trader/research/batch84_out.txt (outside git).
"""
import datetime as dt
import json
import math
import os
import sys
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tqqq_levels as T  # noqa: E402

NY = ZoneInfo("America/New_York")
DATA = os.environ.get("TQQQ_DATA", "/tmp/tqqq")
OUT = os.path.join(os.path.dirname(HERE), "trader", "research", "batch84_out.txt")
QTY = T.QTY
START, Y1END, END = "2024-12-03", "2025-12-02", "2026-12-02"


def load_days():
    days = {}
    for y in (2024, 2025, 2026):
        p = os.path.join(DATA, "TQQQ-1min-%d.json" % y)
        for t, o, h, l, c, v, _vw in json.load(open(p)):
            ny = dt.datetime.fromtimestamp(t, NY)
            hm = ny.strftime("%H:%M")
            if "09:30" <= hm <= "15:59":
                days.setdefault(ny.date().isoformat(), []).append(
                    {"o": o, "h": h, "l": l, "c": c, "v": v, "ny": ny, "hm": hm})
    return days


def simulate(bars, i, p, side):
    """Enter at bar i+1 open. Return (pnl per share before costs, exit index) or None."""
    if i + 1 >= len(bars):
        return None
    e = bars[i + 1]["o"]
    stop, tgt = p["stop"], p["target"]
    if side == 1 and (e <= stop or e >= tgt):
        return None
    if side == -1 and (e >= stop or e <= tgt):
        return None
    for k in range(i + 1, len(bars)):
        b = bars[k]
        if b["hm"] >= "15:54":
            return side * (b["o"] - e), k
        if k > i + 1:
            if side == 1 and b["o"] <= stop:
                return b["o"] - e, k
            if side == -1 and b["o"] >= stop:
                return e - b["o"], k
        if side == 1:
            if b["l"] <= stop:
                return stop - e, k
            if b["h"] >= tgt:
                return tgt - e, k
        else:
            if b["h"] >= stop:
                return e - stop, k
            if b["l"] <= tgt:
                return e - tgt, k
    b = bars[-1]
    return side * (b["c"] - e), len(bars) - 1


def signals(bars, pdx):
    """Per bar index: (long plan or None, strong short plan or None)."""
    out = {}
    for i in range(1, len(bars)):
        b = bars[i]
        if not ("10:00" <= b["hm"] <= "15:30"):
            continue
        lv = T.levels_at(bars, i, pdx)
        day_high = max(x["h"] for x in bars[:i])
        f = T.floor_touch(b, bars[i - 1], lv)
        lp = T.plan(b, f, lv, day_high) if f else None
        hi_i = max(range(i), key=lambda k: bars[k]["h"])
        age = (b["ny"] - bars[hi_i]["ny"]).total_seconds() / 60.0
        c = T.ceiling_entry(b, bars[i - 1], lv, day_high, True, age)
        sp = T.plan_short(b, c, lv) if c else None
        if lp or sp:
            out[i] = (lp, sp)
    return out


def run_day(bars, sig, which):
    trades, i, busy_until, last_exit_t = [], 0, -1, None
    n = {"v1": 0, "S2": 0}
    for i in sorted(sig):
        if i <= busy_until:
            continue
        if last_exit_t is not None and (bars[i]["ny"] - last_exit_t).total_seconds() < T.COOLDOWN_MIN * 60:
            continue
        lp, sp = sig[i]
        cands = []
        if which in ("v1", "BOTH") and lp and n["v1"] < T.MAX_ENTRIES:
            cands.append(("v1", lp, 1))
        if which in ("S2", "BOTH") and sp and n["S2"] < T.MAX_ENTRIES:
            cands.append(("S2", sp, -1))
        for card, p, side in cands:
            r = simulate(bars, i, p, side)
            if r is None:
                continue
            pnl, k = r
            n[card] += 1
            trades.append({"card": card, "side": side, "pnl": pnl, "t": bars[i]["hm"]})
            busy_until, last_exit_t = k, bars[k]["ny"]
            break
    return trades


def stats(x):
    n = len(x)
    if n < 2:
        return n, sum(x), 0.0
    m = sum(x) / n
    sd = math.sqrt(sum((v - m) ** 2 for v in x) / (n - 1))
    return n, sum(x), (m / (sd / math.sqrt(n)) if sd else 0.0)


def main():
    days = load_days()
    keys = sorted(days)
    res = {"v1": [], "S2": [], "BOTH": []}
    for j in range(1, len(keys)):
        d = keys[j]
        if not (START <= d <= END):
            continue
        prev = days[keys[j - 1]]
        pdx = {"pdh": max(b["h"] for b in prev), "pdc": prev[-1]["c"], "pdl": min(b["l"] for b in prev)}
        bars = days[d]
        if len(bars) < 300:
            continue
        sig = signals(bars, pdx)
        for w in res:
            for tr in run_day(bars, sig, w):
                tr["d"] = d
                res[w].append(tr)
    lines = ["Batch 84 TQQQ floors/ceilings, %s to %s, %d shares, SIP split-adjusted" % (START, END, QTY)]
    for w, trs in res.items():
        p1 = [(t["pnl"] - 0.02) * QTY for t in trs]
        p2 = [(t["pnl"] - 0.04) * QTY for t in trs]
        n, tot, tt = stats(p1)
        y1 = sum(v for t, v in zip(trs, p1) if t["d"] <= Y1END)
        y2 = sum(v for t, v in zip(trs, p1) if t["d"] > Y1END)
        won = sum(1 for v in p1 if v > 0) / n if n else 0
        g = [tt >= 2, y1 > 0 and y2 > 0, sum(p2) > 0]
        lines.append("\n%s: n %d, total %+,.0f at 1c, t %.2f, won %.0f%%, avg %+.1f/trade" % (w, n, tot, tt, won * 100, tot / n if n else 0))
        lines.append("  Y1 %+,.0f | Y2 %+,.0f | at 2c %+,.0f" % (y1, y2, sum(p2)))
        if w == "BOTH":
            for c in ("v1", "S2"):
                s = [v for t, v in zip(trs, p1) if t["card"] == c]
                lines.append("  inside BOTH: %s n %d total %+,.0f" % (c, len(s), sum(s)))
        lines.append("  gates G1 %s G2 %s G3 %s -> %s" % tuple(["pass" if x else "fail" for x in g] + ["PASS" if all(g) else "NO PASS"]))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
