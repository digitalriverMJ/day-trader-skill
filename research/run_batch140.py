"""Batch 140: JOSE'S SWING-PEAK CHOP READ (higher highs / higher lows vs lower highs / lower lows vs peaks inside a band).
Jose, Tue 15 Dec 2026, his own detector idea, verbatim: "can you not just calcultae the candel levels if the new peak of
a buy does not go up with futher peaks to indicate  a riasing trend , or viaversa red candels so you calcu;ate these
peaks if theres contiune with no clear trend and peaks are just staying with in a chppy day".
Read as a MARKET-STRUCTURE chop read: find the swing peaks and troughs; a rising trend = higher highs AND higher lows;
a falling trend = lower highs AND lower lows; CHOPPY = neither, with the recent peaks and troughs staying inside a band
(no new highs that hold, no new lows that hold).
Why it needs a careful test: batch 130 (research/run_batch130.py) and batch 132 (research/run_batch132.py) found that
no chop read carries real information beyond what a random walk with the same returns shows. Neither tested the
swing structure itself. THE TRAP: on a pure random walk the swings also often fail to make clean HH/HL or LH/LL
sequences, so "no clean structure" happens on random days too. Every structure read is therefore judged against the
PERM baseline (the same day's bars shuffled), exactly as batch 132 does (EXCESS LIFT = real lift - PERM lift).
Research only: no orders, no broker calls, no download (cached research data only); nothing here changes
trader-desk/, research/jb1_bb.py, a card file, a live rule or a scheduled task. EVERYTHING BELOW WAS WRITTEN AND
COMMITTED BEFORE THE FIRST FULL RUN. Before the commit the code was only run with B140_SMOKE=1 (crash check, counts
only). Any later change is added below as a labelled AMENDMENT, committed separately before the re-run.
Output: trader/research/batch140_out.txt (outside git); run as
  nice -n 10 python3 -I research/run_batch140.py > trader/research/batch140_out.txt
  B140_SMOKE=1 nice -n 10 python3 -I research/run_batch140.py      (crash check on a subset, counts only)

DATA, DAYS, PERIODS, LABELS, BASELINES, BOOTSTRAP: batch 132's, imported and unchanged (run_batch132.analyse,
  make_perm / make_flip / make_gauss with the same generators 1132 / 2132 / 3132 and the same replica counts 4 / 2 / 2,
  Refs with 4132 / 5132, the moving-block bootstrap drawn once per period with default_rng(132) in the order dev,
  check, hold, shared by every detector and paired real vs PERM). QQQ regular-session 1-minute bars 2016-2026
  (run_batch88.load, cached), FULL sessions and score days as batch 132 (full session, from the 21st loaded session).
  PERIODS: dev 2016-01-01..2021-12-31, check 2022-01-01..2023-12-31, hold 2024-01-01..end of data.
  READ TIMES T: 10:30, 11:00, 12:00, 13:00. Bars "up to T" = bars with minute m <= T - 1 (closed by T).
  LABELS: batch 132's L3 (rest-of-day variance ratio below the random-walk 25th percentile) and L4 (volatility-scaled
  band-touch follow-through share at or above the random-walk median), computed by run_batch132.analyse on the real
  series and on every replica; PLUS CHOPH, the hindsight whole-day chop label: on a full session, O = the 09:30 bar's
  open, C = the last bar's close, H / L = the highest high / lowest low of the session, R = H - L; CHOPH = 1 when
  |C - O| / R <= 0.30 AND L + 0.2 R <= C <= L + 0.8 R (close in the middle 60% of the range). CHOPH is computed by
  this script with that exact definition on the real days and on every replica (the same code), so it is judged
  against the PERM baseline like L3 and L4. If trader/research/day_labels.csv exists at run time, the share of real
  days on which it agrees with this script's CHOPH is printed (information; the script's own label is used). Note:
  CHOPH covers the whole day, including the bars the detector reads; PERM days share that overlap (same open, same
  close, same bars in another order), so the excess lift removes the part that comes from the overlap alone.

REPRODUCTION CHECK (printed first; FAILED CHECK and stop if it fails): batch 132's row for XONLY at 12:00, label L3
  (flag / lift / PERM lift / excess / bootstrap per period, PERM flag %, FLIP and GAUSS lift) is rebuilt with batch
  132's own scoring functions and must match the row printed in trader/research/batch132_out.txt character for
  character (after the name column).

SWINGS (the zigzag; run_batch104.zz_pivots / trend_watcher.truth_pivots without the last, unconfirmed extreme).
  sigma_T = sample SD (ddof 1) of today's 1-minute log returns up to T (r_0 = log(c_0 / open_0930), r_j = log(c_j /
  c_{j-1})), as batch 132's sigma. Threshold h = k x sigma_T x sqrt(15) in log-price units (a 15-minute random-walk
  SD), k in {1.5, 2.5}; h is fixed at its value at T and the zigzag is run over the closes up to T (no look-ahead).
  Series: 1M = the 1-minute closes up to T (log); 5M = the close of each 5-minute clock slot (09:30-09:34, ...) whose
  slot end (start + 5 minutes) is <= T, i.e. completed slots only (log); a slot's time is its start minute.
  Zigzag on a series x_0..x_N: start with running high = running low = x_0 and no direction. With no direction: track
  the running high and low (index of the first bar that set each); the first bar j with x_j - low >= h CONFIRMS a
  SWING LOW at the running low's bar (direction becomes up, extreme = x_j); else the first bar with high - x_j >= h
  CONFIRMS a SWING HIGH at the running high's bar (direction down). In an up leg: a new higher close becomes the
  extreme; the first close at least h below the extreme CONFIRMS a SWING HIGH at the extreme's bar (value = that
  close), and a down leg starts from the current close. Down leg mirrored (a close at least h above the lowest close
  of the leg confirms a SWING LOW there). A swing is CONFIRMED at the bar that completed the h reversal; only swings
  confirmed by T are used; the running extreme of the leg in progress is never a swing. Comparisons use h - 1e-12.
  The expected leg length of a random walk at this threshold is about k^2 x 15 minutes (about 34 min for k 1.5, 94
  min for k 2.5), so early read times often have too few swings: a read that lacks the swings it needs is "not
  flagged" (as batch 132: missing inputs = not flagged), and the share of days with enough swings is printed.

DETECTORS (28 = 7 reads x {1M, 5M} x k {1.5, 2.5}; names READ_SERIES_kK, e.g. S3_1M_k15; all from closed bars only):
  S{n}  (STRUCT_n, n in {3, 4}): the last n confirmed swing highs (in time order) and the last n confirmed swing lows.
        UP if the highs are strictly rising AND the lows strictly rising; DOWN if both strictly falling; CHOP
        otherwise. Flagged when CHOP. Fewer than n highs or fewer than n lows: no read (state NONE, not flagged).
  B{n}  (BAND_n): S{n} is CHOP AND (max - min of those n highs) <= 0.5 x today's range so far AND (max - min of those
        n lows) <= 0.5 x today's range so far. Range so far = log(highest bar high up to T) - log(lowest bar low up to
        T) (bar highs and lows of the 1-minute bars up to T, for both series).
  NX60  (NOEXT60): no new session high and no new session low in the last 60 minutes (the first 1-minute bar that set
        the session's highest high up to T, and the first that set its lowest low, both have m < T - 60), AND at least
        2 confirmed swing highs and 2 confirmed swing lows whose swing bar time is in [T - 60, T - 1]. At 10:30 the
        whole session is 60 minutes, so NX60 cannot flag then (by construction).
  S{n}&NX60: both (the 2-way ANDs of STRUCT_n with NOEXT60, same series and k).

SCORES (batch 132's, its functions): per detector, read time and label (L3, L4, CHOPH), per period: flag rate (real),
  base rate, precision P(label | flag), LIFT = precision / base rate, PERM lift, EXCESS LIFT = real - PERM, bootstrap
  share (draws with excess > 0, paired); also PERM flag % and FLIP / GAUSS lift (all periods, information).
  STRUCTURE FACTS (information): for each S{n} series and k at each T, the share of score days with enough swings and
  the UP / DOWN / CHOP shares, real vs PERM (the trap, measured).
PASS RULE (frozen). The batch brief named it "batch 132's" as: excess lift > 0 in dev, check and hold with bootstrap
  share >= 0.95 in each. Batch 132's own frozen rule is: excess lift > 0.15, bootstrap share > 0.90 and real flag rate
  in [15%, 50%] in each period. They differ, so a detector-read-time-label row PASSES DETECTION only if it meets BOTH
  in each of dev, check and hold (excess > 0.15, bootstrap >= 0.95, flag rate in [15%, 50%]); each rule's verdict is
  also printed on its own. Any label (L3, L4, CHOPH) counts. 28 detectors x 4 read times x 3 labels = 336 rows are
  tested; that count is printed with any pass.

TRADING TEST (only for detectors that pass detection; otherwise the output says "not run"):
  Engine, data, days, NEWBASE: batch 137's (run_batch137.prepare, run_batch131.sim, P400 keeper, $100 risk, $750
  daily limit, 1 cent a share a side). COMPARISON DESK G4BASE = NEWBASE with batch 137's G4 gate on JB-1
  (run_batch137.gated(ngate, RT, "G4")), the desk live from 16 Dec (JB-1 v7). REPRODUCTION CHECK first: G4BASE must
  give batch 137's G4 desk row (run_batch133.ref_row(trader/research/batch137_out.txt, "G4"), run_batch131.same_as:
  trades equal, total, max DD, dev, check, hold within $1); FAILED CHECK and stop the trading test if not.
  ARMS: one per distinct passing (detector, read time T*), at most 5, in order of the best dev excess lift over its
  passing labels. In an arm, a JB-1 entry at minute E (the sim's entry time) is refused when E >= T* and the detector,
  read at E from the 1-minute bars closed by E (the same code with T = E), says CHOP; otherwise G4BASE's gate decides.
  Other lines and exits are untouched.
  PASS (frozen desk rule, batch 115 / 137's): desk total beats G4BASE's in EACH of dev, check and hold-out AND the
  full-sample max drawdown is no worse than G4BASE's. LUCK CONTROL: moving block bootstrap of the day-by-day desk
  difference vs G4BASE (run_batch108.boot_share, blocks of 20 trade days, 1,000 draws), seed 140, one generator drawn
  in arm order (full sample then hold-out per arm). Programme count: about 98 tries before this batch (batch 139's
  count); a pass with a full-sample bootstrap under 0.99 is flagged "could be luck".

15 DEC 2026 (information only): if a QQQ 1-minute file covering Tue 15 Dec 2026 is in the scratchpad (the newest
  Yahoo chart file qqq_yahoo_1m_5d.json under b1xx folders, bars converted to New York time, rows with no close
  dropped), every detector is read at each T on that day's bars and printed (flag, STRUCT state, swings used, the 1M
  k 1.5 swings). Jose called that day choppy; it closed down on its low. Nothing is scored on it.

A PASS is evidence only: nothing is approved here; a change goes live only if Jose or Major decide.

AMENDMENTS:
A1 (after the first full run, committed before the re-run). The first run reproduced batch 132's row (check "same")
  but showed that the registered thresholds leave almost no swings: at 10:30 and 11:00 no score day (real or PERM) has
  3 confirmed swing highs and 3 swing lows for any series or k, and at 13:00 only about a fifth of days do with 1M
  k 1.5 (the STRUCTURE FACTS lines). So the registered design can hardly test Jose's idea before 13:00. A1 adds the
  SAME 7 reads on the SAME two series with two smaller thresholds, k in {0.5, 1.0} (names _k5, _k10), chosen only from
  the swing counts (expected random-walk leg about k^2 x 15 = 4 and 15 minutes), before any lift row of the first run
  beyond the empty 10:30 block was looked at. Nothing else changes: same labels, baselines, bootstrap, pass rule
  (both rules in every period) and trading test (arms chosen from all passing rows, at most 5). The registered k 1.5
  / 2.5 rows are reported unchanged; the summary prints passes for the registered rows and the A1 rows separately,
  and the row count doubles to 672 (the multiple-testing count). The first run's output is kept outside git as
  trader/research/batch140_out_run1_registered_k.txt.
"""
import datetime as dt
import glob
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(REPO, "trader-desk"))
sys.path.insert(0, HERE)
import run_batch132 as b132  # noqa: E402

b130 = b132.b130
TS = b132.TS
PERIODS = b132.PERIODS
PN = ("dev", "check", "hold")
OUTDIR = os.path.join(REPO, "trader", "research")
B132_OUT = os.path.join(OUTDIR, "batch132_out.txt")
B137_OUT = os.path.join(OUTDIR, "batch137_out.txt")
DAY_LABELS = os.path.join(OUTDIR, "day_labels.csv")
SCRATCH = "/tmp/claude-0/-home-user-day-trader-skill/05541b74-e0c0-560d-8eac-ecdef0010b25/scratchpad"
KS = (15, 25, 5, 10)      # k x 10; 15 and 25 registered, 5 and 10 added by A1
SERIES = ("1M", "5M")
NS = (3, 4)
M_SWING = 15
BAND_FRAC = 0.5
EPS = 1e-12
LABELS = ("L3", "L4", "CHOPH")
SEED = 140
MAX_ARMS = 5
PROGRAMME_BEFORE = 98
CHECK_T, CHECK_L, CHECK_NAME = 720, "L3", "XONLY"


def names():
    out = []
    for s in SERIES:
        for k in KS:
            sfx = "_%s_k%d" % (s, k)
            out += ["S3" + sfx, "S4" + sfx, "B3" + sfx, "B4" + sfx, "NX60" + sfx, "S3&NX60" + sfx, "S4&NX60" + sfx]
    return out


NAMES = names()


# ---------------------------------------------------------------- swings


def zz_confirmed(x, h):
    """Confirmed zigzag swings on x (list of log closes) with reversal h: [(index, +1 high / -1 low, value)]."""
    piv = []
    n = len(x)
    if n < 2 or not h > 0:
        return piv
    th = h - EPS
    hi = lo = x[0]
    hi_i = lo_i = 0
    d, ext, ext_i = 0, None, None
    for j in range(1, n):
        v = x[j]
        if d == 0:
            if v > hi:
                hi, hi_i = v, j
            if v < lo:
                lo, lo_i = v, j
            if v - lo >= th:
                piv.append((lo_i, -1, lo))
                d, ext, ext_i = 1, v, j
            elif hi - v >= th:
                piv.append((hi_i, 1, hi))
                d, ext, ext_i = -1, v, j
        elif d == 1:
            if v > ext:
                ext, ext_i = v, j
            elif ext - v >= th:
                piv.append((ext_i, 1, ext))
                d, ext, ext_i = -1, v, j
        else:
            if v < ext:
                ext, ext_i = v, j
            elif v - ext >= th:
                piv.append((ext_i, -1, ext))
                d, ext, ext_i = 1, v, j
    return piv


def struct_state(piv, n):
    """(state, highs, lows): state 0 NONE (too few swings), 1 UP, -1 DOWN, 2 CHOP."""
    hs = [p[2] for p in piv if p[1] == 1]
    ls = [p[2] for p in piv if p[1] == -1]
    if len(hs) < n or len(ls) < n:
        return 0, None, None
    hs, ls = hs[-n:], ls[-n:]
    up = all(hs[i + 1] > hs[i] for i in range(n - 1)) and all(ls[i + 1] > ls[i] for i in range(n - 1))
    dn = all(hs[i + 1] < hs[i] for i in range(n - 1)) and all(ls[i + 1] < ls[i] for i in range(n - 1))
    return (1 if up else (-1 if dn else 2)), hs, ls


class DayPrep(object):
    """One session's arrays prepared once (lists for the zigzag loop)."""
    __slots__ = ("m", "lc", "lcl", "h", "l", "r", "slot")

    def __init__(self, D):
        self.m = np.asarray(D["m"])
        self.lc = np.log(np.asarray(D["c"], float))
        self.lcl = self.lc.tolist()
        self.h = np.asarray(D["h"], float)
        self.l = np.asarray(D["l"], float)
        self.r = np.diff(np.concatenate([[math.log(D["o"][0])], self.lc]))
        self.slot = (self.m - 570) // 5


def det_at(P, T, want_detail=False):
    """All 28 detector flags at read time T (bars m <= T - 1) and the S3 / S4 states. None if fewer than 10 bars."""
    k = int(np.searchsorted(P.m, T))
    if k < 10:
        return None
    sg = float(np.std(P.r[:k], ddof=1))
    if not sg > 0:
        return None
    m = P.m[:k]
    hk, lk = P.h[:k], P.l[:k]
    ih, il = int(np.argmax(hk)), int(np.argmin(lk))
    rng_log = math.log(hk[ih]) - math.log(lk[il])
    noext = (m[ih] < T - 60) and (m[il] < T - 60)
    sk = P.slot[:k]
    last = np.where(np.diff(sk, append=sk[-1] + 1) != 0)[0]
    last = last[570 + 5 * (sk[last] + 1) <= T]
    ser = {"1M": (P.lcl[:k], m.tolist()), "5M": (P.lc[last].tolist(), (570 + 5 * sk[last]).tolist())}
    flags, states, detail = {}, {}, {}
    for s in SERIES:
        x, tm = ser[s]
        for kk in KS:
            sfx = "_%s_k%d" % (s, kk)
            piv = zz_confirmed(x, kk / 10.0 * sg * math.sqrt(M_SWING))
            nh = sum(1 for p in piv if p[1] == 1 and tm[p[0]] >= T - 60)
            nl = sum(1 for p in piv if p[1] == -1 and tm[p[0]] >= T - 60)
            nx = bool(noext and nh >= 2 and nl >= 2)
            flags["NX60" + sfx] = nx
            for n in NS:
                st, hs, ls = struct_state(piv, n)
                states["S%d%s" % (n, sfx)] = st
                chop = st == 2
                flags["S%d%s" % (n, sfx)] = chop
                flags["B%d%s" % (n, sfx)] = bool(chop and (max(hs) - min(hs)) <= BAND_FRAC * rng_log and
                                                 (max(ls) - min(ls)) <= BAND_FRAC * rng_log)
                flags["S%d&NX60%s" % (n, sfx)] = bool(chop and nx)
            if want_detail:
                detail[sfx] = [(tm[p[0]], p[1], math.exp(p[2])) for p in piv]
    if want_detail:
        return flags, states, detail, sg
    return flags, states


def choph(D):
    if not D["full"]:
        return np.nan
    O, C = float(D["o"][0]), float(D["c"][-1])
    H, L = float(np.max(D["h"])), float(np.min(D["l"]))
    R = H - L
    if not R > 0:
        return np.nan
    return float(abs(C - O) / R <= 0.30 and L + 0.2 * R <= C <= L + 0.8 * R)


def mine(series):
    """{"det": {T: {name: bool array}}, "st": {T: {S-name: int array}}, "choph": array}."""
    N = len(series)
    det = {T: {nm: np.zeros(N, bool) for nm in NAMES} for T in TS}
    st = {T: {nm: np.zeros(N, np.int8) for nm in NAMES if nm[0] == "S" and "&" not in nm} for T in TS}
    ch = np.full(N, np.nan)
    for i, D in enumerate(series):
        ch[i] = choph(D)
        P = DayPrep(D)
        for T in TS:
            out = det_at(P, T)
            if out is None:
                continue
            f, s = out
            for nm, v in f.items():
                det[T][nm][i] = v
            for nm, v in s.items():
                st[T][nm][i] = v
    return {"det": det, "st": st, "choph": ch}


def full_analyse(series, refs):
    X = b132.analyse(series, refs)
    Y = mine(series)
    X["mine"], X["st"] = Y["det"], Y["st"]
    for T in TS:
        X["lab"][T]["CHOPH"] = Y["choph"]
    return X


# ---------------------------------------------------------------- scoring


def score_row(R, PERM, FLIP, GAUS, T, L, flags_of, score_mask, pidx, Bs, allidx):
    rA = b132.agg([R], T, L, None, score_mask, [flags_of(R)])
    pA = b132.agg(PERM, T, L, None, score_mask, [flags_of(X) for X in PERM])
    fA = b132.agg(FLIP, T, L, None, score_mask, [flags_of(X) for X in FLIP])
    gA = b132.agg(GAUS, T, L, None, score_mask, [flags_of(X) for X in GAUS])
    row = {"T": T, "L": L}
    for p in PN:
        idx = pidx[p]
        s_ = {}
        s_["n"] = rA[3][idx].sum()
        s_["flag"] = rA[1][idx].sum() / s_["n"] if s_["n"] else np.nan
        s_["prec"] = rA[0][idx].sum() / rA[1][idx].sum() if rA[1][idx].sum() else np.nan
        s_["lift"] = b132.lift_of(*rA, idx)
        s_["plift"] = b132.lift_of(*pA, idx)
        s_["exc"] = s_["lift"] - s_["plift"]
        eb = b132.lift_boot(*rA, Bs[p]) - b132.lift_boot(*pA, Bs[p])
        s_["boot"] = float(np.mean(np.nan_to_num(eb, nan=-9.0) > 0))
        row[p] = s_
    row["flip_all"] = b132.lift_of(*fA, allidx)
    row["gauss_all"] = b132.lift_of(*gA, allidx)
    row["perm_flag"] = pA[1][allidx].sum() / max(1.0, pA[3][allidx].sum())
    return row


def judge(row):
    ok = lambda v: v == v  # noqa: E731
    cb, c1 = [], []
    for p in PN:
        s_ = row[p]
        cb.append(ok(s_["exc"]) and s_["exc"] > 0 and s_["boot"] >= 0.95)
        c1 += [ok(s_["exc"]) and s_["exc"] > 0.15, s_["boot"] > 0.90, ok(s_["flag"]) and 0.15 <= s_["flag"] <= 0.50]
    row["brief"] = all(cb)
    row["b132"] = all(c1)
    row["c132"] = c1
    row["pass"] = row["brief"] and row["b132"] and all(row[p]["boot"] >= 0.95 for p in PN)
    return row


def fmt132(nm, row):
    parts = ["%5.1f %5.2f %5.2f %+5.2f %4.2f" % (100 * row[p]["flag"], row[p]["lift"], row[p]["plift"],
                                                 row[p]["exc"], row[p]["boot"]) for p in PN]
    return "  %-30s | %s | P%5.1f F%5.2f G%5.2f |" % (nm[:30], " | ".join(parts), 100 * row["perm_flag"],
                                                      row["flip_all"], row["gauss_all"])


def check_b132(R, PERM, FLIP, GAUS, score_mask, pidx, Bs, allidx):
    row = score_row(R, PERM, FLIP, GAUS, CHECK_T, CHECK_L, lambda X: X["det"][CHECK_T][CHECK_NAME], score_mask, pidx,
                    Bs, allidx)
    mine_txt = fmt132(CHECK_NAME, row)
    ref = None
    try:
        hdr = "READ TIME %s, LABEL %s" % (b132.hm(CHECK_T), CHECK_L)
        inblk = False
        for ln in open(B132_OUT):
            if ln.startswith("READ TIME"):
                inblk = ln.strip() == hdr
            elif inblk and ln.startswith("  %-30s |" % CHECK_NAME):
                ref = ln.rstrip("\n")
                break
    except OSError:
        pass
    ok = ref is not None and ref.startswith(mine_txt)
    return ok, mine_txt, ref


# ---------------------------------------------------------------- 15 Dec 2026


def dec15_series():
    best, path = None, None
    for f in glob.glob(os.path.join(SCRATCH, "b1*", "qqq_yahoo_1m_5d.json")):
        try:
            r = json.load(open(f))["chart"]["result"][0]
            ts = r["timestamp"]
        except Exception:  # noqa: BLE001
            continue
        if best is None or ts[-1] > best[0]:
            best, path = (ts[-1], r), f
    if best is None:
        return None, None
    from zoneinfo import ZoneInfo
    NY = ZoneInfo("America/New_York")
    r = best[1]
    q = r["indicators"]["quote"][0]
    rows = []
    for i, t in enumerate(r["timestamp"]):
        x = dt.datetime.fromtimestamp(t, NY)
        m = x.hour * 60 + x.minute
        if x.date() != dt.date(2026, 12, 15) or not (570 <= m < 960):
            continue
        if q["close"][i] is None or q["open"][i] is None or q["high"][i] is None or q["low"][i] is None:
            continue
        rows.append((m, q["open"][i], q["high"][i], q["low"][i], q["close"][i], q["volume"][i] or 0))
    if not rows:
        return None, path
    a = np.array(rows, float)
    D = {"d": dt.date(2026, 12, 15), "m": a[:, 0].astype(int), "o": a[:, 1], "h": a[:, 2], "l": a[:, 3], "c": a[:, 4],
         "v": a[:, 5], "full": False}
    return D, path


def report_dec15():
    print()
    print("=" * 160)
    print("15 DEC 2026 (information only; Jose called it choppy; not scored)")
    D, path = dec15_series()
    if D is None:
        print("   no QQQ 1-minute file covering 15 Dec 2026 found in the scratchpad: not reported")
        return
    print("   file %s: %d bars %s..%s (Yahoo 1-minute, New York time)" % (
        path, len(D["m"]), b132.hm(int(D["m"][0])), b132.hm(int(D["m"][-1]))))
    P = DayPrep(D)
    word = {0: "NONE", 1: "UP", -1: "DOWN", 2: "CHOP"}
    for T in TS:
        if D["m"][-1] < T - 1:
            print("   %s: file ends before this read time" % b132.hm(T))
            continue
        out = det_at(P, T, want_detail=True)
        if out is None:
            print("   %s: no read" % b132.hm(T))
            continue
        f, s, det, sg = out
        k = int(np.searchsorted(P.m, T))
        print("   %s: last close %.2f, open %.2f, high %.2f, low %.2f so far; sigma_1min %.5f" % (
            b132.hm(T), D["c"][k - 1], D["o"][0], np.max(D["h"][:k]), np.min(D["l"][:k]), sg))
        for ser in SERIES:
            for kk in KS:
                sfx = "_%s_k%d" % (ser, kk)
                print("      %-7s S3 %-4s S4 %-4s | flagged: %s" % (
                    sfx[1:], word[s["S3" + sfx]], word[s["S4" + sfx]],
                    ", ".join(nm.replace(sfx, "") for nm in NAMES if nm.endswith(sfx) and f[nm]) or "none"))
        for sfx in ("_1M_k5", "_1M_k10", "_1M_k15", "_5M_k10"):
            print("      swings%s (time H/L price): %s" % (sfx, " ".join(
                "%s%s%.2f" % (b132.hm(int(t)), "H" if d > 0 else "L", p) for t, d, p in det[sfx]) or "none"))


# ---------------------------------------------------------------- trading test


def trading_test(passing, real, smoke=False):
    import run_batch137 as b137
    b131, b133, b108, b108d, b123, b107 = b137.b131, b137.b133, b137.b108, b137.b108d, b137.b123, b137.b107
    JB1 = b137.JB1
    if smoke:
        DAYS, cards, ngate, G, trend, DR = b137.prepare(dt.date(2016, 4, 1), dt.date(2016, 6, 30))
    else:
        DAYS, cards, ngate, G, trend, DR = b137.prepare()
    rt = b137.RT(trend, DR)
    g4 = b137.gated(ngate, rt, "G4")
    base = b131.sim(cards, g4, DAYS, b137.MODE)
    if smoke:
        print("   SMOKE trading: G4BASE trades %d (JB-1 %d)" % (len(base), sum(1 for r in base if r[6] == JB1)))
    else:
        ref = b133.ref_row(B137_OUT, "G4")
        ok, txt = b131.same_as(ref, base)
        print("   REPRODUCTION CHECK G4BASE vs batch 137's G4 desk row %s: %s -> %s" % (ref, txt,
                                                                                   "same" if ok else "FAILED CHECK"))
        if not ok:
            print("   FAILED CHECK. STOP: G4BASE does not reproduce; no arm run.")
            return
    byd = {D["d"]: i for i, D in enumerate(real)}
    preps = {}
    cache = {}
    refused = {}

    def chop_at(nm, Tstar, D, E):
        d = D["d"]
        mE = (E - b107.core.ts_at(d, "09:30")) // 60 + 570
        if mE < Tstar or d not in byd:
            return False
        key = (d, mE)
        if key not in cache:
            P = preps.get(d)
            if P is None:
                P = preps[d] = DayPrep(real[byd[d]])
            cache[key] = det_at(P, mE)
        out = cache[key]
        return bool(out is not None and out[0][nm])

    def arm_gate(nm, Tstar):
        refused[(nm, Tstar)] = 0

        def fn(card, D, E, side):
            if card["cid"] == JB1 and chop_at(nm, Tstar, D, E):
                refused[(nm, Tstar)] += 1
                return False
            return g4(card, D, E, side)
        return fn

    dates = [D["d"] for D in DAYS]
    hmask = np.array([b137.b105.in_p(d, b137.PERIODS[2]) for d in dates])
    bp = b137.b112.per(base)
    bdd = b108d.maxdd([r[3] for r in base])
    bd = b108.daily(base, dates)
    rng = np.random.default_rng(SEED)
    jb = [r for r in base if r[6] == JB1]
    if not smoke:
        print(b123.row("G4BASE", base)[2] + " base  | JB-1 %d trades $%+.0f" % (len(jb), sum(r[3] for r in jb)))
    for nm, Tstar in passing:
        rows = b131.sim(cards, arm_gate(nm, Tstar), DAYS, b137.MODE)
        jr = [r for r in rows if r[6] == JB1]
        if smoke:
            print("   SMOKE trading arm %s from %s: trades %d (JB-1 %d), JB-1 signals refused %d" % (
                nm, b132.hm(Tstar), len(rows), len(jr), refused[(nm, Tstar)]))
            continue
        p, dd, head = b123.row("%s@%s" % (nm, b132.hm(Tstar)), rows)
        fails = [PN[i] for i in range(3) if not p[i] > bp[i]]
        if dd > bdd:
            fails.append("maxDD")
        diff = b108.daily(rows, dates) - bd
        bs = b108.boot_share(diff, rng)
        bh = b108.boot_share(diff[hmask], rng)
        ok = not fails
        print(head + " %-5s | boot %5.3f hold %5.3f | %s%s | JB-1 %d trades $%+.0f, refused %d" % (
            "PASS" if ok else "fail", bs, bh, ", ".join(fails) or "-", "  could be luck" if ok and bs < 0.99 else "",
            len(jr), sum(r[3] for r in jr), refused[(nm, Tstar)]))
        print("      vs G4BASE: desk %+.0f | dev %+.0f check %+.0f hold %+.0f | maxDD %+.0f" % (
            sum(r[3] for r in rows) - sum(r[3] for r in base), p[0] - bp[0], p[1] - bp[1], p[2] - bp[2], dd - bdd))


# ---------------------------------------------------------------- main


def main():
    t0 = dt.datetime.now()
    smoke = bool(os.environ.get("B140_SMOKE"))
    days = b130.b88.load()
    real = [b130.to_arrays(d, days[d]) for d in sorted(days)]
    del days
    if smoke:
        b132.N_REF, b132.NBOOT = 2000, 100
        real = real[:260] + real[1550:1700] + real[-160:]
        print("SMOKE (crash check, counts only): %d sessions" % len(real))
    else:
        print("BATCH 140: Jose's swing-peak chop read (HH/HL vs LH/LL vs a band). Run started %s." %
              t0.strftime("%Y-%m-%d %H:%M"))
        print("Data: %d sessions %s..%s. Rules committed before the run." % (len(real), real[0]["d"], real[-1]["d"]))
    refs = b132.Refs()
    refs.build_l4()
    R = full_analyse(real, refs)
    rng_p, rng_f, rng_g = np.random.default_rng(1132), np.random.default_rng(2132), np.random.default_rng(3132)
    nperm, nflip, ngau = (1, 1, 1) if smoke else (b132.N_PERM, b132.N_FLIP, b132.N_GAUSS)
    PERM = [full_analyse(b132.make_perm(real, rng_p), refs) for _ in range(nperm)]
    FLIP = [full_analyse(b132.make_flip(real, rng_f), refs) for _ in range(nflip)]
    GAUS = [full_analyse(b132.make_gauss(real, rng_g), refs) for _ in range(ngau)]
    print("Analysed real + PERM %d + FLIP %d + GAUSS %d (%s)" % (nperm, nflip, ngau,
                                                                str(dt.datetime.now() - t0).split(".")[0]))
    sys.stdout.flush()

    dates = np.array([D["d"] for D in real])
    score_mask = np.array([D["full"] for D in real]) & (np.arange(len(real)) >= 20)
    pidx = {p: np.where(score_mask & (dates >= a) & (dates <= b))[0] for p, a, b in PERIODS}
    rng = np.random.default_rng(132)
    Bs = {p: pidx[p][b132.boot_draws(len(pidx[p]), rng)] for p, _a, _b in PERIODS}
    allidx = np.where(score_mask)[0]
    print("Score days: " + ", ".join("%s %d" % (p, len(pidx[p])) for p in PN))

    if not smoke:
        ok, mt, ref = check_b132(R, PERM, FLIP, GAUS, score_mask, pidx, Bs, allidx)
        print("REPRODUCTION CHECK batch 132 row %s %s %s:" % (b132.hm(CHECK_T), CHECK_L, CHECK_NAME))
        print("   batch 132: %s" % ref)
        print("   this run : %s" % mt)
        print("   -> %s" % ("same" if ok else "FAILED CHECK"))
        if not ok:
            print("FAILED CHECK. STOP: batch 132's row does not reproduce; nothing else run.")
            return
    if os.path.exists(DAY_LABELS):
        try:
            import csv
            lab = {}
            for rw in csv.DictReader(open(DAY_LABELS)):
                dk = next((k for k in rw if k.lower() in ("date", "day", "d")), None)
                ck = next((k for k in rw if "chop" in k.lower()), None)
                if dk and ck:
                    lab[rw[dk][:10]] = rw[ck].strip().lower() in ("1", "true", "yes", "chop", "1.0")
            ch = R["lab"][TS[0]]["CHOPH"]
            agree = [lab[str(real[i]["d"])] == bool(ch[i]) for i in allidx if str(real[i]["d"]) in lab]
            print("day_labels.csv found: %d score days matched, agree with this script's CHOPH on %d" % (
                len(agree), sum(agree)))
        except Exception as ex:  # noqa: BLE001
            print("day_labels.csv found but not read: %r" % (ex,))
    else:
        print("day_labels.csv not found: CHOPH built by this script (definition in the docstring)")
    print()

    # structure facts (the trap)
    print("STRUCTURE FACTS (information): share of score days with enough swings for S3 / S4, and among those the"
          " UP / DOWN / CHOP shares; real vs PERM (all periods)")
    for T in TS:
        for nm in [x for x in NAMES if x[0] == "S" and "&" not in x]:
            parts = []
            for tag, Xs in (("real", [R]), ("PERM", PERM)):
                s = np.concatenate([X["st"][T][nm][allidx] for X in Xs])
                e = s != 0
                ne = max(1, int(e.sum()))
                parts.append("%s enough %5.1f%% UP %5.1f DOWN %5.1f CHOP %5.1f" % (
                    tag, 100 * e.mean(), 100 * np.sum(s == 1) / ne, 100 * np.sum(s == -1) / ne,
                    100 * np.sum(s == 2) / ne))
            print("   %s %-10s %s" % (b132.hm(T), nm, " | ".join(parts)))
    print()
    sys.stdout.flush()

    results = []
    for T in TS:
        for L in LABELS:
            for nm in NAMES:
                row = score_row(R, PERM, FLIP, GAUS, T, L, lambda X, nm=nm, T=T: X["mine"][T][nm], score_mask, pidx,
                                Bs, allidx)
                row["name"] = nm
                results.append(judge(row))
    if smoke:
        print("SMOKE: %d rows scored; detector flags on real (all T): %d" % (
            len(results), sum(int(R["mine"][T][nm].sum()) for T in TS for nm in NAMES)))
    else:
        print("Columns per period: flag% (real) / precision / lift (real) / PERM lift / EXCESS / bootstrap share; then"
              " PERM flag% (all), FLIP and GAUSS lift (all).")
        print("Verdicts: brief = excess > 0 and boot >= 0.95 in dev, check, hold; b132 = batch 132's rule (codes of"
              " failed criteria E excess > 0.15, B boot > 0.90, F flag 15-50%, d/c/h); PASS = both.")
        for T in TS:
            for L in LABELS:
                print()
                print("=" * 170)
                bl = []
                for p in PN:
                    y = R["lab"][T][L][pidx[p]]
                    ok_ = ~np.isnan(y)
                    bl.append("%s base %.3f (n %d)" % (p, y[ok_].mean() if ok_.sum() else np.nan, ok_.sum()))
                pb = [np.nanmean(X["lab"][T][L][allidx]) for X in PERM]
                print("READ TIME %s, LABEL %s | real: %s | PERM base %s" % (b132.hm(T), L, ", ".join(bl), ", ".join(
                    "%.3f" % v for v in pb)))
                rows = [r for r in results if r["T"] == T and r["L"] == L]
                rows.sort(key=lambda r: -(r["dev"]["exc"] if r["dev"]["exc"] == r["dev"]["exc"] else -9))
                for r in rows:
                    parts = ["%5.1f %5.3f %5.2f %5.2f %+5.2f %4.2f" % (
                        100 * r[p]["flag"], r[p]["prec"], r[p]["lift"], r[p]["plift"], r[p]["exc"], r[p]["boot"])
                        for p in PN]
                    codes = "".join(c for c, ok_ in zip(["Ed", "Bd", "Fd", "Ec", "Bc", "Fc", "Eh", "Bh", "Fh"],
                                                         r["c132"]) if not ok_)
                    print("  %-16s | %s | P%5.1f F%5.2f G%5.2f | brief %-4s b132 %-4s %-4s %s" % (
                        r["name"], " | ".join(parts), 100 * r["perm_flag"], r["flip_all"], r["gauss_all"],
                        "ok" if r["brief"] else "no", "ok" if r["b132"] else "no", "PASS" if r["pass"] else "fail",
                        codes))

    print()
    print("=" * 170)
    print("SUMMARY (%d rows: %d detectors x %d read times x %d labels)" % (len(results), len(NAMES), len(TS),
                                                                         len(LABELS)))
    passed = sorted([r for r in results if r["pass"]], key=lambda r: -r["dev"]["exc"])
    nb = sum(1 for r in results if r["brief"])
    n1 = sum(1 for r in results if r["b132"])
    print("Rows meeting the brief's rule: %d; batch 132's rule: %d; both (PASS): %d" % (nb, n1, len(passed)))
    reg = lambda r: r["name"].endswith("_k15") or r["name"].endswith("_k25")  # noqa: E731
    print("   registered rows (k 1.5 / 2.5): %d rows, %d PASS; A1 rows (k 0.5 / 1.0): %d rows, %d PASS" % (
        sum(1 for r in results if reg(r)), sum(1 for r in passed if reg(r)), sum(1 for r in results if not reg(r)),
        sum(1 for r in passed if not reg(r))))

    def line(r):
        return ("%s %s %s: flag %.1f/%.1f/%.1f%%, lift %.2f/%.2f/%.2f, PERM lift %.2f/%.2f/%.2f, excess %+.2f/%+.2f/"
                "%+.2f, boot %.2f/%.2f/%.2f, PERM flag %.1f%%" % (
                    (b132.hm(r["T"]), r["L"], r["name"]) + tuple(100 * r[p]["flag"] for p in PN)
                    + tuple(r[p][k] for k in ("lift", "plift", "exc", "boot") for p in PN) + (100 * r["perm_flag"],)))
    for r in passed:
        print("  PASS " + line(r))
    if not passed:
        print("  none passes detection.")
    near = sorted(results, key=lambda r: (-(sum(r["c132"]) + sum(r[p]["boot"] >= 0.95 for p in PN)),
                                          -(r["dev"]["exc"] if r["dev"]["exc"] == r["dev"]["exc"] else -9)))[:8]
    print("Nearest rows (most criteria met, then dev excess; information):")
    for r in near:
        print("  " + line(r) + " | brief %s b132 %s" % ("ok" if r["brief"] else "no", "ok" if r["b132"] else "no"))
    pos = [r for r in results if all(r[p]["exc"] == r[p]["exc"] and r[p]["exc"] > 0 for p in PN)]
    print("Rows with excess lift > 0 in all three periods (any bootstrap): %d of %d" % (len(pos), len(results)))
    print()
    print("TRADING TEST (block JB-1 entries while the detector says CHOP, on top of G4BASE):")
    arms = []
    for r in passed:
        key = (r["name"], r["T"])
        if key not in arms and len(arms) < MAX_ARMS:
            arms.append(key)
    if smoke:
        trading_test([("S3_1M_k15", 630)], real, smoke=True)
    elif arms:
        print("   arms: " + "; ".join("%s from %s" % (n, b132.hm(t)) for n, t in arms))
        sys.stdout.flush()
        trading_test(arms, real)
    else:
        print("   not run (no detector passes detection)")
    report_dec15()
    print("Run time %s." % str(dt.datetime.now() - t0).split(".")[0])


if __name__ == "__main__":
    main()
