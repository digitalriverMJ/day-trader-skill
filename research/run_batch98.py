"""Batch 98: early entries (sell the failed bounce, buy the failed dip) and the NOCHASE filter. Research only:
no orders, no broker calls, nothing here changes trader-desk/desk.py, a card or a running line.
THESE DEFINITIONS WERE WRITTEN AND COMMITTED (AND PUSHED) BEFORE THE SCRIPT WAS FIRST RUN.

Jose, 14 Dec 2026: "You get the trade at the beginning. You don't trade at the end of the signal." Today the
JB lines shorted QQQ at 11:34 on a 1-minute close below the lower Bollinger band, after a long drop, right
before a bounce. The better entry was selling the failed bounce (a lower high under the falling middle band)
in a down trend. Three pullback entries (P1, P2, P3) are tested, and a NOCHASE filter on the existing lines.

DATA. QQQ 1-minute SIP research files as batch 88 / 95 load them (run_batch88.load: 2016-01-04..2026-12-02
plus the 3-10 Dec 2026 extension), regular session 09:30-15:59 New York. P1-P3 trade days: 2016-01-04 to
2026-12-10, not early-close days, at least 385 bars and a bar at or after 15:54 (as batch 85 / 88). The
14 Dec 2026 replay uses Yahoo chart 1-minute QQQ bars fetched during the session (free consolidated feed,
not the SIP research files; the day is not over, so the replay runs to the last completed bar and a position
still open there is marked at that bar's close). Yahoo file: $B98_TODAY, default scratchpad/b98/.

COMMON TO P1, P2, P3
  Trend = Jose's DAY read exactly as batch 97b (run_batch97b.TrendDay.day_read, imported): completed
    10-minute bars (bucket (m - 570) // 10, completed when start + 10 min <= E); needs >= 3 completed bars;
    DOWN when the day high's bar (latest if tied) is after the day low's bar, is at least 3 bars back
    (hi_i <= len - 3) and both of the last two completed bars have highs below the day high; UP is the mirror;
    else NEUTRAL. Read at E = the start of the entry minute. A short needs DOWN, a long needs UP.
  Entry: at the OPEN of the next 1-minute bar after the signal bar closes; the entry minute must be 10:00 to
    15:30 inclusive. One position at a time: a signal whose entry bar is not after the previous trade's exit
    bar is ignored. At most 3 entries a day per rule. A signal that is not taken (trend, time, position, cap,
    stop) is consumed, not carried forward.
  Size: risk $100: shares = floor(100 / |entry - stop|). Skip the trade if |entry - stop| < 0.05 or the entry
    is at or beyond the stop (short: entry >= stop; long: entry <= stop).
  Exit (Major's rule, as trader-desk/trail_watch.py --mode major): walk 1-minute bars from the entry bar. Each
    bar: a bar opening through the stop exits at its open; else a bar touching the stop exits at the stop.
    Then, if it is the 15:54 bar (or the first bar at or after 15:54), flat at its close. Then the best price
    is updated with the bar's high (long) / low (short); once open profit at the best price reaches +$200
    (qty x |best - entry| >= 200) the line is armed: stop = the tighter of the lock price (entry + / - 100 /
    qty) and 0.5% behind the best price (best x 0.995 long, best x 1.005 short), rounded to the cent (long up,
    short down) as trail_watch.cents; the stop only moves in the trade's favour. A stop moved on a bar takes effect from the next bar. No target.
  Costs: 1 cent a share a side ($0.02 x shares a round trip). Long and short (mirror).

P1 pullback to the middle band (1-minute). Middle band = SMA20 of the session's 1-minute closes (bars i-19..i,
  first at the 20th bar of the day, as run_batch85.prep). Short (DAY = DOWN): a TOUCH bar t is a bar whose
  high >= the middle band at t. The SIGNAL is the first later bar s with t < s <= t + 10 whose close is below
  the middle band at s AND below the low of bar t. Stop = the highest high of bars t..s + 0.02. Touch
  bookkeeping: at each bar the active touch is checked first (dropped when s - t > 10); a signal consumes it;
  a bar that touches and does not signal becomes the active touch (the latest touch replaces an older one).
  Long (DAY = UP): mirror (low <= middle band; close above the band and above the touch bar's high; stop = the
  lowest low of bars t..s - 0.02).
P2 pullback to VWAP: P1 with the level = session VWAP through the bar (typical price (h + l + c) / 3 x volume,
  cumulative from 09:30, as run_batch95.Trend).
P3 lower high (5-minute). 5-minute bars bucket (m - 570) // 5 from the 1-minute bars (open first, high max,
  low min, close last; an empty bucket is skipped, neighbours are adjacent existing buckets). A SWING HIGH is
  a 5-minute bar k whose high is above the highs of bars k - 1 and k + 1; it is confirmed when bar k + 1
  closes. Short (DAY = DOWN): when a swing high is confirmed and it is LOWER than the previous confirmed swing
  high of the day, it is ARMED (replacing any armed one); a confirmed swing high that is not lower disarms.
  An armed setup is cancelled when a later 5-minute bar's high is above the swing high. SIGNAL: the first
  5-minute close (bar k + 1 or later) below the low of the swing-high bar k; entry at the open of the next
  1-minute bar (the first minute of the next 5-minute bucket); stop = swing high + 0.02. One signal per
  armed swing. Long (DAY = UP): mirror with swing lows, a HIGHER low, close above the high of the swing-low
  bar, stop = swing low - 0.02.

NOCHASE filter on existing lines, using the same trade generators as batch 95 (run_batch95 routes, its trade
  lists, costs and entry minutes; TQQQ lines read QQQ as batch 95): Card 2 (i2-noise-band-qqq), O1
  (v-qqq-o1), v1 (v-qqq-mauricio-v1), the control (i2c-noise-band-qqq-control), the MP lines
  (v-qqq-card2-mp, v-qqq-o1-mp, v-tqqq-card2-mp, v-tqqq-o1-mp), JB-1 (v-qqq-jb1-bb) and JB-2 (v-qqq-jb2-bb).
  At entry time E the SIGNAL MINUTE is the last QQQ regular-session 1-minute bar that has closed by E (bar
  start <= E - 60); the window is the 15 minutes ending with it (bars starting from signal start - 14 min to
  the signal start, today only). A short is DROPPED when (window high - signal close) / window high > X; a
  long is DROPPED when (signal close - window low) / window low > X. No signal minute (entry at 09:30) = kept.
  X = 0.30% is the PRIMARY test; 0.20% and 0.40% are a pre-registered sensitivity check. Exits unchanged; a
  dropped trade is not replaced.
  GATE (batch 95's rule): the filter helps a line only if the kept trades' average per trade beats the
  unfiltered average in BOTH halves AND the dropped trades are net negative. Even then: a new card version,
  pre-registered, then paper. Never edit a running card.

REPORT. P1, P2, P3: trades, win %, total $, avg $ per trade, per-trade t = mean / (sample sd / sqrt(n)); all
  years, 2016-2021 and 2022-2026; longs and shorts separately; exit reasons. NOCHASE: per line unfiltered vs
  kept and dropped at 0.30% with the gate, and the gate at 0.20% and 0.40% (TQQQ lines split at 2025-12-02 as
  batch 95). 14 Dec 2026 replay: each P1-P3 signal and trade (time, side, entry, stop, shares, exit, $), and
  the JB-1 / JB-2 entries today with the NOCHASE measure. Three P rules with one setting each, and three
  NOCHASE thresholds on ten lines: a t near 2 or one PASS among them can come by luck.
Usage: python3 -I research/run_batch98.py > trader/research/batch98_out.txt
"""
import bisect
import datetime as dt
import json
import math
import os
import sys
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_batch95 as b95  # noqa: E402
import run_batch97b as b97b  # noqa: E402

NY = ZoneInfo("America/New_York")
TODAY = dt.date(2026, 12, 14)
TODAY_FILE = os.environ.get("B98_TODAY", os.path.join(b95.SCRATCH, "b98", "qqq_yahoo_1m_1214.json"))
RISK, ARM, LOCK, TRAIL = 100.0, 200.0, 100.0, 0.005
COST = 0.01
MIN_DIST = 0.05
MAX_ENTRIES = 3
NC_PCTS = (0.30, 0.20, 0.40)
NC_LINES = ("i2-noise-band-qqq", "v-qqq-o1", "v-qqq-mauricio-v1", "i2c-noise-band-qqq-control",
            "v-qqq-card2-mp", "v-qqq-o1-mp", "v-tqqq-card2-mp", "v-tqqq-o1-mp", "v-qqq-jb1-bb", "v-qqq-jb2-bb")


def hm(m):
    return "%02d:%02d" % (m // 60, m % 60)


def cents_stop(x, side):
    return math.ceil(x * 100 - 1e-6) / 100 if side > 0 else math.floor(x * 100 + 1e-6) / 100


# ---------------------------------------------------------------- levels and signals

def mid_band(bars):
    c = [x["c"] for x in bars]
    out = [None] * len(bars)
    s = 0.0
    for i in range(len(c)):
        s += c[i]
        if i >= 20:
            s -= c[i - 20]
        if i >= 19:
            out[i] = s / 20
    return out


def vwap(bars):
    out, pv, vv = [], 0.0, 0.0
    for x in bars:
        pv += (x["h"] + x["l"] + x["c"]) / 3.0 * x["v"]
        vv += x["v"]
        out.append(pv / vv if vv else x["c"])
    return out


def pull_signals(bars, lvl):
    """P1 / P2: [(entry index, side, stop, note)]."""
    out, tS, tL = [], None, None
    for s, x in enumerate(bars):
        L = lvl[s]
        if L is None:
            continue
        if tS is not None and s - tS > 10:
            tS = None
        if tL is not None and s - tL > 10:
            tL = None
        fs = fl = False
        if tS is not None and x["c"] < L and x["c"] < bars[tS]["l"]:
            stop = max(b["h"] for b in bars[tS:s + 1]) + 0.02
            out.append((s + 1, -1, stop, "touch %s, signal %s" % (hm(bars[tS]["m"]), hm(x["m"]))))
            tS, fs = None, True
        if tL is not None and x["c"] > L and x["c"] > bars[tL]["h"]:
            stop = min(b["l"] for b in bars[tL:s + 1]) - 0.02
            out.append((s + 1, 1, stop, "touch %s, signal %s" % (hm(bars[tL]["m"]), hm(x["m"]))))
            tL, fl = None, True
        if not fs and x["h"] >= L:
            tS = s
        if not fl and x["l"] <= L:
            tL = s
    return out


def five_min(bars):
    B = []
    for i, x in enumerate(bars):
        k = (x["m"] - 570) // 5
        if B and B[-1]["k"] == k:
            b = B[-1]
            b["h"], b["l"], b["c"], b["last"] = max(b["h"], x["h"]), min(b["l"], x["l"]), x["c"], i
        else:
            B.append({"k": k, "o": x["o"], "h": x["h"], "l": x["l"], "c": x["c"], "last": i})
    return B


def p3_signals(bars):
    B = five_min(bars)
    out = []
    prev_sh = prev_sl = None
    arm_s = arm_l = None
    for j in range(len(B)):
        cur = B[j]
        fired_s = fired_l = False
        if arm_s is not None:
            if cur["h"] > arm_s["h"]:
                arm_s = None
            elif cur["c"] < arm_s["l"]:
                out.append((cur["last"] + 1, -1, arm_s["h"] + 0.02, arm_s["note"] + ", signal close %s" % hm(
                    bars[cur["last"]]["m"] + 1)))
                arm_s, fired_s = None, True
        if arm_l is not None:
            if cur["l"] < arm_l["l"]:
                arm_l = None
            elif cur["c"] > arm_l["h"]:
                out.append((cur["last"] + 1, 1, arm_l["l"] - 0.02, arm_l["note"] + ", signal close %s" % hm(
                    bars[cur["last"]]["m"] + 1)))
                arm_l, fired_l = None, True
        if j >= 2:
            k = j - 1
            a, b, c = B[k - 1], B[k], B[k + 1]
            if b["h"] > a["h"] and b["h"] > c["h"]:
                if prev_sh is not None and b["h"] < prev_sh:
                    arm_s = {"h": b["h"], "l": b["l"],
                             "note": "swing high %s %.2f < previous %.2f" % (hm(570 + 5 * b["k"]), b["h"], prev_sh)}
                    if not fired_s and cur["c"] < arm_s["l"]:
                        out.append((cur["last"] + 1, -1, arm_s["h"] + 0.02, arm_s["note"] + ", signal close %s" % hm(
                            bars[cur["last"]]["m"] + 1)))
                        arm_s = None
                else:
                    arm_s = None
                prev_sh = b["h"]
            if b["l"] < a["l"] and b["l"] < c["l"]:
                if prev_sl is not None and b["l"] > prev_sl:
                    arm_l = {"h": b["h"], "l": b["l"],
                             "note": "swing low %s %.2f > previous %.2f" % (hm(570 + 5 * b["k"]), b["l"], prev_sl)}
                    if not fired_l and cur["c"] > arm_l["h"]:
                        out.append((cur["last"] + 1, 1, arm_l["l"] - 0.02, arm_l["note"] + ", signal close %s" % hm(
                            bars[cur["last"]]["m"] + 1)))
                        arm_l = None
                else:
                    arm_l = None
                prev_sl = b["l"]
    return out


# ---------------------------------------------------------------- trades

def walk(bars, j0, side, entry, stop, qty):
    """Major's rule. Returns (exit price, exit index, why)."""
    best, armed = entry, False
    lock = entry + side * LOCK / qty
    for j in range(j0, len(bars)):
        x = bars[j]
        if side > 0:
            if x["o"] <= stop:
                return x["o"], j, "trail" if armed else "stop"
            if x["l"] <= stop:
                return stop, j, "trail" if armed else "stop"
        else:
            if x["o"] >= stop:
                return x["o"], j, "trail" if armed else "stop"
            if x["h"] >= stop:
                return stop, j, "trail" if armed else "stop"
        if x["m"] >= 954:
            return x["c"], j, "15:54"
        best = max(best, x["h"]) if side > 0 else min(best, x["l"])
        if not armed and (best - entry) * side * qty >= ARM - 1e-9:
            armed = True
        if armed:
            tr = best * (1 - side * TRAIL)
            new = cents_stop(max(lock, tr) if side > 0 else min(lock, tr), side)
            if (side > 0 and new > stop) or (side < 0 and new < stop):
                stop = new
    return bars[-1]["c"], len(bars) - 1, "open (marked at last bar)"


def run_day(sigs, bars, read, log=None):
    """sigs: [(entry index, side, stop, note)]; read(E) -> DAY read. Returns the trades."""
    trades, last_exit, entries = [], -1, 0
    for ei, side, stop, note in sorted(sigs, key=lambda s: s[0]):
        why = None
        if ei >= len(bars):
            why = "no next bar"
        elif not (600 <= bars[ei]["m"] <= 930):
            why = "entry minute outside 10:00-15:30"
        elif ei <= last_exit:
            why = "position open"
        elif entries >= MAX_ENTRIES:
            why = "3 entries already"
        else:
            day = read(bars[ei]["t"])
            if day != side:
                why = "DAY read %s" % {1: "UP", -1: "DOWN", 0: "NEUTRAL"}[day]
            else:
                entry = bars[ei]["o"]
                dist = (stop - entry) * -side
                if dist <= 0:
                    why = "entry beyond the stop"
                elif dist < MIN_DIST:
                    why = "stop distance %.3f < 0.05" % dist
        if why:
            if log is not None:
                log.append((bars[min(ei, len(bars) - 1)]["m"], side, note, "not taken: " + why))
            continue
        qty = int(math.floor(RISK / dist + 1e-9))
        px, xj, xwhy = walk(bars, ei, side, entry, stop, qty)
        pnl = (px - entry) * side * qty - 2 * COST * qty
        t = {"m": bars[ei]["m"], "t": bars[ei]["t"], "side": side, "entry": entry, "stop": stop, "qty": qty,
             "exit": px, "xm": bars[xj]["m"], "why": xwhy, "pnl": pnl, "note": note}
        trades.append(t)
        if log is not None:
            log.append((t["m"], side, note, "TRADE"))
        last_exit, entries = xj, entries + 1
    return trades


def rule_sigs(rule, bars):
    if rule == "P1":
        return pull_signals(bars, mid_band(bars))
    if rule == "P2":
        return pull_signals(bars, vwap(bars))
    return p3_signals(bars)


RULES = (("P1", "pullback to the middle band (SMA20, 1-minute)"), ("P2", "pullback to session VWAP"),
         ("P3", "lower high / higher low (5-minute swings)"))


# ---------------------------------------------------------------- reports

def half_lines(tag, rows, h1):
    a = b95.stats([r[3] for r in rows])
    x = b95.stats([r[3] for r in rows if h1(r[0])])
    y = b95.stats([r[3] for r in rows if not h1(r[0])])
    print("   %-20s %s | %s | %s" % (tag, b95.f_all(a), b95.f_half(x), b95.f_half(y)))
    return a, x, y


H1 = (lambda d: d.year <= 2021)
P_SUMMARY = []
NC_SUMMARY = []


def p_report(rule, name, T):
    rows = [(d, t["t"], t["side"], t["pnl"]) for d, t in T]
    print("== %s %s" % (rule, name))
    print("   %-20s %-66s | %-41s | %s" % ("", "all years", "2016-2021", "2022-2026"))
    allr = half_lines("all", rows, H1)
    lo = half_lines("long", [r for r in rows if r[2] > 0], H1)
    sh = half_lines("short", [r for r in rows if r[2] < 0], H1)
    whys = {}
    for _, t in T:
        w = whys.setdefault(t["why"], [0, 0.0])
        w[0] += 1
        w[1] += t["pnl"]
    print("   exits: " + "; ".join("%s %d ($%+.0f)" % (k, v[0], v[1]) for k, v in sorted(whys.items())))
    days = len(set(d for d, _ in T))
    print("   trade days %d; avg shares %.0f; avg stop distance $%.3f" % (
        days, sum(t["qty"] for _, t in T) / max(len(T), 1),
        sum(abs(t["entry"] - t["stop"]) for _, t in T) / max(len(T), 1)))
    for y in range(2016, 2027):
        s = b95.stats([r[3] for r in rows if r[0].year == y])
        print("     %d n %4d win %5.1f%% total $%+8.0f avg $%+7.2f" % (y, s["n"], s["win"], s["total"], s["avg"]))
    print()
    P_SUMMARY.append((rule, allr, lo[0], sh[0]))


def nochase_report(cid, rows, idx, h1=None):
    h1 = h1 or H1
    lab = ("2016-2021", "2022-2026") if h1(dt.date(2021, 6, 1)) and not h1(dt.date(2022, 6, 1)) else \
        ("first half", "second half")
    print("   NOCHASE on %s: %d trades (%d long, %d short)" % (cid, len(rows), sum(1 for r in rows if r[2] > 0),
                                                              sum(1 for r in rows if r[2] < 0)))
    print("   %-20s %-66s | %-41s | %s" % ("", "all years", lab[0], lab[1]))
    base = half_lines("none", rows, h1)
    meas = [(r, idx.chase(r[0], r[1], r[2])) for r in rows]
    out = {"card": cid, "base": base, "f": {}}
    for pct in NC_PCTS:
        x = pct / 100.0
        keep = [r for r, c in meas if c is None or c <= x]
        drop = [r for r, c in meas if c is not None and c > x]
        tag = "NC%.2f" % pct
        fk = half_lines(tag + " kept", keep, h1)
        fd = half_lines(tag + " dropped", drop, h1)
        half_lines("  dropped long", [r for r in drop if r[2] > 0], h1)
        half_lines("  dropped short", [r for r in drop if r[2] < 0], h1)
        ok = (fk[1]["n"] > 0 and fk[2]["n"] > 0 and fk[1]["avg"] > base[1]["avg"] and fk[2]["avg"] > base[2]["avg"]
              and fd[0]["n"] > 0 and fd[0]["total"] < 0)
        print("   %s gate: avg %s %+.2f vs %+.2f, %s %+.2f vs %+.2f, dropped net $%+.0f -> %s" % (
            tag, lab[0], fk[1]["avg"], base[1]["avg"], lab[1], fk[2]["avg"], base[2]["avg"], fd[0]["total"],
            "PASS" if ok else "FAIL"))
        out["f"][pct] = (fk, fd, ok)
    nm = sum(1 for _, c in meas if c is None)
    if nm:
        print("   (%d trades had no signal minute and are always kept)" % nm)
    NC_SUMMARY.append(out)
    print()


class Idx(object):
    """QQQ 1-minute highs, lows and closes by day, for the NOCHASE measure."""

    def __init__(self, days):
        self.D = {}
        for d, b in days.items():
            self.D[d] = ([x["t"] for x in b], [x["h"] for x in b], [x["l"] for x in b], [x["c"] for x in b])

    def chase(self, d, E, side):
        """How far the signal close already ran: short (15-min high - close) / high, long (close - low) / low."""
        D = self.D.get(d)
        if D is None:
            return None
        ts, h, lo, c = D
        n = bisect.bisect_right(ts, E - 60)
        if n == 0:
            return None
        k = bisect.bisect_left(ts, ts[n - 1] - 840)
        if side < 0:
            hi = max(h[k:n])
            return (hi - c[n - 1]) / hi
        low = min(lo[k:n])
        return (c[n - 1] - low) / low


# ---------------------------------------------------------------- 14 Dec 2026 replay

def load_today():
    if not os.path.exists(TODAY_FILE):
        return None, None
    j = json.load(open(TODAY_FILE))["chart"]["result"][0]
    q = j["indicators"]["quote"][0]
    asof = j["meta"].get("regularMarketTime")
    bars = []
    for i, ts in enumerate(j["timestamp"]):
        if ts % 60 or None in (q["open"][i], q["high"][i], q["low"][i], q["close"][i]):
            continue
        t = dt.datetime.fromtimestamp(ts, NY)
        m = t.hour * 60 + t.minute
        if t.date() != TODAY or not 570 <= m < 960:
            continue
        if asof is not None and ts + 60 > asof:
            continue
        bars.append({"t": ts, "m": m, "o": q["open"][i], "h": q["high"][i], "l": q["low"][i], "c": q["close"][i],
                     "v": q["volume"][i] or 0})
    return bars, asof


def replay_today():
    print("REPLAY 14 Dec 2026 (Yahoo 1-minute QQQ, %s)" % TODAY_FILE)
    bars, asof = load_today()
    if not bars:
        print("   no bars for 14 Dec 2026 in the file\n")
        return {}
    print("   %d regular-session bars %s..%s (file time %s New York); day not over: positions still open are"
          " marked at the last bar" % (len(bars), hm(bars[0]["m"]), hm(bars[-1]["m"]),
                                       dt.datetime.fromtimestamp(asof, NY).strftime("%H:%M:%S") if asof else "?"))
    tr = b97b.TrendDay({TODAY: bars})
    read = (lambda E: tr.day_read(TODAY, E))
    reads = []
    for b in bars:
        if b["m"] % 10 == 0 and b["m"] >= 600:
            reads.append("%s %s" % (hm(b["m"]), {1: "UP", -1: "DOWN", 0: "NEUT"}[read(b["t"])]))
    print("   DAY read at each 10 minutes: " + ", ".join(reads))
    hi = max(bars, key=lambda x: x["h"])
    lo = min(bars, key=lambda x: x["l"])
    print("   day high %.2f at %s, day low %.2f at %s, last close %.2f" % (hi["h"], hm(hi["m"]), lo["l"], hm(lo["m"]),
                                                                       bars[-1]["c"]))
    res = {}
    for rule, name in RULES:
        log = []
        T = run_day(rule_sigs(rule, bars), bars, read, log)
        print("   %s %s: %d trades, $%+.2f" % (rule, name, len(T), sum(t["pnl"] for t in T)))
        for m, side, note, what in log:
            if what != "TRADE" and not (600 <= m <= 930):
                continue
            print("      %s %-5s %s: %s" % (hm(m), "long" if side > 0 else "short", note, what))
        for t in T:
            print("      TRADE %s %s entry %.2f stop %.2f shares %d -> exit %s %.2f (%s) $%+.2f" % (
                hm(t["m"]), "long" if t["side"] > 0 else "short", t["entry"], t["stop"], t["qty"], hm(t["xm"]),
                t["exit"], t["why"], t["pnl"]))
        res[rule] = T
    idx = Idx({TODAY: bars})
    for var, cid in (("JB1", "v-qqq-jb1-bb"), ("JB2", "v-qqq-jb2-bb")):
        mine = b95.jb_day(var, bars)
        print("   %s entries today on these bars (batch 85/87 rule and exits, 74 shares): %d" % (cid, len(mine)))
        for m, s, p in mine:
            e = [b for b in bars if b["m"] == m][0]
            c = idx.chase(TODAY, e["t"], s)
            print("      %s %-5s entry %.2f, %s $%+.2f; DAY %s; ran %.3f%% from the 15-min %s -> NOCHASE 0.20%% %s,"
                  " 0.30%% %s, 0.40%% %s" % (
                      hm(m), "long" if s > 0 else "short", e["o"], "exit", p * 74 - 2 * 0.01 * 74,
                      {1: "UP", -1: "DOWN", 0: "NEUT"}[read(e["t"])], 100 * c, "high" if s < 0 else "low",
                      *("drop" if c > x / 100 else "keep" for x in NC_PCTS[1:2] + NC_PCTS[0:1] + NC_PCTS[2:])))
    print()
    return res


# ---------------------------------------------------------------- main

def main():
    days = b95.b88.load()
    trend = b97b.TrendDay(days)
    print("Batch 98: early entries P1 (middle-band pullback), P2 (VWAP pullback), P3 (lower high / higher low)")
    print("with Jose's DAY read, Major's exit, $100 risk; and the NOCHASE filter on the batch 95 lines.")
    print("QQQ 1-minute %s..%s. Rules committed before the run.\n" % (min(days), max(days)))
    sys.stdout.flush()
    P = {r: [] for r, _ in RULES}
    for d in sorted(days):
        b = days[d]
        if not (b95.b88.START <= d <= b95.b88.END) or b95.di.is_early_close(d) or len(b) < 385 or b[-1]["m"] < 954:
            continue
        read = (lambda E, d=d: trend.day_read(d, E))
        for rule, _ in RULES:
            for t in run_day(rule_sigs(rule, b), b, read):
                P[rule].append((d, t))
    print("EARLY ENTRY RULES (QQQ, $100 risk, Major's exit, 1 cent a side)\n")
    for rule, name in RULES:
        p_report(rule, name, P[rule])
    sys.stdout.flush()
    idx = Idx(days)
    del trend

    def capture(cid, rows, trend_, h1=None, note=""):
        base_id = cid.split(" ")[0]
        if base_id in NC_LINES:
            nochase_report(base_id, rows, idx, h1)
        else:
            print("   (not a NOCHASE line in this batch)\n")

    b95.report = capture
    print("NOCHASE ON THE BATCH 95 LINES (each route's own check lines first)\n")
    b95.desk_route(days, None)
    sys.stdout.flush()
    b95.b88_route(days, None)
    sys.stdout.flush()
    del days
    b95.jb_route(None)
    sys.stdout.flush()
    replay = replay_today()

    print("SUMMARY")
    print("Early entries (per-trade $ after 1 cent a side; $100 risk; Major's exit; DAY read; QQQ 2016-2026-12-10)")
    for rule, (a, x, y), lo, sh in P_SUMMARY:
        T = replay.get(rule, [])
        print("%s n %d win %.1f%% avg $%+.2f t %+.2f | 2016-2021 avg $%+.2f (n %d) | 2022-2026 avg $%+.2f (n %d) |"
              " long n %d avg $%+.2f | short n %d avg $%+.2f | 14 Dec: %d trades $%+.2f" % (
                  rule, a["n"], a["win"], a["avg"], a["t"], x["avg"], x["n"], y["avg"], y["n"], lo["n"], lo["avg"],
                  sh["n"], sh["avg"], len(T), sum(t["pnl"] for t in T)))
    print("NOCHASE (0.30%% primary; gate = batch 95's rule)")
    for o in NC_SUMMARY:
        b = o["base"]
        fk, fd, ok = o["f"][0.30]
        print("%-28s n %d avg $%+.2f t %+.2f H1 %+.2f H2 %+.2f | NC0.30 n %d avg $%+.2f t %+.2f H1 %+.2f H2 %+.2f"
              " dropped %d $%+.0f %s | NC0.20 %s | NC0.40 %s" % (
                  o["card"], b[0]["n"], b[0]["avg"], b[0]["t"], b[1]["avg"], b[2]["avg"], fk[0]["n"], fk[0]["avg"],
                  fk[0]["t"], fk[1]["avg"], fk[2]["avg"], fd[0]["n"], fd[0]["total"], "PASS" if ok else "fail",
                  "PASS" if o["f"][0.20][2] else "fail", "PASS" if o["f"][0.40][2] else "fail"))


if __name__ == "__main__":
    main()
