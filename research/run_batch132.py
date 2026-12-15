"""Batch 132: CHOP DETECTOR V2 (a detector whose lift comes from real mean reversion, not from scale).
Why: batch 130 (research/run_batch130.py) found that the live VWAP-crosses read (XONLY) carries no information, and that
its one formal pass (a calm-day read) was mechanical: the L2 label used a FIXED 0.15% stop, which is more 1-minute
sigmas wide on calm days, so random walks showed the same lift. Jose: "it didn't work for mathematical reasons, then
mathematically find the solution". So here every label is scale-free (in units of the day's own 1-minute sigma or a
variance ratio), and every lift is judged against the same detector on days with the same returns but no
autocorrelation (EXCESS LIFT).
Research only: no orders, no broker calls; nothing here changes trader-desk/, a card file or a scheduled task.
THE LABELS, DETECTORS, PERIODS, SCORES AND THE PASS RULE BELOW WERE WRITTEN AND COMMITTED BEFORE THE FIRST RUN on real
data. Any later change is added below as a labelled AMENDMENT, committed before a re-run.
Output: trader/research/batch132_out.txt (outside git); run as
  python3 research/run_batch132.py > trader/research/batch132_out.txt
Self-test (synthetic days only, no real data, used to check the code before the commit):
  python3 research/run_batch132.py --selftest

DATA
  QQQ regular-session 1-minute bars 2016-2026 from run_batch88.load (cached, no new download), arrays and FULL session
  flag from run_batch130.to_arrays (not an early close, >= 385 bars, last bar m >= 954). A bar with minute m (09:30 =
  570) closes at m + 1; "bars up to T" = bars with m <= T - 1. SCORE DAYS = full sessions from the 21st loaded session
  on (as batch 130). PERIODS: dev 2016-01-01..2021-12-31, check 2022-01-01..2023-12-31, hold 2024-01-01..end of data.
  READ TIMES T: 10:30, 11:00, 12:00, 13:00.
  1-minute log returns of a day: r_0 = log(c_0 / open_0930), r_j = log(c_j / c_{j-1}). sigma_1min at a bar = sample SD
  (ddof 1) of the day's returns from r_0 up to that bar.

A. LABELS (scale-free; full sessions only; rest of day = bars m in [T, 953], i.e. up to the 15:54 close)
  L3 (rest-of-day variance ratio): the returns of the bars m in [T, 953], the first measured from the last close at T
     (bar T - 1); n = their count. VR(q) = Lo-MacKinlay overlapping, mean-adjusted, bias-corrected variance ratio
     (same formula as run_batch130.vratio). L3 = 1 (choppy) when VR(15) < Q25(15, n), the 25th percentile of VR(15)
     over 20,000 simulated iid Gaussian series of exactly n returns (numpy default_rng(4132)), so about 25% of
     random-walk days are choppy by construction and real lift above the permuted-day lift means real mean reversion.
     L3q5 (information only, not used for the pass rule or the recommendation): the same with VR(5) and Q25(5, n);
     only its top 10 rows are printed.
  L4 (volatility-scaled bounce follow-through), on log closes of the day (the rolling mean restarts each day):
     mid_j = mean of the last 20 log closes up to bar j (bar j included; needs j >= 19); dev_j = log c_j - mid_j.
     Band: |dev_j| > Z x SDdev x sigma_j with Z = 2, sigma_j = sigma_1min at bar j, and SDdev = sqrt(sum_{i=1..19}
     (i/20)^2) = 2.485, the exact random-walk SD of a close's distance from its own 20-bar mean in 1-minute sigmas.
     (The brief wrote sigma_1min x sqrt(20); sqrt(20) = 4.47 is the SD of a 20-bar SUM, which would put the band at
     3.6 SDs of the distance, about 0.03% of bars on a Gaussian walk, leaving almost no touches. The exact SD keeps
     the brief's intent, a 2-sigma band in the day's own sigma units.)
     A TOUCH = a bar j with m in [T, 929] (and j >= 20) whose dev is beyond the band on one side when bar j - 1 was
     not beyond the same side (first entry, as batch 130; consecutive closes beyond the band are one touch). Long
     touch (dev below): it FOLLOWS THROUGH when a later bar jj of the same day (m <= 953) closes at or above mid_{jj-1}
     before any later close is <= log c_j - sqrt(10) x sigma_j (a further 1 x sigma_1min x sqrt(10) against); a close
     meeting both counts as a failure; neither by bar 953 = failure. Short touch mirrored. Closes only (the same rule
     can then run on Gaussian walks with no highs or lows). Day share = follow-throughs / touches after T; days with
     no touch after T have no L4 (left out of every L4 score). L4 = 1 when the share >= MED(T, number of touches):
     the median share among 20,000 simulated iid Gaussian 390-bar days (default_rng(5132)) with the same number of
     touches after T (when fewer than 200 simulated days have that count, the nearest counts are pooled until there
     are at least 200).

B. DETECTORS read at T from bars up to T only (no look-ahead). A detector whose inputs are missing is "not flagged".
  Windows: _D = all of today's returns up to T (from the 09:30 open); _H = the returns of the last 60 bars up to T
  (at 10:30 _H equals _D).
  VR{q}_{t}_{D|H}   VR(q) < t/100 for q in {5, 10, 15, 30}, t in {70, 80, 90}; VR needs n >= 2q returns (24 reads).
  LMZ{q}_{a}_{D|H}  Lo-MacKinlay heteroskedasticity-robust z*(q) = (VR(q) - 1) / sqrt(theta(q)), theta(q) = sum over
                    j = 1..q-1 of (2(q - j)/q)^2 x delta(j), delta(j) = n x sum_t e_t^2 e_{t-j}^2 / (sum_t e_t^2)^2,
                    e = mean-adjusted returns; flagged when z* < -1.0 (a = 10) or < -1.5 (a = 15); q in {5, 10, 15, 30}
                    (16 reads).
  AC1M_{05|10|15}   first-order autocorrelation (mean-adjusted) of today's 1-minute returns up to T < -0.05/-0.10/-0.15.
  AC5M_{10|20|30}   the same for today's 5-minute returns (close of each 5-minute clock slot up to T, the first from the
                    09:30 open) < -0.10/-0.20/-0.30 (needs >= 5 returns).
  SWV{k}_{n}_{D|H}  swing-based VWAP crosses. d_j = log c_j - log VWAP_j (session VWAP including bar j, typical price x
                    volume, run_batch130.vwap); bars with d = 0 are skipped. A RUN = a stretch of bars on one side of
                    VWAP between two sign changes; a sign change at bar j ends the run that started at the previous
                    sign change (or at the first nonzero bar) at bar j0. The cross at j COUNTS when the run's largest
                    |d| >= k/10 x sigma_T x sqrt(j - j0) (sigma_T = sigma_1min at T), i.e. only after a real excursion
                    in random-walk units; any sign change starts a new run. Count the counted crosses at bars up to
                    T - 1 (_D) or in the last 60 bars (_H); flagged when the count >= n. k in {10, 15, 20} (k x 0.1
                    = 1, 1.5, 2), n in {2, 3, 4} (18 reads).
  ERN{20|30}        Kaufman ER in sigma-free form: ER x sqrt(N), ER = |log(c_{T-1} / open)| / sum of |r_j| over the N
                    returns up to T. A random walk has ER of about 1/sqrt(N), so raw ER shrinks with the bar count (why
                    batch 130's L1 was degenerate); ER x sqrt(N) has mean about 1 on a random walk at any T. Flagged
                    when < 0.20 / < 0.30.
  ERR{20|30}        raw ER < 0.20 / 0.30 (reference only, expected degenerate).
  XONLY             the old live read as reference: VWAP crosses (run_batch130.cross_flags) in bars m in [T - 60, T - 1]
                    >= 4, false before 10:30 (checked identical to batch 130's XONLY).
  COMBOS            per read time and label: every 2-way AND of the singles (no 3-way). Eligible when its real dev flag
                    rate is in [15%, 50%], it flags >= 100 dev label days, and it differs from both of its singles on
                    dev. The 3 with the highest DEV EXCESS LIFT are kept (chosen on dev only; check and hold untouched).

  BASELINES (each a full replica of every score day, run through the same detector and label code):
  PERM   4 replicas (default_rng(1132)): each day's bars are randomly permuted as whole bars (return, high and low
         offsets from the close, volume), the price rebuilt from the real 09:30 open. Same returns and same daily
         volatility, no autocorrelation. Used for EXCESS LIFT and the pass rule.
  FLIP   2 replicas (default_rng(2132), information only): each bar's return gets a random sign (a flipped bar is
         mirrored, high and low offsets swapped and negated); the volatility path of the day (open U-shape,
         clustering) is kept exactly, autocorrelation and drift are killed.
  GAUSS  2 replicas (default_rng(3132), information only): iid Gaussian unit-variance walks (constant 1-minute SD;
         scale is irrelevant to these scale-free reads), the real day's bar minutes and volumes, high / low = max /
         min of open and close.

C. SCORES per detector, read time and label, on dev, check and hold separately (score days with the label):
  flag rate (real), base rate, precision P(label | flag), LIFT = precision / base rate; PERM lift = the same on the
  PERM replicas of the same days (counts pooled over the replicas); EXCESS LIFT = real lift - PERM lift. Also printed:
  FLIP lift and GAUSS lift (all periods pooled; FLIP also per period for the summary rows).
  BOOTSTRAP: moving blocks of 20 consecutive score days within the period, 1,000 draws, numpy default_rng(132), drawn
  once per period (dev, check, hold in that order) and shared by every detector; the same drawn days are used for the
  real and the PERM lift (paired); bootstrap share = share of draws with excess lift > 0 (a draw with no flagged day
  counts as not > 0).

D. PASS RULE (frozen; labels L3 and L4 only): in EACH of dev, check and hold: excess lift > 0.15, bootstrap share
  > 0.90, real flag rate in [15%, 50%]. Rank by dev excess lift.
  RECOMMENDATION (at most 2): the passing detector with the highest dev excess lift (any read time, L3 or L4), then
  the next highest from a different family (families: VR incl. LMZ, AC, SWV, ER, VX, COMBO). If none passes: a plain
  statement that none works, and the five nearest misses (most criteria met, then dev excess lift) for information.

E. FOLLOW-THROUGH CHECK (real data; for every passing detector, or if none passes, for the top 2 rows by dev excess
  lift as information only): classic BB20 / 2 SD bands (mean and population SD of the last 20 closes; the 1-minute
  and 5-minute series run on across days, as batch 130). Touch = first close beyond a band; 1-minute touches at bars
  m in [T, 929], 5-minute touches at slots ending in [T + 5, 930]. Move after = side x log(close at +15 / +30 minutes
  (same day; the last bar at or before that minute) / touch close) / (sigma_1min at the touch x sqrt(15 or 30)),
  i.e. in random-walk SD units (positive = the bounce went the right way). Per period: mean move on flagged and on
  unflagged days, touches, days, and a t-stat of the difference from day-level means (Welch).

AMENDMENT A1 (after the first run, committed before the re-run; information only, the pass rule and the
  recommendation are unchanged): nothing passed, and the fallback for section E (top 2 rows by dev excess lift) picked
  rows that flag 1 to 4 days, so it showed nothing. Section E now uses, when nothing passes, the first two nearest
  misses (in the printed order) from different families whose dev flag rate is in [15%, 50%], plus XONLY at 12:00 as
  the old live read. The summary also prints a caution line: an excess lift can come from a PERM lift below 1 on a
  detector that rarely flags on permuted days, so each nearest miss is shown with its real lift and its PERM flag rate.
"""
import datetime as dt
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(REPO, "trader-desk"))
sys.path.insert(0, HERE)
import run_batch130 as b130  # noqa: E402

TS = (630, 660, 720, 780)
PERIODS = (("dev", dt.date(2016, 1, 1), dt.date(2021, 12, 31)),
           ("check", dt.date(2022, 1, 1), dt.date(2023, 12, 31)),
           ("hold", dt.date(2024, 1, 1), dt.date(2100, 1, 1)))
LAST_BAR = 953
TOUCH_LAST = 929
Z_BAND = 2.0
SD_DEV = math.sqrt(sum((i / 20.0) ** 2 for i in range(1, 20)))
STOP_K = math.sqrt(10.0)
NBOOT, BLOCK = 1000, 20
N_PERM, N_FLIP, N_GAUSS = 4, 2, 2
N_REF = 20000
MIN_REF = 200
LABELS = ("L3", "L4", "L3q5")
PASS_LABELS = ("L3", "L4")
QS = (5, 10, 15, 30)
VR_T = (70, 80, 90)
SW_K = (10, 15, 20)
SW_N = (2, 3, 4)
NAN = float("nan")


def hm(T):
    return "%02d:%02d" % (T // 60, T % 60)


def family(name):
    if "&" in name:
        return "COMBO"
    for p, f in (("LMZ", "VR"), ("VR", "VR"), ("AC", "AC"), ("SWV", "SWV"), ("ER", "ER"), ("XONLY", "VX")):
        if name.startswith(p):
            return f
    return name


SINGLES = (["VR%d_%d_%s" % (q, t, w) for q in QS for t in VR_T for w in "DH"]
           + ["LMZ%d_%d_%s" % (q, a, w) for q in QS for a in (10, 15) for w in "DH"]
           + ["AC1M_05", "AC1M_10", "AC1M_15", "AC5M_10", "AC5M_20", "AC5M_30"]
           + ["SWV%d_%d_%s" % (k, n, w) for k in SW_K for n in SW_N for w in "DH"]
           + ["ERN20", "ERN30", "ERR20", "ERR30", "XONLY"])


# ---------------------------------------------------------------- statistics

def vr_lm(x, q, robust=False):
    """Lo-MacKinlay overlapping VR(q) and (optionally) the heteroskedasticity-robust z*."""
    x = np.asarray(x, float)
    n = len(x)
    if q < 2 or n < 2 * q:
        return NAN, NAN
    mu = x.mean()
    e = x - mu
    ss = float(np.sum(e * e))
    if ss <= 0:
        return NAN, NAN
    v1 = ss / (n - 1)
    cs = np.concatenate([[0.0], np.cumsum(x)])
    s = cs[q:] - cs[:-q]
    mq = q * (n - q + 1) * (1.0 - q / n)
    vr = float(np.sum((s - q * mu) ** 2) / mq / v1)
    if not robust:
        return vr, NAN
    e2 = e * e
    theta = 0.0
    for j in range(1, q):
        theta += (2.0 * (q - j) / q) ** 2 * n * float(np.sum(e2[j:] * e2[:-j])) / ss ** 2
    return vr, ((vr - 1.0) / math.sqrt(theta) if theta > 0 else NAN)


def vr_matrix(X, q):
    n = X.shape[1]
    mu = X.mean(axis=1, keepdims=True)
    v1 = ((X - mu) ** 2).sum(axis=1) / (n - 1)
    cs = np.concatenate([np.zeros((X.shape[0], 1)), np.cumsum(X, axis=1)], axis=1)
    s = cs[:, q:] - cs[:, :-q]
    mq = q * (n - q + 1) * (1.0 - q / n)
    return ((s - q * mu) ** 2).sum(axis=1) / mq / v1


def ac1(x):
    x = np.asarray(x, float)
    if len(x) < 5:
        return NAN
    e = x - x.mean()
    ss = float(np.sum(e * e))
    return float(np.sum(e[1:] * e[:-1]) / ss) if ss > 0 else NAN


def expanding_sd(r):
    n = len(r)
    cnt = np.arange(1, n + 1, dtype=float)
    c1, c2 = np.cumsum(r), np.cumsum(r * r)
    with np.errstate(invalid="ignore", divide="ignore"):
        var = (c2 - c1 * c1 / cnt) / (cnt - 1.0)
    var[0] = np.nan
    return np.sqrt(np.maximum(var, 0.0))


class Refs:
    """Random-walk references for the labels (Gaussian simulation at matching bar counts)."""

    def __init__(self):
        self.q25 = {}
        self.rng3 = np.random.default_rng(4132)
        self.med = None

    def vr_q25(self, q, n):
        key = (q, n)
        if key not in self.q25:
            X = self.rng3.normal(size=(N_REF, n))
            self.q25[key] = float(np.percentile(vr_matrix(X, q), 25))
        return self.q25[key]

    def build_l4(self):
        rng = np.random.default_rng(5132)
        m = np.arange(570, 960)
        ns = {T: [] for T in TS}
        ss = {T: [] for T in TS}
        for _ in range(N_REF):
            r = rng.normal(0.0, 0.0005, size=len(m))
            tm, tok = l4_touches(np.log(100.0) + np.cumsum(r), r, m)
            for T in TS:
                s = tm >= T
                ns[T].append(int(s.sum()))
                ss[T].append(int(tok[s].sum()))
        self.med = {}
        self.l4info = {}
        for T in TS:
            n = np.array(ns[T])
            sh = np.where(n > 0, np.array(ss[T]) / np.maximum(n, 1), np.nan)
            tab = {}
            for c in range(1, int(n.max()) + 40):
                w = 0
                while True:
                    sel = (n >= max(1, c - w)) & (n <= c + w) & (n > 0)
                    if sel.sum() >= MIN_REF or w > 200:
                        break
                    w += 1
                tab[c] = float(np.median(sh[sel]))
            self.med[T] = tab
            ok = n > 0
            self.l4info[T] = (float(np.mean(ok)), float(np.mean(n[ok])), float(np.nansum(np.array(ss[T])) /
                                                                              max(1, n.sum())))

    def l4_med(self, T, c):
        tab = self.med[T]
        return tab.get(c, tab[max(tab)])


# ---------------------------------------------------------------- L4 touches

def l4_touches(lc, r, m):
    """Volatility-scaled 20-bar band touches from 10:30 (m >= TS[0]) on log closes; returns (touch minutes, ok)."""
    n = len(lc)
    if n < 40:
        return np.zeros(0, int), np.zeros(0, bool)
    cs = np.concatenate([[0.0], np.cumsum(lc)])
    mid = np.full(n, np.nan)
    mid[19:] = (cs[20:] - cs[:-20]) / 20.0
    sig = expanding_sd(r)
    band = Z_BAND * SD_DEV * sig
    dev = lc - mid
    with np.errstate(invalid="ignore"):
        below = dev < -band
        above = dev > band
    end = int(np.searchsorted(m, LAST_BAR, side="right"))
    cand = np.where(((below[1:] & ~below[:-1]) | (above[1:] & ~above[:-1])))[0] + 1
    tm, tok = [], []
    for j in cand:
        if j < 20 or not (TS[0] <= m[j] <= TOUCH_LAST) or j + 1 >= end:
            continue
        side = 1 if below[j] else -1
        stop = lc[j] - side * STOP_K * sig[j]
        seg = lc[j + 1:end]
        tg = mid[j:end - 1]
        if side == 1:
            hs, ht = seg <= stop, seg >= tg
        else:
            hs, ht = seg >= stop, seg <= tg
        fs = int(np.argmax(hs)) if hs.any() else 10 ** 9
        ft = int(np.argmax(ht)) if ht.any() else 10 ** 9
        tm.append(int(m[j]))
        tok.append(ft < fs)
    return np.array(tm, int), np.array(tok, bool)


# ---------------------------------------------------------------- baseline series

def decompose(D):
    lc = np.log(D["c"])
    r = np.diff(np.concatenate([[math.log(D["o"][0])], lc]))
    return r, np.log(D["h"]) - lc, np.log(D["l"]) - lc


def rebuild(D, r, ho, lo, v):
    o0 = D["o"][0]
    c = o0 * np.exp(np.cumsum(r))
    o = np.concatenate([[o0], c[:-1]])
    h = np.maximum(np.maximum(c * np.exp(ho), o), c)
    lw = np.minimum(np.minimum(c * np.exp(lo), o), c)
    return {"d": D["d"], "m": D["m"], "o": o, "h": h, "l": lw, "c": c, "v": v, "full": D["full"]}


def make_perm(real, rng):
    out = []
    for D in real:
        r, ho, lo = decompose(D)
        p = rng.permutation(len(r))
        out.append(rebuild(D, r[p], ho[p], lo[p], D["v"][p]))
    return out


def make_flip(real, rng):
    out = []
    for D in real:
        r, ho, lo = decompose(D)
        s = rng.choice(np.array([-1.0, 1.0]), size=len(r))
        out.append(rebuild(D, s * r, np.where(s > 0, ho, -lo), np.where(s > 0, lo, -ho), D["v"]))
    return out


def make_gauss(real, rng):
    out = []
    for D in real:
        n = len(D["m"])
        z = np.zeros(n)
        out.append(rebuild(D, rng.normal(0.0, 0.0005, size=n), z, z, D["v"]))
    return out


# ---------------------------------------------------------------- per-series analysis

def swing_crosses(d):
    """Sign-change bars of d (zeros skipped), with each ended run's start bar and largest |d|."""
    nz = np.where(d != 0)[0]
    if len(nz) < 2:
        return np.zeros(0, int), np.zeros(0, int), np.zeros(0)
    sg = np.sign(d[nz])
    ch = nz[1:][sg[1:] != sg[:-1]]
    starts = np.concatenate([[nz[0]], ch])
    if len(starts) < 2:
        return np.zeros(0, int), np.zeros(0, int), np.zeros(0)
    mx = np.maximum.reduceat(np.abs(d), starts)
    return starts[1:], starts[:-1], mx[:-1]


def analyse(series, refs):
    N = len(series)
    det = {T: {s: np.zeros(N, bool) for s in SINGLES} for T in TS}
    lab = {T: {L: np.full(N, np.nan) for L in LABELS} for T in TS}
    l4n = {T: np.zeros(N, int) for T in TS}
    for i, D in enumerate(series):
        m, c = D["m"], D["c"]
        lc = np.log(c)
        r = np.diff(np.concatenate([[math.log(D["o"][0])], lc]))
        vw = b130.vwap(D)
        cx = b130.cross_flags(c, vw)
        d = lc - np.log(vw)
        cross_at, run_start, run_mx = swing_crosses(d[:int(np.searchsorted(m, max(TS)))])
        slots = (m - 570) // 5
        if D["full"]:
            tm, tok = l4_touches(lc, r, m)
        end = int(np.searchsorted(m, LAST_BAR, side="right"))
        for T in TS:
            k = int(np.searchsorted(m, T))
            if k < 10:
                continue
            dT = det[T]
            rk = r[:k]
            wins = {"D": rk, "H": r[max(0, k - 60):k]}
            for w, x in wins.items():
                for q in QS:
                    v, z = vr_lm(x, q, robust=True)
                    if v == v:
                        for t in VR_T:
                            dT["VR%d_%d_%s" % (q, t, w)][i] = v < t / 100.0
                    if z == z:
                        dT["LMZ%d_10_%s" % (q, w)][i] = z < -1.0
                        dT["LMZ%d_15_%s" % (q, w)][i] = z < -1.5
            a1 = ac1(rk)
            if a1 == a1:
                for t in (5, 10, 15):
                    dT["AC1M_%02d" % t][i] = a1 < -t / 100.0
            sk = slots[:k]
            last = np.where(np.diff(sk, append=sk[-1] + 1) != 0)[0]
            r5 = np.diff(np.concatenate([[math.log(D["o"][0])], lc[last]]))
            a5 = ac1(r5)
            if a5 == a5:
                for t in (10, 20, 30):
                    dT["AC5M_%d" % t][i] = a5 < -t / 100.0
            sgT = float(np.std(rk, ddof=1))
            if sgT > 0:
                sel = cross_at < k
                cnt = run_mx[sel] >= (np.array(SW_K)[:, None] / 10.0) * sgT * np.sqrt(
                    (cross_at[sel] - run_start[sel]).astype(float))[None, :]
                inh = (m[cross_at[sel]] >= T - 60)[None, :]
                for a, kk in enumerate(SW_K):
                    nd, nh = int(cnt[a].sum()), int((cnt[a] & inh[0]).sum())
                    for nn in SW_N:
                        dT["SWV%d_%d_D" % (kk, nn)][i] = nd >= nn
                        dT["SWV%d_%d_H" % (kk, nn)][i] = nh >= nn
                path = float(np.sum(np.abs(rk)))
                if path > 0:
                    e = abs(float(np.sum(rk))) / path
                    dT["ERR20"][i], dT["ERR30"][i] = e < 0.20, e < 0.30
                    en = e * math.sqrt(k)
                    dT["ERN20"][i], dT["ERN30"][i] = en < 0.20, en < 0.30
            nx = int(np.sum(cx[:k] & (m[:k] >= T - 60)))
            dT["XONLY"][i] = T >= 630 and nx >= 4
            if D["full"]:
                rr = np.diff(lc[k - 1:end])
                nr = len(rr)
                v15, _ = vr_lm(rr, 15)
                v5, _ = vr_lm(rr, 5)
                if v15 == v15:
                    lab[T]["L3"][i] = float(v15 < refs.vr_q25(15, nr))
                if v5 == v5:
                    lab[T]["L3q5"][i] = float(v5 < refs.vr_q25(5, nr))
                s = tm >= T
                nt = int(s.sum())
                l4n[T][i] = nt
                if nt:
                    lab[T]["L4"][i] = float(tok[s].sum() / nt >= refs.l4_med(T, nt))
    return {"det": det, "lab": lab, "l4n": l4n}


# ---------------------------------------------------------------- scoring helpers

def agg(Xs, T, L, name, score_mask, flags=None):
    """Per-day sums over replicas: A = y f v, F = f v, Y = y v, V = v."""
    A = np.zeros(len(score_mask))
    F, Y, V = A.copy(), A.copy(), A.copy()
    for q, X in enumerate(Xs):
        y = X["lab"][T][L]
        v = score_mask & ~np.isnan(y)
        y = np.nan_to_num(y)
        f = (flags[q] if flags is not None else X["det"][T][name]) & v
        A += y * f
        F += f
        Y += y * v
        V += v
    return A, F, Y, V


def lift_of(A, F, Y, V, idx):
    a, f, y, v = A[idx].sum(), F[idx].sum(), Y[idx].sum(), V[idx].sum()
    if f <= 0 or y <= 0 or v <= 0:
        return NAN
    return (a / f) / (y / v)


def lift_boot(A, F, Y, V, G):
    with np.errstate(invalid="ignore", divide="ignore"):
        return (A[G].sum(1) / F[G].sum(1)) / (Y[G].sum(1) / V[G].sum(1))


def boot_draws(n, rng):
    nb = int(math.ceil(n / BLOCK))
    st = rng.integers(0, n - BLOCK + 1, size=(NBOOT, nb))
    return (st[:, :, None] + np.arange(BLOCK)).reshape(NBOOT, -1)[:, :n]


# ---------------------------------------------------------------- section E

def bb_moves(real):
    """Classic BB20/2SD touches (1-min and 5-min, series across days) with moves after +15/+30 min in RW SD units."""
    rows = []
    allc = np.concatenate([D["c"] for D in real])
    w = np.lib.stride_tricks.sliding_window_view(allc, 20)
    mid = np.full(len(allc), np.nan)
    sd = np.full(len(allc), np.nan)
    mid[19:], sd[19:] = w.mean(axis=1), w.std(axis=1)
    c5, e5, day5, sig5 = [], [], [], []
    off = 0
    for i, D in enumerate(real):
        m, c = D["m"], D["c"]
        lc = np.log(c)
        r = np.diff(np.concatenate([[math.log(D["o"][0])], lc]))
        sig = expanding_sd(r)
        for j in range(1, len(m)):
            if not (TS[0] <= m[j] <= TOUCH_LAST):
                continue
            g = off + j
            if np.isnan(sd[g - 1]) or not sig[j] > 0:
                continue
            lo_, up_ = mid[g] - 2 * sd[g], mid[g] + 2 * sd[g]
            plo, pup = mid[g - 1] - 2 * sd[g - 1], mid[g - 1] + 2 * sd[g - 1]
            side = 1 if (c[j] < lo_ and not c[j - 1] < plo) else (-1 if (c[j] > up_ and not c[j - 1] > pup) else 0)
            if not side:
                continue
            for hzn in (15, 30):
                jj = int(np.searchsorted(m, m[j] + hzn, side="right")) - 1
                if jj > j:
                    rows.append((i, int(m[j]), 1, hzn, side * (lc[jj] - lc[j]) / (sig[j] * math.sqrt(hzn))))
        slots = (m - 570) // 5
        last = np.where(np.diff(slots, append=slots[-1] + 1) != 0)[0]
        for j in last:
            c5.append(c[j])
            e5.append(570 + 5 * (int(slots[j]) + 1))
            day5.append(i)
            sig5.append(sig[j])
        off += len(m)
    c5, e5, day5, sig5 = np.array(c5), np.array(e5), np.array(day5), np.array(sig5)
    w5 = np.lib.stride_tricks.sliding_window_view(c5, 20)
    mid5 = np.full(len(c5), np.nan)
    sd5 = np.full(len(c5), np.nan)
    mid5[19:], sd5[19:] = w5.mean(axis=1), w5.std(axis=1)
    for g in range(20, len(c5)):
        if not (TS[0] + 5 <= e5[g] <= TOUCH_LAST + 1) or not sig5[g] > 0:
            continue
        lo_, up_ = mid5[g] - 2 * sd5[g], mid5[g] + 2 * sd5[g]
        plo, pup = mid5[g - 1] - 2 * sd5[g - 1], mid5[g - 1] + 2 * sd5[g - 1]
        side = 1 if (c5[g] < lo_ and not c5[g - 1] < plo) else (-1 if (c5[g] > up_ and not c5[g - 1] > pup) else 0)
        if not side:
            continue
        for hzn, st in ((15, 3), (30, 6)):
            gg = g + st
            if gg < len(c5) and day5[gg] == day5[g]:
                rows.append((int(day5[g]), int(e5[g]), 5, hzn,
                             side * math.log(c5[gg] / c5[g]) / (sig5[g] * math.sqrt(hzn))))
    return np.array(rows, float)


def welch_days(rows_f, rows_u):
    def daymeans(rw):
        if not len(rw):
            return np.zeros(0)
        ids = rw[:, 0].astype(int)
        u, inv = np.unique(ids, return_inverse=True)
        return np.bincount(inv, weights=rw[:, 4]) / np.bincount(inv)
    a, b = daymeans(rows_f), daymeans(rows_u)
    if len(a) < 3 or len(b) < 3:
        return NAN
    se = math.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
    return (a.mean() - b.mean()) / se if se > 0 else NAN


# ---------------------------------------------------------------- main

def synthetic(n_days=600, seed=99):
    """Self-test days: U-shaped volatility, odd days with AR(1) = -0.25 returns all day (true chop), even days iid."""
    rng = np.random.default_rng(seed)
    out = []
    m = np.arange(570, 960)
    u = 1.0 + 1.5 * ((m - 765) / 195.0) ** 2
    p = 100.0
    for i in range(n_days):
        e = rng.normal(0.0, 0.0005, size=len(m)) * u
        if i % 2:
            r = e.copy()
            for j in range(1, len(m)):
                r[j] = e[j] - 0.25 * r[j - 1]
        else:
            r = e
        c = p * np.exp(np.cumsum(r))
        o = np.concatenate([[p], c[:-1]])
        hi = np.maximum(o, c) * (1 + np.abs(rng.normal(0, 0.0002, len(m))))
        lo = np.minimum(o, c) * (1 - np.abs(rng.normal(0, 0.0002, len(m))))
        out.append({"d": dt.date(2016, 1, 4) + dt.timedelta(days=6 * i), "m": m, "o": o, "h": hi, "l": lo, "c": c,
                    "v": 1000.0 * u, "full": True})
        p = c[-1]
    return out


def main():
    t0 = dt.datetime.now()
    selftest = "--selftest" in sys.argv
    if selftest:
        global N_REF, NBOOT
        N_REF, NBOOT = 3000, 200
        real = synthetic()
        print("SELF-TEST on synthetic days (odd days AR(1) -0.25, even days iid); no real data.")
    else:
        days = b130.b88.load()
        real = [b130.to_arrays(d, days[d]) for d in sorted(days)]
        del days
        print("BATCH 132: chop detector v2. Run started %s." % t0.strftime("%Y-%m-%d %H:%M"))
    print("Data: %d sessions %s..%s" % (len(real), real[0]["d"], real[-1]["d"]))
    refs = Refs()
    refs.build_l4()
    print("L4 Gaussian reference built (%d days): " % N_REF + "; ".join(
        "%s share of days with a touch %.3f, touches per such day %.2f, follow-through %.3f" % ((hm(T),) +
                                                                                               refs.l4info[T])
        for T in TS))
    print("SDdev %.4f, band %.3f sigma_1min, stop %.3f sigma_1min" % (SD_DEV, Z_BAND * SD_DEV, STOP_K))
    R = analyse(real, refs)
    print("Real analysed (%s)" % str(dt.datetime.now() - t0).split(".")[0])
    rng_p, rng_f, rng_g = np.random.default_rng(1132), np.random.default_rng(2132), np.random.default_rng(3132)
    PERM = [analyse(make_perm(real, rng_p), refs) for _ in range(N_PERM)]
    FLIP = [analyse(make_flip(real, rng_f), refs) for _ in range(N_FLIP)]
    GAUS = [analyse(make_gauss(real, rng_g), refs) for _ in range(N_GAUSS)]
    print("Baselines analysed: PERM %d, FLIP %d, GAUSS %d (%s)" % (N_PERM, N_FLIP, N_GAUSS,
                                                                    str(dt.datetime.now() - t0).split(".")[0]))
    print("VR(q) references Q25 used: " + ", ".join("q%d n%d %.3f" % (k[0], k[1], v) for k, v in
                                                    sorted(refs.q25.items())[:12]) + (" ..." if len(refs.q25) > 12
                                                                                      else ""))

    dates = np.array([D["d"] for D in real])
    score_mask = np.array([D["full"] for D in real]) & (np.arange(len(real)) >= 20)
    pidx = {p: np.where(score_mask & (dates >= a) & (dates <= b))[0] for p, a, b in PERIODS}
    print("Score days: " + ", ".join("%s %d" % (p, len(pidx[p])) for p, _a, _b in PERIODS))

    if not selftest:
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

    rng = np.random.default_rng(132)
    Bs = {p: pidx[p][boot_draws(len(pidx[p]), rng)] for p, _a, _b in PERIODS}
    allidx = np.where(score_mask)[0]

    results = []
    combos_chosen = {}
    for T in TS:
        for L in LABELS:
            names = list(SINGLES)
            extra = {}
            # combos on dev only (2-way ANDs), ranked by dev excess lift
            di = pidx["dev"]
            yv = R["lab"][T][L][di]
            vd = ~np.isnan(yv)
            Fd = np.vstack([R["det"][T][s][di][vd] for s in SINGLES]).astype(float)
            yd = np.nan_to_num(yv[vd])
            nf = Fd @ Fd.T
            nyf = Fd @ (Fd * yd).T
            base_r = yd.mean()
            Fp_l, yp_l = [], []
            for X in PERM:
                yx = X["lab"][T][L][di]
                vx = ~np.isnan(yx)
                Fp_l.append(np.vstack([X["det"][T][s][di] & vx for s in SINGLES]).astype(float))
                yp_l.append(np.nan_to_num(yx) * vx)
            Fp = np.concatenate(Fp_l, axis=1)
            yp = np.concatenate(yp_l)
            nfp = Fp @ Fp.T
            nyfp = Fp @ (Fp * yp).T
            vp_tot = sum(float((~np.isnan(X["lab"][T][L][di])).sum()) for X in PERM)
            base_p = yp.sum() / vp_tot if vp_tot else NAN
            nd = len(yd)
            cand = []
            ns_ = len(SINGLES)
            for a in range(ns_):
                for b in range(a + 1, ns_):
                    f_ = nf[a, b]
                    if f_ < 100 or not (0.15 <= f_ / nd <= 0.50) or f_ >= nf[a, a] or f_ >= nf[b, b]:
                        continue
                    if nfp[a, b] <= 0 or base_r <= 0 or base_p <= 0:
                        continue
                    ex = (nyf[a, b] / f_) / base_r - (nyfp[a, b] / nfp[a, b]) / base_p
                    cand.append((ex, a, b))
            cand.sort(key=lambda t: -t[0])
            chosen = []
            for ex, a, b in cand[:3]:
                nm = SINGLES[a] + "&" + SINGLES[b]
                chosen.append(nm)
                extra[nm] = (SINGLES[a], SINGLES[b])
                names.append(nm)
            combos_chosen[(T, L)] = (chosen, len(cand))

            def flags_of(X, nm):
                if nm in extra:
                    a, b = extra[nm]
                    return X["det"][T][a] & X["det"][T][b]
                return X["det"][T][nm]

            for nm in names:
                rA = agg([R], T, L, nm, score_mask, [flags_of(R, nm)])
                pA = agg(PERM, T, L, nm, score_mask, [flags_of(X, nm) for X in PERM])
                fA = agg(FLIP, T, L, nm, score_mask, [flags_of(X, nm) for X in FLIP])
                gA = agg(GAUS, T, L, nm, score_mask, [flags_of(X, nm) for X in GAUS])
                row = {"T": T, "L": L, "name": nm, "fam": family(nm)}
                crit = []
                for p, _a, _b in PERIODS:
                    idx = pidx[p]
                    s_ = {}
                    s_["n"] = rA[3][idx].sum()
                    s_["flag"] = rA[1][idx].sum() / s_["n"] if s_["n"] else NAN
                    s_["base"] = rA[2][idx].sum() / s_["n"] if s_["n"] else NAN
                    s_["prec"] = rA[0][idx].sum() / rA[1][idx].sum() if rA[1][idx].sum() else NAN
                    s_["lift"] = lift_of(*rA, idx)
                    s_["plift"] = lift_of(*pA, idx)
                    s_["flift"] = lift_of(*fA, idx)
                    s_["exc"] = s_["lift"] - s_["plift"]
                    G = Bs[p]
                    eb = lift_boot(*rA, G) - lift_boot(*pA, G)
                    s_["boot"] = float(np.mean(np.nan_to_num(eb, nan=-9.0) > 0))
                    row[p] = s_
                    crit.append(s_["exc"] == s_["exc"] and s_["exc"] > 0.15)
                    crit.append(s_["boot"] > 0.90)
                    crit.append(s_["flag"] == s_["flag"] and 0.15 <= s_["flag"] <= 0.50)
                row["flip_all"] = lift_of(*fA, allidx)
                row["gauss_all"] = lift_of(*gA, allidx)
                row["perm_flag"] = pA[1][allidx].sum() / max(1.0, pA[3][allidx].sum())
                row["crit"] = crit
                row["pass"] = L in PASS_LABELS and all(crit)
                results.append(row)

    # ---------------------------------------------------------------- print
    print()
    print("Columns per period: flag%% (real) / lift (real) / PERM lift / EXCESS (real - PERM) / bootstrap share"
          " (draws with excess > 0). After the periods: PERM flag%% (all), FLIP lift and GAUSS lift (all periods).")
    print("Codes after PASS/fail: failed criteria (E excess > 0.15, B bootstrap > 0.90, F flag 15-50%%; d/c/h).")
    for T in TS:
        for L in LABELS:
            print()
            print("=" * 160)
            hdr = "READ TIME %s, LABEL %s" % (hm(T), L)
            if L == "L3q5":
                hdr += " (information only, top 10 rows)"
            print(hdr)
            bl = []
            for p, _a, _b in PERIODS:
                idx = pidx[p]
                y = R["lab"][T][L][idx]
                ok = ~np.isnan(y)
                bl.append("%s base %.3f (n %d)" % (p, y[ok].mean() if ok.sum() else NAN, ok.sum()))
            print("   real: " + ", ".join(bl))
            for nmB, Xs in (("PERM", PERM), ("FLIP", FLIP), ("GAUSS", GAUS)):
                vals = []
                for X in Xs:
                    y = X["lab"][T][L][allidx]
                    vals.append(np.nanmean(y))
                print("   %s base (all periods, per replica): %s" % (nmB, ", ".join("%.3f" % v for v in vals)))
            if L == "L4":
                for nmB, Xs in (("real", [R]), ("PERM", PERM), ("GAUSS", GAUS)):
                    nt = np.concatenate([X["l4n"][T][allidx] for X in Xs]).astype(float)
                    print("   %s: share of score days with a touch after T %.3f, touches per such day %.2f" % (
                        nmB, np.mean(nt > 0), nt[nt > 0].mean() if (nt > 0).any() else NAN))
            ch, ntried = combos_chosen[(T, L)]
            print("   combos kept (dev excess lift, of %d eligible pairs): %s" % (ntried, "; ".join(ch) or "none"))
            rows = [r for r in results if r["T"] == T and r["L"] == L]
            rows.sort(key=lambda r: -(r["dev"]["exc"] if r["dev"]["exc"] == r["dev"]["exc"] else -9))
            if L == "L3q5":
                rows = rows[:10]
            for r in rows:
                parts = []
                for p, _a, _b in PERIODS:
                    s_ = r[p]
                    parts.append("%5.1f %5.2f %5.2f %+5.2f %4.2f" % (100 * s_["flag"], s_["lift"], s_["plift"],
                                                                    s_["exc"], s_["boot"]))
                codes = "".join(c for c, ok in zip(["Ed", "Bd", "Fd", "Ec", "Bc", "Fc", "Eh", "Bh", "Fh"], r["crit"])
                                if not ok)
                print("  %-30s | %s | P%5.1f F%5.2f G%5.2f | %s %s" % (
                    r["name"][:30], " | ".join(parts), 100 * r["perm_flag"], r["flip_all"], r["gauss_all"],
                    "PASS" if r["pass"] else ("info" if L not in PASS_LABELS else "fail"), codes))

    print()
    print("=" * 160)
    print("SUMMARY")
    print("Singles: %d per read time and label; combos: top 3 2-way ANDs per read time and label, chosen on dev."
          % len(SINGLES))
    print("Old live read XONLY (flag dev/check/hold; lift; PERM lift; excess; boot):")
    for r in results:
        if r["name"] == "XONLY" and r["L"] in PASS_LABELS:
            print("  %s %s: flag %.1f/%.1f/%.1f%%, lift %.2f/%.2f/%.2f, PERM %.2f/%.2f/%.2f, excess %+.2f/%+.2f/%+.2f,"
                  " boot %.2f/%.2f/%.2f" % ((hm(r["T"]), r["L"]) + tuple(100 * r[p]["flag"] for p in ("dev", "check",
                                                                                                    "hold"))
                                           + tuple(r[p][k] for k in ("lift", "plift", "exc", "boot")
                                                   for p in ("dev", "check", "hold"))))
    passed = sorted([r for r in results if r["pass"]], key=lambda r: -r["dev"]["exc"])
    print("PASSING (%d):" % len(passed))

    def line(r):
        return ("%s %s %s: excess %+.2f/%+.2f/%+.2f, lift %.2f/%.2f/%.2f, PERM %.2f/%.2f/%.2f, FLIP %.2f/%.2f/%.2f,"
                " boot %.2f/%.2f/%.2f, flag %.1f/%.1f/%.1f%%, GAUSS %.2f" % (
                    (hm(r["T"]), r["L"], r["name"]) + tuple(r[p][k] for k in ("exc", "lift", "plift", "flift",
                                                                               "boot")
                                                            for p in ("dev", "check", "hold"))
                    + tuple(100 * r[p]["flag"] for p in ("dev", "check", "hold")) + (r["gauss_all"],)))
    for r in passed:
        print("  " + line(r))
    rec = []
    for r in passed:
        if len(rec) < 2 and all(r["fam"] != x["fam"] for x in rec):
            rec.append(r)
    print("RECOMMENDATION (dev-chosen, at most 2):")
    if rec:
        for r in rec:
            print("  %s at %s (label %s), dev excess lift %+.2f" % (r["name"], hm(r["T"]), r["L"], r["dev"]["exc"]))
        show = rec
    else:
        print("  none: no detector passes.")
        pool = [r for r in results if r["L"] in PASS_LABELS]
        near = sorted(pool, key=lambda r: (-sum(r["crit"]), -(r["dev"]["exc"] if r["dev"]["exc"] == r["dev"]["exc"]
                                                              else -9)))[:5]
        print("  nearest misses (information only):")
        for r in near:
            print("    %d of 9 criteria: %s" % (sum(r["crit"]), line(r)))
        print("  caution (A1): real lift and PERM flag rate (all periods) of each nearest miss: " + "; ".join(
            "%s %s %s real %.2f/%.2f/%.2f PERM flag %.1f%%" % ((hm(r["T"]), r["L"], r["name"]) + tuple(
                r[p]["lift"] for p in ("dev", "check", "hold")) + (100 * r["perm_flag"],)) for r in near))
        show = []
        for r in sorted(pool, key=lambda r: (-sum(r["crit"]), -(r["dev"]["exc"] if r["dev"]["exc"] == r["dev"]["exc"]
                                                                 else -9))):
            if len(show) < 2 and 0.15 <= r["dev"]["flag"] <= 0.50 and all(r["fam"] != x["fam"] for x in show):
                show.append(r)
        show += [r for r in pool if r["name"] == "XONLY" and r["T"] == 720 and r["L"] == "L3"]
        print("  section E rows (A1, information only): " + "; ".join(
            "%s %s %s" % (hm(r["T"]), r["L"], r["name"]) for r in show))

    print()
    print("E. BB20/2SD bounce move after the touch, real data, in random-walk SD units (sigma_1min x sqrt(h)); "
          "flagged days | unflagged days (mean, touches, days); t of the difference (day means, Welch)")
    MV = bb_moves(real)
    for r in show:
        T = r["T"]
        nm = r["name"]
        if "&" in nm:
            a, b = nm.split("&")
            f = R["det"][T][a] & R["det"][T][b]
        else:
            f = R["det"][T][nm]
        print("  %s %s %s%s" % (hm(T), r["L"], nm, "" if r["pass"] else " (information only)"))
        for p, _a, _b in PERIODS:
            inp = np.zeros(len(real), bool)
            inp[pidx[p]] = True
            outl = []
            for bar in (1, 5):
                for hzn in (15, 30):
                    sel = (MV[:, 2] == bar) & (MV[:, 3] == hzn) & (MV[:, 1] >= T + (5 if bar == 5 else 0)) & inp[
                        MV[:, 0].astype(int)]
                    fl = f[MV[:, 0].astype(int)]
                    a_, b_ = MV[sel & fl], MV[sel & ~fl]
                    outl.append("%dm+%d %+.3f (%d,%d) | %+.3f (%d,%d) t %+.2f" % (
                        bar, hzn, a_[:, 4].mean() if len(a_) else NAN, len(a_), len(np.unique(a_[:, 0])),
                        b_[:, 4].mean() if len(b_) else NAN, len(b_), len(np.unique(b_[:, 0])),
                        welch_days(a_, b_)))
            print("    %-5s %s" % (p, "; ".join(outl)))
    print("Run time %s." % str(dt.datetime.now() - t0).split(".")[0])


if __name__ == "__main__":
    main()
