"""CHOP-DAY SCOREBOARD: which strategy we ever tested earns money on choppy days? (library + CLI)
Jose, Tue 15 Dec 2026: "I want you working hard to look at every strategy we have that we've checked. I want you to
mathematically go through every single one to see which one can help us to do these choppy days."
On the live desk a choppy day is DECLARED by Jose or Major (trader-desk/desk.py CHOP_DAYS), because no real-time chop
detector passed (batches 116, 130, 132). So the question is: which strategy, of all we ever tested, earns money on
choppy days, so that it could be switched on when a day is declared choppy?
Research only: no orders, no broker calls, no download, nothing here changes trader-desk/, research/jb1_bb.py, a card
or a scheduled task. THE DAY LABELS, THE PERIODS, THE STATISTICS AND THE SCREEN BELOW WERE WRITTEN AND COMMITTED
BEFORE ANY STRATEGY RESULT WAS SCORED WITH THEM. Any later change is added below as a labelled AMENDMENT, committed
before the re-run.

DATA. QQQ regular-session 1-minute bars (09:30..15:59) exactly as the batches load them (run_batch88.load: the
  RESEARCH_DATA files plus the 2026 extension file), 2016-01-04 to the end of the research data. Days after the end of
  the research data are added from the desk's own cache of Alpaca SIP 1-minute bars (trader/desk/cache/60/QQQ, the
  same files research/jb1_g4_shadow.py reads), each marked src = desk_cache in the label file; overlapping days are
  compared and the largest price difference is printed. Day open = the first bar's open, close = the last bar's close,
  high / low over the session (early-close days included as they are).

DAY LABELS (pre-registered, frozen; one row per session in trader/research/day_labels.csv, outside git):
  range           = high - low.
  range_med60     = median range of the 60 previous sessions in the data (earlier days only; fewer than 60: blank).
  first_hour_range, fh_med60 = the same for the 09:30..10:29 bars (batch 137's first hour).
  vwap_crosses_full_day = batch 116's cross count over the whole session: each bar's close vs the session VWAP
                  through that bar (desk_index.vwap_line); above +1, below -1, equal no side; the first side is not
                  a cross; after that a bar on the other side from the last counted side is a cross.
  T1   (trend day, batch 137's definition): close in the top 10% of the range (close >= low + 0.9 x range: +1) or the
                  bottom 10% (close <= low + 0.1 x range: -1) AND range >= range_med60. No median: blank (no read).
  T2   |close - open| / range >= 0.6 (signed by close - open).
  CHOP (hindsight choppy day): |close - open| / range <= 0.30 AND the close within the middle 60% of the range
                  (low + 0.2 x range <= close <= low + 0.8 x range). Read for every day.
  RT11 (real-time stand-in known at 11:00): at the close of the 10:59 bar (the last bar with minute <= 10:59),
                  |price - open| <= 0.35 x r1100 AND r1100 <= r1100_med60, where r1100 = high - low of the 09:30..10:59
                  bars and r1100_med60 = its median over the 60 previous sessions. No median: blank (no read).
  Labels are computed from the bars only, before and without any strategy result.

PERIODS: dev 2016-01-01..2021-12-31, check 2022-01-01..2023-12-31, hold 2024-01-01..end (as batches 108-138).

TRADE INPUT. A per-trade list: date, side (+1 / -1 or long / short), entry_time (HH:MM, may be blank) and either usd
  ($ at the desk's $100 risk) or ret (a return; then every $ figure below is in return units). An optional line
  column scores several lines in one file. A trade belongs to the day it was entered.

STATISTICS, per label set (ALL, CHOP, notCHOP, T1, notT1, RT11, notRT11) and per period (dev, check, hold, ALL):
  trades, won % (value > 0), total, value per trade, t of value per trade (mean / (sd / sqrt(n)), sd with n - 1),
  and BOOT = a moving-block bootstrap probability that the label set's value per trade is above zero: the calendar is
  every labelled session of the period in date order; each session carries the sum and the count of the trades
  entered on it that fall in the label set (zero on the others); 1,000 draws of circular blocks of 20 consecutive
  sessions, as many blocks as cover the period, the last one cut to length; statistic = resampled sum / resampled
  count; BOOT = the share of draws (with at least one trade) where it is above zero. One generator per (label set,
  period), seeded from SEED, the label name and the period, so a row does not depend on which other rows are run.
  Days with no read (T1 or RT11 blank) belong to neither the label nor its complement; trades on days missing from
  the label file are counted apart (unlabelled).

THE SCREEN (pre-registered). A strategy "helps on choppy days" only if ALL hold:
  (1) its CHOP-day value per trade is above zero in dev AND in check AND in hold;
  (2) its CHOP-day t over the full sample (all periods) is >= 2;
  (3) the same sign holds on RT11 days (the real-time stand-in): its RT11-day value per trade over the full sample is
      above zero.
  BOOT is reported next to it, not part of the screen. MULTIPLE TESTING: about 100 or more strategy families (several
  hundred lines) will be screened with this rule. Under no edge, a few will pass by luck. A PASS IS A CANDIDATE FOR A
  PRE-REGISTERED DESK TEST, NOT A RESULT: nothing is approved here, and a line goes live only on Jose's or Major's
  word, shadow first.

FIRST USE (template for phase 2): the NEWBASE desk of research/run_batch133.py (batch 108's ten lines with no daily
  trade limits, JB-1 v6, P400 keeper, $750 daily limit, the XONLY chop block on JB-1), every line's trades as the desk
  sim makes them (run_batch131.sim rows). Sanity check printed first: JB-1 on T1 days must equal batch 137's PART 1
  "ALL trend day" row (count and $), read from trader/research/batch137_out.txt (outside git; no figure is written
  here). Output: trader/research/chop_scoreboard_newbase.txt and the per-trade file newbase_trades.csv (outside git).

Usage:
  RESEARCH_DATA=<dir> python3 -I research/chop_scoreboard.py labels      writes day_labels.csv and prints label shares
  python3 -I research/chop_scoreboard.py score TRADES.csv [--unit usd|ret]   scores a per-trade file (per line)
  RESEARCH_DATA=<dir> nice -n 10 python3 -I research/chop_scoreboard.py newbase   the NEWBASE desk lines
Library: load_labels(), score(trades, labels), screen(result), print_table(name, result), read_trades(path).

AMENDMENTS:
  A1 (after the first newbase run, before any phase 2 use): the sanity-check parser b137_t1_row missed the spaces
     after "$" in batch 137's row and printed None / DIFFERS although the counts matched; the regex now allows them.
     Labels, statistics, the screen and every scored number are unchanged.
"""
import csv
import datetime as dt
import json
import math
import os
import re
import sys
import zlib
from zoneinfo import ZoneInfo

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
OUT = os.path.join(REPO, "trader", "research")
LABEL_CSV = os.path.join(OUT, "day_labels.csv")
CACHE = os.path.join(REPO, "trader", "desk", "cache", "60", "QQQ")
NY = ZoneInfo("America/New_York")

PERIODS = (("dev", dt.date(2016, 1, 1), dt.date(2021, 12, 31)),
           ("check", dt.date(2022, 1, 1), dt.date(2023, 12, 31)),
           ("hold", dt.date(2024, 1, 1), dt.date(2099, 12, 31)))
PNAMES = ("dev", "check", "hold", "ALL")
LABEL_SETS = ("ALL", "CHOP", "notCHOP", "T1", "notT1", "RT11", "notRT11")
MED_N = 60
FH_END = 630            # first hour = bars with minute 570..629 (09:30..10:29)
RT_END = 660            # RT11 window = bars with minute 570..659 (09:30..10:59)
T1_TOP = 0.10
T2_BODY = 0.6
CHOP_BODY = 0.30
CHOP_EDGE = 0.20
RT11_K = 0.35
SEED = 20261215
BLOCK = 20
DRAWS = 1000
COLS = ["date", "src", "open", "high", "low", "close", "range", "range_med60", "first_hour_range", "fh_med60",
        "vwap_crosses_full_day", "body_ratio", "close_pos", "T1", "T2", "CHOP", "p1059", "r1100", "r1100_med60",
        "RT11"]


# ---------------------------------------------------------------- day labels


def vwap_crosses(bars):
    """batch 116's cross count over the whole session (VWAP including the bar)."""
    pv = vv = 0.0
    last, n = 0, 0
    for b in bars:
        pv += (b["h"] + b["l"] + b["c"]) / 3.0 * b["v"]
        vv += b["v"]
        w = pv / vv if vv else b["c"]
        s = 1 if b["c"] > w else (-1 if b["c"] < w else 0)
        if s == 0:
            continue
        if last and s != last:
            n += 1
        last = s
    return n


def cache_days():
    """{date: bars} from the desk's SIP cache (as run_batch88.load shapes them)."""
    out = {}
    if not os.path.isdir(CACHE):
        return out
    for fn in sorted(os.listdir(CACHE)):
        m = re.match(r"(\d{4}-\d{2}-\d{2})\.json$", fn)
        if not m:
            continue
        d = dt.date.fromisoformat(m.group(1))
        bars = []
        for r in json.load(open(os.path.join(CACHE, fn))):
            t = dt.datetime.fromtimestamp(r["t"], NY)
            mm = t.hour * 60 + t.minute
            if t.date() == d and 570 <= mm < 960:
                bars.append({"t": r["t"], "m": mm, "o": r["o"], "h": r["h"], "l": r["l"], "c": r["c"],
                             "v": r.get("v") or 0})
        bars.sort(key=lambda x: x["t"])
        if bars:
            out[d] = bars
    return out


def compare_cache(days, cdays):
    """Largest |price| difference (o, h, l, c) on days in both sets, and the day count."""
    worst, n = 0.0, 0
    for d in sorted(set(days) & set(cdays)):
        a = {b["m"]: b for b in days[d]}
        n += 1
        for b in cdays[d]:
            x = a.get(b["m"])
            if x is None:
                continue
            worst = max(worst, max(abs(x[k] - b[k]) for k in ("o", "h", "l", "c")))
    return worst, n


def med(hist):
    return float(np.median(hist[-MED_N:])) if len(hist) >= MED_N else None


def day_rows(days, src):
    """One label dict per session, in date order. src: {date: 'research' | 'desk_cache'}."""
    rows = []
    rngs, fhs, r11s = [], [], []
    for d in sorted(days):
        b = days[d]
        if not b:
            continue
        o, c = b[0]["o"], b[-1]["c"]
        hi, lo = max(x["h"] for x in b), min(x["l"] for x in b)
        R = hi - lo
        fb = [x for x in b if x["m"] < FH_END]
        fh = (max(x["h"] for x in fb) - min(x["l"] for x in fb)) if fb else None
        rb = [x for x in b if x["m"] < RT_END]
        r11 = (max(x["h"] for x in rb) - min(x["l"] for x in rb)) if rb else None
        p1059 = rb[-1]["c"] if rb else None
        rm, fm, r11m = med(rngs), med(fhs), med(r11s)
        t1 = None
        if rm is not None and R > 0:
            t1 = 0
            if R >= rm:
                if c >= lo + (1 - T1_TOP) * R:
                    t1 = 1
                elif c <= lo + T1_TOP * R:
                    t1 = -1
        body = abs(c - o) / R if R > 0 else 0.0
        cpos = (c - lo) / R if R > 0 else 0.5
        t2 = (1 if c > o else -1) if (R > 0 and body >= T2_BODY) else 0
        chop = int(body <= CHOP_BODY and lo + CHOP_EDGE * R <= c <= lo + (1 - CHOP_EDGE) * R)
        rt = None
        if r11 is not None and r11m is not None:
            rt = int(abs(p1059 - o) <= RT11_K * r11 and r11 <= r11m)
        rows.append({"date": d, "src": src.get(d, "research"), "open": o, "high": hi, "low": lo, "close": c,
                     "range": R, "range_med60": rm, "first_hour_range": fh, "fh_med60": fm,
                     "vwap_crosses_full_day": vwap_crosses(b), "body_ratio": body, "close_pos": cpos, "T1": t1,
                     "T2": t2, "CHOP": chop, "p1059": p1059, "r1100": r11, "r1100_med60": r11m, "RT11": rt})
        rngs.append(R)
        if fh is not None:
            fhs.append(fh)
        if r11 is not None:
            r11s.append(r11)
    return rows


def fmtv(v):
    if v is None:
        return ""
    if isinstance(v, float):
        return "%.4f" % v
    return str(v)


def build_labels(path=LABEL_CSV):
    import run_batch88 as b88
    days = b88.load()
    last = max(days)
    cd = cache_days()
    worst, n = compare_cache(days, cd)
    src = {d: "research" for d in days}
    for d, b in cd.items():
        if d > last:
            days[d] = b
            src[d] = "desk_cache"
    rows = day_rows(days, src)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(COLS)
        for r in rows:
            w.writerow([fmtv(r[k]) if k != "date" else r[k].isoformat() for k in COLS])
    return rows, last, worst, n


def load_labels(path=LABEL_CSV):
    """{date: {T1, T2, CHOP, RT11, ...}} from day_labels.csv (blank = None)."""
    out = {}
    with open(path) as f:
        for r in csv.DictReader(f):
            d = dt.date.fromisoformat(r["date"])
            x = dict(r)
            for k in ("T1", "T2", "CHOP", "RT11", "vwap_crosses_full_day"):
                x[k] = int(r[k]) if r[k] != "" else None
            out[d] = x
    return out


def in_set(lab, name):
    """True / False / None (no read) for label set `name` on a label row."""
    if name == "ALL":
        return True
    if name == "CHOP":
        return bool(lab["CHOP"])
    if name == "notCHOP":
        return not lab["CHOP"]
    if name in ("T1", "notT1"):
        if lab["T1"] is None:
            return None
        return bool(lab["T1"]) == (name == "T1")
    if name in ("RT11", "notRT11"):
        if lab["RT11"] is None:
            return None
        return bool(lab["RT11"]) == (name == "RT11")
    raise ValueError(name)


def pidx(d):
    for i, (_n, a, b) in enumerate(PERIODS):
        if a <= d <= b:
            return i
    return None


def label_summary(rows):
    """Text: label shares per year and the CHOP / RT11 overlap."""
    out = []
    years = sorted({r["date"].year for r in rows})
    out.append("LABEL SHARES PER YEAR (share of sessions; T1 and RT11 over sessions with a read)")
    out.append("   %-5s %5s | %6s %6s %6s %6s | %6s %6s | %s" % (
        "year", "days", "CHOP%", "T1%", "T2%", "RT11%", "noT1", "noRT", "P(CHOP|RT11) P(CHOP|notRT11)"))

    def line(name, rs):
        n = len(rs)
        t1r = [r for r in rs if r["T1"] is not None]
        rtr = [r for r in rs if r["RT11"] is not None]
        rt = [r for r in rtr if r["RT11"]]
        nrt = [r for r in rtr if not r["RT11"]]
        pc = lambda a, b: 100.0 * a / b if b else float("nan")
        return "   %-5s %5d | %6.1f %6.1f %6.1f %6.1f | %6d %6d | %6.1f%% (%d of %d)  %6.1f%%" % (
            name, n, pc(sum(r["CHOP"] for r in rs), n), pc(sum(1 for r in t1r if r["T1"]), len(t1r)),
            pc(sum(1 for r in rs if r["T2"]), n), pc(len(rt), len(rtr)), n - len(t1r), n - len(rtr),
            pc(sum(r["CHOP"] for r in rt), len(rt)), sum(r["CHOP"] for r in rt), len(rt),
            pc(sum(r["CHOP"] for r in nrt), len(nrt)))
    for y in years:
        out.append(line(str(y), [r for r in rows if r["date"].year == y]))
    for i, (pn, a, b) in enumerate(PERIODS):
        out.append(line(pn, [r for r in rows if a <= r["date"] <= b]))
    out.append(line("ALL", rows))
    rtr = [r for r in rows if r["RT11"] is not None]
    ch = [r for r in rtr if r["CHOP"]]
    out.append("   OVERLAP (sessions with an RT11 read): CHOP %d, RT11 %d, both %d | P(CHOP) %.1f%% | P(CHOP | RT11) %.1f%% |"
               " P(RT11 | CHOP) %.1f%% | lift %.2f" % (
                   len(ch), sum(r["RT11"] for r in rtr), sum(1 for r in ch if r["RT11"]),
                   100.0 * len(ch) / len(rtr), 100.0 * sum(1 for r in ch if r["RT11"]) / max(1, sum(r["RT11"] for r in rtr)),
                   100.0 * sum(1 for r in ch if r["RT11"]) / max(1, len(ch)),
                   (sum(1 for r in ch if r["RT11"]) / max(1, sum(r["RT11"] for r in rtr))) / (len(ch) / len(rtr))))
    t1d = [r for r in rows if r["T1"]]
    out.append("   CHOP and T1 on the same day: %d (they exclude each other by construction: T1 closes in the outer 10%%)"
               % sum(1 for r in t1d if r["CHOP"]))
    return out


def day_text(r):
    f = lambda v, p="%.2f": ("-" if v is None else p % v)
    return ("%s (%s): open %.2f high %.2f low %.2f close %.2f | range %.2f (60-day median %s) | first hour %s (median"
            " %s) | VWAP crosses %d | body / range %.2f, close at %.0f%% of the range | T1 %s, T2 %s, CHOP %s | 10:59"
            " close %s, 09:30-10:59 range %s (median %s), |price - open| / range %s -> RT11 %s" % (
                r["date"], r["src"], r["open"], r["high"], r["low"], r["close"], r["range"], f(r["range_med60"]),
                f(r["first_hour_range"]), f(r["fh_med60"]), r["vwap_crosses_full_day"], r["body_ratio"],
                100 * r["close_pos"], r["T1"], r["T2"], r["CHOP"], f(r["p1059"]), f(r["r1100"]),
                f(r["r1100_med60"]),
                f(abs(r["p1059"] - r["open"]) / r["r1100"] if r["r1100"] else None), r["RT11"]))


# ---------------------------------------------------------------- trades and scoring


def read_trades(path, unit=None):
    """[(line, date, side, entry_time, value)] and the unit ('usd' or 'ret') from a CSV file."""
    out = []
    with open(path) as f:
        rd = csv.DictReader(f)
        cols = rd.fieldnames or []
        u = unit or ("usd" if "usd" in cols else "ret")
        for r in rd:
            s = r.get("side", "").strip().lower()
            side = 1 if s in ("1", "+1", "long", "buy") else (-1 if s in ("-1", "short", "sell") else 0)
            out.append((r.get("line") or "line", dt.date.fromisoformat(r["date"][:10]), side,
                        r.get("entry_time", ""), float(r[u])))
    return out, u


def tstat(v):
    n = len(v)
    if n < 2:
        return float("nan")
    sd = float(np.std(v, ddof=1))
    return float(np.mean(v)) / (sd / math.sqrt(n)) if sd > 0 else float("nan")


def boot_share(s, c, rng):
    """Circular moving-block bootstrap of sum(s) / sum(c) over the day series; share of draws above zero."""
    N = len(s)
    if N == 0 or c.sum() == 0:
        return float("nan")
    L = min(BLOCK, N)
    s2, c2 = np.concatenate([s, s[:L]]), np.concatenate([c, c[:L]])
    cs, cc = np.concatenate([[0.0], np.cumsum(s2)]), np.concatenate([[0.0], np.cumsum(c2)])
    nfull, rem = divmod(N, L)
    idx = np.arange(N)
    bs, bc = cs[idx + L] - cs[idx], cc[idx + L] - cc[idx]
    st = rng.integers(0, N, size=(DRAWS, nfull))
    S, C = bs[st].sum(axis=1), bc[st].sum(axis=1)
    if rem:
        sp = rng.integers(0, N, size=DRAWS)
        S = S + (cs[sp + rem] - cs[sp])
        C = C + (cc[sp + rem] - cc[sp])
    ok = C > 0
    if not ok.any():
        return float("nan")
    return float(np.mean(S[ok] / C[ok] > 0))


def score(trades, labels):
    """trades: [(date, side, entry_time, value)] of ONE line. Returns {(label set, period): stats dict} plus
    'unlabelled' (count, total)."""
    res = {}
    cal = sorted(labels)
    by_day = {}
    unl = [0, 0.0]
    for d, _side, _et, v in trades:
        if d not in labels:
            unl[0] += 1
            unl[1] += v
            continue
        by_day.setdefault(d, []).append(v)
    for li, ls in enumerate(LABEL_SETS):
        for pi, pn in enumerate(PNAMES):
            days = [d for d in cal if (pi == 3 or pidx(d) == pi) and in_set(labels[d], ls)]
            vals = [v for d in days for v in by_day.get(d, ())]
            n = len(vals)
            tot = float(sum(vals))
            pdays = [d for d in cal if (pi == 3 or pidx(d) == pi)]
            s = np.array([sum(by_day.get(d, ())) if in_set(labels[d], ls) else 0.0 for d in pdays])
            c = np.array([len(by_day.get(d, ())) if in_set(labels[d], ls) else 0 for d in pdays], dtype=float)
            rng = np.random.default_rng([SEED, zlib.crc32(ls.encode()), pi])
            res[(ls, pn)] = {"n": n, "won": (100.0 * sum(1 for v in vals if v > 0) / n) if n else float("nan"),
                             "tot": tot, "avg": tot / n if n else float("nan"), "t": tstat(vals),
                             "boot": boot_share(s, c, rng), "days": len(days)}
    res["unlabelled"] = tuple(unl)
    return res


def screen(res):
    """(passed, [reasons failed]) under the pre-registered screen."""
    why = []
    for pn in ("dev", "check", "hold"):
        a = res[("CHOP", pn)]["avg"]
        if not (a > 0):
            why.append("CHOP %s %s" % (pn, "no trades" if res[("CHOP", pn)]["n"] == 0 else "<= 0"))
    t = res[("CHOP", "ALL")]["t"]
    if not (t >= 2):
        why.append("CHOP t %.2f < 2" % t if t == t else "CHOP t n/a")
    if not (res[("RT11", "ALL")]["avg"] > 0):
        why.append("RT11 <= 0")
    return not why, why


def print_table(name, res, unit="usd", out=print):
    ok, why = screen(res)
    out("== %s   SCREEN: %s" % (name, "PASS (candidate only)" if ok else "fail (" + "; ".join(why) + ")"))
    out("   %-8s %-5s %6s %6s %10s %9s %6s %5s" % ("label", "per", "n", "won%", "total", "per tr", "t", "boot"))
    nf = "%10.0f %9.2f" if unit == "usd" else "%10.4f %9.5f"
    for ls in LABEL_SETS:
        for pn in PNAMES:
            r = res[(ls, pn)]
            out("   %-8s %-5s %6d %6.1f " % (ls, pn, r["n"], r["won"]) + nf % (r["tot"], r["avg"]) +
                " %6.2f %5.3f" % (r["t"], r["boot"]))
    if res["unlabelled"][0]:
        out("   unlabelled trades %d, total %.2f" % res["unlabelled"])


def headline(name, res):
    c = lambda pn: res[("CHOP", pn)]
    ok, why = screen(res)
    return "%-16s CHOP n %5d $/tr dev %+7.2f check %+7.2f hold %+7.2f | ALL %+7.2f t %5.2f boot %.3f | RT11 %+7.2f" \
           " | notCHOP %+7.2f | T1 %+7.2f | %s" % (
               name, c("ALL")["n"], c("dev")["avg"], c("check")["avg"], c("hold")["avg"], c("ALL")["avg"],
               c("ALL")["t"], c("ALL")["boot"], res[("RT11", "ALL")]["avg"], res[("notCHOP", "ALL")]["avg"],
               res[("T1", "ALL")]["avg"], "PASS" if ok else "fail")


# ---------------------------------------------------------------- NEWBASE (first use)


def b137_t1_row():
    """(n, $) of batch 137's PART 1 'ALL trend day' row under T1, read from its output file."""
    p = os.path.join(OUT, "batch137_out.txt")
    try:
        txt = open(p).read()
    except OSError:
        return None
    i = txt.find("T1 (close in the top")
    if i < 0:
        return None
    m = re.search(r"ALL\s+trend day\s+n\s+(\d+)\s+won\s+[\d.]+%\s+\$\s*([+-]?\d+)", txt[i:])
    return (int(m.group(1)), float(m.group(2))) if m else None


def newbase(out_txt=os.path.join(OUT, "chop_scoreboard_newbase.txt"),
            out_csv=os.path.join(OUT, "newbase_trades.csv")):
    import run_batch133 as b133
    labels = load_labels()
    DAYS, spec, names = b133.prepare()
    cards, g = spec["NEWBASE"]
    rows = b133.b131.sim(cards, g, DAYS, b133.MODE)
    lines = []
    w = lines.append
    w("CHOP-DAY SCOREBOARD, first use: the NEWBASE desk lines (run_batch133.prepare, run_batch131.sim, P400, $750)")
    w("Trade days %d (%s..%s), desk trades %d. Labels: %s. $ at the desk's $100 risk." % (
        len(DAYS), DAYS[0]["d"], DAYS[-1]["d"], len(rows), LABEL_CSV))
    with open(out_csv, "w", newline="") as f:
        cw = csv.writer(f)
        cw.writerow(["line", "cid", "date", "side", "entry_time", "usd"])
        for r in rows:
            et = dt.datetime.fromtimestamp(r[1], NY).strftime("%H:%M")
            cw.writerow([names.get(r[6], r[6]), r[6], r[0].isoformat(), r[2], et, "%.4f" % r[3]])
    jb = [r for r in rows if r[6] == b133.JB1]
    t1 = [r for r in jb if labels.get(r[0], {}).get("T1")]
    ref = b137_t1_row()
    got = (len(t1), round(sum(r[3] for r in t1)))
    same = ref is not None and ref[0] == got[0] and abs(ref[1] - got[1]) <= 1
    w("SANITY CHECK: JB-1 on T1 days here n %d $%+d vs batch 137 PART 1 'ALL trend day' %s -> %s" % (
        got[0], got[1], ref, "same" if same else "DIFFERS"))
    w("")
    by = {}
    for r in rows:
        by.setdefault(r[6], []).append((r[0], r[2], "", r[3]))
    order = [c["cid"] for c in cards]
    results = {}
    for cid in order:
        if cid in by:
            results[cid] = score(by[cid], labels)
    results["DESK"] = score([(r[0], r[2], "", r[3]) for r in rows], labels)
    w("HEADLINE ($ per trade; CHOP = hindsight choppy day; screen = CHOP $/tr > 0 in dev, check and hold, CHOP t >= 2,"
      " RT11 $/tr > 0)")
    for cid in order + ["DESK"]:
        if cid in results:
            w("   " + headline(names.get(cid, cid), results[cid]))
    w("")
    w("CHOP-DAY TOTALS BY LINE ($, all periods): " + ", ".join(
        "%s %+.0f (%d)" % (names.get(c, c), results[c][("CHOP", "ALL")]["tot"], results[c][("CHOP", "ALL")]["n"])
        for c in order + ["DESK"] if c in results))
    w("")
    for cid in order + ["DESK"]:
        if cid in results:
            print_table("%s (%s)" % (names.get(cid, cid), cid), results[cid], "usd", w)
            w("")
    w("Multiple testing: a PASS here is a candidate for a pre-registered desk test, not a result.")
    txt = "\n".join(lines)
    with open(out_txt, "w") as f:
        f.write(txt + "\n")
    print(txt)


# ---------------------------------------------------------------- CLI


def main(argv):
    if not argv or argv[0] not in ("labels", "score", "newbase"):
        print(__doc__.split("Usage:")[1].split("Library:")[0])
        return 2
    if argv[0] == "labels":
        rows, last, worst, n = build_labels()
        txt = ["DAY LABELS written to %s: %d sessions %s..%s (research data to %s; later days from the desk SIP cache)"
               % (LABEL_CSV, len(rows), rows[0]["date"], rows[-1]["date"], last),
               "Desk cache vs research data on %d overlapping sessions: largest o/h/l/c difference %.4f" % (n, worst)]
        txt += label_summary([r for r in rows if r["src"] == "research"])
        txt.append("")
        txt.append("SESSIONS AFTER THE RESEARCH DATA (desk cache) and the last research sessions:")
        for r in rows[-8:]:
            txt.append("   " + day_text(r))
        s = "\n".join(txt)
        with open(os.path.join(OUT, "day_labels_summary.txt"), "w") as f:
            f.write(s + "\n")
        print(s)
        return 0
    if argv[0] == "score":
        unit = None
        if "--unit" in argv:
            unit = argv[argv.index("--unit") + 1]
        trades, u = read_trades(argv[1], unit)
        labels = load_labels()
        by = {}
        for ln, d, side, et, v in trades:
            by.setdefault(ln, []).append((d, side, et, v))
        for ln in by:
            res = score(by[ln], labels)
            print(headline(ln, res))
            print_table(ln, res, u)
            print()
        return 0
    newbase()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
