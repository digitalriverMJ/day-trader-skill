"""DAY LENSES: several mathematical ways of looking at the same window of 1-minute QQQ candles.

Jose, Thu 17 Dec 2026 ~22:20 ET: "the market is numbers and behaviour mathematically, it's a language ... we are
searching patterns in a sea of rough seas and calm and medium markets, maybe something like this might help the
brain see the market from different angles". His picture: a ROUGH sea = highs and lows inside a range, fast
zig-zag, no breakout (choppy); a CALM sea with a current = a smooth one-way move (trend).

Research only: no orders, no broker calls, nothing here changes trader-desk/, a card, a gate or a scheduled task.
This file DESCRIBES windows. It has no pass rule and registers no trial. The `dev` step looks at the development
years 2016-04-01..2021-12-31 ONLY (the dates are cut before any number is computed) and says which lens, if any,
sees the next hour's sea better than plain straightness. Any test on later years needs its own pre-registration.

WINDOWS (New York time, regular session bars only):
  hour windows  H1 09:30-10:29, H2 10:30-11:29, H3 11:30-12:29, H4 12:30-13:29, H5 13:30-14:29, H6 14:30-15:29.
                A window is written only when it holds at least MIN_BARS bars (early closes lose the late windows).
  day card      m1030_lens_* = the lenses on 09:30-10:29 (known at 10:30:00).
                eod_lens_*   = the lenses on the whole session 09:30-15:59: HINDSIGHT, description only, never a filter.
  rod_lens_*   = the lenses on the REST of the day 10:30-15:59: HINDSIGHT, a target that does not overlap the
                 09:30-10:29 window (eod_label does overlap it), description and scoring only.

THE LENSES (each one is scale free: it does not care about the price level or the size of the move)
  er        STRAIGHTNESS (Kaufman efficiency ratio) = |last close - first close| / sum of |1-minute close changes|.
            1 = a straight line, 0 = ended where it started. Rough sea = LOW.
  chop      CHOPPINESS INDEX = 100 x log10(sum of 1-minute true ranges / (window high - window low)) / log10(n),
            n = bars in the window; true range of a bar = max(high, previous close) - min(low, previous close), the
            first bar of the window uses its own high - low. About 100 = the bars keep covering the same ground,
            low = each bar adds new ground. Rough sea = HIGH.
  hurst     HURST EXPONENT by DFA-1 (detrended fluctuation analysis, linear detrending) of the 1-minute log returns.
            Returns r = log(c_i / c_{i-1}), the first one from the window's first open (n bars -> n returns).
            Profile y = cumsum(r - mean r); box sizes s = 4, 5, 6, 8, 10, 12, 15 for a 60-bar window (in general
            about 8 log-spaced sizes from 4 to n/4); boxes cut from the start AND from the end; F(s) = root mean of
            the boxes' residual variance after a straight-line fit; H = slope of log F(s) on log s.
            0.5 = random walk in theory, above = persistent (moves keep going), below = anti-persistent (zig-zag).
            At 60 points DFA reads a random walk HIGHER than 0.5 (bias); `check` prints the simulated value, so
            read H against that number, not against 0.5. The mean return is removed, so a steady drift alone does
            not raise H: it measures the TEXTURE of the path. Rough sea = LOW.
  wave_fast, wave_swell
            WAVE SIZES from the Haar MODWT (maximal overlap discrete wavelet transform, circular, exact energy split)
            of the same log returns. Level j looks at changes over blocks of tau_j = 2^(j-1) minutes (one block
            against the next). J = the largest j with 2^j <= n (5 for 60 bars). Shares of sum(r^2):
            wave_fast  = levels with tau <= 4 minutes (tau 1, 2, 4): small fast waves. Rough sea = HIGH.
            wave_swell = levels with tau >= 16 minutes plus the smooth part V_J (holds the drift): the long swell.
            Rough sea = LOW.
  four_fast, four_swell
            The plain FOURIER version: periodogram of the same returns (zero frequency kept, so the drift counts as
            swell), Parseval shares of sum(r^2). four_fast = periods <= 4 minutes (k >= n/4); four_swell = periods
            >= 16 minutes or the zero frequency (k <= n/16). Rough = fast HIGH / swell LOW.
  pent      PERMUTATION ENTROPY of order 3 of the 1-minute closes (Bandt-Pompe): the 6 possible up/down orderings
            of 3 closes in a row, Shannon entropy of their frequencies / log(6), 0..1. Triplets with a tie (two equal
            closes) are LEFT OUT (ties are frequent at one-cent prices in 2016 and would read as fake order).
            1 = every ordering equally likely; a random walk reads about 0.97 (straight orderings are twice as likely
            as the others), a trend reads lower. Rough sea = HIGH.

  Also on each row: n (bars), open (first bar open), close (last bar close), high, low, net = close - open,
  net_pct = net / open x 100, range = high - low, range_pct = range / open x 100.

OUTPUTS (outside git, numbers never in git):
  trader/research/hour_lenses.csv   date, src, win (0930 ...), win_idx 1..6, n, open, close, high, low, net, net_pct,
                                    range, range_pct, er, chop, hurst, wave_fast, wave_swell, four_fast, four_swell,
                                    pent. Joins day_cards.csv on date.
  trader/research/day_lenses.csv    date, src, m1030_lens_<x> for every column above from n on, eod_lens_<x> the same
                                    on the whole session, rod_lens_<x> on 10:30-15:59 (both hindsight).
  trader/research/lenses_dev_out.txt  the dev-only skill tables (written by `dev`).
  trader/research/lenses_check_out.txt  hand days and simulated random walks (written by `check`).

DATA (read only): day_cards.research_days(): run_batch88.load() (RESEARCH_DATA QQQ-1min-YYYY.json files and the
  2026 extension file) and, after the last research day, the desk's SIP cache trader/desk/cache/60/QQQ.

Usage:
  RESEARCH_DATA=<dir> python3 -I research/day_lenses.py build     full rebuild 2016-04-01..last day
  python3 -I research/day_lenses.py --update                       append desk-cache days after the CSVs' last day
  RESEARCH_DATA=<dir> python3 -I research/day_lenses.py check     hand days (15, 16, 17 Dec 2026) + random walks
  python3 -I research/day_lenses.py dev                            dev-only (2016-04-01..2021-12-31) skill study
Library: window_lenses(bars) -> dict; load_rows(path) -> list of dict.
"""
import csv
import datetime as dt
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(REPO, "trader-desk"))
OUT = os.path.join(REPO, "trader", "research")
HOUR_CSV = os.path.join(OUT, "hour_lenses.csv")
DAY_CSV = os.path.join(OUT, "day_lenses.csv")
DEV_OUT = os.path.join(OUT, "lenses_dev_out.txt")
CHECK_OUT = os.path.join(OUT, "lenses_check_out.txt")
CARDS_CSV = os.path.join(OUT, "day_cards.csv")

FIRST_DAY = dt.date(2016, 4, 1)
DEV_FROM, DEV_TO = dt.date(2016, 4, 1), dt.date(2021, 12, 31)
MIN_BARS = 50
WINDOWS = [(570 + 60 * i, 630 + 60 * i) for i in range(6)]       # minute-of-day [start, end)
WIN_NAME = ["%02d%02d" % (a // 60, a % 60) for a, _b in WINDOWS]
LENS = ["er", "chop", "hurst", "wave_fast", "wave_swell", "four_fast", "four_swell", "pent"]
BASIC = ["n", "open", "close", "high", "low", "net", "net_pct", "range", "range_pct"]
# +1: a HIGH value reads ROUGH (choppy); -1: a LOW value reads rough. Fixed by the definitions above, not by data.
ROUGH_SIGN = {"er": -1, "chop": 1, "hurst": -1, "wave_fast": 1, "wave_swell": -1, "four_fast": 1, "four_swell": -1,
              "pent": 1}
HOUR_COLS = ["date", "src", "win", "win_idx"] + BASIC + LENS
DAY_COLS = ["date", "src"] + [p + c for p in ("m1030_lens_", "eod_lens_", "rod_lens_") for c in BASIC + LENS]


# ---------------------------------------------------------------- the lenses


def efficiency(c):
    d = np.abs(np.diff(c)).sum()
    return float(abs(c[-1] - c[0]) / d) if d > 0 else 0.0


def choppiness(h, lo, c):
    n = len(c)
    pc = np.concatenate([[np.nan], c[:-1]])
    hi = np.where(np.isnan(pc), h, np.maximum(h, pc))
    lw = np.where(np.isnan(pc), lo, np.minimum(lo, pc))
    tr = (hi - lw).sum()
    rng = h.max() - lo.min()
    if rng <= 0 or tr <= 0 or n < 2:
        return float("nan")
    return float(100.0 * math.log10(tr / rng) / math.log10(n))


def dfa_sizes(n):
    if n == 60:
        return [4, 5, 6, 8, 10, 12, 15]
    top = max(5, n // 4)
    s = sorted(set(int(round(x)) for x in np.logspace(math.log10(4), math.log10(top), 8)))
    return [x for x in s if x >= 4]


def hurst_dfa(r):
    n = len(r)
    if n < 20 or np.all(r == r[0]):
        return float("nan")
    y = np.cumsum(r - r.mean())
    xs, fs = [], []
    for s in dfa_sizes(n):
        m = n // s
        if m < 2:
            continue
        segs = np.vstack([y[:m * s].reshape(m, s), y[n - m * s:].reshape(m, s)])
        t = np.arange(s, dtype=float)
        A = np.vstack([t, np.ones(s)]).T
        P = A @ np.linalg.pinv(A)                       # projection on a straight line
        res = segs - segs @ P.T
        f = math.sqrt((res ** 2).mean())
        if f > 0:
            xs.append(math.log(s))
            fs.append(math.log(f))
    if len(xs) < 3:
        return float("nan")
    return float(np.polyfit(xs, fs, 1)[0])


def modwt_shares(r):
    """(fast, swell): Haar MODWT energy shares, fast = tau <= 4 min, swell = tau >= 16 min plus the smooth V_J."""
    n = len(r)
    tot = float((r ** 2).sum())
    if tot <= 0:
        return float("nan"), float("nan")
    J = int(math.floor(math.log2(n)))
    v = r.astype(float)
    fast = swell = 0.0
    for j in range(1, J + 1):
        lag = 2 ** (j - 1)
        vs = np.roll(v, lag)
        w = 0.5 * (v - vs)
        v = 0.5 * (v + vs)
        e = float((w ** 2).sum())
        if lag <= 4:
            fast += e
        if lag >= 16:
            swell += e
    swell += float((v ** 2).sum())
    return fast / tot, swell / tot


def fourier_shares(r):
    n = len(r)
    X = np.fft.fft(r)
    p = np.abs(X) ** 2 / n                          # sum(p) == sum(r^2) (Parseval)
    tot = p.sum()
    if tot <= 0:
        return float("nan"), float("nan")
    k = np.arange(n)
    kk = np.minimum(k, n - k)                       # |frequency| index
    fast = p[kk >= n / 4.0].sum() / tot             # periods n/kk <= 4 minutes
    swell = p[kk <= n / 16.0].sum() / tot           # periods >= 16 minutes or zero frequency
    return float(fast), float(swell)


def perm_entropy3(c):
    a, b, d = c[:-2], c[1:-1], c[2:]
    ok = (a != b) & (b != d) & (a != d)
    if ok.sum() < 10:
        return float("nan")
    a, b, d = a[ok], b[ok], d[ok]
    code = (a < b).astype(int) * 4 + (b < d).astype(int) * 2 + (a < d).astype(int)
    cnt = np.bincount(code, minlength=8).astype(float)
    p = cnt[cnt > 0] / cnt.sum()
    return float(-(p * np.log(p)).sum() / math.log(6))


def lenses_arrays(o0, h, lo, c):
    """All lenses from arrays (first open, highs, lows, closes)."""
    px = np.concatenate([[o0], c])
    r = np.diff(np.log(px))
    wf, ws = modwt_shares(r)
    ff, fsw = fourier_shares(r)
    return {"er": efficiency(c), "chop": choppiness(h, lo, c), "hurst": hurst_dfa(r), "wave_fast": wf,
            "wave_swell": ws, "four_fast": ff, "four_swell": fsw, "pent": perm_entropy3(c)}


def window_lenses(bars):
    o = np.array([b["o"] for b in bars], float)
    h = np.array([b["h"] for b in bars], float)
    lo = np.array([b["l"] for b in bars], float)
    c = np.array([b["c"] for b in bars], float)
    out = {"n": len(bars), "open": o[0], "close": c[-1], "high": h.max(), "low": lo.min(), "net": c[-1] - o[0],
           "net_pct": (c[-1] / o[0] - 1) * 100, "range": h.max() - lo.min(),
           "range_pct": (h.max() - lo.min()) / o[0] * 100}
    out.update(lenses_arrays(o[0], h, lo, c))
    return out


# ---------------------------------------------------------------- rows


def day_rows(d, bars, src):
    hrs = []
    for i, (a, b) in enumerate(WINDOWS):
        w = [x for x in bars if a <= x["m"] < b]
        if len(w) >= MIN_BARS:
            r = {"date": d.isoformat(), "src": src, "win": WIN_NAME[i], "win_idx": i + 1}
            r.update(window_lenses(w))
            hrs.append(r)
    day = {"date": d.isoformat(), "src": src}
    w = [x for x in bars if 570 <= x["m"] < 630]
    if len(w) >= MIN_BARS:
        for k, v in window_lenses(w).items():
            day["m1030_lens_" + k] = v
    if len(bars) >= 2 * MIN_BARS:
        for k, v in window_lenses(bars).items():
            day["eod_lens_" + k] = v
    w = [x for x in bars if x["m"] >= 630]
    if len(w) >= 2 * MIN_BARS:
        for k, v in window_lenses(w).items():
            day["rod_lens_" + k] = v
    return hrs, day


def fmt(v):
    if v is None:
        return ""
    if isinstance(v, float):
        return "" if math.isnan(v) else "%.6f" % v
    return str(v)


def write(path, cols, rows, mode="w"):
    os.makedirs(OUT, exist_ok=True)
    with open(path, mode, newline="") as f:
        w = csv.writer(f)
        if mode == "w":
            w.writerow(cols)
        for r in rows:
            w.writerow([fmt(r.get(c)) for c in cols])


def load_rows(path):
    out = []
    with open(path) as f:
        for r in csv.DictReader(f):
            x = {}
            for k, v in r.items():
                if k in ("date", "src", "win"):
                    x[k] = v
                elif v == "":
                    x[k] = None
                else:
                    x[k] = float(v)
            out.append(x)
    return out


def build():
    import day_cards
    days, src = day_cards.research_days()
    H, D = [], []
    for d in sorted(days):
        if d < FIRST_DAY or not days[d]:
            continue
        hrs, day = day_rows(d, days[d], src[d])
        H += hrs
        D.append(day)
    write(HOUR_CSV, HOUR_COLS, H)
    write(DAY_CSV, DAY_COLS, D)
    print("day_lenses build: %d days (%s..%s), %d hour windows -> %s, %s"
          % (len(D), D[0]["date"], D[-1]["date"], len(H), HOUR_CSV, DAY_CSV))


def update():
    import chop_scoreboard as cs
    if not (os.path.exists(DAY_CSV) and os.path.exists(HOUR_CSV)):
        raise SystemExit("no %s yet: run build first" % DAY_CSV)
    last = dt.date.fromisoformat(load_rows(DAY_CSV)[-1]["date"])
    cdays = cs.cache_days()
    new = sorted(d for d in cdays if d > last and cdays[d])
    if not new:
        print("day_lenses update: nothing new after %s" % last)
        return
    H, D = [], []
    for d in new:
        hrs, day = day_rows(d, cdays[d], "desk_cache")
        H += hrs
        D.append(day)
    write(HOUR_CSV, HOUR_COLS, H, mode="a")
    write(DAY_CSV, DAY_COLS, D, mode="a")
    print("day_lenses update: added %s" % ", ".join(r["date"] for r in D))


# ---------------------------------------------------------------- check: hand days and random walks


def sim_path(kind, n, rng, sub=10, p0=300.0, sig=0.0005, tick=None):
    """One simulated window: n 1-minute bars, each from `sub` sub-steps. kind: rw, trend, revert."""
    m = n * sub
    e = rng.standard_normal(m) * sig / math.sqrt(sub)
    if kind == "rw":
        lp = np.log(p0) + np.cumsum(e)
    elif kind == "trend":                            # drift of 0.5 sigma a minute
        lp = np.log(p0) + np.cumsum(e + 0.5 * sig / sub)
    else:                                            # revert: Ornstein-Uhlenbeck pulled back to p0, half-life ~3 min
        k = 1 - 0.5 ** (1.0 / (3 * sub))
        lp = np.empty(m)
        x = 0.0
        for i in range(m):
            x = x - k * x + e[i]
            lp[i] = x
        lp = np.log(p0) + lp
    p = np.exp(np.concatenate([[np.log(p0)], lp]))
    if tick:
        p = np.round(p / tick) * tick
    o = p[0:m:sub]
    c = p[sub::sub]
    seg = np.concatenate([p[:-1].reshape(n, sub), p[sub::sub].reshape(n, 1)], axis=1)
    return o[0], seg.max(axis=1), seg.min(axis=1), c


def sim_table(n, reps, seed, tick=None, sig=0.0005, p0=300.0):
    rng = np.random.default_rng(seed)
    out = {}
    for kind in ("rw", "trend", "revert"):
        vals = {k: [] for k in LENS}
        for _ in range(reps):
            L = lenses_arrays(*sim_path(kind, n, rng, tick=tick, sig=sig, p0=p0))
            for k in LENS:
                vals[k].append(L[k])
        out[kind] = {k: (float(np.nanmean(v)), float(np.nanstd(v)), float(np.nanpercentile(v, 5)),
                         float(np.nanpercentile(v, 95))) for k, v in vals.items()}
    return out


def check():
    import day_cards
    days, src = day_cards.research_days()
    lines = []
    P = lines.append
    P("DAY LENSES check (research only). Written %s." % dt.datetime.now().strftime("%Y-%m-%d %H:%M"))
    P("")
    P("1) Simulated windows, 60 one-minute bars (10 sub-steps a bar for highs and lows), 4,000 each.")
    P("   rw = random walk; trend = random walk + drift 0.5 sigma a minute; revert = pulled back to a level")
    P("   (Ornstein-Uhlenbeck, half-life about 3 minutes) = a rough sea in a box.")
    for label, kw in (("continuous prices", {}),
                      ("prices rounded to 1 cent, QQQ ~105, sigma 0.05% a minute (2016-like ties)",
                       {"tick": 0.01, "p0": 105.0})):
        T = sim_table(60, 4000, 7, **kw)
        P("   %s: mean (sd) [5%%..95%%]" % label)
        P("   %-11s %-30s %-30s %-30s" % ("lens", "rw", "trend", "revert"))
        for k in LENS:
            P("   %-11s %s" % (k, " ".join("%-30s" % ("%.3f (%.3f) [%.3f..%.3f]" % T[x][k]) for x in
                                          ("rw", "trend", "revert"))))
        P("")
    T390 = sim_table(390, 1000, 8)
    P("   Whole-session length (390 bars), random walk only, continuous: "
      + ", ".join("%s %.3f (%.3f)" % (k, T390["rw"][k][0], T390["rw"][k][1]) for k in LENS))
    P("")
    P("   HURST BIAS: DFA-1 on 60 returns reads a pure random walk at the rw mean above, not 0.5. Read a real")
    P("   window's hurst against that number: below it = more zig-zag than chance, above it = more persistent.")
    P("")
    # dev distribution of each lens at H1 for percentiles
    hrows = load_rows(HOUR_CSV) if os.path.exists(HOUR_CSV) else []
    dev = {k: np.array([r[k] for r in hrows if r["win_idx"] == 1 and r[k] is not None and
                        DEV_FROM <= dt.date.fromisoformat(r["date"]) <= DEV_TO]) for k in LENS}
    P("2) Hand days: 09:30-10:29 and the whole session. pct = percentile of the 09:30-10:29 value among dev")
    P("   (2016-04-01..2021-12-31) 09:30-10:29 windows; rough? = which side of the dev median it sits on,")
    P("   read in the lens's own rough direction.")
    for ds in ("2026-12-15", "2026-12-16", "2026-12-17"):
        d = dt.date.fromisoformat(ds)
        if d not in days:
            P("   %s: no bars" % ds)
            continue
        b = days[d]
        m = window_lenses([x for x in b if 570 <= x["m"] < 630])
        e = window_lenses(b)
        P("   %s (%s) 09:30-10:29: net %+.2f range %.2f | whole day: net %+.2f range %.2f"
          % (ds, src[d], m["net"], m["range"], e["net"], e["range"]))
        for k in LENS:
            pct = float((dev[k] < m[k]).mean() * 100) if len(dev[k]) else float("nan")
            side = (m[k] - float(np.median(dev[k]))) * ROUGH_SIGN[k] if len(dev[k]) else float("nan")
            P("      %-11s 10:30 %.3f (pct %4.1f, %s)   whole day %.3f"
              % (k, m[k], pct, "rough side" if side > 0 else "calm side", e[k]))
    P("")
    txt = "\n".join(lines)
    print(txt)
    with open(CHECK_OUT, "w") as f:
        f.write(txt + "\n")


# ---------------------------------------------------------------- dev: which lens sees the next hour


def ranks(x):
    """Average ranks scaled to 0..1 (ties share the mean rank)."""
    x = np.asarray(x, float)
    o = np.argsort(x, kind="stable")
    r = np.empty(len(x))
    r[o] = np.arange(len(x))
    xs = x[o]
    i = 0
    while i < len(x):
        j = i
        while j + 1 < len(x) and xs[j + 1] == xs[i]:
            j += 1
        if j > i:
            r[o[i:j + 1]] = (i + j) / 2.0
        i = j + 1
    return r / max(1, len(x) - 1)


def spearman(a, b):
    ra, rb = ranks(a), ranks(b)
    return float(np.corrcoef(ra, rb)[0, 1])


def resid(y, x):
    X = np.vstack([x, np.ones(len(x))]).T
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    return y - X @ beta


def terc(x):
    q1, q2 = np.quantile(x, [1 / 3, 2 / 3])
    return np.where(x <= q1, 0, np.where(x <= q2, 1, 2))


def auc(score, label):
    """P(score of a positive > score of a negative), ties half."""
    r = ranks(score) * (len(score) - 1) + 1
    npos = label.sum()
    nneg = len(label) - npos
    if npos == 0 or nneg == 0:
        return float("nan")
    return float((r[label == 1].sum() - npos * (npos + 1) / 2) / (npos * nneg))


def dev_data():
    rows = [r for r in load_rows(HOUR_CSV) if DEV_FROM <= dt.date.fromisoformat(r["date"]) <= DEV_TO]
    assert all(dt.date.fromisoformat(r["date"]) <= DEV_TO for r in rows)
    by = {}
    for r in rows:
        by.setdefault(r["date"], {})[int(r["win_idx"])] = r
    return rows, by


def dev():
    rows, by = dev_data()
    L = []
    P = L.append
    P("DAY LENSES, dev-only skill study (research/day_lenses.py dev). Written %s."
      % dt.datetime.now().strftime("%Y-%m-%d %H:%M"))
    P("Data: trader/research/hour_lenses.csv, dates %s..%s ONLY (dev). No 2022-2026 row is read: the rows are cut"
      % (DEV_FROM, DEV_TO))
    P("by date before any number is computed. Descriptive; no pass rule; no trial registered.")
    P("")
    er_all = np.array([r["er"] for r in rows])
    cut = float(np.quantile(er_all, 1 / 3))
    P("Target: the NEXT hour window's straightness ER. 'Rough next hour' = next ER in the bottom third of ALL dev")
    P("hour windows (H1..H6 pooled): ER <= %.4f. Dev days %d, dev hour windows %d." % (cut, len(by), len(rows)))
    P("Rough direction of each lens is fixed by its definition (ROUGH_SIGN), not chosen from the data:")
    P("  " + ", ".join("%s %s" % (k, "high=rough" if s > 0 else "low=rough") for k, s in ROUGH_SIGN.items()))
    P("rho = Spearman of the lens (oriented so + = 'reads calm') with next-hour ER: + means the lens sees it.")
    P("P(rough|R) / P(rough|C) = share of rough next hours when the lens is in its roughest / calmest third")
    P("(thirds cut within that hour on dev). spread = R - C (bigger = sharper). ER row = the plain baseline.")
    P("")
    pairs = []          # (k, date, lens dict now, next er)
    for d, w in sorted(by.items()):
        for k in range(1, 6):
            if k in w and k + 1 in w:
                pairs.append((k, d, w[k], w[k + 1]["er"]))
    stats = {}
    for k in range(1, 6):
        sub = [p for p in pairs if p[0] == k]
        nxt = np.array([p[3] for p in sub])
        rough = (nxt <= cut).astype(int)
        P("H%d %s -> H%d %s: %d day pairs, base P(rough next) %.3f"
          % (k, WIN_NAME[k - 1], k + 1, WIN_NAME[k], len(sub), rough.mean()))
        P("   %-11s %7s %9s %9s %8s | %9s %10s" % ("lens", "rho", "P(r|R)", "P(r|C)", "spread", "partial", "dbl-spread"))
        er_now = np.array([p[2]["er"] for p in sub])
        for lens in LENS:
            x = np.array([np.nan if p[2][lens] is None else p[2][lens] for p in sub])
            ok = ~np.isnan(x)
            calm = -ROUGH_SIGN[lens] * x[ok]
            rho = spearman(calm, nxt[ok])
            t = terc(calm)
            pr, pc = rough[ok][t == 0].mean(), rough[ok][t == 2].mean()
            # beyond plain ER: partial Spearman given current ER, and the spread inside current-ER thirds
            if lens == "er":
                part, dbl = float("nan"), float("nan")
            else:
                re = ranks(er_now[ok])
                part = float(np.corrcoef(resid(ranks(calm), re), resid(ranks(nxt[ok]), re))[0, 1])
                te = terc(er_now[ok])
                sp = []
                for g in range(3):
                    m = te == g
                    tt = terc(calm[m])
                    sp.append(rough[ok][m][tt == 0].mean() - rough[ok][m][tt == 2].mean())
                dbl = float(np.mean(sp))
            stats[(k, lens)] = (rho, pr, pc, pr - pc, part, dbl)
            P("   %-11s %+7.3f %9.3f %9.3f %+8.3f | %+9.3f %+10.3f" % (lens, rho, pr, pc, pr - pc, part, dbl))
        P("")
    P("partial = Spearman partial correlation of the lens with next ER after removing current ER (ranks within the")
    P("hour). dbl-spread = inside each third of current ER, P(rough next | lens roughest third) - P(.. | calmest")
    P("third), averaged over the three ER thirds: what the lens adds when plain straightness is already known.")
    P("")
    # pooled over H1..H5 with within-hour ranks, day-clustered bootstrap
    P("POOLED H1..H5 (ranks taken within each hour, then pooled), with a day-clustered bootstrap (1,000 resamples of")
    P("days, seed 1): rho and partial with 95% intervals; and the two halves of dev (2016-04..2018 / 2019..2021).")
    dates = sorted(set(p[1] for p in pairs))
    di = {d: i for i, d in enumerate(dates)}
    cols = {lens: np.full(len(pairs), np.nan) for lens in LENS}
    nxt_r = np.full(len(pairs), np.nan)
    hr = np.array([p[0] for p in pairs])
    dix = np.array([di[p[1]] for p in pairs])
    yr = np.array([int(p[1][:4]) for p in pairs])
    for k in range(1, 6):
        idx = np.where(hr == k)[0]
        nxt_r[idx] = ranks(np.array([pairs[i][3] for i in idx]))
        for lens in LENS:
            v = np.array([np.nan if pairs[i][2][lens] is None else -ROUGH_SIGN[lens] * pairs[i][2][lens]
                          for i in idx])
            okk = ~np.isnan(v)
            rr = np.full(len(idx), np.nan)
            rr[okk] = ranks(v[okk])
            cols[lens][idx] = rr
    rough_all = np.array([1 if p[3] <= cut else 0 for p in pairs])

    def pooled(sel, lens):
        x, y, e = cols[lens][sel], nxt_r[sel], cols["er"][sel]
        ok = ~np.isnan(x)
        x, y, e = x[ok], y[ok], e[ok]
        rho = float(np.corrcoef(x, y)[0, 1])
        if lens == "er":
            return rho, float("nan")
        return rho, float(np.corrcoef(resid(x, e), resid(y, e))[0, 1])

    rng = np.random.default_rng(1)
    B = 1000
    groups = [np.where(dix == i)[0] for i in range(len(dates))]
    boots = {lens: [] for lens in LENS}
    for _ in range(B):
        pick = rng.integers(0, len(dates), len(dates))
        sel = np.concatenate([groups[i] for i in pick])
        for lens in LENS:
            boots[lens].append(pooled(sel, lens))
    allsel = np.arange(len(pairs))
    h1 = np.where(yr <= 2018)[0]
    h2 = np.where(yr >= 2019)[0]
    P("   %-11s %22s %22s %16s %16s" % ("lens", "rho [95%]", "partial [95%]", "rho 16-18/19-21", "part 16-18/19-21"))
    pooled_res = {}
    for lens in LENS:
        rho, part = pooled(allsel, lens)
        b = np.array(boots[lens])
        ci_r = np.percentile(b[:, 0], [2.5, 97.5])
        ci_p = np.percentile(b[:, 1], [2.5, 97.5]) if lens != "er" else (float("nan"), float("nan"))
        a1, p1 = pooled(h1, lens)
        a2, p2 = pooled(h2, lens)
        pooled_res[lens] = (rho, part, ci_p)
        P("   %-11s %+.3f [%+.3f,%+.3f] %+.3f [%+.3f,%+.3f] %+.3f / %+.3f  %+.3f / %+.3f"
          % (lens, rho, ci_r[0], ci_r[1], part, ci_p[0], ci_p[1], a1, a2, p1, p2))
    P("")
    # rough next hour: pooled thirds, single and double sort
    P("POOLED rough-next-hour shares (thirds within hour): P(r|R), P(r|C), spread; dbl-spread inside ER thirds.")
    for lens in LENS:
        x = cols[lens]
        ok = ~np.isnan(x)
        t = np.where(x < 1 / 3, 0, np.where(x < 2 / 3, 1, 2))     # ranks are 0..1 within hour; calm = high
        pr = rough_all[ok & (t == 0)].mean()
        pc = rough_all[ok & (t == 2)].mean()
        if lens == "er":
            dbl = float("nan")
        else:
            te = np.where(cols["er"] < 1 / 3, 0, np.where(cols["er"] < 2 / 3, 1, 2))
            sp = []
            for g in range(3):
                for k in range(1, 6):
                    m = ok & (te == g) & (hr == k)
                    tt = terc(x[m])
                    sp.append(rough_all[m][tt == 0].mean() - rough_all[m][tt == 2].mean())
            dbl = float(np.mean(sp))
        P("   %-11s %.3f %.3f %+.3f   dbl %+.3f" % (lens, pr, pc, pr - pc, dbl))
    P("")
    # all lenses together: increment in explained rank variance
    P("ALL TOGETHER (pooled ranks): R^2 of next-hour ER rank on current ER rank alone, then with each lens added,")
    P("then with every lens added (ordinary least squares on ranks, in-sample, dev only).")
    base_ok = ~np.isnan(nxt_r)

    def r2(cs):
        m = base_ok.copy()
        for c in cs:
            m &= ~np.isnan(cols[c])
        X = np.vstack([cols[c][m] for c in cs] + [np.ones(m.sum())]).T
        y = nxt_r[m]
        beta, *_ = np.linalg.lstsq(X, y, rcond=None)
        e = y - X @ beta
        return 1 - e.var() / y.var(), int(m.sum())
    r0, n0 = r2(["er"])
    P("   ER alone: R^2 %.4f (n %d)" % (r0, n0))
    for lens in LENS[1:]:
        r1, n1 = r2(["er", lens])
        P("   ER + %-10s R^2 %.4f (+%.4f)" % (lens, r1, r1 - r0))
    ra, na = r2(LENS)
    P("   ER + all lenses R^2 %.4f (+%.4f), n %d" % (ra, ra - r0, na))
    P("")
    # overlap between lenses
    P("OVERLAP: Spearman between lenses (oriented: + = both read calm), every dev hour window H1..H6, ranks pooled.")
    M = {lens: [] for lens in LENS}
    for r in rows:
        if all(r[lens] is not None for lens in LENS):
            for lens in LENS:
                M[lens].append(-ROUGH_SIGN[lens] * r[lens])
    P("   %-11s " % "" + " ".join("%10s" % x for x in LENS))
    for a in LENS:
        P("   %-11s " % a + " ".join("%+10.3f" % spearman(np.array(M[a]), np.array(M[b])) for b in LENS))
    P("")
    # day label at 10:30
    P("EACH LENS AT 10:30 (09:30-10:29) vs THE DAY'S eod_label (hindsight label from day_cards.csv), dev days only.")
    import day_cards
    cards = {r["date"]: r for r in day_cards.load_cards(CARDS_CSV)
             if DEV_FROM <= dt.date.fromisoformat(r["date"]) <= DEV_TO}
    D = [(by[d][1], cards[d]["eod_label"]) for d in sorted(by) if 1 in by[d] and d in cards and cards[d]["eod_label"]]
    lab = np.array([x[1] for x in D])
    P("   %d days: CHOP %.3f, TREND %.3f, MIXED %.3f" % (len(D), (lab == "CHOP").mean(), (lab == "TREND").mean(),
                                                         (lab == "MIXED").mean()))
    P("   AUC-CHOP = P(a CHOP day reads rougher than a non-CHOP day); AUC-TREND = P(a TREND day reads calmer than a")
    P("   non-TREND day); 0.5 = no skill. Thirds: share CHOP / TREND when the lens is roughest vs calmest third.")
    P("   'part' = AUC inside current-ER thirds (averaged): what the lens adds on top of 10:30 straightness.")
    P("   %-11s %8s %9s %21s %21s %10s %10s" % ("lens", "AUC-CHOP", "AUC-TREND", "CHOP rough/calm",
                                                   "TREND rough/calm", "part-CHOP", "part-TRND"))
    er10 = np.array([x[0]["er"] for x in D])
    te10 = terc(er10)
    for lens in LENS:
        v = np.array([np.nan if x[0][lens] is None else -ROUGH_SIGN[lens] * x[0][lens] for x in D])
        ok = ~np.isnan(v)
        ch = (lab[ok] == "CHOP").astype(int)
        tr = (lab[ok] == "TREND").astype(int)
        a_c = auc(-v[ok], ch)
        a_t = auc(v[ok], tr)
        t = terc(v[ok])
        pcs = []
        pts = []
        for g in range(3):
            m = te10[ok] == g
            pcs.append(auc(-v[ok][m], ch[m]))
            pts.append(auc(v[ok][m], tr[m]))
        P("   %-11s %8.3f %9.3f %10.3f/%-10.3f %10.3f/%-10.3f %10s %10s"
          % (lens, a_c, a_t, ch[t == 0].mean(), ch[t == 2].mean(), tr[t == 0].mean(), tr[t == 2].mean(),
             "-" if lens == "er" else "%.3f" % np.mean(pcs), "-" if lens == "er" else "%.3f" % np.mean(pts)))
    P("   Day bootstrap (300, seed 3) 95% intervals of part-CHOP / part-TRND:")
    rng3 = np.random.default_rng(3)
    boots3 = [rng3.integers(0, len(D), len(D)) for _ in range(300)]

    def fauc(s, y):
        r = np.argsort(np.argsort(s, kind="stable"), kind="stable") + 1.0
        npos = y.sum()
        nneg = len(y) - npos
        return (r[y == 1].sum() - npos * (npos + 1) / 2) / (npos * nneg) if npos and nneg else np.nan
    for lens in LENS[1:]:
        v = np.array([np.nan if x[0][lens] is None else -ROUGH_SIGN[lens] * x[0][lens] for x in D])
        ch_all = (lab == "CHOP").astype(int)
        tr_all = (lab == "TREND").astype(int)
        bc, bt = [], []
        for b in boots3:
            vb, cb, tb, eb = v[b], ch_all[b], tr_all[b], er10[b]
            ok = ~np.isnan(vb)
            te = terc(eb[ok])
            bc.append(np.nanmean([fauc(-vb[ok][te == g], cb[ok][te == g]) for g in range(3)]))
            bt.append(np.nanmean([fauc(vb[ok][te == g], tb[ok][te == g]) for g in range(3)]))
        P("   %-11s part-CHOP [%.3f, %.3f]  part-TRND [%.3f, %.3f]"
          % (lens, *np.percentile(bc, [2.5, 97.5]), *np.percentile(bt, [2.5, 97.5])))
    P("   NOTE: eod_label is computed on the whole session, which CONTAINS the 09:30-10:29 window (a smooth first")
    P("   hour builds the day's body), so part of every AUC above is overlap, not foresight. The next section")
    P("   uses the rest of the day only.")
    P("")
    # 10:30 lenses vs the REST of the day (10:30-15:59), a target with no overlap with the 09:30-10:29 window
    P("EACH LENS AT 10:30 vs THE REST OF THE DAY's straightness (rod_lens_er, 10:30-15:59, hindsight; no overlap with")
    P("the 09:30-10:29 window, unlike eod_label). 'Rough rest of day' = rod ER in the bottom third of dev days.")
    P("rho / partial (given 10:30 ER) with a day bootstrap (1,000, seed 2) 95% interval; halves 2016-18 / 2019-21;")
    P("P(rough rest|R) / P(..|C) = roughest vs calmest third of the lens; dbl = the same inside 10:30-ER thirds.")
    drows = [r for r in load_rows(DAY_CSV) if DEV_FROM <= dt.date.fromisoformat(r["date"]) <= DEV_TO
             and r.get("rod_lens_er") is not None and r.get("m1030_lens_er") is not None]
    rod = np.array([r["rod_lens_er"] for r in drows])
    rcut = float(np.quantile(rod, 1 / 3))
    rrough = (rod <= rcut).astype(int)
    e10 = np.array([r["m1030_lens_er"] for r in drows])
    dyr = np.array([int(r["date"][:4]) for r in drows])
    P("   %d dev days, rough cut rod ER <= %.4f" % (len(drows), rcut))
    P("   %-11s %22s %22s %16s %16s %13s %7s" % ("lens", "rho [95%]", "partial [95%]", "rho 16-18/19-21",
                                                 "part 16-18/19-21", "P(r|R)/P(r|C)", "dbl"))
    rng2 = np.random.default_rng(2)
    bidx = [rng2.integers(0, len(drows), len(drows)) for _ in range(1000)]

    def rp(x, y, e):
        rho = spearman(x, y)
        if e is None:
            return rho, float("nan")
        re = ranks(e)
        return rho, float(np.corrcoef(resid(ranks(x), re), resid(ranks(y), re))[0, 1])
    for lens in LENS:
        v = np.array([np.nan if r["m1030_lens_" + lens] is None else -ROUGH_SIGN[lens] * r["m1030_lens_" + lens]
                      for r in drows])
        ok = ~np.isnan(v)
        ee = None if lens == "er" else e10[ok]
        rho, part = rp(v[ok], rod[ok], ee)
        bs = []
        vo, ro, eo = v[ok], rod[ok], e10[ok]
        for b in bidx:
            b = b[b < len(vo)]
            bs.append(rp(vo[b], ro[b], None if lens == "er" else eo[b]))
        bs = np.array(bs)
        cr = np.nanpercentile(bs[:, 0], [2.5, 97.5])
        cp = np.nanpercentile(bs[:, 1], [2.5, 97.5]) if lens != "er" else (float("nan"),) * 2
        hh = []
        for m in (dyr[ok] <= 2018, dyr[ok] >= 2019):
            hh.append(rp(vo[m], ro[m], None if lens == "er" else eo[m]))
        t = terc(vo)
        rr = rrough[ok]
        if lens == "er":
            dbl = float("nan")
        else:
            te = terc(eo)
            sp = []
            for g in range(3):
                m = te == g
                tt = terc(vo[m])
                sp.append(rr[m][tt == 0].mean() - rr[m][tt == 2].mean())
            dbl = float(np.mean(sp))
        P("   %-11s %+.3f [%+.3f,%+.3f] %+.3f [%+.3f,%+.3f] %+.3f / %+.3f  %+.3f / %+.3f  %.3f/%.3f %+7.3f"
          % (lens, rho, cr[0], cr[1], part, cp[0], cp[1], hh[0][0], hh[1][0], hh[0][1], hh[1][1],
             rr[t == 0].mean(), rr[t == 2].mean(), dbl))
    P("")
    txt = "\n".join(L)
    print(txt)
    with open(DEV_OUT, "w") as f:
        f.write(txt + "\n")


def main(argv):
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return
    cmd = argv[0]
    if cmd == "build":
        build()
    elif cmd in ("--update", "update"):
        update()
    elif cmd == "check":
        check()
    elif cmd == "dev":
        dev()
    else:
        raise SystemExit("unknown command %s" % cmd)


if __name__ == "__main__":
    main(sys.argv[1:])
