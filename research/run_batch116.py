"""Batch 116: A CHOP DETECTOR AND A CHOPPY-MARKET CARD (CHOP-FADE).
Jose, Tue 15 Dec 2026 about 12:00 ET, after QQQ chopped around VWAP (about 634) all morning in a 630.70-639.05
range, F2 flipped DOWN / NEUTRAL again and again, JB-1 took three losers and the noise-band cards never fired:
he wants (1) a chop detector and (2) a strategy that makes money in choppy markets.
Research only: no orders, no broker calls, nothing here changes trader-desk/, trail_watch.py, jb1_bb.py, a card or a
trigger. THESE RULES, PARAMETERS, VARIANTS, PERIODS AND THE PASS RULE WERE WRITTEN AND COMMITTED BEFORE THE FIRST
RUN. Any later change is added below as a labelled AMENDMENT and counted as an extra variant.

ENGINE, DESK, GATE, PERIODS: batch 115's. Batch 108's sim_desk with the P400 exit as live (each line its own +$400
take; $100 risk at the card's stop; at +$200 lock +$100 then trail 0.5%; flat 15:54), the $750 daily loss limit on
new entries, 1 cent a share a side, gate = batch 115's live_gate (desk.card_filter as live, F2 on every line), no
daily caps. The engine is COPIED below (sim_desk116) with one addition, the "fade" kind for the new card (target,
chop-off exit); a check runs the copy and batch 108's sim_desk on the NOJB desk and prints any difference as a
FAILED CHECK. Data: run_batch88.load (RESEARCH_DATA, as batches 88-115), trade days = run_batch107.build_days.
BASELINES: NOJB = batch 108's ten lines (JB-1 removed), LIVE6 = the ten lines + JB-1 (batch 115's LIVE6).
PERIODS: dev 2016-01-01..2021-12-31, check 2022-01-01..2023-12-31, hold-out 2024-01-01..end.

THE CHOP READS (computed per day from that day's QQQ 1-minute bars; a read at clock minute T, the start of the
minute in which an entry fills, uses only bars that closed by T, i.e. bars with m <= T - 1; no look-ahead):
  window = the closed bars with m in [T - 60, T - 1]. CHOP is false for every version when T < 10:30.
  Session VWAP = desk_index.vwap_line (typical price x volume, cumulative from 09:30).
  VWAP cross: each 1-minute bar's close vs the session VWAP at that bar (VWAP including the bar): side +1 above,
    -1 below, equal = no side. The first side of the day is not a cross; after that a bar whose side is the other
    side from the last counted side is a cross (and becomes the counted side).
  60-minute range R(T) = max high - min low of the window bars. Its 14-day average at that time of day A(T) = the
    mean of R(T) over the 14 previous sessions in the data (every session, early closes too, where R(T) exists);
    fewer than 10 of the 14 with a value = no A(T), and the range part is then false.
    (The range part used is the 14-day-average version, NOT the 0.6% of price alternative.)
  F2 at clock minute T = batch 95's Trend.get(d, E at T)[1] (VWAP + 5-minute EMA50 slope vs 6 buckets back, as the
    gate reads it). An F2 flip at T = F2 at T differs from F2 at T - 1 (any change, NEUTRAL included).
  VERSIONS:
    X      (VWAP-cross version)  CHOP = crosses in the window >= 4 AND R(T) <= 1.2 x A(T).
    XONLY  (added before the commit, on the coordinator's note that today's 60-minute range never came under
           0.6% of price) CHOP = crosses in the window >= 4, no range condition.
    F2     (F2-flip version)     CHOP = F2 flips at minutes T' with T - 60 < T' <= T  >= 3.

THE NEW CARD, CHOP-FADE (kind "fade", id r-qqq-chop-fade; one position at a time, no daily cap, $100 risk):
  Signal: a closed 1-minute bar k with its close beyond the session VWAP +/- 2 x the volume-weighted session
    standard deviation at bar k (SD = sqrt(sum v x tp^2 / sum v - VWAP^2), tp = (h + l + c) / 3, from 09:30);
    above +2 SD = short, below -2 SD = long. Entry at the open of bar k + 1, only when that bar starts at or after
    10:30 and before 15:30, before the 15:54 bar, and CHOP (the card's version) is true at that bar's minute.
    Skipped when the entry open is already at or past the target.
  Stop = 0.25% beyond the entry (cents toward the entry, as every pct card). Target = the session VWAP at bar k (the
    last VWAP known at entry). Exits: the target touched in a minute (high >= target for a long, low <= target for
    a short) = exit at the target price (an open at or past it = exit at the open); the stop is assumed hit first
    when one minute reaches both; CHOP false at a minute's start = exit at that open ("chopoff"); 15:54 flatten;
    and the desk keeper (P400 take, +$200 arm / lock +$100 / 0.5% trail) like every line.
  NOT gated by Rule One (a counter-trend card that only runs in chop). The $750 daily loss limit applies.
  GATED form (4b): enters only when F2 at the entry minute is NEUTRAL. (A short signal closes above VWAP, so F2
    there is UP or NEUTRAL; "not against F2" and "F2 NEUTRAL only" are the same rule here.)

THE VARIANTS (each vs its baseline; the gate as batch 115 everywhere else; exits are never blocked):
  On the NOJB desk, vs NOJB:
    CB-X          CHOP-BLOCK: no NEW entry on any line while CHOP X is true.
    CB-F2         CHOP-BLOCK-F2: the same with CHOP F2.
    CB-XONLY      the same with CHOP XONLY.
    FADE-X        CHOP-FADE (version X) added to the NOJB desk.
    FADE-G-X      CHOP-FADE-GATED (version X, F2 NEUTRAL only) added to the NOJB desk.
    FADE-XONLY    CHOP-FADE with version XONLY.
    FADE-G-XONLY  CHOP-FADE-GATED with version XONLY.
    FADE+CB-X     FADE-X and CB-X together (the block does not apply to the fade card).
    FADE+CB-XONLY the same with XONLY.
  On the LIVE6 desk (ten lines + JB-1), vs LIVE6:
    CBJB-X        CHOP-BLOCK-JB: only JB-1 is blocked while CHOP X is true.
    CBJB-XONLY    the same with XONLY.
    CB-X-J        CHOP-BLOCK on every line (version X) on the LIVE6 desk.
    CB-F2-J       the same with F2.
    CB-XONLY-J    the same with XONLY.
PASS RULE (frozen, batch 115's): a variant PASSES when the desk total $ beats its baseline's in EACH of dev, check
  and hold-out AND its full-sample max drawdown is at most the baseline's. Luck control (reported): moving block
  bootstrap of the day-by-day desk difference vs the baseline, blocks of 20 trade days, 1,000 draws, seed 116;
  share of draws ahead (full and hold-out); under 0.90 flagged "could be luck".
REPORTED per variant: trades, won %, desk total, max drawdown, dev / check / hold-out totals, the fade card's own
  trades (line_stats), bootstrap shares, PASS / fail. INFORMATION (no pass rule): CHOP coverage per version (trade
  days with any CHOP minute 10:30-15:53, CHOP minutes, share of the 10:30-15:53 minutes); the baselines' trades
  that were entered while each version was CHOP vs not (n, won %, avg, total); the fade card alone (no other line)
  per version; the fade card's exits.
TODAY (15 Dec 2026) and the other days after the research data: QQQ 1-minute bars from Yahoo's chart JSON,
  scratchpad/b116/qqq_yahoo_1m_5d.json ($B116_TODAY overrides), regular session only, bars with a missing value
  skipped, the file's last bar dropped (it may not be closed); history = the research sessions before the first
  Yahoo day, then the Yahoo days. Printed per day after the research data: the CHOP minutes of each version (as
  intervals), and at each half hour from 10:30 the crosses, R(T) as % of price, R(T) / A(T) and the F2 flips; for
  15 Dec, the CHOP-FADE signals and their outcome (that card alone, the day not over: open trades marked).
A PASS is evidence only: nothing is approved here; a chop rule or a new card goes live only if Jose or Major decide.
Usage: RESEARCH_DATA=... python3 -I research/run_batch116.py > trader/research/batch116_out.txt

AMENDMENTS: none.
"""
import bisect
import datetime as dt
import json
import math
import os
import sys
import warnings
from zoneinfo import ZoneInfo

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_batch115 as b115  # noqa: E402

b112 = b115.b112
b108, b108d, b109 = b112.b108, b112.b108d, b112.b109
b107, b105, b106, b95, b88 = b112.b107, b112.b105, b112.b106, b112.b95, b112.b88
core, dix = b95.core, b88.dix
NY = ZoneInfo("America/New_York")
PERIODS = b108.PERIODS
SEED = 116
JB1 = b112.JB1
RISK, ARM, LOCK, TRAIL, COST, DAY_LIMIT = b107.RISK, 200.0, b107.LOCK, b107.TRAIL, b107.COST, b107.DAY_LIMIT
cents_stop, entry_px, hm = b107.cents_stop, b107.entry_px, b107.hm

WIN = 60                 # minutes in the chop window
START_T = 630            # 10:30, CHOP false before
MIN_CROSS = 4
RANGE_X = 1.2
AVG_N, AVG_MIN = 14, 10
MIN_FLIPS = 3
FADE_K = 2.0
FADE_STOP_PCT = 0.25
FADE_FIRST, FADE_LAST = 630, 930     # entry bar starts in [10:30, 15:30)
VERSIONS = ("X", "XONLY", "F2")
NT = 391                 # clock minutes 09:30..16:00 (index T - 570)
TODAY = dt.date(2026, 12, 15)
TODAY_FILE = os.path.join(b107.SCRATCH, "b116", "qqq_yahoo_1m_5d.json")


def fade_card(ver):
    return {"cid": "r-qqq-chop-fade", "name": "CHOP-FADE", "kind": "fade", "src": "fade" + ver,
            "stop": ("pct", FADE_STOP_PCT), "sym": "QQQ", "chop": ver}


# ---------------------------------------------------------------- the chop reads

def minute_arrays(bars):
    """Per clock slot (m - 570, 0..389): high, low (NaN when no bar)."""
    h = np.full(390, np.nan)
    lo = np.full(390, np.nan)
    for b in bars:
        s = b["m"] - 570
        if 0 <= s < 390:
            h[s], lo[s] = b["h"], b["l"]
    return h, lo


def range_by_T(bars):
    """R(T) for T = 630..960 (index T - 630): max high - min low of the bars with m in [T - 60, T - 1]."""
    h, lo = minute_arrays(bars)
    hw = np.lib.stride_tricks.sliding_window_view(h, WIN)
    lw = np.lib.stride_tricks.sliding_window_view(lo, WIN)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", category=RuntimeWarning)
        return np.nanmax(hw, axis=1) - np.nanmin(lw, axis=1)


def avg_range(hist):
    """A(T) from the previous sessions' R arrays (the last AVG_N), NaN where fewer than AVG_MIN have a value."""
    if len(hist) < AVG_N:
        return np.full(NT - (START_T - 570), np.nan)
    a = np.vstack(hist[-AVG_N:])
    ok = np.sum(~np.isnan(a), axis=0)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", category=RuntimeWarning)
        m = np.nanmean(a, axis=0)
    m[ok < AVG_MIN] = np.nan
    return m


def vwap_sd(bars):
    vw, sd = [], []
    pv = vv = p2 = 0.0
    for b in bars:
        tp = (b["h"] + b["l"] + b["c"]) / 3.0
        pv += tp * b["v"]
        p2 += tp * tp * b["v"]
        vv += b["v"]
        if vv:
            m = pv / vv
            vw.append(m)
            sd.append(math.sqrt(max(0.0, p2 / vv - m * m)))
        else:
            vw.append(b["c"])
            sd.append(None)
    return vw, sd


def f2_series(trend, d):
    t930 = core.ts_at(d, "09:30")
    return np.array([trend.get(d, t930 + 60 * i)[1] for i in range(NT)])


def chop_reads(bars, R, A, f2):
    """{version: bool array over T = 570..960 (index T - 570)} plus the detail arrays."""
    vw = dix.vwap_line(bars)
    cx = np.zeros(390)
    last = 0
    for b, v in zip(bars, vw):
        s = 1 if b["c"] > v else (-1 if b["c"] < v else 0)
        if not s:
            continue
        if last and s != last:
            cx[b["m"] - 570] = 1
        last = s
    cum = np.concatenate([[0.0], np.cumsum(cx)])
    flip = np.zeros(NT)
    flip[1:] = f2[1:] != f2[:-1]
    cumf = np.concatenate([[0.0], np.cumsum(flip)])
    out = {v: np.zeros(NT, dtype=bool) for v in VERSIONS}
    det = {"cross": np.zeros(NT), "flips": np.zeros(NT), "R": np.full(NT, np.nan), "A": np.full(NT, np.nan)}
    for T in range(START_T, 961):
        i = T - 570
        n_x = cum[i] - cum[i - WIN]
        n_f = cumf[i + 1] - cumf[i + 1 - WIN]
        r, a = R[T - START_T], A[T - START_T]
        det["cross"][i], det["flips"][i], det["R"][i], det["A"][i] = n_x, n_f, r, a
        out["XONLY"][i] = n_x >= MIN_CROSS
        out["X"][i] = n_x >= MIN_CROSS and not np.isnan(r) and not np.isnan(a) and r <= RANGE_X * a
        out["F2"][i] = n_f >= MIN_FLIPS
    return out, det


def fade_events(D, ver):
    """D['ev']['fade' + ver]: (signal bar k, side, None), entry at k + 1; D['fade_tgt'][src][k + 1] = target."""
    B, F = D["B"], D["F"]
    ch = D["chop"][ver]
    vw, sd = D["vsd"]
    ev, tg = [], {}
    for k in range(len(B) - 1):
        e = k + 1
        if e >= F:
            break
        me = B[e]["m"]
        if me >= FADE_LAST:
            break
        if me < FADE_FIRST or not ch[me - 570] or sd[k] is None:
            continue
        c = B[k]["c"]
        side = -1 if c > vw[k] + FADE_K * sd[k] else (1 if c < vw[k] - FADE_K * sd[k] else 0)
        if not side:
            continue
        P, tgt = B[e]["o"], vw[k]
        if side * (tgt - P) <= 0:
            continue
        ev.append((k, side, None))
        tg[e] = tgt
    src = "fade" + ver
    D["ev"][src] = ev
    D.setdefault("fade_tgt", {})[src] = tg


def T_of(D, E):
    return min(960, max(570, (E - D["t930"]) // 60 + 570))


# ---------------------------------------------------------------- the engine (batch 108's sim_desk + "fade")

def sim_desk116(cards, gate, DAYS, mode, log=None):
    """batch 108's sim_desk, unchanged, plus the fade kind (target and chop-off exits)."""
    M = b108.MODES[mode]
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
            s = l["side"]
            if why == "stop" and l["armed"] and s * (l["S"] - l["lock"]) >= -1e-9:
                why = "trail"
            p = s * (x - l["P"]) * l["q"] - 2 * COST * l["q"]
            realised += p
            tot = p + l["bank"]
            rows.append((D["d"], l["E"], s, tot, (l["c"]["cid"], D["d"], l["e"], s), why, l["c"]["cid"],
                         l["halfdone"]))
            if log is not None:
                log.append({"name": l["c"]["name"], "e": l["e"], "side": s, "P": l["P"], "S0": l["S0"], "q": l["q0"],
                            "j": jj, "x": x, "why": why, "pnl": tot, "tgt": l.get("ftgt")})
            if tot < 0:
                l["losers"] += 1
            l["pos"], l["last_exit"], l["last_why"] = 0, jj, why
            if why in ("flat", "close", "open (marked)"):
                l["done"] = True

        def open_(l, jj, P, S, q, side, E):
            tk = None if M["take"] is None else P + side * M["take"] / q
            l.update(pos=1, side=side, P=P, S=S, S0=S, q=q, q0=q, e=jj, E=E, best=P, armed=False, bank=0.0,
                     halfdone=False, halfinfo=None, lock=cents_stop(P + side * LOCK / q, side), tk=tk)
            if l["c"]["kind"] == "fade":
                l["ftgt"] = D["fade_tgt"][l["c"]["src"]][jj]
            l["ntr"] += 1

        def line_take(jj, at_open):
            for l in L:
                if not l["pos"] or l["tk"] is None:
                    continue
                b = l["B"][jj]
                if b is None or (at_open and jj <= l["e"]):
                    continue
                s, t = l["side"], l["tk"]
                if at_open:
                    hit, x = s * (b["o"] - t) >= 0, b["o"]
                else:
                    hit, x = (s > 0 and b["h"] >= t) or (s < 0 and b["l"] <= t), t
                if hit:
                    close(l, jj, x, "take")

        assert not M["shared"] and not M["half"]
        take_fn = None if M["take"] is None else line_take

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
                elif l["c"]["kind"] == "fade":
                    if not D["chop"][l["c"]["chop"]][b["m"] - 570]:
                        close(l, j, b["o"], "chopoff")
                    elif l["side"] * (b["o"] - l["ftgt"]) >= 0:
                        close(l, j, b["o"], "target")
            if take_fn:
                take_fn(j, True)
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
            for l in L:
                if not l["pos"] or l["c"]["kind"] != "fade":
                    continue
                b = l["B"][j]
                if b is None:
                    continue
                if (l["side"] > 0 and b["h"] >= l["ftgt"]) or (l["side"] < 0 and b["l"] <= l["ftgt"]):
                    close(l, j, l["ftgt"], "target")
            if take_fn:
                take_fn(j, False)
            for l in L:
                if not l["pos"]:
                    continue
                b = l["B"][j]
                if b is None:
                    continue
                s = l["side"]
                l["best"] = max(l["best"], b["h"]) if s > 0 else min(l["best"], b["l"])
                if not l["armed"] and s * (l["best"] - l["P"]) * l["q0"] >= ARM:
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
    rows.sort(key=lambda r: (r[0], r[1]))
    return rows


# ---------------------------------------------------------------- gates

def make_gate(base, trend, block=None, scope="all", fade_gated=False):
    def g(card, D, E, side):
        if card["kind"] == "fade":
            return (not fade_gated) or trend.get(D["d"], E)[1] == 0
        if block and (scope == "all" or card["cid"] == JB1) and D["chop"][block][T_of(D, E) - 570]:
            return False
        return base(card, D, E, side)
    return g


# ---------------------------------------------------------------- preparing the days

def prep_chop(days, DAYS, trend):
    """Adds t930, chop reads, VWAP / SD and the fade events to every trade day."""
    Rs, A = {}, {}
    hist = []
    for d in sorted(days):
        A[d] = avg_range(hist)
        r = range_by_T(days[d])
        Rs[d] = r
        hist.append(r)
        hist = hist[-AVG_N:]
    for D in DAYS:
        d = D["d"]
        D["t930"] = core.ts_at(d, "09:30")
        D["chop"], _det = chop_reads(D["B"], Rs[d], A[d], f2_series(trend, d))
        D["vsd"] = vwap_sd(D["B"])
        for v in ("X", "XONLY"):
            fade_events(D, v)
        del D["vsd"]


def coverage(DAYS):
    print("CHOP COVERAGE (minutes T from 10:30 to 15:53, the entry minutes)")
    tot_min = 0
    per_v = {v: [0, 0, []] for v in VERSIONS}
    for D in DAYS:
        lo, hi = START_T - 570, 954 - 570
        tot_min += hi - lo
        for v in VERSIONS:
            k = int(np.sum(D["chop"][v][lo:hi]))
            if k:
                per_v[v][0] += 1
                per_v[v][2].append(k)
            per_v[v][1] += k
    for v in VERSIONS:
        dd, mm, ks = per_v[v]
        print("   %-6s days with CHOP %5d of %d (%.1f%%) | CHOP minutes %7d (%.1f%% of the 10:30-15:53 minutes) | "
              "median minutes on a CHOP day %s" % (v, dd, len(DAYS), 100.0 * dd / len(DAYS), mm, 100.0 * mm / tot_min,
                                                   int(np.median(ks)) if ks else 0))
    by_year = {}
    for D in DAYS:
        y = D["d"].year
        a = by_year.setdefault(y, [0, 0, 0, 0])
        a[0] += 1
        for i, v in enumerate(VERSIONS):
            a[i + 1] += bool(np.any(D["chop"][v][START_T - 570:954 - 570]))
    print("   days with any CHOP minute per year (trade days / X / XONLY / F2): " + ", ".join(
        "%d %d/%d/%d/%d" % (y, a[0], a[1], a[2], a[3]) for y, a in sorted(by_year.items())))


def split_by_chop(rows, Dmap, tag):
    for v in VERSIONS:
        ins, outs = [], []
        for r in rows:
            D = Dmap[r[0]]
            (ins if D["chop"][v][T_of(D, r[1]) - 570] else outs).append(r[3])
        f = lambda xs: "n %5d won %5.1f%% avg $%+7.2f total $%+9.0f" % (
            len(xs), 100.0 * sum(1 for x in xs if x > 0) / (len(xs) or 1), sum(xs) / (len(xs) or 1), sum(xs))
        print("   %-6s %-6s entered in CHOP: %s | not: %s" % (tag, v, f(ins), f(outs)))


def won(rows):
    return 100.0 * sum(1 for r in rows if r[3] > 0) / (len(rows) or 1)


# ---------------------------------------------------------------- today and the days after the research data

def load_yahoo(path):
    r = json.load(open(path))["chart"]["result"][0]
    q = r["indicators"]["quote"][0]
    out = []
    for i, t in enumerate(r["timestamp"]):
        vals = [q[k][i] for k in ("open", "high", "low", "close")]
        if any(x is None for x in vals):
            continue
        m = dt.datetime.fromtimestamp(t, NY)
        mm = m.hour * 60 + m.minute
        if 570 <= mm < 960:
            out.append((m.date(), {"t": t, "m": mm, "o": vals[0], "h": vals[1], "l": vals[2], "c": vals[3],
                                   "v": q["volume"][i] or 0}))
    out = out[:-1]
    days = {}
    for d, b in out:
        days.setdefault(d, []).append(b)
    return days


def intervals(arr):
    out, s = [], None
    for T in range(570, 961):
        on = bool(arr[T - 570])
        if on and s is None:
            s = T
        if not on and s is not None:
            out.append((s, T - 1))
            s = None
    if s is not None:
        out.append((s, 960))
    return ", ".join(hm(a) if a == b else "%s-%s" % (hm(a), hm(b)) for a, b in out) or "none"


def today_report(days):
    path = os.environ.get("B116_TODAY") or TODAY_FILE
    print("DAYS AFTER THE RESEARCH DATA (Yahoo 1-minute, %s)" % path)
    if not os.path.exists(path):
        print("   no file: skipped")
        return
    yd = load_yahoo(path)
    first = min(yd)
    hist_days = {d: days[d] for d in sorted(d for d in days if d < first)[-80:]}
    comb = dict(hist_days)
    comb.update(yd)
    trend = b95.Trend(comb)
    hist = []
    Rs, A = {}, {}
    for d in sorted(comb):
        A[d] = avg_range(hist)
        Rs[d] = range_by_T(comb[d])
        hist.append(Rs[d])
        hist = hist[-AVG_N:]
    last_research = max(days)
    for d in sorted(yd):
        if d <= last_research:
            continue
        bars = yd[d]
        ch, det = chop_reads(bars, Rs[d], A[d], f2_series(trend, d))
        print("   %s: %d bars, last %s" % (d, len(bars), hm(bars[-1]["m"])))
        for v in VERSIONS:
            print("      CHOP %-6s %s" % (v, intervals(ch[v])))
        vw = dix.vwap_line(bars)
        last_T = bars[-1]["m"] + 1
        for T in range(START_T, min(961, last_T + 1), 30):
            i = T - 570
            k = bisect.bisect_right([b["m"] for b in bars], T - 1) - 1
            px = bars[k]["c"]
            r, a = det["R"][i], det["A"][i]
            print("      %s crosses %2d | range %.2f (%.2f%% of price) | range / 14-day avg %s | F2 flips %d | "
                  "close %.2f VWAP %.2f | X %s XONLY %s F2 %s" % (
                      hm(T), det["cross"][i], r, 100.0 * r / px, "%.2f" % (r / a) if a == a else "n/a",
                      det["flips"][i], px, vw[k], "Y" if ch["X"][i] else "-", "Y" if ch["XONLY"][i] else "-",
                      "Y" if ch["F2"][i] else "-"))
        if d == TODAY:
            n = len(bars)
            D = {"d": d, "B": bars, "TQ": None, "F": n, "n": n, "ev": {}, "chk": {}, "replay": True,
                 "t930": core.ts_at(d, "09:30"), "chop": ch, "vsd": vwap_sd(bars)}
            for v in ("X", "XONLY"):
                fade_events(D, v)
                log = []
                rows = sim_desk116([fade_card(v)], lambda *a: True, [D], "P400", log)
                print("      CHOP-FADE %-6s signals %d, trades %d, $%+.0f (alone; the day is not over)" % (
                    v, len(D["ev"]["fade" + v]), len(rows), sum(r[3] for r in rows)))
                for x in log:
                    print("         %s %s %3d @%.2f stop %.2f target %.2f -> %s %.2f %s $%+.0f" % (
                        hm(bars[x["e"]]["m"]), "L" if x["side"] > 0 else "S", x["q"], x["P"], x["S0"], x["tgt"],
                        hm(bars[x["j"]]["m"]), x["x"], x["why"], x["pnl"]))


# ---------------------------------------------------------------- main

def main():
    days = b88.load()
    trend = b95.Trend(days)
    lines = b105.Lines(days)
    v2 = b106.V2([(d, days[d]) for d in sorted(days)])
    DAYS, _cj = b107.build_days(days)
    for D in DAYS:
        b109.jb_events(D)
    prep_chop(days, DAYS, trend)
    Dmap = {D["d"]: D for D in DAYS}
    G = b107.Gates(lines, trend, v2)
    base = b115.live_gate(G)
    jb1 = [c for c in b109.JB if c["cid"] == JB1]
    ten = [c for c in b107.CARDS if c.get("desk", True)]
    six = ten + jb1
    print("Batch 116: chop detector (CHOP-BLOCK) and CHOP-FADE. Gate as live now (batch 115), P400, $750 limit.")
    print("Trade days %d (%s..%s). Rules committed before the run." % (len(DAYS), DAYS[0]["d"], DAYS[-1]["d"]))
    sys.stdout.flush()
    coverage(DAYS)
    print()
    ref = b108.sim_desk(ten, base, DAYS, "P400")
    mine = sim_desk116(ten, base, DAYS, "P400")
    norm = lambda rs: sorted((r[0], r[1], r[2], round(r[3], 6), r[5]) for r in rs)
    a, b = norm(mine), norm(ref)
    nd = sum(1 for x, y in zip(a, b) if x != y) + abs(len(a) - len(b))
    print("ENGINE CHECK: sim_desk116 vs batch 108 sim_desk on NOJB: %d vs %d trades, %d differ%s" % (
        len(a), len(b), nd, "" if nd == 0 else " (FAILED CHECK)"))
    sys.stdout.flush()
    fX, fXO = fade_card("X"), fade_card("XONLY")
    SPEC = [
        ("NOJB", None, ten, {}),
        ("CB-X", "NOJB", ten, {"block": "X"}),
        ("CB-F2", "NOJB", ten, {"block": "F2"}),
        ("CB-XONLY", "NOJB", ten, {"block": "XONLY"}),
        ("FADE-X", "NOJB", ten + [fX], {}),
        ("FADE-G-X", "NOJB", ten + [fX], {"fade_gated": True}),
        ("FADE-XONLY", "NOJB", ten + [fXO], {}),
        ("FADE-G-XONLY", "NOJB", ten + [fXO], {"fade_gated": True}),
        ("FADE+CB-X", "NOJB", ten + [fX], {"block": "X"}),
        ("FADE+CB-XONLY", "NOJB", ten + [fXO], {"block": "XONLY"}),
        ("LIVE6", None, six, {}),
        ("CBJB-X", "LIVE6", six, {"block": "X", "scope": "jb"}),
        ("CBJB-XONLY", "LIVE6", six, {"block": "XONLY", "scope": "jb"}),
        ("CB-X-J", "LIVE6", six, {"block": "X"}),
        ("CB-F2-J", "LIVE6", six, {"block": "F2"}),
        ("CB-XONLY-J", "LIVE6", six, {"block": "XONLY"}),
    ]
    res = {}
    for name, _b, cards, kw in SPEC:
        res[name] = mine if name == "NOJB" else sim_desk116(cards, make_gate(base, trend, **kw), DAYS, "P400")
    dates = [D["d"] for D in DAYS]
    hmask = np.array([b105.in_p(d, PERIODS[2]) for d in dates])
    rng = np.random.default_rng(SEED)
    print()
    print("DESK RESULTS (each variant vs its baseline; pass = beats it in dev, check and hold AND maxDD <= its)")
    print("%-14s %-6s %6s %6s %10s %8s | %9s %9s %9s | %-5s | %5s %5s" % (
        "variant", "vs", "n", "won%", "total $", "maxDD", "dev $", "check $", "hold $", "pass", "boot", "b-hold"))
    passing = []
    for name, bname, _c, _k in SPEC:
        rows = res[name]
        p = b112.per(rows)
        dd = b108d.maxdd([r[3] for r in rows])
        head = "%-14s %-6s %6d %6.1f %+10.0f %8.0f | %+9.0f %+9.0f %+9.0f |" % (
            name, bname or "-", len(rows), won(rows), sum(r[3] for r in rows), dd, p[0], p[1], p[2])
        if bname is None:
            print(head + " base  |")
            continue
        brows = res[bname]
        bp = b112.per(brows)
        bdd = b108d.maxdd([r[3] for r in brows])
        ok = all(p[i] > bp[i] for i in range(3)) and dd <= bdd
        diff = b108.daily(rows, dates) - b108.daily(brows, dates)
        bs = b108.boot_share(diff, rng)
        bh = b108.boot_share(diff[hmask], rng)
        if ok:
            passing.append(name)
        print(head + " %-5s | %5.3f %5.3f%s" % ("PASS" if ok else "fail", bs, bh,
                                               "  could be luck" if ok and bs < 0.90 else ""))
    print()
    print("DIFFERENCE vs BASELINE per period ($ dev / check / hold)")
    for name, bname, _c, _k in SPEC:
        if bname:
            p, bp = b112.per(res[name]), b112.per(res[bname])
            print("   %-14s %+8.0f %+8.0f %+8.0f" % (name, p[0] - bp[0], p[1] - bp[1], p[2] - bp[2]))
    print()
    print("THE FADE CARD'S OWN TRADES inside the desk")
    for name in ("FADE-X", "FADE-G-X", "FADE-XONLY", "FADE-G-XONLY", "FADE+CB-X", "FADE+CB-XONLY"):
        fr = [r for r in res[name] if r[6] == "r-qqq-chop-fade"]
        ex = {}
        for r in fr:
            ex[r[5]] = ex.get(r[5], 0) + 1
        print("   %-14s %s" % (name, b112.line_stats(fr)))
        print("   %-14s exits: %s" % ("", ", ".join("%s %d" % kv for kv in sorted(ex.items()))))
    print("THE FADE CARD ALONE (no other line, the $750 limit its own)")
    for c in (fX, fXO):
        for gated in (False, True):
            rows = sim_desk116([c], make_gate(base, trend, fade_gated=gated), DAYS, "P400")
            print("   %-6s %-7s %s" % (c["chop"], "gated" if gated else "ungated", b112.line_stats(rows)))
            for s, nm in ((1, "longs"), (-1, "shorts")):
                print("   %-6s %-7s   %-6s %s" % ("", "", nm, b112.line_stats([r for r in rows if r[2] == s])))
    print()
    print("THE BASELINES' TRADES SPLIT BY THE CHOP READ AT ENTRY (information)")
    split_by_chop(res["NOJB"], Dmap, "NOJB")
    split_by_chop(res["LIVE6"], Dmap, "LIVE6")
    split_by_chop([r for r in res["LIVE6"] if r[6] == JB1], Dmap, "JB-1")
    print()
    print("VERDICT (frozen rule): " + ("passing: %s" % ", ".join(passing) if passing else "no variant passes")
          + ". Nothing is approved by this batch.")
    print()
    sys.stdout.flush()
    today_report(days)


if __name__ == "__main__":
    main()
