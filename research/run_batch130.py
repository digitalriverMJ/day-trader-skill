"""Batch 130: CHOP DETECTOR STUDY (which reads pick out the days / windows where bounces follow through).
Why: the live chop read (4 or more VWAP crosses in the previous 60 closed 1-minute bars, from 10:30; desk.py
trend_read, run_batch116.py XONLY) fires on most days, so it cannot single out real choppy days. Jose's rule switches
JB-1 off in chop, and the bounce programme needs a detector that picks the days where bounces follow through.
Background: research_notes/Choppy market intraday strategies/range_detection.md (Q5 design) and academic_evidence.md
(volatility surprise, noise area, dealer gamma).
Research only: no orders, no broker calls; nothing here changes trader-desk/, trail_watch.py, research/jb1_bb.py, a
card file or a scheduled task. THE LABELS, DETECTORS, PERIODS, SCORES AND THE PASS RULE BELOW WERE WRITTEN AND
COMMITTED BEFORE THE FIRST RUN. Any later change is added below as a labelled AMENDMENT, committed before a re-run.
Output: trader/research/batch130_out.txt (outside git); run as
  python3 research/run_batch130.py > trader/research/batch130_out.txt

DATA
  QQQ regular-session 1-minute bars 2016-2026 from run_batch88.load (RESEARCH_DATA cache, no new download). A bar
  with minute m (09:30 = 570) closes at m + 1; "bars up to T" = bars with m <= T - 1 (closed by clock minute T).
  Daily VIX and VIX3M: Yahoo chart JSON downloaded into the scratchpad b130 folder and parsed with python3 -I into
  vix_vix3m_daily.json ({"VIX": {date: [open, close]}, "VIX3M": {...}}). Only PRIOR-day closes are used.
  FULL session = not an early close (desk_index.is_early_close), at least 385 bars, last bar m >= 954.
  SCORE DAYS = full sessions from the 21st loaded session on (so the 20-day histories exist).
  PERIODS: dev 2016-01-01..2021-12-31, check 2022-01-01..2023-12-31, hold 2024-01-01..end of data.
  READ TIMES T: 10:00, 10:30, 11:00, 12:00.

A. LABELS (rest of day after T, full sessions only)
  L1 (quiet, range-bound rest of day): Kaufman efficiency ratio of the closes from the last close at T (bar T - 1)
     through the 15:54 close (bar m = 953) < 0.25, AND the 15:54 close inside the middle 60% of the range (max high
     to min low) of the bars m in [T, 953].
     Diagnostic printed with L1: the share of score days where the ER part alone is true (real and random walk),
     because an ER over a few hundred 1-minute closes is small for almost any path.
  L2 (bounces follow through): BB20 / 2 on 1-minute closes (mean of the last 20 closes, population SD; the series runs
     on across days, as batch 123). A TOUCH = a bar j with m in [T, 929] whose close is below the lower band (long
     touch) or above the upper band (short touch), when the previous bar's close was not beyond the same band. A
     long touch FOLLOWS THROUGH when a later bar jj of the same day (m <= 953) has high >= the middle band at bar
     jj - 1 before any bar has low <= close_j x (1 - 0.0015); a bar that reaches both counts as a failure; nothing
     by bar 953 = failure. Short touch mirrored (low <= middle, high >= close_j x 1.0015). Day share = follow-throughs
     / touches; days with no touch after T have no L2 (left out of every L2 score). L2 = 1 when the share is >= the
     median share over dev score days at that T.

B. DETECTORS read at T from bars up to T only (no look-ahead). A detector whose inputs are missing is "not flagged".
  XONLY     the live read, run_batch116 XONLY: VWAP crosses in bars m in [T - 60, T - 1] >= 4, false before 10:30.
            Cross counting as run_batch116.chop_reads (side of each close vs the session VWAP including the bar,
            typical price x volume from 09:30; the first side is not a cross). Checked against run_batch116.chop_reads
            on a sample of days (printed).
  VXn_w     the same count over the last w minutes (window clipped at 09:30), >= n, any T; n 3, 4, 5, 6; w 30, 60, 90.
  VXP       the 60-minute count at T is at or above the 70th percentile rank of the same count at T over the previous
            60 sessions (share of previous values strictly below today's >= 0.70; at least 20 previous values).
  SWXk_n    swing-based crosses (scale-aware): sigma = SD of today's 1-minute log returns up to T (from the 09:30 open),
            P = the last close; a bar arms side +1 when close - VWAP >= k x sigma x P, side -1 when <= -k x sigma x P;
            a counted cross = the armed side changes from one side to the other (the first arming is not a cross);
            crosses at bars m in [T - 60, T - 1] >= n. k 2, 4; n 2, 3.
  CHOP5     Choppiness Index (14) on 5-minute bars > 61.8: 100 x log10(sum TR14 / (HH14 - LL14)) / log10(14); 5-minute
            bars from the 1-minute bars by clock slot, a slot counts when its end <= T; the 5-minute series runs on
            across days (TR uses the previous 5-minute close).
  ADX5      ADX(14) on the same 5-minute series (Wilder smoothing) < 20.
  ER30/ER20 Kaufman ER of [09:30 open, closes up to T] < 0.30 / < 0.20.
  ER60      Kaufman ER of the closes of bars m in [T - 61, T - 1] (from the 09:30 open when the day is shorter) < 0.20.
  VR5_09, VR5_08, VR10_08  Lo-MacKinlay variance ratio (overlapping, mean-adjusted) of today's 1-minute log returns
            up to T (from the 09:30 open): VR(5) < 0.9, VR(5) < 0.8, VR(10) < 0.8 (random walk = 1, < 1 = reverting).
  IBW / IBN first-hour range (bars m in [570, min(T, 630) - 1]) / its mean over the previous 20 sessions (>= 15
            values): IBW ratio >= 1.0 (wide), IBN ratio <= 0.8 (narrow).
  OPENIN    today's 09:30 open inside the previous session's [low, high] (open-auction proxy).
  OVL       Brooks overlap: among today's completed 5-minute bars, the last up to 12 pairs (bar, previous bar); a bar
            overlaps when (min(h, h_prev) - max(l, l_prev)) / (h - l) > 0.5 (a zero-range bar overlaps when inside
            the previous bar's range); share >= 0.75; at least 5 pairs.
  VS        volatility surprise: RV(T) = sqrt(sum of squared 1-minute log returns from the 09:30 open to T) / its
            mean at T over the previous 20 sessions (>= 15 values) <= 1.0.
  NA_ALL    noise area: sigma(minute) = mean |close / open - 1| at that minute over the previous 14 sessions (>= 10
            values, desk_index.moves / sigma_from); every bar up to T with a sigma has |close / open - 1| <= sigma,
            and the bar at T - 1 has a sigma.
  NA_NOW    the same for the last bar (T - 1) only.
  VIXLOW    prior-day VIX close < the mean of the 20 VIX closes before it.
  VIXTS     prior-day VIX close / prior-day VIX3M close < 0.90.
  COMBOS    for each read time and label: every 2-way and every 3-way AND of the singles above; eligible when its dev
            flag rate is in [15%, 50%] and it flags >= 100 dev score days (L2: days with a touch); the one with the
            highest dev lift is kept (ties: first in order). Chosen on DEV ONLY; check and hold reported untouched.

  RANDOM-WALK BASELINE (coordinator, added before the commit): 3 replicas of the whole day sequence are simulated
  (numpy default_rng(1130)). Each simulated day has the real day's bar minutes and volumes; its 09:30 open = the
  previous simulated close x (1 + the real day's open gap vs the previous real close); each bar = 6 Gaussian log
  steps with total SD = the real day's SD of 1-minute log close-to-close returns; open = previous close, close = last
  step, high / low = max / min of the 7 path points. Every detector and both labels are computed on the simulated
  series by the same code (VIXLOW / VIXTS use the aligned real day's value). RW flag rate = share of simulated score
  days flagged (all periods, replicas pooled). Reported for every detector with the ratio P(flag | label = 1, real
  dev) / RW flag rate, and the labels' base rates on random walks.

C. SCORES per detector, read time and label, separately on dev, check, hold (score days; L2 only days with a touch):
  flag rate, base rate P(label), precision P(label | flagged), lift = precision / base rate, recall P(flagged |
  label); for L2 also the pooled follow-through rate of touches on flagged vs unflagged days.
  BOOTSTRAP: moving blocks of 20 consecutive score days within the period, 1,000 draws, numpy default_rng(130); the
  draws are made once per period (dev, check, hold in that order) and shared by every detector; bootstrap share =
  share of draws with lift > 1 (a draw with no flagged day counts as not > 1).

D. PASS RULE (frozen): a detector passes for a (read time, label) when, in EACH of dev, check and hold:
  lift > 1.2, bootstrap share > 0.90, flag rate in [15%, 50%]; AND (random-walk check) its RW flag rate at that T
  <= P(flag | label = 1) on real dev days / 1.5 (not applied to VIXLOW / VIXTS alone). Rank by dev lift.
  RECOMMENDATION (at most 2, dev-chosen): among passing detectors on L2 (any read time), the highest dev lift, then
  the next highest from a different family (families: VX incl. XONLY / VXP, SWX, CHOP, ADX, ER, VR, IB, OPEN, OVL,
  VS, NA, VIX, COMBO); if nothing passes on L2, the same on L1; if nothing passes, no recommendation, and the five
  nearest misses (most criteria met, then dev lift) are printed for information.

AMENDMENT A1 (after the first run, committed before the re-run; information only, the pass rule and the
  recommendation rule are unchanged): every L2 detector that scored well reads low volatility. L2 uses a fixed 0.15%
  adverse move, which is more 1-minute sigmas on a calm day, so part of the lift could be mechanical. Each row now
  also prints RWlift = the detector's lift against the same label computed on the random-walk replicas (pooled
  score days; L2 with the real dev median; L1 as defined). A random walk has no real mean reversion, so an RWlift
  near the real lift means the lift comes from the label's scale, not from chop.
"""
import datetime as dt
import itertools
import json
import math
import os
import sys
import warnings

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(REPO, "trader-desk"))
sys.path.insert(0, HERE)
import run_batch88 as b88  # noqa: E402
import desk_index as dix  # noqa: E402

SCR = "/tmp/claude-0/-home-user-day-trader-skill/05541b74-e0c0-560d-8eac-ecdef0010b25/scratchpad/b130"
VIXF = os.path.join(SCR, "vix_vix3m_daily.json")
TS = (600, 630, 660, 720)
PERIODS = (("dev", dt.date(2016, 1, 1), dt.date(2021, 12, 31)),
           ("check", dt.date(2022, 1, 1), dt.date(2023, 12, 31)),
           ("hold", dt.date(2024, 1, 1), dt.date(2100, 1, 1)))
LAST_BAR = 953
TOUCH_LAST = 929
L2_AGAINST = 0.0015
NBOOT, BLOCK = 1000, 20
N_RW = 3
FAMILY = {"XONLY": "VX", "VXP": "VX", "SWX": "SWX", "CHOP5": "CHOP", "ADX5": "ADX", "ER": "ER", "VR": "VR",
          "IBW": "IB", "IBN": "IB", "OPENIN": "OPEN", "OVL": "OVL", "VS": "VS", "NA_": "NA", "VIX": "VIX",
          "VX": "VX"}


def family(name):
    if "&" in name:
        return "COMBO"
    for k in sorted(FAMILY, key=len, reverse=True):
        if name.startswith(k):
            return FAMILY[k]
    return name


def hm(T):
    return "%02d:%02d" % (T // 60, T % 60)


# ---------------------------------------------------------------- series building

def to_arrays(d, bars):
    return {"d": d, "m": np.array([b["m"] for b in bars]), "o": np.array([b["o"] for b in bars], float),
            "h": np.array([b["h"] for b in bars], float), "l": np.array([b["l"] for b in bars], float),
            "c": np.array([b["c"] for b in bars], float), "v": np.array([b["v"] for b in bars], float),
            "full": (not dix.is_early_close(d)) and len(bars) >= 385 and bars[-1]["m"] >= 954}


def simulate(real, rng):
    out, prev_c, prev_real_c = [], None, None
    for D in real:
        lr = np.diff(np.log(D["c"]))
        sd = float(np.std(lr, ddof=1)) if len(lr) > 2 else 0.0005
        gap = 0.0 if prev_real_c is None else D["o"][0] / prev_real_c - 1.0
        o0 = D["o"][0] if prev_c is None else prev_c * (1.0 + gap)
        n = len(D["m"])
        steps = rng.normal(0.0, sd / math.sqrt(6.0), size=(n, 6))
        path = np.log(o0) + np.concatenate([[0.0], np.cumsum(steps.ravel())])
        pts = np.exp(path)
        o = pts[0:-1:6]
        c = pts[6::6]
        blk = np.vstack([pts[i:i + 6 * n:6] for i in range(7)])
        out.append({"d": D["d"], "m": D["m"], "o": o, "h": blk.max(axis=0), "l": blk.min(axis=0), "c": c,
                    "v": D["v"], "full": D["full"]})
        prev_c, prev_real_c = c[-1], D["c"][-1]
    return out


# ---------------------------------------------------------------- indicators

def er(x):
    x = np.asarray(x, float)
    if len(x) < 3:
        return np.nan
    p = np.sum(np.abs(np.diff(x)))
    return abs(x[-1] - x[0]) / p if p > 0 else np.nan


def vratio(r, q):
    n = len(r)
    if n < 2 * q + 2:
        return np.nan
    mu = r.mean()
    v1 = np.sum((r - mu) ** 2) / (n - 1)
    if v1 <= 0:
        return np.nan
    s = np.convolve(r, np.ones(q), mode="valid")
    mq = q * (n - q + 1) * (1.0 - q / n)
    return (np.sum((s - q * mu) ** 2) / mq) / v1


def five_min(series):
    """Global 5-minute series; per day the start index and slot end minutes."""
    O, H, L, C, start, ends = [], [], [], [], [], []
    for D in series:
        slots = (D["m"] - 570) // 5
        start.append(len(C))
        e = []
        for s in np.unique(slots):
            sel = slots == s
            O.append(D["o"][sel][0])
            H.append(D["h"][sel].max())
            L.append(D["l"][sel].min())
            C.append(D["c"][sel][-1])
            e.append(570 + 5 * (int(s) + 1))
        ends.append(np.array(e))
    H, L, C = np.array(H), np.array(L), np.array(C)
    n = len(C)
    pc = np.concatenate([[C[0]], C[:-1]])
    tr = np.maximum(H, pc) - np.minimum(L, pc)
    chop = np.full(n, np.nan)
    cs = np.concatenate([[0.0], np.cumsum(tr)])
    for j in range(14, n):
        hh, ll = H[j - 13:j + 1].max(), L[j - 13:j + 1].min()
        if hh > ll:
            chop[j] = 100.0 * math.log10((cs[j + 1] - cs[j - 13]) / (hh - ll)) / math.log10(14)
    adx = np.full(n, np.nan)
    up = np.concatenate([[0.0], H[1:] - H[:-1]])
    dn = np.concatenate([[0.0], L[:-1] - L[1:]])
    pdm = np.where((up > dn) & (up > 0), up, 0.0)
    mdm = np.where((dn > up) & (dn > 0), dn, 0.0)
    if n > 30:
        st, sp, sm = tr[1:15].sum(), pdm[1:15].sum(), mdm[1:15].sum()
        dxs = []
        a = None
        for j in range(15, n):
            st = st - st / 14.0 + tr[j]
            sp = sp - sp / 14.0 + pdm[j]
            sm = sm - sm / 14.0 + mdm[j]
            pdi, mdi = (100.0 * sp / st, 100.0 * sm / st) if st > 0 else (0.0, 0.0)
            dx = 100.0 * abs(pdi - mdi) / (pdi + mdi) if (pdi + mdi) > 0 else 0.0
            if a is None:
                dxs.append(dx)
                if len(dxs) == 14:
                    a = sum(dxs) / 14.0
                    adx[j] = a
            else:
                a = (a * 13.0 + dx) / 14.0
                adx[j] = a
    return {"H": H, "L": L, "chop": chop, "adx": adx, "start": start, "ends": ends}


def vwap(D):
    tp = (D["h"] + D["l"] + D["c"]) / 3.0
    cv = np.cumsum(D["v"])
    cpv = np.cumsum(tp * D["v"])
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(cv > 0, cpv / np.where(cv > 0, cv, 1.0), D["c"])


def cross_flags(c, vw):
    cx = np.zeros(len(c), bool)
    last = 0
    for j in range(len(c)):
        s = 1 if c[j] > vw[j] else (-1 if c[j] < vw[j] else 0)
        if not s:
            continue
        if last and s != last:
            cx[j] = True
        last = s
    return cx


def swing_crosses(c, vw, m, k, sig_p, lo_m, hi_m):
    side, n = 0, 0
    for j in range(len(c)):
        dd = c[j] - vw[j]
        s = 1 if dd >= k * sig_p else (-1 if dd <= -k * sig_p else 0)
        if s and s != side:
            if side and lo_m <= m[j] <= hi_m:
                n += 1
            side = s
    return n


# ---------------------------------------------------------------- the per-series analysis

SINGLES = (["XONLY"] + ["VX%d_%d" % (n, w) for n in (3, 4, 5, 6) for w in (30, 60, 90)] + ["VXP"]
           + ["SWX%d_%d" % (k, n) for k in (2, 4) for n in (2, 3)]
           + ["CHOP5", "ADX5", "ER30", "ER20", "ER60", "VR5_09", "VR5_08", "VR10_08", "IBW", "IBN", "OPENIN",
              "OVL", "VS", "NA_ALL", "NA_NOW", "VIXLOW", "VIXTS"])


def analyse(series, vixf):
    N = len(series)
    det = {T: {s: np.zeros(N, bool) for s in SINGLES} for T in TS}
    l1 = {T: np.full(N, np.nan) for T in TS}
    l1er = {T: np.full(N, np.nan) for T in TS}
    l2n = {T: np.zeros(N) for T in TS}
    l2s = {T: np.zeros(N) for T in TS}
    allc = np.concatenate([D["c"] for D in series])
    w = np.lib.stride_tricks.sliding_window_view(allc, 20)
    mid = np.full(len(allc), np.nan)
    sd = np.full(len(allc), np.nan)
    mid[19:] = w.mean(axis=1)
    sd[19:] = w.std(axis=1)
    up, lo = mid + 2 * sd, mid - 2 * sd
    f5 = five_min(series)
    ib_h = {T: [] for T in TS}
    rv_h = {T: [] for T in TS}
    vx_h = {T: [] for T in TS}
    mv_h = []
    off = 0
    prev = None
    for i, D in enumerate(series):
        m, o, h, lw, c = D["m"], D["o"], D["h"], D["l"], D["c"]
        nb = len(m)
        vw = vwap(D)
        cx = cross_flags(c, vw)
        o0 = o[0]
        mv = np.full(392, np.nan)
        mi = m - 570 + 1
        ok = (mi >= 1) & (mi <= 391)
        mv[mi[ok]] = np.abs(c[ok] / o0 - 1.0)
        if len(mv_h) >= 10:
            hs = np.vstack(mv_h[-14:])
            cnt = np.sum(~np.isnan(hs), axis=0)
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", category=RuntimeWarning)
                sig = np.nanmean(hs, axis=0)
            sig[cnt < 10] = np.nan
        else:
            sig = np.full(392, np.nan)
        lr_all = np.diff(np.log(np.concatenate([[o0], c])))
        # L2 touches (full days)
        touch_m, touch_ok = [], []
        if D["full"]:
            for j in range(1, nb):
                if not (600 <= m[j] <= TOUCH_LAST):
                    continue
                g = off + j
                if np.isnan(lo[g]) or np.isnan(lo[g - 1]):
                    continue
                side = 1 if c[j] < lo[g] and not c[j - 1] < lo[g - 1] else (
                    -1 if c[j] > up[g] and not c[j - 1] > up[g - 1] else 0)
                if not side:
                    continue
                stop = c[j] * (1 - L2_AGAINST) if side == 1 else c[j] * (1 + L2_AGAINST)
                res = False
                for jj in range(j + 1, nb):
                    if m[jj] > LAST_BAR:
                        break
                    tgt = mid[off + jj - 1]
                    if side == 1:
                        if lw[jj] <= stop:
                            break
                        if h[jj] >= tgt:
                            res = True
                            break
                    else:
                        if h[jj] >= stop:
                            break
                        if lw[jj] <= tgt:
                            res = True
                            break
                touch_m.append(m[j])
                touch_ok.append(res)
        touch_m, touch_ok = np.array(touch_m), np.array(touch_ok, bool)
        p5 = f5["start"][i]
        ends = f5["ends"][i]
        for T in TS:
            k = int(np.searchsorted(m, T))
            if k < 5:
                continue
            P = c[k - 1]
            dT = det[T]
            mk = m[:k]
            cxk = cx[:k]
            for wv in (30, 60, 90):
                nx = int(np.sum(cxk & (mk >= T - wv)))
                for n in (3, 4, 5, 6):
                    dT["VX%d_%d" % (n, wv)][i] = nx >= n
                if wv == 60:
                    nx60 = nx
                    dT["XONLY"][i] = T >= 630 and nx >= 4
                    hist = vx_h[T][-60:]
                    if len(hist) >= 20:
                        dT["VXP"][i] = np.mean(np.array(hist) < nx) >= 0.70
            vx_h[T].append(nx60)
            r = lr_all[:k]
            sgm = float(np.std(r, ddof=1)) if k > 2 else np.nan
            if sgm == sgm and sgm > 0:
                for kk in (2, 4):
                    ns = swing_crosses(c[:k], vw[:k], mk, kk, sgm * P, T - 60, T - 1)
                    for n in (2, 3):
                        dT["SWX%d_%d" % (kk, n)][i] = ns >= n
            pos = int(np.searchsorted(ends, T, side="right")) - 1
            if pos >= 0:
                g5 = p5 + pos
                ch, ad = f5["chop"][g5], f5["adx"][g5]
                dT["CHOP5"][i] = ch == ch and ch > 61.8
                dT["ADX5"][i] = ad == ad and ad < 20
                if pos >= 5:
                    a0 = max(1, pos - 11)
                    hh, ll = f5["H"][p5 + a0 - 1:g5 + 1], f5["L"][p5 + a0 - 1:g5 + 1]
                    ov = []
                    for q in range(1, len(hh)):
                        rg = hh[q] - ll[q]
                        if rg > 0:
                            ov.append((min(hh[q], hh[q - 1]) - max(ll[q], ll[q - 1])) / rg > 0.5)
                        else:
                            ov.append(ll[q - 1] <= hh[q] <= hh[q - 1])
                    dT["OVL"][i] = np.mean(ov) >= 0.75
            seq = np.concatenate([[o0], c[:k]])
            e = er(seq)
            dT["ER30"][i] = e == e and e < 0.30
            dT["ER20"][i] = e == e and e < 0.20
            e60 = er(np.concatenate([[o0], c[:k]])[-61:]) if k < 61 else er(c[k - 61:k])
            dT["ER60"][i] = e60 == e60 and e60 < 0.20
            v5, v10 = vratio(r, 5), vratio(r, 10)
            dT["VR5_09"][i] = v5 == v5 and v5 < 0.9
            dT["VR5_08"][i] = v5 == v5 and v5 < 0.8
            dT["VR10_08"][i] = v10 == v10 and v10 < 0.8
            sel = mk < min(T, 630)
            ibr = h[:k][sel].max() - lw[:k][sel].min()
            ih = ib_h[T][-20:]
            if len(ih) >= 15 and np.mean(ih) > 0:
                ratio = ibr / np.mean(ih)
                dT["IBW"][i] = ratio >= 1.0
                dT["IBN"][i] = ratio <= 0.8
            ib_h[T].append(ibr)
            rv = math.sqrt(float(np.sum(r ** 2)))
            rh = rv_h[T][-20:]
            if len(rh) >= 15 and np.mean(rh) > 0:
                dT["VS"][i] = rv / np.mean(rh) <= 1.0
            rv_h[T].append(rv)
            if prev is not None:
                dT["OPENIN"][i] = prev[1] <= o0 <= prev[0]
            sgk = sig[mi[:k].clip(0, 391)]
            mvk = np.abs(c[:k] / o0 - 1.0)
            if sgk[-1] == sgk[-1]:
                okk = ~np.isnan(sgk)
                dT["NA_NOW"][i] = mvk[-1] <= sgk[-1]
                dT["NA_ALL"][i] = bool(np.all(mvk[okk] <= sgk[okk]))
            if vixf is not None:
                dT["VIXLOW"][i], dT["VIXTS"][i] = vixf[i]
            if D["full"]:
                rest = (m >= T) & (m <= LAST_BAR)
                cr = c[rest]
                if len(cr) > 5:
                    e1 = er(np.concatenate([[P], cr]))
                    hi_, lo_ = h[rest].max(), lw[rest].min()
                    rg = hi_ - lo_
                    inside = lo_ + 0.2 * rg <= cr[-1] <= hi_ - 0.2 * rg
                    l1[T][i] = 1.0 if (e1 < 0.25 and inside) else 0.0
                    l1er[T][i] = 1.0 if e1 < 0.25 else 0.0
                if len(touch_m):
                    s = touch_m >= T
                    l2n[T][i] = s.sum()
                    l2s[T][i] = touch_ok[s].sum()
        mv_h.append(mv)
        mv_h = mv_h[-14:]
        prev = (h.max(), lw.min())
        off += nb
    return {"det": det, "l1": l1, "l1er": l1er, "l2n": l2n, "l2s": l2s}


# ---------------------------------------------------------------- VIX

def vix_flags(series):
    if not os.path.exists(VIXF):
        return None, "VIX file missing"
    j = json.load(open(VIXF))
    vx, v3 = j.get("VIX", {}), j.get("VIX3M", {})
    dates = sorted(vx)
    out = []
    import bisect
    for D in series:
        p = bisect.bisect_left(dates, D["d"].isoformat()) - 1
        if p < 20:
            out.append((False, False))
            continue
        cl = vx[dates[p]][1]
        mean20 = np.mean([vx[dates[q]][1] for q in range(p - 20, p)])
        low = cl < mean20
        ts = dates[p] in v3 and v3[dates[p]][1] and cl / v3[dates[p]][1] < 0.90
        out.append((bool(low), bool(ts)))
    return out, "VIX %s..%s, VIX3M %s..%s" % (dates[0], dates[-1], min(v3), max(v3))


# ---------------------------------------------------------------- scoring

def boot_draws(n, rng):
    nb = int(math.ceil(n / BLOCK))
    st = rng.integers(0, n - BLOCK + 1, size=(NBOOT, nb))
    return (st[:, :, None] + np.arange(BLOCK)).reshape(NBOOT, -1)[:, :n]


def score(f, y, valid, B):
    """Point stats and bootstrap share for one period. f bool, y 0/1, valid bool (all arrays per period day)."""
    fv, yv = f[valid], y[valid]
    n = len(fv)
    out = {"n": n, "flag": fv.mean() if n else np.nan, "base": yv.mean() if n else np.nan}
    nf = fv.sum()
    out["prec"] = yv[fv].mean() if nf else np.nan
    out["lift"] = out["prec"] / out["base"] if nf and out["base"] > 0 else np.nan
    out["rec"] = fv[yv == 1].mean() if (yv == 1).sum() else np.nan
    if B is not None:
        fb, yb, vb = f[B], y[B], valid[B]
        with np.errstate(invalid="ignore", divide="ignore"):
            base = (yb * vb).sum(1) / vb.sum(1)
            prec = (yb * fb * vb).sum(1) / (fb * vb).sum(1)
            lift = prec / base
        out["boot"] = float(np.mean(np.nan_to_num(lift, nan=0.0) > 1.0))
    else:
        out["boot"] = np.nan
    return out


def main():
    t0 = dt.datetime.now()
    days = b88.load()
    real = [to_arrays(d, days[d]) for d in sorted(days)]
    del days
    vixf, vmsg = vix_flags(real)
    print("BATCH 130: chop detector study. Run started %s." % t0.strftime("%Y-%m-%d %H:%M"))
    print("Data: %d sessions %s..%s. VIX: %s" % (len(real), real[0]["d"], real[-1]["d"], vmsg))
    R = analyse(real, vixf)
    dates = np.array([D["d"] for D in real])
    score_mask = np.array([D["full"] for D in real]) & (np.arange(len(real)) >= 20)
    pmask = {p: score_mask & (dates >= a) & (dates <= b) for p, a, b in PERIODS}
    print("Score days: " + ", ".join("%s %d" % (p, pmask[p].sum()) for p, _a, _b in PERIODS))

    # XONLY identity check against run_batch116.chop_reads
    try:
        import run_batch116 as b116
        bad = n = 0
        for i in np.where(score_mask)[0][::25]:
            bars = [{"m": int(a), "o": b, "h": c, "l": d, "c": e, "v": f} for a, b, c, d, e, f in
                    zip(real[i]["m"], real[i]["o"], real[i]["h"], real[i]["l"], real[i]["c"], real[i]["v"])]
            out, _det = b116.chop_reads(bars, np.full(331, np.nan), np.full(331, np.nan), np.zeros(391))
            for T in TS:
                n += 1
                bad += bool(out["XONLY"][T - 570]) != bool(R["det"][T]["XONLY"][i])
        print("XONLY check vs run_batch116.chop_reads: %d reads, %d differ" % (n, bad))
    except Exception as ex:  # noqa: BLE001
        print("XONLY check not run: %r" % (ex,))

    rng_rw = np.random.default_rng(1130)
    RW = []
    for _r in range(N_RW):
        RW.append(analyse(simulate(real, rng_rw), vixf))
    print("Random-walk replicas: %d (run time so far %s)" % (N_RW, str(dt.datetime.now() - t0).split(".")[0]))

    rng = np.random.default_rng(130)
    Bs = {p: boot_draws(int(pmask[p].sum()), rng) for p, _a, _b in PERIODS}

    # labels
    labels = {}
    for T in TS:
        y1 = R["l1"][T]
        v1 = score_mask & ~np.isnan(y1)
        share = np.where(R["l2n"][T] > 0, R["l2s"][T] / np.maximum(R["l2n"][T], 1), np.nan)
        dev_ok = pmask["dev"] & (R["l2n"][T] > 0)
        med = float(np.median(share[dev_ok]))
        y2 = np.where(R["l2n"][T] > 0, (share >= med).astype(float), np.nan)
        v2 = score_mask & (R["l2n"][T] > 0)
        rwl = []
        for X in RW:
            sh = np.where(X["l2n"][T] > 0, X["l2s"][T] / np.maximum(X["l2n"][T], 1), np.nan)
            ok = score_mask & (X["l2n"][T] > 0)
            rwl.append((np.nanmean(X["l1"][T][score_mask]), np.mean(sh[ok] >= med),
                        X["l2s"][T][score_mask].sum() / max(1.0, X["l2n"][T][score_mask].sum())))
        labels[T] = {"L1": (np.nan_to_num(y1), v1, None), "L2": (np.nan_to_num(y2), v2, med), "rw": rwl}

    results = []
    n_combo_tried = 0
    for T in TS:
        for L in ("L1", "L2"):
            y, valid, med = labels[T][L]
            flags = dict(R["det"][T])
            rwflags = {s: np.concatenate([X["det"][T][s][score_mask] for X in RW]) for s in SINGLES}
            for s in ("VIXLOW", "VIXTS"):
                rwflags[s] = np.concatenate([R["det"][T][s][score_mask]] * N_RW)
            # combos on dev only
            dvm = pmask["dev"] & valid
            yd = y[dvm]
            base_d = yd.mean()
            mat = np.vstack([flags[s][dvm] for s in SINGLES])
            best = {}
            for kk in (2, 3):
                bl, bc = -1.0, None
                for comb in itertools.combinations(range(len(SINGLES)), kk):
                    n_combo_tried += 1
                    f = mat[comb[0]].copy()
                    for q in comb[1:]:
                        f &= mat[q]
                    nf = f.sum()
                    if nf < 100 or not (0.15 <= nf / len(f) <= 0.50):
                        continue
                    lift = yd[f].mean() / base_d
                    if lift > bl:
                        bl, bc = lift, comb
                if bc is not None:
                    nm = "&".join(SINGLES[q] for q in bc)
                    f = flags[SINGLES[bc[0]]].copy()
                    rf = rwflags[SINGLES[bc[0]]].copy()
                    for q in bc[1:]:
                        f &= flags[SINGLES[q]]
                        rf &= rwflags[SINGLES[q]]
                    flags[nm] = f
                    rwflags[nm] = rf
                    best[kk] = nm
            rwy, rwv = [], []
            for X in RW:
                if L == "L1":
                    yy = X["l1"][T][score_mask]
                    rwv.append(~np.isnan(yy))
                    rwy.append(np.nan_to_num(yy))
                else:
                    nn = X["l2n"][T][score_mask]
                    sh = X["l2s"][T][score_mask] / np.maximum(nn, 1)
                    rwv.append(nn > 0)
                    rwy.append(((sh >= med) & (nn > 0)).astype(float))
            rwy, rwv = np.concatenate(rwy), np.concatenate(rwv)
            for name, f in flags.items():
                row = {"T": T, "L": L, "name": name, "fam": family(name)}
                rf_ = rwflags[name] & rwv
                row["rwlift"] = (rwy[rf_].mean() / rwy[rwv].mean()) if rf_.sum() and rwy[rwv].mean() > 0 else np.nan
                for p, _a, _b in PERIODS:
                    pm = pmask[p]
                    row[p] = score(f[pm], y[pm], valid[pm], Bs[p])
                    if L == "L2":
                        sel = pm & valid
                        a = R["l2s"][T][sel & f].sum() / max(1.0, R["l2n"][T][sel & f].sum())
                        b = R["l2s"][T][sel & ~f].sum() / max(1.0, R["l2n"][T][sel & ~f].sum())
                        row[p]["ft"] = (a, b)
                row["rw"] = rwflags[name].mean()
                pfl = f[dvm][yd == 1].mean() if (yd == 1).sum() else np.nan
                row["pfl"] = pfl
                row["rwratio"] = pfl / row["rw"] if row["rw"] > 0 else np.inf
                crit = []
                for p, _a, _b in PERIODS:
                    s_ = row[p]
                    crit.append(s_["lift"] == s_["lift"] and s_["lift"] > 1.2)
                    crit.append(s_["boot"] > 0.90)
                    crit.append(0.15 <= s_["flag"] <= 0.50)
                rwok = name in ("VIXLOW", "VIXTS") or row["rw"] <= pfl / 1.5
                crit.append(bool(rwok))
                row["crit"] = crit
                row["pass"] = all(crit)
                results.append(row)
            labels[T][L + "best"] = best

    # ---------------------------------------------------------------- print
    print()
    print("Columns per period: flag%% / precision / lift / recall / bootstrap share (draws with lift > 1);"
          " L2 also FT = follow-through rate of touches on flagged | unflagged days.")
    print("RW = flag rate on random-walk days; RWx = P(flag | label=1, real dev) / RW. Codes after PASS/fail: failed"
          " criteria (L lift, B bootstrap, F flag rate; d/c/h period; R random-walk check).")
    for T in TS:
        for L in ("L1", "L2"):
            y, valid, med = labels[T][L]
            print()
            print("=" * 150)
            hdr = "READ TIME %s, LABEL %s" % (hm(T), L)
            if L == "L2":
                hdr += " (dev median follow-through share %.3f)" % med
            print(hdr)
            bl = []
            for p, _a, _b in PERIODS:
                pm = pmask[p] & valid
                bl.append("%s base %.3f (n %d)" % (p, y[pm].mean(), pm.sum()))
            print("   " + ", ".join(bl))
            rw = labels[T]["rw"]
            if L == "L1":
                print("   random-walk L1 rate (replicas): " + ", ".join("%.3f" % r[0] for r in rw))
                print("   share of score days with the ER part (ER < 0.25) true: real %.3f, random walk %s" % (
                    np.nanmean(R["l1er"][T][score_mask]),
                    ", ".join("%.3f" % np.nanmean(X["l1er"][T][score_mask]) for X in RW)))
            else:
                print("   random-walk L2 rate vs the real dev median: " + ", ".join("%.3f" % r[1] for r in rw)
                      + "; random-walk touch follow-through: " + ", ".join("%.3f" % r[2] for r in rw))
                pooled = []
                for p, _a, _b in PERIODS:
                    pm = pmask[p] & valid
                    pooled.append("%s %.3f" % (p, R["l2s"][T][pm].sum() / max(1.0, R["l2n"][T][pm].sum())))
                print("   real touch follow-through, all days: " + ", ".join(pooled))
            print("   best combos (dev): " + "; ".join("%d-way %s" % (k, v) for k, v in
                                                       sorted(labels[T].get(L + "best", {}).items())))
            rows = [r for r in results if r["T"] == T and r["L"] == L]
            rows.sort(key=lambda r: -(r["dev"]["lift"] if r["dev"]["lift"] == r["dev"]["lift"] else -9))
            for r in rows:
                parts = []
                for p, _a, _b in PERIODS:
                    s_ = r[p]
                    t = "%5.1f %5.3f %5.2f %5.2f %4.2f" % (100 * s_["flag"], s_["prec"], s_["lift"], s_["rec"],
                                                          s_["boot"])
                    if L == "L2":
                        t += " FT %.3f|%.3f" % s_["ft"]
                    parts.append(t)
                codes = "".join(c for c, ok in zip(
                    ["Ld", "Bd", "Fd", "Lc", "Bc", "Fc", "Lh", "Bh", "Fh", "R"], r["crit"]) if not ok)
                print("  %-26s RW %5.1f RWx %5.2f RWlift %5.2f | %s | %s %s" % (
                    r["name"][:26], 100 * r["rw"], r["rwratio"], r["rwlift"], " | ".join(parts),
                    "PASS" if r["pass"] else "fail", codes))

    print()
    print("=" * 150)
    print("SUMMARY")
    print("Detectors scored: %d singles per read time and label, %d combinations searched on dev (all tables)."
          % (len(SINGLES), n_combo_tried))
    print("Current live read XONLY:")
    for r in results:
        if r["name"] == "XONLY":
            print("  %s %s: flag dev/check/hold %.1f/%.1f/%.1f%%, lift %.2f/%.2f/%.2f, boot %.2f/%.2f/%.2f, RW flag "
                  "%.1f%%" % (hm(r["T"]), r["L"], 100 * r["dev"]["flag"], 100 * r["check"]["flag"],
                              100 * r["hold"]["flag"], r["dev"]["lift"], r["check"]["lift"], r["hold"]["lift"],
                              r["dev"]["boot"], r["check"]["boot"], r["hold"]["boot"], 100 * r["rw"]))
    passed = [r for r in results if r["pass"]]
    print("PASSING (%d):" % len(passed))
    for r in sorted(passed, key=lambda r: -r["dev"]["lift"]):
        print("  %s %s %s: lift %.2f/%.2f/%.2f, flag %.1f/%.1f/%.1f%%, RW %.1f%%, RWlift %.2f (A1)" % (
            hm(r["T"]), r["L"], r["name"], r["dev"]["lift"], r["check"]["lift"], r["hold"]["lift"],
            100 * r["dev"]["flag"], 100 * r["check"]["flag"], 100 * r["hold"]["flag"], 100 * r["rw"],
            r["rwlift"]))
    print("A1 random-walk lift of the L2 low-volatility reads (real dev lift / RWlift):")
    for r in results:
        if r["L"] == "L2" and r["name"] in ("VS", "VIXTS", "IBN", "VR5_08", "VR10_08", "NA_ALL", "XONLY"):
            print("  %s %s: %.2f / %.2f" % (hm(r["T"]), r["name"], r["dev"]["lift"], r["rwlift"]))
    rec = []
    for L in ("L2", "L1"):
        cand = sorted([r for r in passed if r["L"] == L], key=lambda r: -r["dev"]["lift"])
        for r in cand:
            if len(rec) < 2 and all(r["fam"] != x["fam"] for x in rec):
                rec.append(r)
        if rec:
            break
    print("RECOMMENDATION (dev-chosen, at most 2):")
    if rec:
        for r in rec:
            print("  %s at %s (label %s), dev lift %.2f" % (r["name"], hm(r["T"]), r["L"], r["dev"]["lift"]))
    else:
        print("  none: no detector passes.")
        near = sorted(results, key=lambda r: (-sum(r["crit"]), -(r["dev"]["lift"] if r["dev"]["lift"] ==
                                                                 r["dev"]["lift"] else -9)))[:5]
        print("  nearest misses (information only):")
        for r in near:
            print("    %s %s %s: %d of 10 criteria, lift %.2f/%.2f/%.2f, boot %.2f/%.2f/%.2f, flag %.1f/%.1f/%.1f%%"
                  ", RW %.1f%% RWx %.2f" % (
                      hm(r["T"]), r["L"], r["name"], sum(r["crit"]), r["dev"]["lift"], r["check"]["lift"],
                      r["hold"]["lift"], r["dev"]["boot"], r["check"]["boot"], r["hold"]["boot"],
                      100 * r["dev"]["flag"], 100 * r["check"]["flag"], 100 * r["hold"]["flag"], 100 * r["rw"],
                      r["rwratio"]))
    print("Run time %s." % str(dt.datetime.now() - t0).split(".")[0])


if __name__ == "__main__":
    main()
