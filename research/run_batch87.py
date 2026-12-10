"""Batch 87: JB-1 / JB-2 with the trend, follow-through and late-day filters from Jose's 10 Dec briefing.
Jose, 10 Dec 2026 evening, on the briefing "Trading Desk Briefing: Lessons from Thu 10 Dec 2026": test
the band rules as filters ("write those filters as rules for JB-1 and JB-2, commit them before the run").
Research only. RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN OF THIS BATCH. Nothing here changes a
card or a running line.

Data, bands, strong candles, entry/exit mechanics, costs, samples: exactly as batch 85 (run_batch85.py,
whose prep() is imported): QQQ 1-minute SIP, 09:30-15:59, BB 20/2 population std on the session's closes,
signal on a bar's close, entry at the next bar's open, signal bars from 09:49, entry bar before 15:30,
74 shares, one position at a time, max 3 entries a day, flat at the 15:54 bar's open, stop worst case.
Main sample 2024-12-03 to 2026-12-02 (Y1 to 2025-12-02); long check 2016-01-04 to 2024-12-02.
New inputs:
  VWAP  session VWAP through the signal bar: sum(typical price x volume) / sum(volume), typical price
        (high + low + close) / 3, SIP volume, 09:30 onwards.
  PDC   prior day close = close of the prior session's last 1-minute bar in the files.
Base rules (batch 85): JB1-100 = close beyond the band with the middle band sloping the same way, stop at
the middle band -/+ 0.10 capped at 0.25% from the signal close, target +$100 (100/74 a share).
JB2 = two strong candles in a row, the second beyond the band, middle sloping the same way, same stop
and target.

Variants (briefing rule numbers in brackets)
  JB1-TRV   JB1-100, longs only when the signal close is above VWAP, shorts only below VWAP [1, 2].
  JB1-TR    JB1-TRV and also: longs only above PDC, shorts only below PDC (trade with the day) [1, 2, 5].
  JB2-TR    JB2 with the JB1-TR filter.
  JB1-FT    JB1-100 with follow-through [4]: after a long signal at bar i, wait up to 3 bars; the first
            bar k (i+1..i+3) with a high above bar i's high AND a close above the middle band confirms;
            a bar closing below the middle band first cancels. Entry at bar k+1's open (before 15:30).
            Stop: middle band at bar k - 0.10, capped at 0.25% from bar k's close. Target +$100.
            Short: mirror (low below bar i's low, close below the middle band).
  JB1-TRFT  JB1-FT with the JB1-TR filter checked at the signal bar i.
  JB1-LT    JB1-100, but from 15:15 (signal bar) no entry against VWAP (long below VWAP, short
            above VWAP) [5].
  JB-FADE   The briefing's rule 2 as a fade: SHORT when a bar closes above the upper band while the close
            is below VWAP and below PDC; LONG when a bar closes below the lower band while above VWAP and
            above PDC. No middle-band slope condition. Stop: the signal bar's high + 0.10 (short) / low -
            0.10 (long), capped at 0.25% from the signal close. Target +$100.

Gates (as batch 85): G1 total > 0 at 1 cent and t >= 2 over the two years; G2 both years positive at
1 cent; G3 positive at 2 cents; G4 2016-2024 positive at 1 cent. Seven variants are tested, so one
t of 2 can come by luck; a pass is PROPOSED to Jose as a candidate, never approved. Comparisons printed:
each variant against its base (JB1-100 or JB2, rerun here), long and short apart.
"""
import datetime as dt
import json
import os
import statistics as st
import sys
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from run_batch85 import prep  # noqa: E402

NY = ZoneInfo("America/New_York")
DATA = os.environ.get("RESEARCH_DATA", "/tmp/claude-0/-home-user-day-trader-skill/05541b74-e0c0-560d-8eac-ecdef0010b25/scratchpad/nas")
SH = 74
TP = 100.0 / SH
MAIN = (dt.date(2024, 12, 3), dt.date(2026, 12, 2))
Y1_END = dt.date(2025, 12, 2)
LONG = (dt.date(2016, 1, 4), dt.date(2024, 12, 2))
VARS = ["JB1-100", "JB2", "JB1-TRV", "JB1-TR", "JB2-TR", "JB1-FT", "JB1-TRFT", "JB1-LT", "JB-FADE"]


def load():
    days = {}
    for y in range(2016, 2027):
        for r in json.load(open(os.path.join(DATA, "qqq", f"QQQ-1min-{y}.json"))):
            t = dt.datetime.fromtimestamp(r[0], NY)
            m = t.hour * 60 + t.minute
            if 570 <= m < 960:
                days.setdefault(t.date(), []).append({"m": m, "o": r[1], "h": r[2], "l": r[3], "c": r[4], "v": r[5]})
    keys = sorted(days)
    out, pdc = {}, None
    for d in keys:
        b = days[d]
        full = len(b) >= 385 and b[-1]["m"] >= 954
        if full and pdc is not None:
            out[d] = (b, pdc)
        pdc = b[-1]["c"]
    return out


def vwap_line(b):
    pv = v = 0.0
    out = []
    for x in b:
        pv += (x["h"] + x["l"] + x["c"]) / 3 * x["v"]
        v += x["v"]
        out.append(pv / v if v else x["c"])
    return out


def base_side(var, b, i, up, mid, lo, strong):
    if i < 20 or mid[i - 1] is None:
        return None
    x = b[i]
    rising, falling = mid[i] > mid[i - 1], mid[i] < mid[i - 1]
    if var.startswith("JB2"):
        if strong[i - 1] == "r" and strong[i] == "r" and x["c"] < lo[i] and falling:
            return -1
        if strong[i - 1] == "g" and strong[i] == "g" and x["c"] > up[i] and rising:
            return 1
        return None
    if var == "JB-FADE":
        return None
    return -1 if (x["c"] < lo[i] and falling) else (1 if (x["c"] > up[i] and rising) else None)


def signal(var, b, i, up, mid, lo, strong, vw, pdc):
    """Return (side, stop) for an entry at bar i+1's open, or None. For FT variants returns the raw
    side; confirmation is handled in run_day."""
    x = b[i]
    if var == "JB-FADE":
        if i < 19:
            return None
        if x["c"] > up[i] and x["c"] < vw[i] and x["c"] < pdc:
            return -1, min(x["h"] + 0.10, x["c"] * 1.0025)
        if x["c"] < lo[i] and x["c"] > vw[i] and x["c"] > pdc:
            return 1, max(x["l"] - 0.10, x["c"] * 0.9975)
        return None
    s = base_side(var, b, i, up, mid, lo, strong)
    if not s:
        return None
    if var.endswith("TRV") or "-TR" in var:
        if (s == 1 and x["c"] <= vw[i]) or (s == -1 and x["c"] >= vw[i]):
            return None
    if "-TR" in var and not var.endswith("TRV"):
        if (s == 1 and x["c"] <= pdc) or (s == -1 and x["c"] >= pdc):
            return None
    if var == "JB1-LT" and x["m"] >= 915:
        if (s == 1 and x["c"] < vw[i]) or (s == -1 and x["c"] > vw[i]):
            return None
    return s, band_stop(s, mid[i], x["c"])


def band_stop(s, mid_i, ref):
    raw = mid_i - 0.10 if s == 1 else mid_i + 0.10
    cap = ref * 0.0025
    return max(raw, ref - cap) if s == 1 else min(raw, ref + cap)


def run_day(var, b, pdc):
    up, mid, lo, strong = prep(b)
    vw = vwap_line(b)
    ft = var.endswith("FT")
    trades, pos, pend, entries = [], None, None, 0
    n = len(b)
    for i in range(19, n):
        m = b[i]["m"]
        if pos:
            x = b[i]
            s, e, stop, tp = pos["s"], pos["e"], pos["stop"], pos["tp"]
            out = None
            if m >= 954:
                out = x["o"]
            elif s == 1:
                if x["o"] <= stop:
                    out = x["o"]
                elif x["l"] <= stop:
                    out = stop
                elif x["o"] >= tp:
                    out = x["o"]
                elif x["h"] >= tp:
                    out = tp
            else:
                if x["o"] >= stop:
                    out = x["o"]
                elif x["h"] >= stop:
                    out = stop
                elif x["o"] <= tp:
                    out = x["o"]
                elif x["l"] <= tp:
                    out = tp
            if out is not None:
                trades.append((s, (out - e) * s))
                pos = None
            continue
        go = None
        if pend:
            x, s = b[i], pend["s"]
            if (s == 1 and x["c"] < mid[i]) or (s == -1 and x["c"] > mid[i]):
                pend = None
            elif (s == 1 and x["h"] > pend["h"] and x["c"] > mid[i]) or (s == -1 and x["l"] < pend["l"] and x["c"] < mid[i]):
                go = (s, band_stop(s, mid[i], x["c"]))
                pend = None
            elif i - pend["i"] >= 3:
                pend = None
            if go is None:
                continue
        elif entries < 3 and m >= 589:
            sig = signal(var, b, i, up, mid, lo, strong, vw, pdc)
            if sig and ft:
                pend = {"s": sig[0], "i": i, "h": b[i]["h"], "l": b[i]["l"]}
                continue
            go = sig
        if go and entries < 3 and i + 1 < n and b[i + 1]["m"] < 930:
            s, stop = go
            e = b[i + 1]["o"]
            if (s == 1 and stop >= e) or (s == -1 and stop <= e):
                stop = e - 0.01 * s
            pos = {"s": s, "e": e, "stop": stop, "tp": e + s * TP}
            entries += 1
    return trades


def summarize(rows, cost):
    pnl = [r[2] * SH - 2 * cost * SH for r in rows]
    if not pnl:
        return "n     0", 0.0, 0.0
    mu = st.mean(pnl)
    sd = st.pstdev(pnl) if len(pnl) > 1 else 0
    t = mu / (sd / len(pnl) ** 0.5) if sd else 0
    won = sum(1 for p in pnl if p > 0)
    return f"n {len(pnl):5d}  won {won / len(pnl):5.1%}  avg ${mu:7.2f}  total ${sum(pnl):10.2f}  t {t:5.2f}", sum(pnl), t


def main():
    days = load()
    out = []
    for v in VARS:
        rows = [(d, s, p) for d in sorted(days) for s, p in run_day(v, *days[d])]
        mr = [r for r in rows if MAIN[0] <= r[0] <= MAIN[1]]
        y1 = [r for r in mr if r[0] <= Y1_END]
        y2 = [r for r in mr if r[0] > Y1_END]
        lg = [r for r in rows if LONG[0] <= r[0] <= LONG[1]]
        s1, tot1, t1 = summarize(mr, 0.01)
        _, tot2, _ = summarize(mr, 0.02)
        _, ty1, _ = summarize(y1, 0.01)
        _, ty2, _ = summarize(y2, 0.01)
        sl, tl, _ = summarize(lg, 0.01)
        g = [tot1 > 0 and t1 >= 2, ty1 > 0 and ty2 > 0, tot2 > 0, tl > 0]
        out += [f"== {v}", f"   2y 1c      {s1}", f"   Y1 {ty1:+.0f} | Y2 {ty2:+.0f} | 2y at 2c {tot2:+.0f}",
                f"   long side  {summarize([r for r in mr if r[1] == 1], 0.01)[0]}",
                f"   short side {summarize([r for r in mr if r[1] == -1], 0.01)[0]}",
                f"   2016-2024  {sl}",
                "   gates " + " ".join(f"G{k + 1} {'pass' if x else 'fail'}" for k, x in enumerate(g)) + (" -> PASS" if all(g) else " -> NO PASS")]
        print("\n".join(out[-7:]), flush=True)
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "trader", "research", "batch87_out.txt")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w").write("\n".join(out) + "\n")


if __name__ == "__main__":
    main()
