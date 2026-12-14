"""Batch 105: the TREND-LINE BOUNCE GATE on every QQQ trading card (Jose, 14 Dec 2026 ~14:55: "every time we
draw the line for an uptrend ... it can tell that it's continuing the trend [by] how many times the candles touch
it and bounce off it ... if it comes back up quickly and touches the line and then bounces back up, then we can
say, yeah, it looks like an uptrend, so now we're going to do buys, and then vice versa").
This is a GATE on the EXISTING cards, not a new strategy: on an up line with bounces only the cards' LONG
signals are taken, on a down line with bounces only their SHORT signals. Research only: no orders, no broker
calls (free market-data reads only), nothing here changes trader-desk/, a card, a trigger or a running line.
THESE RULES, PARAMETERS, PERIODS AND PASS CRITERIA WERE WRITTEN AND COMMITTED BEFORE THE FIRST RUN.
Any later change is added below as a labelled AMENDMENT and counted as an extra variant.

TRADES (reused unchanged). research/run_batch95.py is IMPORTED and its routes are called unchanged, in its own
order (desk route, batch 88/90/92 route, research route), so every card's trades, sizing, costs and checks are
exactly batch 95's: Card 2 (i2) noise band, its control, Mauricio v1, O1, Card 46 narrow-range ORB and 46C,
the MIX-A line and its members, the MP lines (QQQ and TQQQ; TQQQ lines are gated on QQQ at the same minute),
the vc lag-1 line, M retest, JB1 / JB2, BB bounce, M touch short (off paper), J2G bounce and reject short.
Only its report() is replaced (by a collector) so that the new gate can be applied to the same rows
(date, entry time E, side, $). Batch 95's own filter numbers are not reprinted. QQQ filter data = run_batch88.load
(research files 2016-01-04..2026-12-02 plus the 3-10 Dec 2026 extension), regular session 09:30-15:59.

AT A TRADE'S ENTRY TIME E (the start of the minute in which the entry fills) only CLOSED bars are used:
1-minute bars with start + 60 s <= E (as batch 95), and 5-minute bars (clock aligned, 09:30 + 5k) whose end
(start + 5 min) <= the entry minute.
ADR20 = mean session (high - low) of the 20 previous sessions in the filter data (every session with regular
bars, early closes included). Fewer than 20 previous sessions: no zigzag and no line (state NONE).

THE LINE (trader-desk/trend_watcher.py zigzag, five_bars, trend_line logic, rebuilt point in time):
 1. INTERMEDIATE ZIGZAG on today's closed 1-minute closes, threshold R = 0.25 x ADR20, exactly as
    trend_watcher.zigzag (first leg once a close is R from the running low / high; turns after a move of R
    against the leg from its best close; strict new highs / lows). It gives the direction UP / DOWN / NONE and
    the pivot (the 1-minute bar of the low that started the UP leg, or the high that started the DOWN leg).
 2. THE LINE from the pivot over completed 5-minute bars. Pivot bucket pk = the 5-minute bar holding the pivot
    minute; P = that 5-minute bar's low (UP) / high (DOWN), as trend_watcher.trend_line. done = the completed
    5-minute bars after pk. Fewer than 3 done bars (or the pivot bar not completed): no line. Slope of the line
    through bars S: UP = min over x in S of (low_x - P) / (t_x - pk) (minutes, t = bar start), DOWN = max over
    highs (the steepest line from the pivot that every later low sits on or above / every high on or under).
    The line value at time t = P + slope x (t - pk).
    ATR5 = mean true range of the last 14 completed 5-minute bars of the day at E (the day's first bar uses its
    own high - low), one value for the whole line at E (as trend_watcher).
 3. A BOUNCE: done bar j (j >= 1, i.e. not the first bar after the pivot, which only starts the line) judged
    against the line AS DRAWN FROM THE DONE BARS BEFORE IT (slope over done[0..j-1]), called line_j. UP:
      touch: low_j <= line_j(t_j) + 0.15 x ATR5 (within 0.15 ATR, or under it), AND
      (a) close_j > line_j(t_j) or close_{j+1} > line_j(t_{j+1}) (a dip under taken back within 10 minutes), AND
      (b) close_k >= line_j(t_k) + 0.25 x ATR5 for k = j+1 or j+2 (only done bars; a touch whose (a)/(b) bars
          are not complete yet at E is not counted yet), AND
      at least 15 minutes after the previous counted bounce (bar start times; bars scanned in time order).
    DOWN is the mirror (high_j >= line_j - 0.15 ATR; closes below; a close <= line_j - 0.25 ATR).
    Because each bar is judged on the line drawn before it, a held dip only makes later lines flatter.
 4. BROKEN (exactly trend_watcher): with more than 2 done bars, the last two done closes are both beyond (UP:
    under) the line drawn through done[:-2].
 LINE STATE at E: CONFIRMED-k UP if the line is UP, has >= k bounces and is not BROKEN; DOWN mirror; otherwise
 NO CONFIRMED LINE (no zigzag, no line drawn, too few bounces, or broken).

THE GATE VARIANTS (a long needs UP, a short needs DOWN; a dropped trade is not replaced; exits unchanged):
  L1      kept iff the CONFIRMED-1 state equals the trade's side; no confirmed line = DROPPED.
  L2      the same with CONFIRMED-2 (>= 2 bounces).
  L1n     like L1, but no confirmed line = ALLOWED; only trades against a confirmed line are dropped.
  Z       zigzag direction only: drop a long when the zigzag says DOWN, a short when UP; NONE allows.
  LIVE    the live gate alone, rebuilt as trader-desk/desk.py trend_gate: f = desk.card_filter(card id)
          (IMPORTED); checks = [f] (skipped when f is F4 and the DAY read is not NEUTRAL) + DAY + (OPEN when E is
          before 10:30); the trade is dropped when any check says the opposite direction. F1, F2, F4 = batch 95's
          Trend.get at E (unchanged); DAY read = desk.trend_read's DAY (with the 11:51 fix) rebuilt as
          run_batch99.day_read on the 10-minute bars (09:30 + 10k) completed by the entry minute; OPEN = the last
          two completed 10-minute bars (DOWN if lower high and lower low, UP mirror). Live uses IEX, here SIP.
  L1+LIVE kept iff L1n keeps it AND LIVE keeps it.

PERIODS: development 2016-01-01..2021-12-31, check 2022-01-01..2023-12-31, hold-out 2024-01-01..end (all run
once, in the same run). REPORT per card and variant: trades kept and dropped, avg $ a trade (the card's own
sizing and costs, as batch 95), t = mean / (sample sd / sqrt n), total, max drawdown of the cumulative $ curve
(trades in entry order); per period; long and short; and the DROPPED trades (n, avg, total, per period).
PASS for a variant on a card: in every period where the card has trades, the kept trades' avg $ > all trades'
avg $ (a period with trades but none kept fails); AND the dropped trades' full-sample avg $ < 0 (no dropped
trade = FAIL). A card whose trades lie in fewer periods (the TQQQ lines: hold-out only) is judged on its periods.
DESK-WIDE: every card reported except the MIX-A members (they are inside the MIX-A line), all trades vs each
variant, the same columns (pooled $ of different sizes; information).
INFORMATION (not tests): for each line state at entry (no line / broken / 0 / 1 / 2 / 3+ bounces) the avg $
of trades WITH the line (side = line direction) vs AGAINST it, per card and desk-wide.
TODAY'S REPLAY (14 Dec 2026): QQQ IEX 1-minute bars from the Alpaca data API saved to scratchpad/b105/ before
the run ($B105_TODAY; only bars closed by the file time are used), with 11 Dec 2026 1-minute bars
($B105_1211, SIP, IEX if SIP is refused) for ADR20, yesterday's close and the EMA; the history for the replay is
the last 30 sessions of the filter data (the EMA50 starts there, an approximation). Printed: the line state every
15 minutes (direction, pivot, slope an hour, line now, bounces with times, broken) and what each variant would
have done to today's real card entries: trader/desk/paper_sim.json "trades" dated 2026-12-14 (entry time from
the record, or from the latest opening order of that card and side in trader/desk/approvals.jsonl before it),
the other opening orders in approvals.jsonl, and the index book's MIX-A shadow entries (trader/desk/mix_shadow.jsonl).
Variants counted: L1, L2, L1n, Z, L1+LIVE, LIVE (comparison) = 6 per card over ~26 cards: some passes come by luck.
Usage: python3 -I research/run_batch105.py > trader/research/batch105_out.txt

AMENDMENTS: none.
"""
import bisect
import datetime as dt
import json
import os
import statistics as st
import sys
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(REPO, "trader-desk"))
sys.path.insert(0, HERE)
import run_batch95 as b95  # noqa: E402
import run_batch88 as b88  # noqa: E402
import desk  # noqa: E402

core = b95.core
NY = ZoneInfo("America/New_York")
SCRATCH = b95.SCRATCH
TODAY = dt.date(2026, 12, 14)
PREV = dt.date(2026, 12, 11)
TODAY_FILE = os.environ.get("B105_TODAY", os.path.join(SCRATCH, "b105", "qqq_iex_1m_1214.json"))
PREV_FILE = os.environ.get("B105_1211", os.path.join(SCRATCH, "b105", "qqq_1m_1211.json"))
PERIODS = (("dev", dt.date(2016, 1, 1), dt.date(2021, 12, 31)),
           ("check", dt.date(2022, 1, 1), dt.date(2023, 12, 31)),
           ("hold", dt.date(2024, 1, 1), dt.date(2099, 1, 1)))
VARIANTS = ("L1", "L2", "L1n", "Z", "L1+LIVE", "LIVE")
DIRW = {1: "UP", -1: "DOWN", 0: "NONE"}


def hm(m):
    return "%02d:%02d" % (m // 60, m % 60)


# ---------------------------------------------------------------- the line

def zigzag_states(closes, R):
    """trend_watcher.zigzag run bar by bar: after each bar i, (dir +1/-1/0, pivot bar index)."""
    out = []
    if not closes or not R:
        return [(0, None)] * len(closes)
    hi = lo = closes[0]
    hi_i = lo_i = 0
    d, piv = 0, None
    for i, c in enumerate(closes):
        if d == 0:
            if c > hi:
                hi, hi_i = c, i
            if c < lo:
                lo, lo_i = c, i
            if c - lo >= R:
                d, piv, hi, hi_i = 1, lo_i, c, i
            elif hi - c >= R:
                d, piv, lo, lo_i = -1, hi_i, c, i
        elif d == 1:
            if c > hi:
                hi, hi_i = c, i
            if hi - c >= R:
                d, piv, lo, lo_i = -1, hi_i, c, i
        else:
            if c < lo:
                lo, lo_i = c, i
            if c - lo >= R:
                d, piv, hi, hi_i = 1, lo_i, c, i
        out.append((d, piv))
    return out


def draw(done, P, pk, up, atr):
    """done: completed 5-minute bars after the pivot bar [{t, o, h, l, c}] (t = start minute).
    Returns (final slope, bounce bar start minutes, broken)."""
    s = 1 if up else -1
    tol, push = 0.15 * atr, 0.25 * atr
    pre, sl = [], None
    for x in done:
        pre.append(sl)
        v = x["l"] if up else x["h"]
        s1 = (v - P) / (x["t"] - pk)
        sl = s1 if sl is None else (min(sl, s1) if up else max(sl, s1))
    bounces, last = [], None
    n = len(done)
    for j in range(1, n):
        sj, x = pre[j], done[j]

        def lv(t, sj=sj):
            return P + sj * (t - pk)
        ext = x["l"] if up else x["h"]
        if s * (ext - lv(x["t"])) > tol:
            continue
        if last is not None and x["t"] - last < 15:
            continue
        if j + 1 >= n:
            continue
        y = done[j + 1]
        a = s * (x["c"] - lv(x["t"])) > 0 or s * (y["c"] - lv(y["t"])) > 0
        b = any(s * (done[k]["c"] - lv(done[k]["t"])) >= push for k in (j + 1, j + 2) if k < n)
        if a and b:
            bounces.append(x["t"])
            last = x["t"]
    broken = False
    if n > 2:
        base = pre[n - 2]
        broken = all(s * (x["c"] - (P + base * (x["t"] - pk))) < 0 for x in done[-2:])
    return sl, bounces, broken


class Lines(object):
    def __init__(self, days):
        """days: {date: [bar dicts t, m, o, h, l, c, v]} (run_batch88.load)."""
        self.D = {}
        rng = []
        for d in sorted(days):
            b = [x for x in days[d] if 570 <= x["m"] < 960]
            if not b:
                continue
            adr = sum(rng[-20:]) / 20.0 if len(rng) >= 20 else None
            rng.append(max(x["h"] for x in b) - min(x["l"] for x in b))
            g = {}
            for x in b:
                k = x["m"] // 5 * 5
                o = g.get(k)
                if o is None:
                    g[k] = {"t": k, "o": x["o"], "h": x["h"], "l": x["l"], "c": x["c"]}
                else:
                    o["h"], o["l"], o["c"] = max(o["h"], x["h"]), min(o["l"], x["l"]), x["c"]
            B5 = [g[k] for k in sorted(g)]
            trs, pc = [], None
            for x in B5:
                trs.append(x["h"] - x["l"] if pc is None else max(x["h"] - x["l"], abs(x["h"] - pc), abs(x["l"] - pc)))
                pc = x["c"]
            g10 = {}
            for x in b:
                c = (x["m"] - 570) // 10
                if c in g10:
                    g10[c][0], g10[c][1] = max(g10[c][0], x["h"]), min(g10[c][1], x["l"])
                else:
                    g10[c] = [x["h"], x["l"]]
            self.D[d] = {"ts": [x["t"] for x in b], "m": [x["m"] for x in b], "adr": adr,
                         "zz": zigzag_states([x["c"] for x in b], 0.25 * adr if adr else None),
                         "B5": B5, "s5": [x["t"] for x in B5], "tr": trs, "pos5": {x["t"]: i for i, x in enumerate(B5)},
                         "b10": [(c, g10[c]) for c in sorted(g10)], "t930": core.ts_at(d, "09:30")}
        self.cache = {}

    def state(self, d, E):
        key = (d, E)
        if key in self.cache:
            return self.cache[key]
        D = self.D.get(d)
        r = {"zz": 0, "line": None}
        if D is not None and D["adr"]:
            n = bisect.bisect_right(D["ts"], E - 60)
            emin = (E - D["t930"]) // 60 + 570
            if n:
                zd, piv = D["zz"][n - 1]
                r["zz"] = zd
                if zd:
                    r["pivot_m"] = D["m"][piv]
                    kc = bisect.bisect_right(D["s5"], emin - 5)      # completed 5-minute bars
                    pk = D["m"][piv] // 5 * 5
                    idx = D["pos5"].get(pk)
                    if idx is not None and idx < kc and kc - idx - 1 >= 3:
                        up = zd == 1
                        P = D["B5"][idx]["l"] if up else D["B5"][idx]["h"]
                        tr = D["tr"][:kc][-14:]
                        atr = sum(tr) / len(tr)
                        sl, bnc, broken = draw(D["B5"][idx + 1:kc], P, pk, up, atr)
                        r["line"] = {"dir": zd, "P": P, "pk": pk, "slope": sl, "bounces": bnc, "broken": broken,
                                     "atr": atr, "now": P + sl * (emin - pk)}
            # DAY and OPEN reads on the 10-minute bars completed by the entry minute
            m10 = [v for c, v in D["b10"] if 570 + 10 * (c + 1) <= emin]
            r["DAY"], r["OPEN"] = day_read(m10), open_read(m10)
        self.cache[key] = r
        return r


def day_read(m10):
    """run_batch99.day_read (desk.trend_read DAY with the 14 Dec 11:51 fix) on completed 10-minute [h, l]."""
    n = len(m10)
    if n < 3:
        return 0
    hi_i = max(range(n), key=lambda q: (m10[q][0], q))
    lo_i = min(range(n), key=lambda q: (m10[q][1], -q))
    hi, lo = m10[hi_i][0], m10[lo_i][1]
    if hi_i > lo_i and hi_i <= n - 3 and all(x[0] < hi for x in m10[-2:]):
        return -1
    if lo_i > hi_i and lo_i <= n - 3 and all(x[1] > lo for x in m10[-2:]):
        return 1
    if lo_i > hi_i and lo_i >= n - 2:
        return -1
    if hi_i > lo_i and hi_i >= n - 2:
        return 1
    return 0


def open_read(m10):
    if len(m10) < 2:
        return 0
    a, b = m10[-2], m10[-1]
    return -1 if (b[0] < a[0] and b[1] < a[1]) else (1 if (b[0] > a[0] and b[1] > a[1]) else 0)


def confirmed(st_, k):
    ln = st_["line"]
    if ln and not ln["broken"] and len(ln["bounces"]) >= k:
        return ln["dir"]
    return 0


def live_keep(cid, st_, f, side, E, t930):
    """desk.trend_gate rebuilt: f = (f1, f2, f3, f4, f5, f6) from batch 95's Trend.get."""
    flt = desk.card_filter(cid)
    vals = {"F1": f[0], "F2": f[1], "F4": f[3], "DAY": st_.get("DAY", 0), "OPEN": st_.get("OPEN", 0)}
    checks = ([] if (flt == "F4" and vals["DAY"] != 0) else [flt]) + ["DAY"] + (["OPEN"] if E < t930 + 3600 else [])
    return not any(vals[k] == -side for k in checks)


def decisions(cid, d, E, side, st_, f, t930):
    c1, c2 = confirmed(st_, 1), confirmed(st_, 2)
    live = live_keep(cid, st_, f, side, E, t930)
    l1n = c1 in (0, side)
    return {"L1": c1 == side, "L2": c2 == side, "L1n": l1n, "Z": st_["zz"] in (0, side),
            "L1+LIVE": l1n and live, "LIVE": live}


# ---------------------------------------------------------------- statistics

def stats(xs):
    n = len(xs)
    if not n:
        return {"n": 0, "avg": 0.0, "t": 0.0, "total": 0.0, "dd": 0.0}
    a = sum(xs) / n
    sd = st.stdev(xs) if n > 1 else 0.0
    cum = peak = dd = 0.0
    for x in xs:
        cum += x
        peak = max(peak, cum)
        dd = max(dd, peak - cum)
    return {"n": n, "avg": a, "t": a / (sd / n ** 0.5) if sd else 0.0, "total": sum(xs), "dd": dd}


def in_p(d, p):
    return p[1] <= d <= p[2]


def fmt(s):
    return "n %6d avg $%+8.2f t %+6.2f total $%+10.0f maxDD $%9.0f" % (s["n"], s["avg"], s["t"], s["total"], s["dd"])


def fs(s):
    return "%5d %+8.2f" % (s["n"], s["avg"])


def block(tag, sel):
    """One line: full sample, per period, long, short."""
    a = stats([r[3] for r in sel])
    per = [stats([r[3] for r in sel if in_p(r[0], p)]) for p in PERIODS]
    lo = stats([r[3] for r in sel if r[2] > 0])
    sh = stats([r[3] for r in sel if r[2] < 0])
    print("   %-15s %s | %s | %s | %s | L %s S %s" % (tag, fmt(a), fs(per[0]), fs(per[1]), fs(per[2]), fs(lo), fs(sh)))
    return a, per


SUMMARY = []


def analyse(cid, rows, lines, trend, note=""):
    rows = sorted(rows, key=lambda r: (r[0], r[1]))
    dec = []
    for r in rows:
        st_ = lines.state(r[0], r[1])
        f = trend.get(r[0], r[1])
        D = lines.D.get(r[0])
        t930 = D["t930"] if D else core.ts_at(r[0], "09:30")
        dec.append((r, st_, decisions(cid, r[0], r[1], r[2], st_, f, t930)))
    nl = sum(1 for r in rows if r[2] > 0)
    print("== %s: %d trades (%d long, %d short)%s" % (cid, len(rows), nl, len(rows) - nl, note))
    print("   %-15s %-66s | %-14s | %-14s | %-14s | %s" % ("", "full sample", "dev 16-21", "check 22-23",
                                                          "hold 24-26", "long / short (n avg)"))
    base, bper = block("ALL", rows)
    out = {"card": cid, "base": (base, bper), "v": {}}
    for v in VARIANTS:
        keep = [r for r, _, k in dec if k[v]]
        drop = [r for r, _, k in dec if not k[v]]
        ka, kper = block(v + " kept", keep)
        da, dper = block(v + " dropped", drop)
        why = []
        judged = 0
        for i, p in enumerate(PERIODS):
            if bper[i]["n"] == 0:
                continue
            judged += 1
            if kper[i]["n"] == 0 or not kper[i]["avg"] > bper[i]["avg"]:
                why.append("%s kept %+.2f <= all %+.2f" % (p[0], kper[i]["avg"], bper[i]["avg"]))
        if da["n"] == 0:
            why.append("nothing dropped")
        elif not da["avg"] < 0:
            why.append("dropped avg %+.2f >= 0" % da["avg"])
        ok = judged > 0 and not why
        print("   %-15s %s%s" % (v + " ->", "PASS" if ok else "FAIL", "" if ok else " (" + "; ".join(why) + ")"))
        out["v"][v] = (ka, kper, da, ok)
    # information: with / against the line by bounce count
    print("   INFO line state at entry: WITH the line (side = line dir) vs AGAINST it, n avg $")
    cells = bounce_cells(dec)
    for b in ("no line", "broken", "0", "1", "2", "3+"):
        w, a = cells.get((b, 1), []), cells.get((b, -1), [])
        sw, sa = stats(w), stats(a)
        print("     %-8s with %s   against %s" % (b, fs(sw), fs(sa)))
    SUMMARY.append(out)
    print()
    return dec


def bounce_bucket(st_):
    ln = st_["line"]
    if not ln:
        return "no line"
    if ln["broken"]:
        return "broken"
    k = len(ln["bounces"])
    return "3+" if k >= 3 else str(k)


def bounce_cells(dec):
    cells = {}
    for r, st_, _ in dec:
        b = bounce_bucket(st_)
        if b == "no line":
            w = 1 if st_["zz"] in (0, r[2]) else -1     # no line: "with" = not against the zigzag
        else:
            w = 1 if st_["line"]["dir"] == r[2] else -1
        cells.setdefault((b, w), []).append(r[3])
    return cells


def summary(all_dec):
    print("SUMMARY: PASS / FAIL per card and variant (kept avg $ full sample vs all trades' avg $; dropped avg $)")
    print("%-34s %6s %9s | %s" % ("card", "n", "all avg", " | ".join("%-24s" % v for v in VARIANTS)))
    for o in SUMMARY:
        b = o["base"][0]
        cells = []
        for v in VARIANTS:
            ka, _, da, ok = o["v"][v]
            cells.append("%-4s k%+7.2f d%+8.2f  " % ("PASS" if ok else "fail", ka["avg"], da["avg"]))
        print("%-34s %6d %+9.2f | %s" % (o["card"][:34], b["n"], b["avg"], " | ".join(cells)))
    print()
    desk_rows = [(r, s, k) for cid, dec in all_dec if ":" not in cid for r, s, k in dec]
    desk_rows.sort(key=lambda x: (x[0][0], x[0][1]))
    print("DESK-WIDE (every card above except the MIX-A members; pooled $, information)")
    print("   %-15s %-66s | %-14s | %-14s | %-14s | %s" % ("", "full sample", "dev 16-21", "check 22-23",
                                                          "hold 24-26", "long / short (n avg)"))
    block("ALL", [r for r, _, _ in desk_rows])
    for v in VARIANTS:
        block(v + " kept", [r for r, _, k in desk_rows if k[v]])
        block(v + " dropped", [r for r, _, k in desk_rows if not k[v]])
    print("   INFO desk-wide line state at entry: WITH vs AGAINST, n avg $")
    cells = bounce_cells(desk_rows)
    for b in ("no line", "broken", "0", "1", "2", "3+"):
        print("     %-8s with %s   against %s" % (b, fs(stats(cells.get((b, 1), []))), fs(stats(cells.get((b, -1), [])))))
    print()


# ---------------------------------------------------------------- today's replay

def load_bars(path, day):
    if not os.path.exists(path):
        return None, None
    j = json.load(open(path))
    asof = os.path.getmtime(path)
    bars = []
    for x in j.get("bars") or []:
        t = dt.datetime.fromisoformat(x["t"].replace("Z", "+00:00"))
        ts = int(t.timestamp())
        n = t.astimezone(NY)
        m = n.hour * 60 + n.minute
        if n.date() != day or not 570 <= m < 960 or ts + 60 > asof:
            continue
        bars.append({"t": ts, "m": m, "o": x["o"], "h": x["h"], "l": x["l"], "c": x["c"], "v": x["v"] or 0})
    return bars, asof


def line_text(st_):
    z = st_["zz"]
    if not z:
        return "zigzag NONE, no line"
    ln = st_["line"]
    zt = "zigzag %s since %s" % (DIRW[z], hm(st_["pivot_m"]))
    if not ln:
        return zt + ", line not drawn yet (fewer than 3 completed 5-minute bars after the pivot bar)"
    return "%s | %s line from %.2f (%s) %+.2f an hour, now %.2f, ATR5 %.2f, bounces %d (%s)%s" % (
        zt, "RISING" if ln["dir"] == 1 else "FALLING", ln["P"], hm(ln["pk"]), ln["slope"] * 60, ln["now"], ln["atr"],
        len(ln["bounces"]), " ".join(hm(t) for t in ln["bounces"]) or "none", ", BROKEN" if ln["broken"] else "")


def today_entries():
    out = []
    appr = []
    try:
        for line in open(os.path.join(REPO, "trader", "desk", "approvals.jsonl")):
            x = json.loads(line)
            if x.get("at", "").startswith(TODAY.isoformat()) and x.get("opening"):
                o = x["order"]
                appr.append({"at": x["at"][11:16], "card": x["card"], "side": 1 if o["side"] == "buy" else -1,
                             "type": o.get("type")})
    except (OSError, ValueError, KeyError):
        pass
    used = set()
    try:
        ps = json.load(open(os.path.join(REPO, "trader", "desk", "paper_sim.json")))
    except (OSError, ValueError):
        ps = {}
    for t in ps.get("trades", []):
        if t.get("date") != TODAY.isoformat():
            continue
        side = 1 if t.get("side") in ("long", "buy") else -1
        cards = [c.strip() for c in t["card"].split("(")[0].split("+")]
        cid = cards[0]
        if "rule_entry" in t:
            when = t["rule_entry"]["time"]
            src = "paper_sim rule entry"
        else:
            cand = [a for a in appr if a["card"] == cid and a["side"] == side and a["at"] <= t.get("time", "99")]
            if not cand:
                continue
            when = cand[-1]["at"]
            used.add((cand[-1]["at"], cid, side))
            src = "paper_sim (entry time from approvals)"
        pnl = (t.get("exit") or {}).get("pnl_usd") if isinstance(t.get("exit"), dict) else t.get("pnl")
        out.append({"time": when, "card": cid, "side": side, "src": src, "pnl": pnl})
    for a in appr:
        if a["type"] == "stop":       # resting bracket orders at 09:31, not an entry
            continue
        k = (a["at"], a["card"], a["side"])
        if k in used or any(e["card"] == a["card"] and e["side"] == a["side"] and abs(
                int(e["time"][:2]) * 60 + int(e["time"][3:5]) - int(a["at"][:2]) * 60 - int(a["at"][3:5])) <= 12
                for e in out):
            continue
        out.append({"time": a["at"], "card": a["card"], "side": a["side"], "src": "approvals opening order",
                    "pnl": None})
    try:
        for line in open(os.path.join(REPO, "trader", "desk", "mix_shadow.jsonl")):
            x = json.loads(line)
            if x.get("date") == TODAY.isoformat() and x.get("action") == "entry":
                out.append({"time": x["time"] if x["time"] >= "09:30" else "09:30", "card": "m-qqq-mix-a:" + x["member"],
                            "side": 1 if x["side"] == "long" else -1, "src": "index book (MIX-A shadow)", "pnl": None})
    except (OSError, ValueError, KeyError):
        pass
    return sorted(out, key=lambda e: e["time"])


def replay(days):
    print("TODAY'S REPLAY 14 Dec 2026 (QQQ IEX 1-minute, %s)" % TODAY_FILE)
    tb, asof = load_bars(TODAY_FILE, TODAY)
    if not tb:
        print("   no file for today; replay skipped")
        return
    pb, _ = load_bars(PREV_FILE, PREV)
    hist = sorted(d for d in days if d < PREV)[-30:]
    rd = {d: days[d] for d in hist}
    if pb:
        rd[PREV] = pb
    else:
        print("   no 11 Dec file: ADR20, yesterday's close and the EMA come from 10 Dec and before")
    rd[TODAY] = tb
    L = Lines(rd)
    T = b95.Trend(rd)
    D = L.D[TODAY]
    print("   bars %d, last closed bar %s, file time %s NY; ADR20 %.2f (R %.2f); live Watcher ADR20 (watcher.jsonl) %s" % (
        len(tb), hm(tb[-1]["m"]), dt.datetime.fromtimestamp(asof, NY).strftime("%H:%M:%S"), D["adr"], 0.25 * D["adr"],
        live_adr()))
    print("   LINE STATE every 15 minutes (at the minute shown, closed bars only):")
    m = 585
    while m <= tb[-1]["m"] + 1:
        E = core.ts_at(TODAY, hm(m))
        s = L.state(TODAY, E)
        print("   %s  %s | L1 %s L2 %s" % (hm(m), line_text(s), DIRW[confirmed(s, 1)], DIRW[confirmed(s, 2)]))
        m += 15
    print("\n   TODAY'S CARD ENTRIES and what each variant would have done (KEEP / drop):")
    for e in today_entries():
        E = core.ts_at(TODAY, e["time"])
        s = L.state(TODAY, E)
        f = T.get(TODAY, E)
        k = decisions(e["card"], TODAY, E, e["side"], s, f, D["t930"])
        print("   %s %-26s %-5s [%s]%s" % (e["time"], e["card"][:26], "LONG" if e["side"] > 0 else "SHORT", e["src"],
                                          "" if e["pnl"] is None else " P&L $%+.2f" % e["pnl"]))
        print("         %s" % line_text(s))
        print("         reads F1 %s F2 %s F4 %s DAY %s OPEN %s (filter %s) | %s" % (
            DIRW[f[0]], DIRW[f[1]], DIRW[f[3]], DIRW[s.get("DAY", 0)], DIRW[s.get("OPEN", 0)], desk.card_filter(e["card"]),
            "  ".join("%s %s" % (v, "KEEP" if k[v] else "drop") for v in VARIANTS)))


def live_adr():
    try:
        for line in open(os.path.join(REPO, "trader", "desk", "watcher.jsonl")):
            x = json.loads(line)
            if x.get("kind") == "report" and x.get("adr20"):
                v = x["adr20"]
        return "%.2f" % v
    except (OSError, ValueError, NameError, UnboundLocalError):
        return "n/a"


# ---------------------------------------------------------------- main

COLLECT = []


def collect(cid, rows, trend, h1=None, note=""):
    COLLECT.append((cid, rows, note))
    print("   (batch 105: %d trades collected for %s)\n" % (len(rows), cid))


def main():
    b95.report = collect                       # the only change to batch 95: its report becomes a collector
    days = b88.load()
    trend = b95.Trend(days)
    lines = Lines(days)
    print("Batch 105: trend-line bounce gate on every QQQ card. Rules committed before the run.")
    print("Filter data QQQ 1-minute %s..%s. Trades: research/run_batch95.py routes, unchanged.\n" % (
        min(lines.D), max(lines.D)))
    print("TRADE GENERATION (batch 95 routes and their checks)\n")
    sys.stdout.flush()
    b95.desk_route(days, trend)
    sys.stdout.flush()
    b95.b88_route(days, trend)
    sys.stdout.flush()
    print("RESEARCH ROUTE\n")
    b95.vc_route(trend)
    b95.mretest_route(trend)
    b95.jb_route(trend)
    b95.bb_route(trend)
    b95.mtouch_route(trend)
    b95.new_cards_route(trend)
    print("\nGATE RESULTS (columns: full sample | dev | check | hold-out | long / short; n avg $)\n")
    all_dec = []
    for cid, rows, note in COLLECT:
        dec = analyse(cid, rows, lines, trend, note)
        all_dec.append((cid, dec))
        sys.stdout.flush()
    summary(all_dec)
    replay(days)


if __name__ == "__main__":
    main()
