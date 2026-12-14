"""Batch 107: WATCHER-STEERED ENTRIES WITH STOP-ONLY EXITS (MAJOR'S RULE) on every QQQ / TQQQ paper line.
Jose, 14 Dec 2026 ~15:23 ET: "forget about if the computer thinks that the trend is going another way, it will pull
out of the trade ... We'll put the stop loss, and the stop loss will do that ... I just want the watcher to be able
to tell the desk where the market is going, and then the desk to react to that information." Then: "Do a retest
like that." So the Watcher only steers ENTRIES (a card takes a new trade only in the direction the gate allows);
EXITS are never decided by the Watcher: they are the live desk's exits under MAJOR'S RULE (trader-desk/MAJOR_RULE.md)
as the paper lines run them today. Batches 105 / 106 gated batch 95's trades, whose exits are the cards' OLD exits
(not Major's rule); this batch re-simulates every line with the live exits, so it is new.
Research only: no orders, no broker calls, nothing here changes trader-desk/, a card, a trigger or the live Watcher.
THESE RULES, PARAMETERS, PERIODS AND PASS CRITERIA WERE WRITTEN AND COMMITTED BEFORE THE FIRST RUN.
Any later change is added below as a labelled AMENDMENT and counted as an extra variant.

EXISTING CODE CHECKED FIRST (grep research/ for major, MAJOR_RULE, +200, tp200): research/run_batch98.py walk()
simulates Major's rule as it stood before 11:47 ET (arm at +$200, lock +$100, trail 0.5%, no take). It does NOT match
the live keeper any more: trader-desk/trail_watch.py one_pass() calls take_profit() FIRST on every pass, and
take_profit closes the WHOLE TRADE (every open major-mode line in the same symbol and direction, summed) at market
once its open profit reaches +$200 (TAKE_USD = 200, Jose 14 Dec ~11:47). The per-line arm / lock +$100 / 0.5% trail
still runs below that, so it can only matter when several lines share a symbol and side and the group is under
+$200 while one line alone is over it. research/jb1_bb.py / jb2_bb.py only call trail_watch. So the exit walk is
written here (below), replicating trail_watch.py as it is in this commit.

DATA. QQQ 1-minute SIP research files as run_batch88.load (2016-01-04..2026-12-02 plus the 3-10 Dec 2026 extension),
regular session 09:30-15:59 New York. TRADE DAYS (all lines): run_batch88.START..END (2016-01-04..2026-12-10), not
early-close days (the live checks skip after 12:30 there), at least 385 bars, a bar at or after 15:54, a pivot table
entry (run_batch88.pivot_table) and at least 14 earlier sessions (Card 2 sigma). TQQQ lines: run_batch89.load_tqqq
(2024-12-03..2026-12-10), TQQQ bars aligned to the QQQ minutes with run_batch89.align; signals and gate reads on QQQ.
Prior close and dividend: run_batch88.divs; sigma history: desk_index.moves of every earlier session (14 used), as
run_batch95.b88_route. Card 46 daily rows: (open, high, low, close) of each earlier session from the 1-minute bars.

THE LINES (paper card ids as in MAJOR_RULE.md; the gate uses the batch 95 / 106 card id shown first):
  1 Card 2          i2-noise-band-qqq (paper v-qqq-card2-tp250). WANT line: at each check (the 1-minute bar closing at
                    10:00, 10:30 ... 15:30; desk_index.noise_band_day's wanted position: close beyond the noise band
                    and VWAP, sigma missing = flat) the wanted side W. Open and W differs (flat or the other side) =
                    signal exit at the next minute's open (a flip then enters the other side at the same open, if the
                    gate allows). Flat (also after a stop or a take) and W long / short = NEW entry at the next
                    minute's open. Stop = entry -/+ 0.40%.
  2 Control         i2c-noise-band-qqq-control (paper v-qqq-control-tp250). WANT line, checks 10:15, 10:45 ... 15:45.
                    Stop 0.75%.
  3 Mauricio v1     v-qqq-mauricio-v1. ENTER line: a NEW entry at the next minute's open when the index engine's v1
                    (desk_index.noise_band_day with the card's params, final) ENTERS at that check (10:00 ... 15:30)
                    and the paper line is flat. No signal exit. Stop 1%.
  4 O1              v-qqq-o1. ENTER line on the index engine O1's entries (10:00 ... 15:30). Stop = the index
                    engine's stop for that entry (past the band, max 0.3%). No new entry after 4 paper losers that day.
  5 Card 46         i46-narrow-range-orb-qqq: armed days (desk_index.armed on the earlier sessions), bands = official
                    open -/+ stretch (mean min(h - o, o - l) of the last 10 sessions). First minute before 10:30 whose
                    high reaches the upper band (long) or low the lower band (short); a minute touching both ends the
                    day's scan (as desk_index). Entry = the band (or the minute's open if it opened beyond it), qty =
                    floor(100 / (2 x stretch)) as the live check computes it, stop = the other band. One trade a day.
                    A touch whose side the gate blocks: that band is ignored for the rest of the morning ("keep
                    watching the other band until 10:29").
  6 Card 46C        i46c-narrow-range-orb-qqq-reentry: Card 46, plus after a STOP exit a new entry on the next band
                    touch (a later minute) before 10:30. (The live paper line "card46" is this one: Card 46's first
                    fill counts for both; the desk-wide run uses 46C only.)
  7 Card 2 MP QQQ   v-qqq-card2-mp: WANT line as Card 2 with Major's pivot filter (longs only above the previous week's
                    AND month's floor PP, shorts only below both, run_batch88.mp_ok). Stop = entry -/+ 2.70.
  8 O1 MP QQQ       v-qqq-o1-mp: ENTER line on the index O1-MP entries (O1 with the pivot filter). Stop -/+ 2.70.
                    4-loser rule.
  9 Card 2 MP TQQQ  v-tqqq-card2-mp: the Card 2 MP QQQ signals, filled on TQQQ at the same minute. Stop -/+ 0.33.
 10 O1 MP TQQQ      v-tqqq-o1-mp: the O1 MP QQQ entries, filled on TQQQ. Stop -/+ 0.33. 4-loser rule.
 11 Lag-1           v-qqq-vc-lag1: the vc_shadow rule (run_batch76.run, lag 1, as run_batch95.vc_route) gives the
                    day's side; entry at the 15:30 open; stop 0.5%; its market-on-close exit stays (exit at the 15:59
                    bar's close, not the 15:54 flatten).
  Not covered: JB-1 / JB-1x / JB-2 (their own scripts and watchers, intrabar 1-minute Bollinger entries), M retest
  (removed by Jose at 14:58 ET). Checks are clock minutes; a check bar missing from the data = no check.

MAJOR'S RULE EXITS (trader-desk/trail_watch.py as committed; one walk for every line):
  Size: stop S rounded to the cent toward the entry (trail_watch.cents "stop": long up, short down); shares =
    floor(100 / |entry - S|) (Card 46: floor(100 / (2 x stretch))). Under 1 share, or S not beyond the entry: no entry.
  Each minute of an open trade, in this order:
    at the open: the 15:54 minute (first bar at or after 15:54) = flat at its open (the flatten job; not Lag-1);
      a WANT line's check at the previous minute wanting something else = signal exit at this open;
      an open through the stop = exit at the open (stop leg); an open with the whole trade at or over +$200 = take
      at the open;
    in the minute: low <= stop (long) / high >= stop (short) = exit at the stop; else the whole trade reaching +$200
      (price entry + / - 200 / shares) = take at that price (the stop is assumed hit first when one minute reaches
      both); then the line's best price moves with the minute's high (long) / low (short) and, once the line's own
      open profit at its best price is >= +$200 and it is still open, it is ARMED: stop = the tighter of the lock
      price (entry + / - 100 / shares, cents "stop") and 0.5% behind the best price, cents "stop", only in the
      trade's favour, effective from the next minute (trail_watch's major branch).
    The entry minute: no open checks (the entry fills at its open, or at the band for Card 46).
  Costs: 1 cent a share a side ($0.02 x shares a round trip), no commission (Alpaca). P&L $ = side x (exit - entry)
  x shares - costs.
  PER CARD (the tested cells) each line runs ALONE, so the take is the line's own +$200 and the arm never triggers.
  DESK-WIDE runs lines 1-4, 6-11 TOGETHER minute by minute: the take sums every open line in the same symbol and
  side (the keeper's take_profit grouping), the per-line arm / lock / trail runs below it, and the $750 daily loss
  limit is applied to new entries (today's realised loss on closed trades + $100 must be <= $750). Positions are
  not netted across lines (Alpaca netting not modelled).
  After an exit: a WANT line may enter again at a later check (a check at or after the exit minute; a signal exit
  re-reads the same check, so a flip enters at once); an ENTER line needs the index entry at a check at or after
  the exit minute (and flat at that check).

THE GATES, applied to ENTRIES ONLY (a blocked entry is not taken; the line stays flat and the card's next check or
touch may enter later if the gate then allows; exits are never changed). Read at E = the start of the minute in which
the entry fills (Card 46: the touch minute), QQQ closed bars only:
  NONE      no gate (the baseline).
  LIVE      Rule Number One as it runs now: run_batch105.live_keep (IMPORTED) on run_batch105.Lines DAY / OPEN reads
            and batch 95's Trend F1 / F2 / F4 at E, filter per line from desk.card_filter(card id).
  V2I       Watcher V2 INTERMEDIATE read (run_batch106.V2, IMPORTED: per session from 09:30, no read yet = allowed):
            a long is blocked when it is DOWN, a short when UP.
  V2D       the same with the V2 DAY read.
  V2B       blocked if V2I OR V2D is against (both must not be against).
  V2D+LIVE  allowed iff V2D allows it AND LIVE allows it.
  Tested: LIVE, V2I, V2D, V2B, V2D+LIVE = 5 per card. V2 spec checked against trader/research/watcher_v_next.json
  (run_batch106.check_spec). NO LOOK-AHEAD CHECK: run_batch106.lookahead_check (seed 106, 400 random entries of
  the NONE runs, V2 recomputed from the 30 previous sessions plus only the bars closed by E); a mismatch is printed
  as a FAILED CHECK at the top of the results.

PERIODS: dev 2016-01-01..2021-12-31, check 2022-01-01..2023-12-31, hold-out 2024-01-01..end (run_batch105.PERIODS),
all run once in the same run.
DEFINITIONS (a gated run is re-simulated, so it is not a subset of NONE): ALL = the NONE run's trades. KEPT = the
gated run's trades. DROPPED = the NONE trades (same day, entry minute and side; desk-wide also the same line) that the
gated run does not take, at their NONE $. ADDED (information) = gated trades that NONE does not have (re-entries).
PASS for a variant on a card (batch 106's rule): in every period where the card has NONE trades, the kept trades'
avg $ > all trades' avg $ (a period with trades but none kept fails); AND the dropped trades' full-sample avg $ < 0
(nothing dropped = FAIL). The TQQQ lines (hold-out only) are judged on their periods.
DESK-WIDE: the joint run above, the same pass rule on its rows (PASS / FAIL); also, for information, the per-card
runs pooled (lines 1-4, 6-11).
REPORT per card and variant: n, avg $, t, total $, max drawdown of the cumulative $ curve (trades in entry order),
per period, long / short, for ALL, KEPT, DROPPED, ADDED; entry attempts and how many the gate blocked; exit reasons.
Summary tables: PASS / FAIL with kept and dropped avg; total $ and max drawdown kept vs all.
LUCK CONTROL: for each card and tested variant (55 cells), 200 random gates (seed 107): each entry attempt is blocked
independently with probability q = the real gate's blocked attempts / attempts in that cell (cells with q = 0 or 1
fail by the rule and have chance 0), the line re-simulated, judged by the same pass rule. Printed: expected passes
by chance (sum of per-cell pass rates), the 95th percentile and maximum of the chance pass count over the 200 draws
(one random gate per cell per draw), and the share of draws with at least the observed number of passes. Random
gates ignore the correlation between variants (information).

TODAY'S REPLAY (14 Dec 2026): QQQ IEX 1-minute bars from scratchpad/b106/, b104/ or b105/ qqq_iex_1m_1214.json (the
newest file present; $B107_TODAY overrides; only bars closed by the file time), 11 Dec bars scratchpad/b105/
qqq_1m_1211.json, history from the research data (30 sessions for the reads, as batch 106; 120 for pivots and
Card 46). Missing IEX minutes are filled with a flat bar at the previous close (volume 0) so the check clock is
kept. The day is not over: a trade still open at the last bar is marked at its close. Lines 1-8 (no TQQQ file;
Lag-1 enters at 15:30). Printed per line and gate: each attempt (time, side, gate reads, taken or blocked) and each
trade (entry, stop, shares, exit, why, $), and the desk-wide joint total per gate.
Usage: python3 -I research/run_batch107.py > trader/research/batch107_out.txt

AMENDMENTS: none.
"""
import bisect
import datetime as dt
import math
import os
import random
import sys
from zoneinfo import ZoneInfo

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(REPO, "trader-desk"))
sys.path.insert(0, HERE)
import run_batch95 as b95  # noqa: E402
import run_batch88 as b88  # noqa: E402
import run_batch89 as b89  # noqa: E402
import run_batch76 as b76  # noqa: E402
import run_batch105 as b105  # noqa: E402
import run_batch106 as b106  # noqa: E402
import desk  # noqa: E402

core = b95.core
dix = b88.dix
ie = b95.ie
NY = ZoneInfo("America/New_York")
SCRATCH = b95.SCRATCH
TODAY, PREV = dt.date(2026, 12, 14), dt.date(2026, 12, 11)
PREV_FILE = os.path.join(SCRATCH, "b105", "qqq_1m_1211.json")
PERIODS = b105.PERIODS
VARIANTS = ("NONE", "LIVE", "V2I", "V2D", "V2B", "V2D+LIVE")
TESTED = VARIANTS[1:]
RISK, TAKE, LOCK, TRAIL, COST = 100.0, 200.0, 100.0, 0.005, 0.01
DAY_LIMIT = 750.0
SEED, NRAND = 107, 200
DIRW = {1: "UP", -1: "DOWN", 0: "NONE"}
stats, in_p, fs = b105.stats, b105.in_p, b105.fs

# kind: want / enter / orb. stop: (pct, x) | (abs, x) | (index,) | (band,). flat: 1554 | close.
CARDS = [
    {"cid": "i2-noise-band-qqq", "name": "Card 2", "kind": "want", "src": "c2", "stop": ("pct", 0.40), "sym": "QQQ"},
    {"cid": "i2c-noise-band-qqq-control", "name": "Control", "kind": "want", "src": "ctl", "stop": ("pct", 0.75),
     "sym": "QQQ"},
    {"cid": "v-qqq-mauricio-v1", "name": "Mauricio v1", "kind": "enter", "src": "v1", "stop": ("pct", 1.0),
     "sym": "QQQ"},
    {"cid": "v-qqq-o1", "name": "O1", "kind": "enter", "src": "o1", "stop": ("index",), "sym": "QQQ", "losers": 4},
    {"cid": "i46-narrow-range-orb-qqq", "name": "Card 46", "kind": "orb", "src": "orb", "stop": ("band",),
     "sym": "QQQ", "reentry": False, "desk": False},
    {"cid": "i46c-narrow-range-orb-qqq-reentry", "name": "Card 46C", "kind": "orb", "src": "orb", "stop": ("band",),
     "sym": "QQQ", "reentry": True},
    {"cid": "v-qqq-card2-mp", "name": "Card 2 MP QQQ", "kind": "want", "src": "c2mp", "stop": ("abs", 2.70),
     "sym": "QQQ"},
    {"cid": "v-qqq-o1-mp", "name": "O1 MP QQQ", "kind": "enter", "src": "o1mp", "stop": ("abs", 2.70), "sym": "QQQ",
     "losers": 4},
    {"cid": "v-tqqq-card2-mp", "name": "Card 2 MP TQQQ", "kind": "want", "src": "c2mp", "stop": ("abs", 0.33),
     "sym": "TQQQ"},
    {"cid": "v-tqqq-o1-mp", "name": "O1 MP TQQQ", "kind": "enter", "src": "o1mp", "stop": ("abs", 0.33),
     "sym": "TQQQ", "losers": 4},
    {"cid": "v-qqq-vc-lag1", "name": "Lag-1", "kind": "enter", "src": "lag1", "stop": ("pct", 0.5), "sym": "QQQ",
     "flat": "close"},
]
CARD_FILES = {"v1": "variant_cards/v-qqq-mauricio-v1.json", "o1": "variant_cards/v-qqq-o1.json",
              "o1mp": "variant_cards/v-qqq-o1-mp.json"}


def hm(m):
    return "%02d:%02d" % (m // 60, m % 60)


def cents_stop(x, side):
    """trail_watch.cents(x, side, "stop"): long up, short down (the risk never exceeds the line's risk)."""
    return math.ceil(x * 100 - 1e-6) / 100 if side > 0 else math.floor(x * 100 + 1e-6) / 100


# ---------------------------------------------------------------- per-day signals

def prep_day(d, bars, h14, pc, div, pv, daily_prev, lag_side, ib, cards_json, replay=False):
    """Signals of every line for one day. Returns a dict, or None when the day has no Card 2 sigma."""
    n = len(bars)
    F = next((i for i, b in enumerate(bars) if b["m"] >= 954), None)
    if F is None:
        F = n                                        # replay: the day is not over
    D = {"d": d, "B": bars, "TQ": ib, "F": F, "n": n, "ev": {}, "chk": {}, "replay": replay}
    sig = dix.sigma_from(h14, 14, 10)
    ok = bool(bars) and bool(sig) and pc is not None and len(h14) >= 14
    t0 = bars[0]["t"]
    if ok:
        o = bars[0]["o"]
        up, lo = max(o, pc - div), min(o, pc - div)
        vw = dix.vwap_line(bars)
        for src, off, last, piv in (("c2", 0, 360, False), ("ctl", 15, 375, False), ("c2mp", 0, 360, True)):
            chk = {}
            for i, b in enumerate(bars):
                m = dix.minute_of(b, t0)
                if m < 30 + off or (m - off) % 30 or m > last or i + 1 >= F:
                    continue
                s = sig.get(m)
                if s is None:
                    w = 0
                else:
                    ub, lb = up * (1 + s), lo * (1 - s)
                    w = 1 if (b["c"] > ub and b["c"] > vw[i]) else (-1 if (b["c"] < lb and b["c"] < vw[i]) else 0)
                    if w and piv and (pv is None or not b88.mp_ok(w, b["c"], pv)):
                        w = 0
                chk[i] = w
            D["chk"][src] = chk
            D["ev"][src] = [(i, w, None) for i, w in sorted(chk.items()) if w]
        pvd = {"w": pv["w"]["PP"], "m": pv["m"]["PP"]} if pv else None
        tix = {b["t"]: i for i, b in enumerate(bars)}
        for src in ("v1", "o1", "o1mp"):
            tr, _, _ = dix.noise_band_day(cards_json[src], bars, h14, pc, div, True, pvd)
            ev = []
            for t in tr:
                e = tix.get(t["entry_t"])
                if e is None or e < 1 or e >= F:
                    continue
                if dix.minute_of(bars[e - 1], t0) > 360:
                    continue
                ev.append((e - 1, t["side"], t.get("stop")))
            D["ev"][src] = ev
    # Card 46
    ok46, why = dix.armed(daily_prev)
    D["ev"]["orb"] = []
    if ok46 and bars:
        st_ = sum(min(r["h"] - r["o"], r["o"] - r["l"]) for r in daily_prev[-10:]) / 10.0
        if st_ > 0:
            o = bars[0]["o"]
            upb, dnb = o + st_, o - st_
            end = core.ts_at(d, "10:30")
            touches = []
            for k, b in enumerate(bars):
                if b["t"] >= end or k >= F:
                    break
                hu, hd = b["h"] >= upb, b["l"] <= dnb
                if hu and hd:
                    break
                if hu or hd:
                    touches.append((k, 1 if hu else -1, None))
            D["ev"]["orb"] = touches
            D["orb"] = {"up": upb, "dn": dnb, "stretch": st_, "qty": int(math.floor(RISK / (2 * st_) + 1e-9)),
                        "why": why}
    # Lag-1: entry at the 15:30 open
    D["ev"]["lag1"] = []
    if lag_side:
        k = next((i for i, b in enumerate(bars) if b["m"] == 930), None)
        if k is not None and k >= 1:
            D["ev"]["lag1"].append((k - 1, lag_side, None))
    return D


def entry_px(card, D, e, side):
    """(bars, entry price, stop, shares) or None."""
    B = D["TQ"] if card["sym"] == "TQQQ" else D["B"]
    if B is None or B[e] is None:
        return None
    if card["kind"] == "orb":
        o = D["orb"]
        P = max(o["up"], B[e]["o"]) if side > 0 else min(o["dn"], B[e]["o"])
        S = cents_stop(o["dn"] if side > 0 else o["up"], side)
        q = o["qty"]
    else:
        P = B[e]["o"]
        k = card["stop"]
        if k[0] == "pct":
            S = cents_stop(P * (1 - side * k[1] / 100.0), side)
        elif k[0] == "abs":
            S = cents_stop(P - side * k[1], side)
        else:
            S = cents_stop(D["_istop"], side)
        if (P - S) * side <= 0:
            return None
        q = int(math.floor(RISK / abs(P - S) + 1e-9))
    if q < 1 or (P - S) * side <= 0:
        return None
    return B, P, S, q


def walk(card, D, B, e, side, P, S, q):
    """Alone: (exit index, exit price, why). Major's rule exits as in the docstring."""
    take = P + side * TAKE / q
    chk = D["chk"].get(card["src"]) if card["kind"] == "want" else None
    F = None if card.get("flat") == "close" else D["F"]
    n = len(B)
    for j in range(e, n):
        b = B[j]
        if F is not None and j == F and not D["replay"]:
            return j, b["o"], "flat"
        if b is None:
            continue
        if j > e:
            if chk is not None and chk.get(j - 1, side) != side:
                return j, b["o"], "signal"
            if side * (b["o"] - S) <= 0:
                return j, b["o"], "stop"
            if side * (b["o"] - take) >= 0:
                return j, b["o"], "take"
        if (side > 0 and b["l"] <= S) or (side < 0 and b["h"] >= S):
            return j, S, "stop"
        if (side > 0 and b["h"] >= take) or (side < 0 and b["l"] <= take):
            return j, take, "take"
    if card.get("flat") == "close" and not D["replay"]:
        return n - 1, B[n - 1]["c"], "close"
    return n - 1, B[n - 1]["c"], "open (marked)"


# ---------------------------------------------------------------- the gates

class Gates(object):
    def __init__(self, lines, trend, v2):
        self.lines, self.trend, self.v2 = lines, trend, v2
        self.memo = {}

    def reads(self, cid, d, E, side):
        key = (cid, d, E, side)
        r = self.memo.get(key)
        if r is None:
            st_ = self.lines.state(d, E)
            f = self.trend.get(d, E)
            Dl = self.lines.D.get(d)
            t930 = Dl["t930"] if Dl else core.ts_at(d, "09:30")
            rd = self.v2.read(d, E)
            k = b106.decisions(cid, E, side, st_, f, t930, rd)
            k["NONE"] = True
            r = {"k": k, "INT": rd["INT"], "DAY": rd["DAY"], "f": f, "DAYr": st_.get("DAY", 0),
                 "OPEN": st_.get("OPEN", 0)}
            self.memo[key] = r
        return r

    def fn(self, v):
        return lambda card, D, E, side: self.reads(card["cid"], D["d"], E, side)["k"][v]


# ---------------------------------------------------------------- one line alone

WALKS = {}


def sim_card(card, gate, DAYS, log=None):
    """Returns (rows, attempts, blocked). rows: (d, E, side, pnl, key, why)."""
    rows, att, blk = [], 0, 0
    src, kind = card["src"], card["kind"]
    for D in DAYS:
        ev = D["ev"].get(src)
        if not ev:
            continue
        B = D["TQ"] if card["sym"] == "TQQQ" else D["B"]
        if B is None:
            continue
        free, losers, blocked = -1, 0, set()
        for c, side, istop in ev:
            if c < free:
                continue
            e = c if kind == "orb" else c + 1
            if kind == "orb" and side in blocked:
                continue
            if card.get("losers") and losers >= card["losers"]:
                break
            D["_istop"] = istop
            px = entry_px(card, D, e, side)
            if px is None:
                continue
            Bx, P, S, q = px
            E = Bx[e]["t"]
            att += 1
            if not gate(card, D, E, side):
                blk += 1
                if kind == "orb":
                    blocked.add(side)
                if log is not None:
                    log.append(("blocked", card, D, e, side, E))
                continue
            key = (card["cid"], D["d"], e, side)
            w = WALKS.get(key)
            if w is None:
                w = walk(card, D, Bx, e, side, P, S, q)
                if not D["replay"]:
                    WALKS[key] = w
            j, x, why = w
            pnl = side * (x - P) * q - 2 * COST * q
            rows.append((D["d"], E, side, pnl, (D["d"], e, side), why))
            if log is not None:
                log.append(("trade", card, D, e, side, E, P, S, q, j, x, why, pnl))
            if pnl < 0:
                losers += 1
            if why in ("flat", "close", "open (marked)"):
                break
            if kind == "orb":
                if not card.get("reentry") or why != "stop":
                    break
                free = j + 1
            elif why == "signal":
                free = j - 1
            else:
                free = j
    return rows, att, blk


# ---------------------------------------------------------------- the desk, all lines together

def sim_desk(cards, gate, DAYS, log=None):
    """Joint run: keeper take on the whole trade per (symbol, side), per-line arm / lock / trail, $750 limit."""
    rows = []
    for D in DAYS:
        act = [c for c in cards if D["ev"].get(c["src"]) and (c["sym"] != "TQQQ" or D["TQ"] is not None)]
        if not act:
            continue
        n, F = D["n"], D["F"]
        evb = set()
        L = []
        for c in act:
            ent = {}
            for cc, side, istop in D["ev"][c["src"]]:
                k = cc if c["kind"] == "orb" else cc + 1
                ent.setdefault(k, (side, istop))
                evb.add(k)
            L.append({"c": c, "B": D["TQ"] if c["sym"] == "TQQQ" else D["B"], "ent": ent, "pos": 0, "last_exit": -1,
                      "last_why": None, "losers": 0, "blocked": set(), "done": False, "ntr": 0,
                      "chk": D["chk"].get(c["src"]) if c["kind"] == "want" else None})
        evs = sorted(evb)
        realised = 0.0
        j = 0

        def close(l, jj, x, why):
            nonlocal realised
            p = l["side"] * (x - l["P"]) * l["q"] - 2 * COST * l["q"]
            rows.append((D["d"], l["E"], l["side"], p, (l["c"]["cid"], D["d"], l["e"], l["side"]), why, l["c"]["cid"]))
            realised += p
            if p < 0:
                l["losers"] += 1
            l["pos"], l["last_exit"], l["last_why"] = 0, jj, why
            if why in ("flat", "close", "open (marked)"):
                l["done"] = True

        def open_(l, jj, P, S, q, side, E):
            l.update(pos=1, side=side, P=P, S=S, q=q, e=jj, E=E, best=P, armed=False,
                     lock=cents_stop(P + side * LOCK / q, side), take=P + side * TAKE / q)
            l["ntr"] += 1

        def group_take(jj, at_open):
            groups = {}
            for l in L:
                if l["pos"] and l["B"][jj] is not None and (not at_open or jj > l["e"]):
                    groups.setdefault((l["c"]["sym"], l["side"]), []).append(l)
            for (sym, side), xs in groups.items():
                Q = sum(l["q"] for l in xs)
                EQ = sum(l["P"] * l["q"] for l in xs)
                pstar = (EQ + side * TAKE) / Q
                b = xs[0]["B"][jj]
                if at_open:
                    if side * (b["o"] - pstar) >= 0:
                        for l in xs:
                            close(l, jj, b["o"], "take")
                elif (side > 0 and b["h"] >= pstar) or (side < 0 and b["l"] <= pstar):
                    for l in xs:
                        close(l, jj, pstar, "take")

        def attempt(l, jj, side, istop):
            c = l["c"]
            if c.get("losers") and l["losers"] >= c["losers"]:
                return
            if max(0.0, -realised) + RISK > DAY_LIMIT:
                return
            D["_istop"] = istop
            px = entry_px(c, D, jj, side)
            if px is None:
                return
            Bx, P, S, q = px
            E = Bx[jj]["t"]
            if not gate(c, D, E, side):
                if c["kind"] == "orb":
                    l["blocked"].add(side)
                return
            open_(l, jj, P, S, q, side, E)

        while j < n:
            if not any(l["pos"] for l in L):
                k = bisect.bisect_left(evs, j)
                if k >= len(evs):
                    break
                j = evs[k]
            # at the open
            for l in L:
                if not l["pos"]:
                    continue
                b = l["B"][j]
                if l["c"].get("flat") != "close" and j == F and not D["replay"]:
                    close(l, j, b["o"], "flat")
                    continue
                if b is None or j <= l["e"]:
                    continue
                if l["chk"] is not None and l["chk"].get(j - 1, l["side"]) != l["side"]:
                    close(l, j, b["o"], "signal")
                elif l["side"] * (b["o"] - l["S"]) <= 0:
                    close(l, j, b["o"], "stop")
            group_take(j, True)
            if j < F or D["replay"]:
                for l in L:
                    c = l["c"]
                    if l["pos"] or l["done"] or c["kind"] == "orb" or j not in l["ent"]:
                        continue
                    if l["B"][j] is None:
                        continue
                    ok = l["last_exit"] <= j - 1 or (l["last_why"] == "signal" and l["last_exit"] == j)
                    if ok:
                        attempt(l, j, *l["ent"][j])
                for l in L:
                    c = l["c"]
                    if c["kind"] != "orb" or l["pos"] or l["done"] or j not in l["ent"]:
                        continue
                    if l["ntr"] and (not c.get("reentry") or l["last_why"] != "stop" or l["last_exit"] >= j):
                        continue
                    side = l["ent"][j][0]
                    if side in l["blocked"]:
                        continue
                    attempt(l, j, side, None)
            # in the minute
            for l in L:
                if not l["pos"]:
                    continue
                b = l["B"][j]
                if b is None:
                    continue
                if (l["side"] > 0 and b["l"] <= l["S"]) or (l["side"] < 0 and b["h"] >= l["S"]):
                    close(l, j, l["S"], "stop")
            group_take(j, False)
            for l in L:
                if not l["pos"]:
                    continue
                b = l["B"][j]
                if b is None:
                    continue
                s = l["side"]
                l["best"] = max(l["best"], b["h"]) if s > 0 else min(l["best"], b["l"])
                if not l["armed"] and s * (l["best"] - l["P"]) * l["q"] >= TAKE:
                    l["armed"] = True
                if l["armed"]:
                    tr = l["best"] * (1 - s * TRAIL)
                    new = cents_stop(max(l["lock"], tr) if s > 0 else min(l["lock"], tr), s)
                    if (s > 0 and new > l["S"]) or (s < 0 and new < l["S"]):
                        l["S"] = new
                if l["c"].get("flat") == "close" and j == n - 1 and not D["replay"]:
                    close(l, j, b["c"], "close")
            if j == n - 1:
                for l in L:
                    if l["pos"]:
                        close(l, j, l["B"][j]["c"], "open (marked)")
            j += 1
            if j > F and not D["replay"] and not any(l["pos"] for l in L):
                break
    return rows


# ---------------------------------------------------------------- judging and printing

def judge(allr, kept, drop):
    return b106.judge(allr, kept, drop)


def block(tag, sel):
    return b105.block(tag, sel)


def split(none_rows, rows, keyi=4):
    ks = set(r[keyi] for r in rows)
    nk = set(r[keyi] for r in none_rows)
    drop = [r for r in none_rows if r[keyi] not in ks]
    added = [r for r in rows if r[keyi] not in nk]
    return drop, added


def why_counts(rows, wi=5):
    c = {}
    for r in rows:
        c[r[wi]] = c.get(r[wi], 0) + 1
    return ", ".join("%s %d" % (k, v) for k, v in sorted(c.items()))


SUMMARY = []


def analyse(card, DAYS, G):
    res = {}
    for v in VARIANTS:
        rows, att, blk = sim_card(card, G.fn(v), DAYS)
        rows.sort(key=lambda r: (r[0], r[1]))
        res[v] = (rows, att, blk)
    none = res["NONE"][0]
    nl = sum(1 for r in none if r[2] > 0)
    print("== %s (%s, %s): NONE %d trades (%d long, %d short), %d entry attempts; exits: %s" % (
        card["name"], card["cid"], card["sym"], len(none), nl, len(none) - nl, res["NONE"][1], why_counts(none)))
    print("   %-16s %-66s | %-14s | %-14s | %-14s | %s" % ("", "full sample", "dev 16-21", "check 22-23", "hold 24-26",
                                                          "long / short (n avg)"))
    base, _ = block("NONE (all)", none)
    out = {"card": card, "base": base, "v": {}, "none": none}
    for v in TESTED:
        rows, att, blk = res[v]
        drop, added = split(none, rows)
        ka, _ = block(v + " kept", rows)
        da, _ = block(v + " dropped", drop)
        block(v + " added", added)
        ok, why = judge(none, rows, drop)
        print("   %-16s %s%s | attempts %d, blocked %d (%.0f%%); exits kept: %s" % (
            v + " ->", "PASS" if ok else "FAIL", "" if ok else " (" + "; ".join(why) + ")", att, blk,
            100.0 * blk / att if att else 0, why_counts(rows)))
        out["v"][v] = {"ka": ka, "da": da, "ok": ok, "q": blk / att if att else 0.0, "rows": rows}
    SUMMARY.append(out)
    print()
    sys.stdout.flush()
    return res


def summary():
    print("SUMMARY 1: PASS / FAIL per line and gate (k = kept avg $, d = dropped avg $, full sample)")
    print("%-16s %6s %9s | %s" % ("line", "n", "all avg", " | ".join("%-24s" % v for v in TESTED)))
    npass = 0
    for o in SUMMARY:
        b = o["base"]
        cells = []
        for v in TESTED:
            x = o["v"][v]
            npass += x["ok"]
            cells.append("%-4s k%+7.2f d%+8.2f  " % ("PASS" if x["ok"] else "fail", x["ka"]["avg"], x["da"]["avg"]))
        print("%-16s %6d %+9.2f | %s" % (o["card"]["name"], b["n"], b["avg"], " | ".join(cells)))
    print("passes: %d of %d line x gate cells\n" % (npass, len(SUMMARY) * len(TESTED)))
    print("SUMMARY 2: total $ / max drawdown $ (kept trades of each gate vs all trades; trades in brackets)")
    print("%-16s %-26s | %s" % ("line", "NONE total / maxDD (n)", " | ".join("%-27s" % v for v in TESTED)))
    for o in SUMMARY:
        b = o["base"]
        cells = ["%+9.0f / %7.0f (%5d)" % (o["v"][v]["ka"]["total"], o["v"][v]["ka"]["dd"], o["v"][v]["ka"]["n"])
                 for v in TESTED]
        print("%-16s %+9.0f / %7.0f (%5d) | %s" % (o["card"]["name"], b["total"], b["dd"], b["n"], " | ".join(cells)))
    print()
    return npass


def desk_report(DAYS, G):
    dcards = [c for c in CARDS if c.get("desk", True)]
    print("DESK-WIDE, ALL LINES TOGETHER (%s): keeper take on the whole trade per symbol and side, per-line arm / lock"
          " / trail, $750 daily loss limit" % ", ".join(c["name"] for c in dcards))
    print("   %-16s %-66s | %-14s | %-14s | %-14s | %s" % ("", "full sample", "dev 16-21", "check 22-23", "hold 24-26",
                                                          "long / short (n avg)"))
    res = {}
    for v in VARIANTS:
        rows = sim_desk(dcards, G.fn(v), DAYS)
        rows.sort(key=lambda r: (r[0], r[1]))
        res[v] = rows
        sys.stdout.flush()
    none = res["NONE"]
    base, _ = block("NONE (all)", none)
    print("   NONE exits: %s" % why_counts(none))
    tab = []
    for v in TESTED:
        rows = res[v]
        drop, added = split(none, rows)
        ka, _ = block(v + " kept", rows)
        da, _ = block(v + " dropped", drop)
        block(v + " added", added)
        ok, why = judge(none, rows, drop)
        print("   %-16s %s%s" % (v + " ->", "PASS" if ok else "FAIL", "" if ok else " (" + "; ".join(why) + ")"))
        tab.append((v, ok, ka, da))
    print("\n   DESK-WIDE TABLE: gate | PASS | n | avg $ | total $ | max DD $ | dropped n / avg $")
    print("   %-9s %-4s %6d %+8.2f %+10.0f %9.0f |" % ("NONE", "", base["n"], base["avg"], base["total"], base["dd"]))
    for v, ok, ka, da in tab:
        print("   %-9s %-4s %6d %+8.2f %+10.0f %9.0f | %5d %+8.2f" % (v, "PASS" if ok else "fail", ka["n"], ka["avg"],
                                                                     ka["total"], ka["dd"], da["n"], da["avg"]))
    print("   per line inside the joint run (NONE vs each gate: n / total $):")
    for c in dcards:
        cells = []
        for v in VARIANTS:
            xs = [r[3] for r in res[v] if r[6] == c["cid"]]
            cells.append("%s %4d %+8.0f" % (v, len(xs), sum(xs)))
        print("     %-16s %s" % (c["name"], " | ".join(cells)))
    print()
    print("   INFORMATION: the per-line runs pooled (each line alone, no shared take, no $750 limit)")
    pooled = {v: [] for v in VARIANTS}
    for o in SUMMARY:
        if not o["card"].get("desk", True):
            continue
        pooled["NONE"] += [r[:4] + ((o["card"]["cid"],) + r[4],) for r in o["none"]]
        for v in TESTED:
            pooled[v] += [r[:4] + ((o["card"]["cid"],) + r[4],) for r in o["v"][v]["rows"]]
    for v in VARIANTS:
        pooled[v].sort(key=lambda r: (r[0], r[1]))
    block("NONE (all)", pooled["NONE"])
    for v in TESTED:
        drop, _ = split(pooled["NONE"], pooled[v])
        block(v + " kept", pooled[v])
        ok, why = judge(pooled["NONE"], pooled[v], drop)
        print("   %-16s %s%s (information)" % (v + " ->", "would PASS" if ok else "would fail",
                                              "" if ok else " (" + "; ".join(why) + ")"))
    print()
    return res


def luck(npass, DAYS):
    rng = random.Random(SEED)
    draws = np.zeros(NRAND, int)
    rate = []
    for o in SUMMARY:
        card, none = o["card"], o["none"]
        bavg = [stats([r[3] for r in none if in_p(r[0], p)]) for p in PERIODS]
        bavg = [s["avg"] if s["n"] else None for s in bavg]
        nkeys = [(r[4], r[3]) for r in none]
        for v in TESTED:
            q = o["v"][v]["q"]
            hits = np.zeros(NRAND, bool)
            if 0 < q < 1:
                for s in range(NRAND):
                    rows, _, _ = sim_card(card, lambda *a: rng.random() >= q, DAYS)
                    ks = set(r[4] for r in rows)
                    ok = True
                    for i, p in enumerate(PERIODS):
                        if bavg[i] is None:
                            continue
                        xs = [r[3] for r in rows if in_p(r[0], p)]
                        if not xs or not sum(xs) / len(xs) > bavg[i]:
                            ok = False
                            break
                    if ok:
                        dr = [x for k, x in nkeys if k not in ks]
                        ok = bool(dr) and sum(dr) / len(dr) < 0
                    hits[s] = ok
            draws += hits
            rate.append(hits.mean())
        sys.stdout.flush()
    print("LUCK CONTROL: %d cells (%d lines x %d tested gates); random gates blocking each entry attempt with the real"
          " gate's block rate" % (len(rate), len(SUMMARY), len(TESTED)))
    print("   expected passes by chance %.2f; 95th percentile %d; max %d over %d draws; observed %d; share of draws"
          " with >= %d passes: %.3f" % (sum(rate), int(np.percentile(draws, 95)), int(draws.max()), NRAND, npass, npass,
                                         float((draws >= npass).mean())))
    print()


# ---------------------------------------------------------------- data

def build_days(days):
    """The DAYS list (trade days with signals) for the backtest."""
    dv = b88.divs()
    pvt = b88.pivot_table(days)
    tq = b89.load_tqqq()
    cards_json = {k: core.read_json(os.path.join(REPO, "trader-desk", v)) for k, v in CARD_FILES.items()}
    dates, X = b76.exposure()
    fl = b76.flows(dates, X, 1)
    q, _p = ie.load("QQQ")
    res, _alld = b76.run(q, fl)
    lag = {d: int(v[0][2]) for d, v in res.items()}
    del q
    hist, prev_last, daily_prev = [], None, []
    out = []
    for d in sorted(days):
        bars = days[d]
        ok = b88.START <= d <= b88.END and not dix.is_early_close(d) and len(bars) >= 385 and bars[-1]["m"] >= 954
        if ok and d in pvt and len(hist) >= 14:
            pc, div = dv.get(d, (prev_last, 0.0))
            ib = b89.align(bars, tq[d]) if (b89.T0 <= d <= b89.T1 and d in tq) else None
            D = prep_day(d, bars, hist[-14:], pc, div, pvt[d], daily_prev[-30:], lag.get(d), ib, cards_json)
            out.append(D)
        hist.append(dix.moves(bars))
        hist = hist[-30:]
        prev_last = bars[-1]["c"]
        daily_prev.append({"o": bars[0]["o"], "h": max(x["h"] for x in bars), "l": min(x["l"] for x in bars),
                           "c": bars[-1]["c"]})
    return out, cards_json


def engine_check(DAYS, cards_json, days):
    """Card 2 wants vs desk_index.noise_band_day's own checks; O1 entries vs run_batch88.o1_trades."""
    c2 = core.read_json(os.path.join(REPO, "trader-desk", "index_cards", "i2-noise-band-qqq.json"))
    srt = sorted(days)
    pos = {d: i for i, d in enumerate(srt)}
    dv = b88.divs()
    bad = n = bad1 = n1 = 0
    for D in DAYS[::7]:
        d = D["d"]
        i = pos[d]
        h14 = [dix.moves(days[x]) for x in srt[max(0, i - 14):i]]
        pc, div = dv.get(d, (days[srt[i - 1]][-1]["c"], 0.0))
        _, _, checks = dix.noise_band_day(c2, D["B"], h14, pc, div, True, None)
        tix = {b["t"]: k for k, b in enumerate(D["B"])}
        for ck in checks:
            k = tix[ck["t"] - 60]
            if k in D["chk"]["c2"]:
                n += 1
                bad += D["chk"]["c2"][k] != ck["position"]
        o1 = b88.o1_trades(D["B"], h14, pc, div)
        mine = [(D["B"][c + 1]["t"], s) for c, s, _ in D["ev"]["o1"]]
        ref = [(t["entry_t"], t["side"]) for t in o1 if t["entry_t"] in tix and dix.minute_of(
            D["B"][tix[t["entry_t"]] - 1], D["B"][0]["t"]) <= 360]
        n1 += 1
        bad1 += mine != ref
    print("ENGINE CHECK (every 7th day): Card 2 wanted position vs desk_index.noise_band_day: %d checks, %d differ; "
          "O1 index entries vs run_batch88.o1_trades: %d days, %d differ" % (n, bad, n1, bad1))


# ---------------------------------------------------------------- today's replay

def today_file():
    env = os.environ.get("B107_TODAY")
    if env:
        return env
    c = [os.path.join(SCRATCH, x, "qqq_iex_1m_1214.json") for x in ("b106", "b104", "b105")]
    c = [p for p in c if os.path.exists(p)]
    return max(c, key=os.path.getmtime) if c else c


def fill_minutes(bars):
    out = []
    for b in bars:
        while out and b["m"] > out[-1]["m"] + 1:
            p = out[-1]
            out.append({"t": p["t"] + 60, "m": p["m"] + 1, "o": p["c"], "h": p["c"], "l": p["c"], "c": p["c"], "v": 0,
                        "filled": True})
        out.append(b)
    return out


def replay(days, cards_json):
    path = today_file()
    print("TODAY'S REPLAY 14 Dec 2026 (QQQ IEX 1-minute, %s)" % path)
    tb, asof = b105.load_bars(path, TODAY) if path else (None, None)
    if not tb:
        print("   no file for today; replay skipped")
        return
    nraw = len(tb)
    tb = fill_minutes(tb)
    pb, _ = b105.load_bars(PREV_FILE, PREV)
    srt = sorted(d for d in days if d < PREV)
    rd = {d: [dict(x) for x in days[d]] for d in srt[-30:]}
    long_ = {d: days[d] for d in srt[-120:]}
    if pb:
        rd[PREV] = pb
        long_[PREV] = pb
    else:
        print("   no 11 Dec file: history ends 10 Dec")
    rd[TODAY] = tb
    long_[TODAY] = tb
    L = b105.Lines(rd)
    T = b95.Trend(rd)
    W = b106.V2([(d, rd[d]) for d in sorted(rd)])
    G = Gates(L, T, W)
    pvt = b88.pivot_table(long_)
    ls = sorted(long_)
    prevs = [d for d in ls if d < TODAY]
    h14 = [dix.moves(long_[d]) for d in prevs[-14:]]
    pc = long_[prevs[-1]][-1]["c"]
    dprev = [{"o": long_[d][0]["o"], "h": max(x["h"] for x in long_[d]), "l": min(x["l"] for x in long_[d]),
              "c": long_[d][-1]["c"]} for d in prevs[-30:]]
    D = prep_day(TODAY, tb, h14, pc, 0.0, pvt.get(TODAY), dprev, None, None, cards_json, replay=True)
    print("   bars %d (%d from the file, %d filled), last closed bar %s, file time %s NY; prior close %.2f; pivots %s;"
          " Card 46 %s" % (len(tb), nraw, len(tb) - nraw, hm(tb[-1]["m"]),
                           dt.datetime.fromtimestamp(asof, NY).strftime("%H:%M:%S"), pc,
                           ("week PP %.2f month PP %.2f" % (pvt[TODAY]["w"]["PP"], pvt[TODAY]["m"]["PP"]))
                           if TODAY in pvt else "n/a",
                           ("armed (%s), bands %.2f / %.2f, %d shares" % (", ".join(D["orb"]["why"]), D["orb"]["up"],
                                                                          D["orb"]["dn"], D["orb"]["qty"]))
                           if "orb" in D else "not armed"))
    qcards = [c for c in CARDS if c["sym"] == "QQQ" and c["src"] != "lag1"]
    tot = {v: 0.0 for v in VARIANTS}
    for c in qcards:
        print("   -- %s" % c["name"])
        for v in VARIANTS:
            log = []
            rows, att, blk = sim_card(c, G.fn(v), [D], log)
            s = sum(r[3] for r in rows)
            if c.get("desk", True):
                tot[v] += s
            parts = []
            for x in log:
                if x[0] == "blocked":
                    _, _, _, e, side, E = x
                    r = G.reads(c["cid"], TODAY, E, side)
                    parts.append("%s %s BLOCKED (V2 INT %s DAY %s, live DAY %s OPEN %s)" % (
                        hm(tb[e]["m"]), "L" if side > 0 else "S", DIRW[r["INT"]], DIRW[r["DAY"]], DIRW[r["DAYr"]],
                        DIRW[r["OPEN"]]))
                else:
                    _, _, _, e, side, E, P, S, q, j, xx, why, pnl = x
                    parts.append("%s %s %d @%.2f stop %.2f -> %s %.2f %s $%+.0f" % (
                        hm(tb[e]["m"]), "L" if side > 0 else "S", q, P, S, hm(tb[j]["m"]), xx, why, pnl))
            print("      %-9s %2d trades $%+7.0f | %s" % (v, len(rows), s, "; ".join(parts) or "no attempt"))
    print("   gate reads at each entry attempt of the NONE runs (V2 INT / V2 DAY | live DAY / OPEN / card filter):")
    seen = set()
    for c in qcards:
        log = []
        sim_card(c, G.fn("NONE"), [D], log)
        for x in log:
            E, side = x[5], x[4]
            if (c["cid"], E, side) in seen:
                continue
            seen.add((c["cid"], E, side))
            r = G.reads(c["cid"], TODAY, E, side)
            print("      %s %-14s %-5s V2 INT %-4s DAY %-4s | DAY %-4s OPEN %-4s %s %-4s | %s" % (
                core.hm(E), c["name"], "LONG" if side > 0 else "SHORT", DIRW[r["INT"]], DIRW[r["DAY"]], DIRW[r["DAYr"]],
                DIRW[r["OPEN"]], desk.card_filter(c["cid"]),
                DIRW[{"F1": r["f"][0], "F2": r["f"][1], "F4": r["f"][3]}[desk.card_filter(c["cid"])]],
                " ".join("%s %s" % (v, "KEEP" if r["k"][v] else "drop") for v in TESTED)))
    print("   sum of the per-line runs (desk lines, QQQ only): " + " | ".join("%s $%+.0f" % (v, tot[v])
                                                                         for v in VARIANTS))
    dcards = [c for c in qcards if c.get("desk", True)]
    cells = []
    for v in VARIANTS:
        rows = sim_desk(dcards, G.fn(v), [D])
        cells.append("%s %d trades $%+.0f" % (v, len(rows), sum(r[3] for r in rows)))
    print("   desk-wide joint run (QQQ lines, shared take, $750 limit): " + " | ".join(cells))


# ---------------------------------------------------------------- main

def main():
    days = b88.load()
    print("Batch 107: Watcher-steered entries with stop-only exits (Major's rule) on every paper line. Rules committed"
          " before the run.")
    print("V2 spec vs trader/research/watcher_v_next.json: %s" % b106.check_spec())
    sys.stdout.flush()
    trend = b95.Trend(days)
    lines = b105.Lines(days)
    v2 = b106.V2([(d, days[d]) for d in sorted(days)])
    print("V2 built: %d minutes, %d sessions" % (v2.S.N, len(v2.S.dates)))
    DAYS, cards_json = build_days(days)
    print("Trade days %d (%s..%s); TQQQ days %d; Card 46 armed days %d; Lag-1 signal days %d\n" % (
        len(DAYS), DAYS[0]["d"], DAYS[-1]["d"], sum(1 for D in DAYS if D["TQ"] is not None),
        sum(1 for D in DAYS if "orb" in D), sum(1 for D in DAYS if D["ev"]["lag1"])))
    engine_check(DAYS, cards_json, days)
    sys.stdout.flush()
    G = Gates(lines, trend, v2)
    none_rows = []
    for c in CARDS:
        none_rows += [(r[0], r[1]) for r in sim_card(c, G.fn("NONE"), DAYS)[0]]
    done, bad = b106.lookahead_check(days, v2, sorted(set(none_rows)))
    print("\nNO LOOK-AHEAD CHECK: %d random entries recomputed from only the bars closed by E: %s" % (
        done, "all reads equal (PASSED)" if not bad else "%d MISMATCHES (FAILED CHECK)" % len(bad)))
    for d, t, a, b in bad[:20]:
        print("   %s %s full %s truncated %s" % (d, t, a, b))
    print("\nPER-LINE RESULTS, EACH LINE ALONE (columns: full sample | dev | check | hold-out | long / short; n avg $)\n")
    sys.stdout.flush()
    for c in CARDS:
        analyse(c, DAYS, G)
    npass = summary()
    sys.stdout.flush()
    desk_report(DAYS, G)
    sys.stdout.flush()
    luck(npass, DAYS)
    sys.stdout.flush()
    replay(days, cards_json)


if __name__ == "__main__":
    main()
