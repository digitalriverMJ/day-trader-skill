"""Batch 135: FIVE RULES FROM PUBLISHED EVIDENCE (Instinct's "What is actually worth testing next", research_notes/
Choppy market intraday strategies/instinct_reply.md, sections 4.1, 4.2, 10 and Item 7), FOR JOSE'S BOUNCE PROGRAMME.
A narrow-first-hour value-area fade (A), a failed initial-balance break (B), a tight second test (C), a narrow first
hour traded as a breakout (D, the momentum control) and Safari-Schmidhuber trend strength faded at long horizons (E).
Card id r-qqq-pub135. Research only: no orders, no broker calls, no download (the cached research data only), nothing
here changes trader-desk/, trail_watch.py, research/jb1_bb.py, a card file or a scheduled task. THESE RULES, PARAMETER
VALUES, VARIANTS, PERIODS AND THE PASS RULE WERE WRITTEN AND COMMITTED BEFORE THE FIRST RUN. Any later change is added
below as a labelled AMENDMENT, committed separately before the re-run. Before the commit the code was only run with
B135_SMOKE=1 (2016-04..2016-09, dev months, counts only: signals, trades, half exits; no $ and no price after entry).

ENGINE, DATA, PERIODS (reused, not invented):
  Data: run_batch88.load (cached RESEARCH_DATA QQQ 1-minute bars, regular session, no new download); trade days =
    run_batch107.build_days (2,664 days, 2016-04-01..2026-12-10, every one with all 390 minutes); previous sessions
    for the day context = every session in the data in date order (an early-close session counts as a session).
  Cost model (the desk's, run_batch107.COST): 1 cent a share a side, so 2 cents a share a round trip.
  Sizing (the desk's): stop rounded to the cent toward the entry (run_batch107.cents_stop), shares = floor(100 /
    |entry - stop|) ($100 risk), no trade when under 1 share.
  Desk engine: batch 108's sim_desk rebuilt with the replacements batch 129 used (per-line take; maxtr; a dict event
    carrying "stop", "tgt" (resting limit target for the whole position, used when nearer than the +$400 take, label
    "target"), "tx" (exit at the open of that 1-minute index, label "time"); market entry at the open of the
    1-minute bar after the signal bar: run_batch129.entry_px129) plus ONE addition for arm C: "tgt2". With tgt2, the
    first target tgt banks HALF the shares (floor(q / 2), when at least 1) at tgt, and the rest then has the target
    tgt2 (or the +$400 take on the remaining shares if that is nearer; label "target2"); the banked half is added to
    the trade's $ (the engine's existing bank field). Only a card whose events carry these keys is affected; NEWBASE
    has none. P400 keeper on every line as live (arm at +$200 open profit, lock +$100, trail 0.5%, take +$400 per
    line), flat at the open of the 15:54 minute, the desk's $750 daily limit on new entries (realised desk loss +
    $100 <= $750), one position at a time per line.
  PERIODS: dev 2016-01-01..2021-12-31, check 2022-01-01..2023-12-31, hold-out 2024-01-01..end.
  REPRODUCTION CHECK (printed first): NEWBASE run with this engine must give batch 133's NEWBASE row (trades equal;
    total, max drawdown, dev, check, hold each within $1) read from trader/research/batch133_out.txt, and that row
    must equal HANDOVER's NEWBASE (18,171 trades, max drawdown 13,530; the script checks these two numbers too, so a
    wrong row cannot be read, the batch 127 / 128 pitfall). If not: FAILED CHECK, stop, nothing else runs.

COMPARISON DESK NEWBASE (as batches 126-133): batch 108's ten lines with no daily trade limits (run_batch119.no_limit)
  + JB-1 v6, P400, batch 115's live_gate; JB-1 takes no new entry while the XONLY CHOP read is on
  (run_batch116.make_gate(block="XONLY", scope="jb")). The new line is added to NEWBASE one variant at a time, not
  gated by Rule One (run_batch120.chopline_gate, as every programme line since batch 126).

DEFINITIONS (QQQ regular-session 1-minute bars; a value is read at the close of the bar it belongs to; every entry is
  at the open of the NEXT 1-minute bar; no look-ahead):
  First hour (IB) = the 1-minute bars 09:30..10:29: IBH, IBL = its high, low; IB range = IBH - IBL. Its own direction
    = sign(close of the 10:29 bar - open of the 09:30 bar) (0 = none).
  Narrow first hour = IB range <= 0.75 x the median IB range of the previous 60 sessions (earlier sessions only; fewer
    than 60 earlier sessions = no trade).
  Prior-day value area (batch 81's code unchanged: run_batch81.rows_from_bars, $0.05 rows, each 1-minute bar's volume
    spread over its range; run_batch81.value_area, 70% of the volume, POC = the row with most volume) of the previous
    session: yVAL, yVAH, yPOC. Prior-day high / low: yH, yL.
  5-minute bars: today's 1-minute bars grouped by (minute - 570) // 5 (run_batch129.prep); a 5-minute signal at its
    last 1-minute index k enters at the open of k + 1.
  ATR14 (5-minute) = run_batch120.atr14(D, minute of the signal bar + 1) (simple mean of the last 14 completed
    5-minute true ranges, yesterday's bars filling in; none = no trade).
  Entry window (every arm, the programme's convention since batch 126): entry minute 10:30..15:29 (E: see E).
  STOP SANITY RULE (every arm; judgment, because a stop 1-3 cents away sizes to thousands of shares): a raw stop that
    is not on the protective side of the entry = no trade; a raw stop closer than 0.10% of the entry is widened to
    0.10%; no cap. The report gives how often the floor bound per arm.
  A target already reached at the entry (long entry >= target, short entry <= target) = no trade.

THE ARMS (exactly these; long side described, short = mirror where an arm has one):
  A  NARROW-FIRST-HOUR VALUE-AREA FADE, long only, one trade a day. Needs: narrow first hour; today's 09:30 open >
     yVAH (opened above the prior value area); price has traded back inside (some 1-minute low <= yVAH from 09:30 up
     to the signal bar). Signal: the first 1-minute bar at or after 10:30 whose low <= yVAL (touch) and whose close >
     yVAL (closes back above). Entry next open. Stop: that bar's low - 1.0 x ATR14. Target: yPOC. Out 15:54 (flat).
  B  FAILED IB BREAK, opposite extreme, one trade a day. From 10:30 the first 1-minute bar with high > IBH or low <
     IBL is the break (a bar doing both = no trade that day); only that first break counts. Up break at minute m0:
     the first 5-minute bar whose last 1-minute bar is at or after m0 and whose close < IBH is the reclaim; it counts
     only when its close time (last minute + 1) - m0 <= 60 and its close > IBL. Entry short next open. Stop: the
     highest high from the break bar to the reclaim bar + 0.25 x IB range. Target: IBL. Out 15:54. Down break =
     mirror, long, target IBH. Desk variants: B (both sides), B-LONG (down-break failures only), B-SHORT (up-break
     failures only); standalone reports both sides separately.
  C  SECOND TEST, tight, at most one trade a day. Levels: IBH and yH (upper), IBL and yL (lower); every probe and
     entry from 10:30. A failed break of an upper level L: a probe starts at the first 1-minute bar (from 10:30) with
     high > L whose previous bar closed <= L; it ends at the first 5-minute bar (last 1-minute bar at or after the
     probe start) whose close < L (the reclaim); extreme X = the highest high from the probe start to the reclaim
     bar. A probe with no reclaim by the close ends that level for the day. Two CONSECUTIVE failed breaks of the same
     level (1 then 2) qualify when (reclaim 2's close time) - (probe 1's start minute) <= 60 minutes and |X2 - X1| <=
     0.15 x ATR14 at reclaim 2. Entry short at the open after reclaim 2. Stop X2 + 0.01. Range: IB levels use the IB
     (IBL..IBH), prior-day levels the prior-day range (yL..yH). Half off at the range midpoint (tgt), the rest at the
     opposite edge (tgt2: IBL, yL). Out 15:54. Lower levels mirror (long, stop X2 - 0.01). The day's first
     qualifying signal (earliest entry; tie: IBH, IBL, yH, yL) is the only one.
  D  NARROW FIRST HOUR, TRADE THE BREAK (momentum control), one trade a day. Needs: narrow first hour and an IB
     direction. From the 10:30 5-minute bar on, the first 5-minute close above IBH (direction up; below IBL for
     down). Entry next open, with the direction. Stop: the opposite end of the IB (IBL for a long). No target. Out
     15:54.
  E  SAFARI-SCHMIDHUBER TREND STRENGTH (Physica A 675, 2025, 130796), long-horizon reversion.
     r(i) = ln(close(i) / close(i - 1)) for the 1-minute bars 09:31..15:59 (the 09:30 bar has no return: the first
     minute of the day is dropped, no overnight return). sigma = sample std of every r of the previous 20 sessions
     (no look-ahead). R(i) = r(i) / sigma, capped at +/- 20. w_T(n) = n x exp(-2n / T), n >= 1. Within the day only:
     phi_T(i) = sum_{n=1..i} w_T(n) R(i + 1 - n) / sqrt(sum_{n=1..i} w_T(n)^2) (normalised over the weights in use so
     sum w^2 = 1 and phi is a t-statistic; the most recent return has weight w(1)); defined only after the T-minute
     ramp-up (i >= T returns). phi capped at +/- 2.5 (the paper's cap).
     E-REG (information, not a variant): OLS of R(i + 1) = a + b phi_T(i) + c phi_T(i)^3 over every defined i with a
     next return in the day, for T in {64, 128, 256}, pooled by period. Reported: b, c (in % of sigma), OLS t and
     day-clustered t, n, per period (dev first; nothing is chosen from it; the trade's T is fixed below). Paper's
     long-horizon finding to compare: b > 0, c < 0.
     E (the trade), T = 128 fixed: a cross = phi(i - 1) <= +2.0 < phi(i) (short) or phi(i - 1) >= -2.0 > phi(i)
     (long), both defined, bar i at or after 11:00; only the first cross per side per day (one trade per side per
     day; maxtr 2). Entry next open (entry minute up to 15:29). Stop: 1.0 x ATR14 from the entry. Exit at the open of
     the bar after the first bar (from the entry bar on) with |phi| < 0.5 (tx), else the stop, else 15:54.
     E-PERM (control, standalone only, 5 seeds 1351..1355): each standalone E trade gets a random entry minute on
     the SAME day, same side, stop 1.0 x ATR14 from the random entry, exit after the same number of minutes the real
     trade was held (or the stop, or 15:54). Two draws, both reported: PERM-DAY = uniform over every possible E entry
     minute that day (after the ramp-up and 11:00, up to 15:29), as asked; PERM-AFTER = uniform over the real entry
     minute .. 15:29 (the 2026-12-08 incident rule: a control drawn before the signal knows the day will trend, so
     PERM-DAY carries that look-ahead and PERM-AFTER is the clean one).

STANDALONE (each arm alone, its own rule exactly: stop, target(s), tx, out at the open of the 15:54 minute; NO keeper,
  no gate, no $750 limit; $100 sizing, 2 cents a share round trip; one position at a time per arm; in a minute the
  stop is checked before the target, an open beyond the stop or target exits at the open). Reported per arm (and per
  side): trades, won %, net bps per trade (trade $ / (shares x entry) x 10,000) with its t, $ per trade with its t,
  total $ per period (dev / check / hold), exits, and the move after entry (+30 / +60 minutes, bps, net of 2 cents),
  stop-floor count.

DESK VARIANTS (exactly these seven, each NEWBASE + the line): A, B, B-LONG, B-SHORT, C, D, E.
PASS RULE (frozen, batch 115's, unchanged): a variant PASSES when the desk total $ beats NEWBASE's in EACH of dev,
  check and hold-out AND its full-sample max drawdown (desk trades in entry order, run_batch108d.maxdd) is at most
  NEWBASE's. Nothing is chosen on check or hold. LUCK CONTROL (reported, not part of the rule): moving block bootstrap
  of the day-by-day desk difference vs NEWBASE (run_batch108.boot_share: blocks of 20 trade days, 1,000 draws), seed
  135, one generator drawn in variant order (full sample then hold-out per variant); share of draws ahead. A pass
  under 0.90 is flagged "could be luck".
MULTIPLE TESTING: about 61 variants were tried in the bounce programme before this batch (126:10, 127:10, 128:14,
  129:10, 131:8, 133:3, 134:6). These 7 raise it to about 68; a pass is taken seriously only with a full-sample
  bootstrap well above 0.99 (about 0.05 / 68 = 0.0007 from 1, so about 0.999). E-REG and E-PERM are information.
REPORTED, in this order: (0) reproduction check; (1) E-REG table; (2) standalone table per arm and side, E-PERM;
  (3) desk table vs NEWBASE with pass and bootstrap; (4) difference vs NEWBASE per period; (5) the line's own trades
  inside the desk (longs / shorts, exits); (6) verdict and the variant count.
A PASS is evidence only: nothing is approved here; a winner goes to SHADOW first and to paper only if Jose or Major
decide.
Usage: nice -n 10 python3 -I research/run_batch135.py > trader/research/batch135_out.txt
       B135_SMOKE=1 nice python3 -I research/run_batch135.py   (counts only, 2016-04..2016-09)

AMENDMENTS: none.
"""
import datetime as dt
import inspect
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_batch129 as b129  # noqa: E402
import run_batch81 as b81  # noqa: E402

b126 = b129.b126
b123, b120 = b129.b123, b129.b120
b119, b116, b115, b112 = b129.b119, b129.b116, b129.b115, b129.b112
b108, b108d, b109 = b129.b108, b129.b108d, b129.b109
b107, b105, b106, b95, b88 = b129.b107, b129.b105, b129.b106, b129.b95, b129.b88
PERIODS = b108.PERIODS
SEED = 135
PERM_SEEDS = (1351, 1352, 1353, 1354, 1355)
MODE = "P400"
REPO = b123.REPO
B133_OUT = os.path.join(REPO, "trader", "research", "batch133_out.txt")
HANDOVER_NEWBASE = (18171, 13530.0)   # trades, max drawdown (trader/desk/HANDOVER.md, batches 126-133)
CID = "r-qqq-pub135"
COST = b107.COST
RISK = b107.RISK
FIRST_M, LAST_M = 630, 930            # entry minute 10:30..15:29
IB_END = 630
NARROW_X, MED_N = 0.75, 60
A_ATR = 1.0
B_WIN, B_PAD = 60, 0.25
C_WIN, C_TOL = 60, 0.15
E_T, E_IN, E_OUT, E_FROM = 128, 2.0, 0.5, 660
E_TS = (64, 128, 256)
SIG_N = 20
R_CAP, PHI_CAP = 20.0, 2.5
MIN_STOP_PCT = 0.10
PROGRAMME_BEFORE = 61

# name: (arm, sides kept, maxtr)
VARIANTS = [
    ("A", "A", (1,), 1),
    ("B", "B", (1, -1), 1),
    ("B-LONG", "B", (1,), 1),
    ("B-SHORT", "B", (-1,), 1),
    ("C", "C", (1, -1), 1),
    ("D", "D", (1, -1), 1),
    ("E", "E", (1, -1), 2),
]


def card(v):
    return {"cid": CID, "name": v[0], "kind": "enter", "src": "b135_%s" % v[0], "stop": ("index",), "sym": "QQQ",
            "chopline": True, "maxtr": v[3]}


# ---------------------------------------------------------------- the engine (batch 129's plus the half target)

def x135(l, D):
    x = D.get("_istop")
    l["tx"], l["tkwhy"], l["tk2"] = None, None, None
    if not isinstance(x, dict):
        return
    l["tx"] = x.get("tx")
    t = x.get("tgt")
    if t is not None and (l["tk"] is None or l["side"] * (t - l["tk"]) < 0):
        l["tk"], l["tkwhy"] = t, "target"
        l["tk2"] = x.get("tgt2")


HALF_SRC = (
    '                if l.get("tk2") is not None and l["q"] // 2 >= 1:\n'
    '                    h = l["q"] // 2\n'
    '                    bank = s * (x - l["P"]) * h - 2 * COST * h\n'
    '                    l["bank"] += bank\n'
    '                    realised += bank\n'
    '                    l["q"] -= h\n'
    '                    t2, tkm = l["tk2"], l["c"].get("take", M["take"])\n'
    '                    tko = None if tkm is None else l["P"] + s * tkm / l["q"]\n'
    '                    if tko is not None and s * (tko - t2) < 0:\n'
    '                        l["tk"], l["tkwhy"] = tko, "take"\n'
    '                    else:\n'
    '                        l["tk"], l["tkwhy"] = t2, "target2"\n'
    '                    l["tk2"] = None\n'
    '                    l["halfdone"] = True\n'
    '                    l["halfinfo"] = (jj, x, h, bank)\n'
    '                    continue\n')


def _build_engine():
    src = inspect.getsource(b108.sim_desk)
    reps = [
        ('tk = None if M["take"] is None else P + side * M["take"] / q',
         'tk = None if l["c"].get("take", M["take"]) is None else P + side * l["c"].get("take", M["take"]) / q'),
        ("            open_(l, jj, P, S, q, side, E)\n",
         "            open_(l, jj, P, S, q, side, E)\n            x135(l, D)\n"),
        ('        def attempt(l, jj, side, istop):\n            c = l["c"]\n',
         '        def attempt(l, jj, side, istop):\n            c = l["c"]\n'
         '            if c.get("maxtr") and l["ntr"] >= c["maxtr"]:\n                return\n'),
        ('                if b is None or j <= l["e"]:\n                    continue\n                if l["chk"]',
         '                if b is None or j <= l["e"]:\n                    continue\n'
         '                if l.get("tx") is not None and j >= l["tx"]:\n'
         '                    close(l, j, b["o"], "time")\n                    continue\n                if l["chk"]'),
        ('close(l, jj, x, "take")', 'close(l, jj, x, l.get("tkwhy") or "take")'),
        ('                if M["half"] and l["q"] // 2 >= 1:\n',
         HALF_SRC + '                if M["half"] and l["q"] // 2 >= 1:\n'),
    ]
    for old, new in reps:
        assert src.count(old) == 1, old
        src = src.replace(old, new)
    src = src.replace("def sim_desk(", "def sim_desk135(")
    ns = dict(vars(b108))
    ns["entry_px"] = b129.entry_px129
    ns["x135"] = x135
    exec(compile(src, "<sim_desk135>", "exec"), ns)
    return ns["sim_desk135"]


sim = _build_engine()


# ---------------------------------------------------------------- day context (previous sessions only)

def day_context(days):
    srt = sorted(days)
    out = {}
    fh, rets = [], []
    prev = None
    for d in srt:
        bars = days[d]
        c = {}
        if prev is not None:
            pb = days[prev]
            c["yh"] = max(b["h"] for b in pb)
            c["yl"] = min(b["l"] for b in pb)
            c["yva"] = b81.value_area(b81.rows_from_bars(b129.tuples(pb)))
        if len(fh) >= MED_N:
            c["fhmed"] = float(np.median(fh[-MED_N:]))
        if len(rets) >= SIG_N:
            c["sigma"] = float(np.std(np.concatenate(rets[-SIG_N:]), ddof=1))
        out[d] = c
        first = [b for b in bars if 570 <= b["m"] < IB_END]
        if first:
            fh.append(max(b["h"] for b in first) - min(b["l"] for b in first))
        cl = np.array([b["c"] for b in bars if b["m"] >= 570], dtype=float)
        rets.append(np.diff(np.log(cl)) if len(cl) > 1 else np.zeros(0))
        fh, rets = fh[-MED_N:], rets[-SIG_N:]
        prev = d
    return out


# ---------------------------------------------------------------- per-day prep and helpers

def ib(D):
    B = D["B"]
    f = B[:60]
    H, L = max(b["h"] for b in f), min(b["l"] for b in f)
    dirn = (B[59]["c"] > B[0]["o"]) - (B[59]["c"] < B[0]["o"])
    return H, L, dirn


def narrow(D):
    med = D["ctx"].get("fhmed")
    if not med:
        return False
    H, L, _ = ib(D)
    return (H - L) <= NARROW_X * med + 1e-12


def entry_ok(D, e):
    B = D["B"]
    return 0 <= e < len(B) and e < D["F"] and FIRST_M <= B[e]["m"] < LAST_M


def atr_k(D, k):
    return b120.atr14(D, D["B"][k]["m"] + 1)


def mk(D, k, side, raw_stop, extra=None):
    """Event (k, side, dict) entering at k + 1, or None. Applies the stop sanity rule and the target check."""
    e = k + 1
    if not entry_ok(D, e):
        return None
    P = D["B"][e]["o"]
    dist = side * (P - raw_stop)
    if dist <= 0:
        return None
    floor = P * MIN_STOP_PCT / 100.0
    fl = dist < floor
    x = {"P": P, "stop": P - side * max(dist, floor), "floored": fl}
    if extra:
        x.update(extra)
    t = x.get("tgt")
    if t is not None and side * (t - P) <= 0:
        return None
    return (k, side, x)


# ---------------------------------------------------------------- arm signals

def sig_a(D):
    ctx, B = D["ctx"], D["B"]
    va = ctx.get("yva")
    if not va or not narrow(D) or not B[0]["o"] > va["vah"]:
        return []
    inside = False
    for i, b in enumerate(B):
        if b["l"] <= va["vah"]:
            inside = True
        if b["m"] < IB_END:
            continue
        if i + 1 >= len(B) or B[i + 1]["m"] >= LAST_M:
            break
        if inside and b["l"] <= va["val"] and b["c"] > va["val"]:
            a = atr_k(D, i)
            if not a:
                return []
            ev = mk(D, i, 1, b["l"] - A_ATR * a, {"tgt": va["poc"]})
            return [ev] if ev else []
    return []


def sig_b(D):
    B, f5 = D["B"], D["f5"]
    H, L, _ = ib(D)
    t0 = side = None
    for i in range(60, len(B)):
        up, dn = B[i]["h"] > H, B[i]["l"] < L
        if up and dn:
            return []
        if up or dn:
            t0, side = i, (-1 if up else 1)
            break
    if t0 is None:
        return []
    m0 = B[t0]["m"]
    for x in f5:
        k = x["k"]
        if k < t0:
            continue
        c = x["c"]
        back = c < H if side < 0 else c > L
        if not back:
            continue
        if (B[k]["m"] + 1) - m0 > B_WIN:
            return []
        if not (L < c < H):
            return []
        seg = B[t0:k + 1]
        rng = H - L
        if side < 0:
            raw = max(b["h"] for b in seg) + B_PAD * rng
            ev = mk(D, k, -1, raw, {"tgt": L})
        else:
            raw = min(b["l"] for b in seg) - B_PAD * rng
            ev = mk(D, k, 1, raw, {"tgt": H})
        return [ev] if ev else []
    return []


def failed_breaks(D, L, up):
    """[(probe start index, reclaim 5-minute last index k, extreme)] for level L, from 10:30."""
    B, f5 = D["B"], D["f5"]
    out = []
    p = ext = None
    i = 60
    n = len(B)
    k5 = {x["k"]: x for x in f5}
    while i < n:
        b = B[i]
        if p is None:
            hit = b["h"] > L if up else b["l"] < L
            prev_in = B[i - 1]["c"] <= L if up else B[i - 1]["c"] >= L
            if hit and prev_in:
                p, ext = i, (b["h"] if up else b["l"])
        else:
            ext = max(ext, b["h"]) if up else min(ext, b["l"])
        if p is not None and i in k5:
            c = k5[i]["c"]
            if (up and c < L) or (not up and c > L):
                out.append((p, i, ext))
                p = ext = None
        i += 1
    return out


def sig_c(D):
    B, ctx = D["B"], D["ctx"]
    H, L, _ = ib(D)
    levels = [("IBH", H, True, (L, H)), ("IBL", L, False, (L, H))]
    if "yh" in ctx:
        levels += [("YH", ctx["yh"], True, (ctx["yl"], ctx["yh"])), ("YL", ctx["yl"], False, (ctx["yl"], ctx["yh"]))]
    cands = []
    for rank, (_nm, lvl, up, (lo, hi)) in enumerate(levels):
        fb = failed_breaks(D, lvl, up)
        for a, b in zip(fb, fb[1:]):
            p1, _k1, x1 = a
            _p2, k2, x2 = b
            if (B[k2]["m"] + 1) - B[p1]["m"] > C_WIN:
                continue
            at = atr_k(D, k2)
            if not at or abs(x2 - x1) > C_TOL * at + 1e-12:
                continue
            mid = (lo + hi) / 2.0
            if up:
                ev = mk(D, k2, -1, x2 + 0.01, {"tgt": mid, "tgt2": lo})
            else:
                ev = mk(D, k2, 1, x2 - 0.01, {"tgt": mid, "tgt2": hi})
            if ev:
                cands.append((k2, rank, ev))
                break
    if not cands:
        return []
    cands.sort(key=lambda t: (t[0], t[1]))
    return [cands[0][2]]


def sig_d(D):
    if not narrow(D):
        return []
    H, L, dirn = ib(D)
    if dirn == 0:
        return []
    for x in D["f5"]:
        if D["B"][x["f"]]["m"] < IB_END:
            continue
        c = x["c"]
        if (dirn > 0 and c > H) or (dirn < 0 and c < L):
            ev = mk(D, x["k"], dirn, L if dirn > 0 else H)
            return [ev] if ev else []
    return []


# ---------------------------------------------------------------- E: trend strength

WK = {T: np.array([n * math.exp(-2.0 * n / T) for n in range(1, 400)]) for T in E_TS}
WN = {T: np.sqrt(np.cumsum(WK[T] ** 2)) for T in E_TS}


def phi_day(D, T):
    """(R, phi): R[i] for i >= 1 (R[0] nan), phi[i] defined for i >= T (nan otherwise), capped."""
    sg = D["ctx"].get("sigma")
    cl = np.array([b["c"] for b in D["B"]], dtype=float)
    n = len(cl)
    R = np.full(n, np.nan)
    phi = np.full(n, np.nan)
    if not sg:
        return R, phi
    r = np.diff(np.log(cl)) / sg
    R[1:] = np.clip(r, -R_CAP, R_CAP)
    x = R[1:]
    m = len(x)
    num = np.convolve(x, WK[T][:m])[:m]
    ph = num / WN[T][:m]
    phi[1:] = ph
    phi[:T] = np.nan
    return R, np.clip(phi, -PHI_CAP, PHI_CAP)


def sig_e(D):
    B = D["B"]
    _R, phi = D["phi"][E_T]
    out = []
    for side in (-1, 1):
        for i in range(1, len(B) - 1):
            if B[i]["m"] < E_FROM or np.isnan(phi[i]) or np.isnan(phi[i - 1]):
                continue
            if i + 1 >= len(B) or B[i + 1]["m"] >= LAST_M:
                break
            if side < 0:
                cross = phi[i - 1] <= E_IN < phi[i]
            else:
                cross = phi[i - 1] >= -E_IN > phi[i]
            if not cross:
                continue
            a = atr_k(D, i)
            if not a:
                break
            e = i + 1
            if not entry_ok(D, e):
                break
            tx = None
            for j in range(e, len(B)):
                if not np.isnan(phi[j]) and abs(phi[j]) < E_OUT:
                    tx = j + 1 if j + 1 < len(B) else None
                    break
            ev = mk(D, i, side, B[e]["o"] - side * A_ATR * a, {"tx": tx})
            if ev:
                out.append(ev)
            break
    out.sort(key=lambda t: t[0])
    return out


def e_window(D):
    """Possible E entry indices that day (after the ramp-up, signal bar from 11:00, entry minute up to 15:29)."""
    B = D["B"]
    return [i + 1 for i in range(E_T + 1, len(B) - 1) if B[i]["m"] >= E_FROM and entry_ok(D, i + 1)]


# ---------------------------------------------------------------- events

def all_events(DAYS, ctx):
    st = {}
    for D in DAYS:
        b129.prep(D, st, ctx[D["d"]])
        D["phi"] = {T: phi_day(D, T) for T in E_TS}
        arms = {"A": sig_a(D), "B": sig_b(D), "C": sig_c(D), "D": sig_d(D), "E": sig_e(D)}
        D["arms"] = arms
        for v in VARIANTS:
            name, arm, sides, _mx = v
            D["ev"][card(v)["src"]] = [ev for ev in arms[arm] if ev[1] in sides]


# ---------------------------------------------------------------- standalone simulation

def solo_trade(D, e, side, x, tx=None):
    """(P&L $, net bps, exit index, why, shares) of one trade by the arm's own rule, or None."""
    B, F = D["B"], D["F"]
    P = B[e]["o"]
    S = b107.cents_stop(x["stop"], side)
    if side * (P - S) <= 0:
        return None
    q = int(math.floor(RISK / abs(P - S) + 1e-9))
    if q < 1:
        return None
    tk, tk2 = x.get("tgt"), x.get("tgt2")
    tx = x.get("tx") if tx is None else tx
    qq, bank = q, 0.0
    X = why = None
    jx = len(B) - 1

    def half(px):
        nonlocal qq, bank
        h = qq // 2
        bank += side * (px - P) * h - 2 * COST * h
        qq -= h

    for j in range(e, len(B)):
        b = B[j]
        if j > e:
            if j >= F:
                X, why, jx = b["o"], "flat", j
                break
            if tx is not None and j >= tx:
                X, why, jx = b["o"], "time", j
                break
            if side * (b["o"] - S) <= 0:
                X, why, jx = b["o"], "stop", j
                break
            if tk is not None and side * (b["o"] - tk) >= 0:
                if tk2 is not None and qq // 2 >= 1:
                    half(b["o"])
                    tk, tk2 = tk2, None
                else:
                    X, why, jx = b["o"], "target", j
                    break
        if (side > 0 and b["l"] <= S) or (side < 0 and b["h"] >= S):
            X, why, jx = S, "stop", j
            break
        if tk is not None and ((side > 0 and b["h"] >= tk) or (side < 0 and b["l"] <= tk)):
            if tk2 is not None and qq // 2 >= 1:
                half(tk)
                tk, tk2 = tk2, None
                continue
            X, why, jx = tk, "target", j
            break
    if X is None:
        X, why = B[-1]["c"], "close"
    pnl = side * (X - P) * qq - 2 * COST * qq + bank
    return pnl, pnl / (q * P) * 1e4, jx, why, q


def move_bps(D, e, side, mm):
    B = D["B"]
    P = B[e]["o"]
    c = B[min(e + mm - 1, len(B) - 1)]["c"]
    return (side * (c - P) - 2 * COST) / P * 1e4


def standalone(DAYS, v):
    """[(d, side, pnl, bps, why, floored, m30, m60, e, jx)] for the variant's events, one position at a time."""
    src = card(v)["src"]
    out = []
    for D in DAYS:
        last = -1
        for k, side, x in D["ev"][src]:
            e = k + 1
            if e <= last:
                continue
            r = solo_trade(D, e, side, x)
            if r is None:
                continue
            pnl, bps, jx, why, _q = r
            last = jx
            out.append((D["d"], side, pnl, bps, why, x["floored"], move_bps(D, e, side, 30), move_bps(D, e, side, 60),
                        e, jx))
    return out


def tstat(a):
    a = np.asarray(a, dtype=float)
    if len(a) < 2 or a.std(ddof=1) == 0:
        return float("nan")
    return float(a.mean() / (a.std(ddof=1) / math.sqrt(len(a))))


def solo_line(name, rows):
    if not rows:
        return "%-14s trades     0" % name
    p = [r[2] for r in rows]
    bp = [r[3] for r in rows]
    per = [sum(r[2] for r in rows if b105.in_p(r[0], pp)) for pp in PERIODS]
    return ("%-14s trades %5d | won %5.1f%% | net bps/trade %+7.2f (t %+5.2f) | $/trade %+7.2f (t %+5.2f) | total $%+8.0f"
            " | dev $%+7.0f check $%+7.0f hold $%+7.0f | +30m %+6.2f bps +60m %+6.2f bps" % (
                name, len(rows), 100.0 * sum(1 for x in p if x > 0) / len(p), np.mean(bp), tstat(bp), np.mean(p),
                tstat(p), sum(p), per[0], per[1], per[2], np.mean([r[6] for r in rows]),
                np.mean([r[7] for r in rows])))


def perm_rows(DAYS, real, mode, seed):
    rng = np.random.default_rng(seed)
    Dmap = {D["d"]: D for D in DAYS}
    out = []
    for d, side, _p, _b, _w, _f, _m3, _m6, e, jx in real:
        D = Dmap[d]
        win = e_window(D)
        if mode == "AFTER":
            win = [i for i in win if i >= e]
        if not win:
            continue
        e2 = int(win[rng.integers(0, len(win))])
        a = atr_k(D, e2 - 1)
        if not a:
            continue
        P = D["B"][e2]["o"]
        x = {"stop": P - side * A_ATR * a}
        r = solo_trade(D, e2, side, x, tx=e2 + max(1, jx - e))
        if r is None:
            continue
        out.append((d, side, r[0], r[1], r[3], False, 0.0, 0.0, e2, r[2]))
    return out


# ---------------------------------------------------------------- E regression

def e_regression(DAYS):
    print("(1) E-REG: R(t+1) = a + b phi_T(t) + c phi_T(t)^3, pooled 1-minute observations; b, c in % of sigma;"
          " t OLS / t clustered by day")
    for T in E_TS:
        for pn, p in zip(("dev", "check", "hold"), PERIODS):
            Xs, ys = [], []
            for D in DAYS:
                if not b105.in_p(D["d"], p):
                    continue
                R, phi = D["phi"][T]
                f = phi[:-1]
                y = R[1:]
                ok = ~np.isnan(f) & ~np.isnan(y)
                if not ok.any():
                    continue
                f, y = f[ok], y[ok]
                Xs.append(np.column_stack([np.ones_like(f), f, f ** 3]))
                ys.append(y)
            X = np.vstack(Xs)
            y = np.concatenate(ys)
            XtX = X.T @ X
            inv = np.linalg.inv(XtX)
            beta = inv @ (X.T @ y)
            u = y - X @ beta
            s2 = (u @ u) / (len(y) - 3)
            se = np.sqrt(np.diag(inv) * s2)
            meat = np.zeros((3, 3))
            for Xg, yg in zip(Xs, ys):
                sg = Xg.T @ (yg - Xg @ beta)
                meat += np.outer(sg, sg)
            G = len(Xs)
            vc = inv @ meat @ inv * (G / (G - 1.0))
            sec = np.sqrt(np.diag(vc))
            print("   T %3d %-5s n %8d days %4d | b %+7.3f%% (t %+5.2f / cl %+5.2f) | c %+7.3f%% (t %+5.2f / cl %+5.2f)"
                  " | a %+7.3f%%" % (T, pn, len(y), G, 100 * beta[1], beta[1] / se[1], beta[1] / sec[1],
                                    100 * beta[2], beta[2] / se[2], beta[2] / sec[2], 100 * beta[0]))
    print("   Paper (Table 6, horizons 1 hour and longer, 16 futures): b > 0, c < 0 (weak trends persist, strong ones"
          " revert).")
    print()


# ---------------------------------------------------------------- main

def prepare(lo=None, hi=None):
    days = b88.load()
    trend = b95.Trend(days)
    lines = b105.Lines(days)
    v2 = b106.V2([(d, days[d]) for d in sorted(days)])
    DAYS, _cj = b107.build_days(days)
    if lo is not None:
        DAYS = [D for D in DAYS if lo <= D["d"] <= hi]
    b120.prep_reads(DAYS)
    ctx = day_context(days)
    for D in DAYS:
        b109.jb_events(D)
    b116.prep_chop(days, DAYS, trend)
    all_events(DAYS, ctx)
    G = b107.Gates(lines, trend, v2)
    gate = b115.live_gate(G)
    jb1 = [c for c in b109.JB if c["cid"] == b126.JB1]
    ten = b119.no_limit([c for c in b107.CARDS if c.get("desk", True)])
    ngate = b116.make_gate(gate, trend, block="XONLY", scope="jb")
    return DAYS, ten + jb1, ngate


def smoke():
    DAYS, base, ngate = prepare(dt.date(2016, 4, 1), dt.date(2016, 9, 30))
    print("B135_SMOKE: counts only, %d trade days (%s..%s); no $ and no price after entry" % (
        len(DAYS), DAYS[0]["d"], DAYS[-1]["d"]))
    nar = sum(1 for D in DAYS if narrow(D))
    print("   narrow first-hour days %d; days with sigma %d; days with prior VA %d" % (
        nar, sum(1 for D in DAYS if D["ctx"].get("sigma")), sum(1 for D in DAYS if D["ctx"].get("yva"))))
    cg = b120.chopline_gate(ngate)
    for v in VARIANTS:
        src = card(v)["src"]
        ev = [x for D in DAYS for x in D["ev"][src]]
        solo = standalone(DAYS, v)
        rows = sim(base + [card(v)], cg, DAYS, MODE)
        fr = [r for r in rows if r[6] == CID]
        print("   %-8s signals %4d (long %3d, short %3d; floored %d; tgt %d, tgt2 %d, tx %d) | standalone trades %d |"
              " desk line trades %d (half exits %d)" % (
                  v[0], len(ev), sum(1 for x in ev if x[1] > 0), sum(1 for x in ev if x[1] < 0),
                  sum(1 for x in ev if x[2]["floored"]), sum(1 for x in ev if x[2].get("tgt") is not None),
                  sum(1 for x in ev if x[2].get("tgt2") is not None), sum(1 for x in ev if x[2].get("tx") is not None),
                  len(solo), len(fr), sum(1 for r in fr if r[7])))


def main():
    DAYS, base, ngate = prepare()
    print("Batch 135: five rules from published evidence (A value-area fade, B failed IB break, C second test, D narrow")
    print("first hour breakout, E Safari-Schmidhuber trend strength), line r-qqq-pub135, vs NEWBASE.")
    print("P400, $750. Trade days %d (%s..%s). Rules committed before the run." % (
        len(DAYS), DAYS[0]["d"], DAYS[-1]["d"]))
    sys.stdout.flush()
    nb = sim(base, ngate, DAYS, MODE)
    ntot, ndd = sum(r[3] for r in nb), b108d.maxdd([r[3] for r in nb])
    np_ = b112.per(nb)
    import run_batch133 as b133
    ref = b133.ref_row(B133_OUT, "NEWBASE")
    same = (ref is not None and len(nb) == ref[0] and abs(ntot - ref[1]) <= 1 and abs(ndd - ref[2]) <= 1
            and all(abs(np_[i] - ref[3 + i]) <= 1 for i in range(3))
            and ref[0] == HANDOVER_NEWBASE[0] and abs(ref[2] - HANDOVER_NEWBASE[1]) <= 1)
    print("(0) REPRODUCTION CHECK vs batch 133 NEWBASE %s and HANDOVER (%d trades, maxDD %.0f): NEWBASE %d trades, "
          "$%+.0f, maxDD %.0f, dev %+.0f check %+.0f hold %+.0f -> %s" % (
              ref, HANDOVER_NEWBASE[0], HANDOVER_NEWBASE[1], len(nb), ntot, ndd, np_[0], np_[1], np_[2],
              "same" if same else "FAILED CHECK"))
    if not same:
        print("STOP: NEWBASE does not reproduce; nothing else run.")
        return
    print()
    sys.stdout.flush()
    e_regression(DAYS)
    sys.stdout.flush()

    print("(2) STANDALONE (each arm's own rule, no keeper, no gate, no $750 limit; $100 risk; 2c a share round trip)")
    solos = {}
    for v in VARIANTS:
        rows = standalone(DAYS, v)
        solos[v[0]] = rows
        print("   " + solo_line(v[0], rows))
        if v[0] in ("A", "B", "C", "D", "E"):
            for s, nm in ((1, "  longs"), (-1, "  shorts")):
                sel = [r for r in rows if r[1] == s]
                if sel:
                    print("   " + solo_line(nm, sel))
        ex = {}
        for r in rows:
            ex[r[4]] = ex.get(r[4], 0) + 1
        print("   %-14s exits: %s | stop floor bound %d | signals %d" % (
            "", ", ".join("%s %d" % kv for kv in sorted(ex.items())), sum(1 for r in rows if r[5]),
            sum(len(D["ev"][card(v)["src"]]) for D in DAYS)))
    print()
    print("   E-PERM (same day, same side, stop 1 ATR, same holding minutes; 5 seeds)")
    ereal = solos["E"]
    print("   " + solo_line("E (real)", ereal))
    for mode in ("DAY", "AFTER"):
        bps_means, totals = [], []
        for sd in PERM_SEEDS:
            pr = perm_rows(DAYS, ereal, mode, sd)
            bps_means.append(np.mean([r[3] for r in pr]) if pr else float("nan"))
            totals.append(sum(r[2] for r in pr))
            print("   " + solo_line("PERM-%s %d" % (mode, sd), pr))
        rb = np.mean([r[3] for r in ereal]) if ereal else float("nan")
        print("   PERM-%s: mean net bps over seeds %+.2f (real E %+.2f); real E beats %d of %d seeds on net bps; "
              "mean total $%+.0f (real E $%+.0f)%s" % (
                  mode, np.nanmean(bps_means), rb, sum(1 for b in bps_means if rb > b), len(PERM_SEEDS),
                  np.mean(totals), sum(r[2] for r in ereal),
                  "  (look-ahead: draws before the signal know the day trends)" if mode == "DAY" else ""))
    print()
    sys.stdout.flush()

    cg = b120.chopline_gate(ngate)
    res = {}
    for v in VARIANTS:
        res[v[0]] = sim(base + [card(v)], cg, DAYS, MODE)
        print("   ran %s" % v[0])
        sys.stdout.flush()
    print()
    dates = [D["d"] for D in DAYS]
    hmask = np.array([b105.in_p(d, PERIODS[2]) for d in dates])
    rng = np.random.default_rng(SEED)
    nbd = b108.daily(nb, dates)
    print("(3) DESK RESULTS vs NEWBASE (pass = beats NEWBASE in dev, check and hold AND maxDD <= NEWBASE's)")
    print("%-22s %6s %6s %10s %8s | %9s %9s %9s | %-5s | %5s %5s" % (
        "variant", "n", "won%", "total $", "maxDD", "dev $", "check $", "hold $", "pass", "boot", "b-hold"))
    print(b123.row("NEWBASE", nb)[2] + " base  |")
    passing, boots, fails = [], {}, {}
    for v in VARIANTS:
        name = v[0]
        rows = res[name]
        p, ddv, head = b123.row(name, rows)
        why = [pn for i, pn in enumerate(("dev", "check", "hold")) if not p[i] > np_[i]]
        if ddv > ndd:
            why.append("maxDD")
        fails[name] = why
        ok = not why
        diff = b108.daily(rows, dates) - nbd
        bs = b108.boot_share(diff, rng)
        bh = b108.boot_share(diff[hmask], rng)
        boots[name] = (bs, bh)
        if ok:
            passing.append(name)
        print(head + " %-5s | %5.3f %5.3f%s" % ("PASS" if ok else "fail", bs, bh,
                                               "  could be luck" if ok and bs < 0.90 else ""))
    print()
    print("(4) DIFFERENCE vs NEWBASE per period ($ dev / check / hold), total, maxDD; failing criteria")
    for v in VARIANTS:
        rows = res[v[0]]
        p = b112.per(rows)
        print("   %-8s %+8.0f %+8.0f %+8.0f | total %+8.0f | maxDD %+6.0f | fails on: %s" % (
            v[0], p[0] - np_[0], p[1] - np_[1], p[2] - np_[2], sum(r[3] for r in rows) - ntot,
            b108d.maxdd([r[3] for r in rows]) - ndd, ", ".join(fails[v[0]]) or "nothing (PASS)"))
    print()
    print("(5) THE LINE'S OWN TRADES inside the desk (keeper and $750 limit apply)")
    for v in VARIANTS:
        fr = [r for r in res[v[0]] if r[6] == CID]
        print("   %-8s %s" % (v[0], b112.line_stats(fr)))
        for s, nm in ((1, "longs"), (-1, "shorts")):
            print("   %-8s   %-7s %s" % ("", nm, b112.line_stats([r for r in fr if r[2] == s])))
        print("   %-8s exits: %s | half exits %d | other lines vs NEWBASE $%+.0f" % (
            "", b119.exits(fr), sum(1 for r in fr if r[7]), sum(r[3] for r in res[v[0]] if r[6] != CID) - ntot))
    print()
    total_n = PROGRAMME_BEFORE + len(VARIANTS)
    print("(6) VERDICT (frozen rule): " + ("passing: %s" % ", ".join(
        "%s (boot %.3f%s)" % (n, boots[n][0], ", could be luck" if boots[n][0] < 0.90 else "") for n in passing)
        if passing else "no variant passes") + ". Nothing is approved by this batch.")
    print("   Variants: %d in this batch; the bounce programme had about %d before, now about %d. A pass among about %d"
          " tries needs a full-sample bootstrap of about 0.999 (0.05 / %d) to be taken seriously." % (
              len(VARIANTS), PROGRAMME_BEFORE, total_n, total_n, total_n))
    sys.stdout.flush()


if __name__ == "__main__":
    if os.environ.get("B135_SMOKE"):
        smoke()
    else:
        main()
