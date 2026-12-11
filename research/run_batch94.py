"""Batch 94: two shadow-idea cards from Fri 11 Dec 2026 (Jose), with their variants.
Research only. RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN OF THIS BATCH: the card files
research/cards/v-qqq-j2g-bounce.json (variants A-C) and research/cards/v-qqq-reject-short.json (variants A-D)
were committed (commit db1c082) before this script was first run. Nothing here changes a card or a running
line; no orders, no broker calls. Live reference code for the same rules on one day:
scratchpad mq/j2g.py and mq/rej_short.py.

DATA: QQQ 1-minute SIP bars, the research files (QQQ-1min-YYYY.json, 2016 to 2 Dec 2026) plus the Alpaca SIP
extension file for 3-10 Dec 2026 (as batch 88). Regular session 09:30-16:00 New York (13:00 on early closes).
Early-close days are part of the history (EMA, bands, yesterday's close) but are not traded. A day is traded
only with at least 300 regular-session bars. An optional third argument is a Yahoo 1-minute chart file for
Fri 11 Dec 2026: that day is run only as the sanity check (the day the cards were built from) and is kept
out of every statistic.

v-qqq-j2g-bounce (exactly the card; details as the live code mq/j2g.py):
  Band = max(Bollinger lower band of the last 20 session closes with 2 population sd, session VWAP + 1 sd),
  VWAP and sd volume weighted on the typical price (h + l + c) / 3, through the current bar. From the 21st
  bar of the day: ARMED on the first bar whose low is at or below the band (that bar is not counted as a
  green bar). While armed: low since arming tracked; a bar that is green (close > open) and closes above the
  band adds 1 to the count, any other bar resets it to 0. When the count reaches 2 on a bar starting at or
  before 14:29: buy at the next bar's open. Disarm when a bar starts more than 30 minutes after the arming bar
  with no entry (checked after that bar's count); a later bar may arm again.
  Stop = lowest low since arming x 0.9995. Target = max(middle band at the signal bar, entry + 1R).
  Exits from the entry bar on: low at or below the stop -> min(stop, open); else high at or above the
  target -> max(target, open); else at the open of the bar starting 30 minutes after the entry, or of the
  15:55 bar (time). One trade a day.
  B = A on days the signal bar closes above yesterday's close; C = A when it closes below.
v-qqq-reject-short (exactly the card; interpretations written here before the run):
  5-minute bars start 09:30 + 5k (regular session). Bollinger Bands (20, 2 population sd) and EMA50
  (alpha 2/51, seeded with the first 5-minute close of 2016) on 5-minute closes, both carried across days
  (the card's earliest dip bar 10:00 needs bands before the day's 20th bar). A bar's own close is in its bands.
  DIP: a bar starting 10:00 or later whose low is at or below its lower band. Then, bar by bar:
    a lower low than the dip low restarts the setup at that bar (new dip low, highest high, count, bounce);
    a high at or above the middle band (dip bar included) cancels;
    more than 12 bars after the dip: expired;
    a close above the EMA50 marks the BOUNCE; after a bounce, the first close below the EMA50 on a bar
    starting at or before 15:40 is the TRIGGER.
  After a cancel or expiry the same bar may start a new dip. Entry: short at the next 5-minute bar's open
  (its first minute's open). Stop = highest high since the dip + 0.01. Target = dip low - 0.02. A trigger whose
  entry is at or below the target, or at or above the stop, is skipped (no trade) and the search goes on.
  Exits on 1-minute bars from the entry minute: a minute starting 15:55 exits at its open; a later minute
  opening at or above the stop exits at its open; a high at or above the stop exits at the stop (stop first
  when one minute touches both); a low at or below the target exits at min(target, open). One trade a day.
  B = A when the entry is below session VWAP (through the last 1-minute bar before the entry);
  C = A when the trigger close is below yesterday's close; D = A when the trigger bar starts at or after 13:00.
Variants are subsets of variant A's trades.

COSTS (both cards, as batch 93): 74 shares, 1 cent slippage a side + $0.0035 a share commission (min $0.35)
a side. STATISTIC: per trade, t = mean / (sample sd / sqrt(n)).
GATES (the cards): t >= 2 over all years and the total positive in both 2016-2021 and 2022-2026.
Usage: python3 -I research/run_batch94.py <folder with QQQ-1min-YYYY.json> [ext.json] [yahoo_1211.json]
       [alpaca_iex_1211.json] > trader/research/batch94_out.txt
(the fourth file, the live watch's own IEX bars of 11 Dec to 14:34, is only used for the J2G sanity check)
"""
import datetime as dt
import json
import math
import os
import statistics as st
import sys
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "trader-desk"))
import desk_index as dix  # noqa: E402

NY = ZoneInfo("America/New_York")
SH = 74
SLIP, COMM, MINC = 0.01, 0.0035, 0.35
COST = 2 * SLIP * SH + 2 * max(COMM * SH, MINC)
SCRATCH = "/tmp/claude-0/-home-user-day-trader-skill/05541b74-e0c0-560d-8eac-ecdef0010b25/scratchpad"
DEF_DATA = os.path.join(SCRATCH, "nas", "qqq")
DEF_EXT = os.path.join(SCRATCH, "qqq_ext", "QQQ-1min-2026-ext.json")
CHECK_DAY = dt.date(2026, 12, 11)


# ---------------------------------------------------------------- data

def load(folder=DEF_DATA, ext=DEF_EXT, yahoo=None):
    """[(date, bars, traded)] in order; bars = [(ts, minute of day, o, h, l, c, v)] of the regular session."""
    rows = {}
    for y in range(2016, 2027):
        p = os.path.join(folder, "QQQ-1min-%d.json" % y)
        if os.path.exists(p):
            for r in json.load(open(p)):
                rows[r[0]] = r
    if ext and os.path.exists(ext):
        for r in json.load(open(ext)):
            rows.setdefault(r[0], r)
    if yahoo and os.path.exists(yahoo):
        doc = json.load(open(yahoo))["chart"]["result"][0]
        q = doc["indicators"]["quote"][0]
        for k, ts in enumerate(doc["timestamp"]):
            if None not in (q["open"][k], q["high"][k], q["low"][k], q["close"][k]):
                rows.setdefault(ts, [ts, q["open"][k], q["high"][k], q["low"][k], q["close"][k], q["volume"][k] or 0])
    days = {}
    for ts in sorted(rows):
        r = rows[ts]
        t = dt.datetime.fromtimestamp(ts, NY)
        days.setdefault(t.date(), []).append((ts, t.hour * 60 + t.minute, r[1], r[2], r[3], r[4], r[5] or 0))
    out = []
    for d in sorted(days):
        early = dix.is_early_close(d)
        end = 780 if early else 960
        b = [x for x in days[d] if 570 <= x[1] < end]
        if b:
            out.append((d, b, (not early) and len(b) >= 300))
    return out


def pnl(entry, exit_, side):
    return (exit_ - entry) * side * SH - COST


# ---------------------------------------------------------------- v-qqq-j2g-bounce

def j2g_day(b, start=0):
    """The day's trade or None: dict(entry_t, m, side, entry, stop, target, exit, exit_m, why, sig_close).
    start: minute of day before which no bar is looked at (0 = the card; the live watch used 12:23)."""
    pv = v = pv2 = 0.0
    closes = []
    armed = low = None
    greens = 0
    n = len(b)
    for i, (ts, m, o, h, l, c, vol) in enumerate(b):
        tp = (h + l + c) / 3
        pv += tp * vol
        v += vol
        pv2 += tp * tp * vol
        closes.append(c)
        if i < 20 or m < start:
            continue
        w = closes[-20:]
        mid = sum(w) / 20
        sd20 = math.sqrt(sum((y - mid) ** 2 for y in w) / 20)
        vw = pv / v if v else c
        vsd = math.sqrt(max(pv2 / v - vw * vw, 0)) if v else 0.0
        band = max(mid - 2 * sd20, vw + vsd)
        if armed is None:
            if l <= band:
                armed, low, greens = m, l, 0
            continue
        low = min(low, l)
        greens = greens + 1 if (c > o and c > band) else 0
        if greens >= 2 and i + 1 < n and m < 870:
            e = b[i + 1][2]
            stop = low * 0.9995
            tgt = max(mid, e + (e - stop))
            return j2g_exit(b, i + 1, e, stop, tgt, c)
        if m - armed > 30:
            armed = None
    return None


def j2g_exit(b, k0, e, stop, tgt, sig_close):
    t_in = b[k0][1]
    for k in range(k0, len(b)):
        ts, m, o, h, l, c, _ = b[k]
        ex = None
        if l <= stop:
            ex = (min(stop, o), "stop")
        elif h >= tgt:
            ex = (max(tgt, o), "target")
        elif m >= 955 or m - t_in >= 30:
            ex = (o, "time")
        if ex:
            return {"entry_t": b[k0][0], "m": t_in, "side": 1, "entry": e, "stop": stop, "target": tgt,
                    "exit": ex[0], "exit_m": m, "why": ex[1], "sig_close": sig_close}
    return {"entry_t": b[k0][0], "m": t_in, "side": 1, "entry": e, "stop": stop, "target": tgt,
            "exit": b[-1][5], "exit_m": b[-1][1], "why": "last bar", "sig_close": sig_close}


# ---------------------------------------------------------------- v-qqq-reject-short

def fives(b):
    g = {}
    for k, x in enumerate(b):
        g.setdefault((x[1] - 570) // 5, []).append(k)
    out = []
    for key in sorted(g):
        ks = g[key]
        out.append({"m": 570 + 5 * key, "k0": ks[0], "k1": ks[-1], "o": b[ks[0]][2],
                    "h": max(b[k][3] for k in ks), "l": min(b[k][4] for k in ks), "c": b[ks[-1]][5]})
    return out


class Five(object):
    """5-minute EMA50 and Bollinger (20, 2 pop sd) carried across days."""

    def __init__(self):
        self.ema = None
        self.win = []

    def push(self, c):
        self.ema = c if self.ema is None else self.ema + 2.0 / 51 * (c - self.ema)
        self.win = (self.win + [c])[-20:]
        if len(self.win) < 20:
            return self.ema, None, None, None
        mu = sum(self.win) / 20
        sd = math.sqrt(sum((y - mu) ** 2 for y in self.win) / 20)
        return self.ema, mu + 2 * sd, mu, mu - 2 * sd


def rej_day(b, f5, fv):
    """Run the day's 5-minute bars through the carried indicators fv; returns the day's trade or None.
    f5 = fives(b). The indicators are always advanced through the whole day."""
    ind = [fv.push(f["c"]) for f in f5]
    vw, pv, v = [], 0.0, 0.0
    for x in b:
        pv += (x[3] + x[4] + x[5]) / 3 * x[6]
        v += x[6]
        vw.append(pv / v if v else x[5])
    s = None
    for j, f in enumerate(f5):
        ema, ub, mid, lb = ind[j]
        if lb is None:
            continue
        if s is not None:
            if f["l"] < s["low"]:
                s = {"k": j, "low": f["l"], "hh": f["h"], "bounce": False}
                if f["h"] >= mid:
                    s = None
                continue
            s["hh"] = max(s["hh"], f["h"])
            if f["h"] >= mid or j - s["k"] > 12:
                s = None
            elif not s["bounce"]:
                if f["c"] > ema:
                    s["bounce"] = True
                continue
            elif f["c"] < ema:
                if f["m"] <= 940 and j + 1 < len(f5):
                    nx = f5[j + 1]
                    e = nx["o"]
                    stop, tgt = s["hh"] + 0.01, s["low"] - 0.02
                    if tgt < e < stop:
                        return rej_exit(b, nx["k0"], e, stop, tgt, f, vw[nx["k0"] - 1], s)
                s = None
                continue
            else:
                continue
        if s is None and f["m"] >= 600 and f["l"] <= lb:
            s = {"k": j, "low": f["l"], "hh": f["h"], "bounce": False}
            if f["h"] >= mid:
                s = None
    return None


def rej_exit(b, k0, e, stop, tgt, trig, vwap_before, s):
    base = {"entry_t": b[k0][0], "m": b[k0][1], "side": -1, "entry": e, "stop": stop, "target": tgt,
            "trig_m": trig["m"], "trig_close": trig["c"], "vwap": vwap_before, "dip_low": s["low"]}
    for k in range(k0, len(b)):
        ts, m, o, h, l, c, _ = b[k]
        ex = None
        if m >= 955:
            ex = (o, "time")
        elif k > k0 and o >= stop:
            ex = (o, "stop")
        elif h >= stop:
            ex = (stop, "stop")
        elif l <= tgt:
            ex = (min(tgt, o), "target")
        if ex:
            return dict(base, exit=ex[0], exit_m=m, why=ex[1])
    return dict(base, exit=b[-1][5], exit_m=b[-1][1], why="last bar")


# ---------------------------------------------------------------- run both cards over the history

def run_all(days):
    """{"j2g": [(date, trade, prev_close)], "rej": [...]} for every traded day (the check day included)."""
    out = {"j2g": [], "rej": []}
    fv = Five()
    prevc = None
    for d, b, traded in days:
        f5 = fives(b)
        if traded and prevc is not None:
            t = j2g_day(b)
            if t:
                out["j2g"].append((d, t, prevc))
            r = rej_day(b, f5, fv)
            if r:
                out["rej"].append((d, r, prevc))
        else:
            for f in f5:
                fv.push(f["c"])
        prevc = b[-1][5]
    return out


VARIANTS = {
    "j2g": {"A": lambda t, pc: True, "B": lambda t, pc: t["sig_close"] > pc, "C": lambda t, pc: t["sig_close"] < pc},
    "rej": {"A": lambda t, pc: True, "B": lambda t, pc: t["entry"] < t["vwap"],
            "C": lambda t, pc: t["trig_close"] < pc, "D": lambda t, pc: t["trig_m"] >= 780},
}


def stats(xs):
    n = len(xs)
    if not n:
        return {"n": 0, "win": 0.0, "total": 0.0, "avg": 0.0, "t": 0.0}
    a = sum(xs) / n
    sd = st.stdev(xs) if n > 1 else 0.0
    return {"n": n, "win": 100.0 * sum(1 for x in xs if x > 0) / n, "total": sum(xs), "avg": a,
            "t": a / (sd / n ** 0.5) if sd else 0.0}


def fmt(s):
    return "trades %4d  win %5.1f%%  total $%+9.0f  avg $%+7.2f  t %+5.2f" % (s["n"], s["win"], s["total"], s["avg"], s["t"])


def hm(m):
    return "%02d:%02d" % (m // 60, m % 60)


def main():
    folder = sys.argv[1] if len(sys.argv) > 1 else DEF_DATA
    ext = sys.argv[2] if len(sys.argv) > 2 else DEF_EXT
    yahoo = sys.argv[3] if len(sys.argv) > 3 else None
    days = load(folder, ext, yahoo)
    res = run_all(days)
    last = max(d for d, _, tr in days if tr and d != CHECK_DAY)
    print("Batch 94: two shadow-idea cards of 11 Dec 2026, QQQ 1-minute SIP %s..%s, 74 shares, after 1 cent a side"
          " and commission. Rules committed before the run." % (days[0][0], last))
    for key, cid in (("j2g", "v-qqq-j2g-bounce"), ("rej", "v-qqq-reject-short")):
        rows = [(d, t, pc) for d, t, pc in res[key] if d <= last]
        print("\n== %s" % cid)
        for v, keep in VARIANTS[key].items():
            sel = [(d, pnl(t["entry"], t["exit"], t["side"])) for d, t, pc in rows if keep(t, pc)]
            a = stats([x for _, x in sel])
            h1 = stats([x for d, x in sel if d.year <= 2021])
            h2 = stats([x for d, x in sel if d.year >= 2022])
            ok = a["t"] >= 2 and h1["total"] > 0 and h2["total"] > 0
            print("%s all years   %s" % (v, fmt(a)))
            print("   2016-2021  %s" % fmt(h1))
            print("   2022-2026  %s" % fmt(h2))
            print("   gate (t >= 2, both halves positive): %s" % ("PASS" if ok else "FAIL"))
        why = {}
        for _, t, _ in rows:
            why[t["why"]] = why.get(t["why"], 0) + 1
        print("   A exits: %s" % why)
        yrs = {}
        for d, t, _ in rows:
            yrs[d.year] = yrs.get(d.year, 0.0) + pnl(t["entry"], t["exit"], t["side"])
        print("   A by year: " + "  ".join("%d %+.0f" % (y, yrs[y]) for y in sorted(yrs)))
    chk = [(k, t) for k in ("j2g", "rej") for d, t, _ in res[k] if d == CHECK_DAY]
    print("\nSanity check, Fri 11 Dec 2026 (Yahoo 1-minute bars, not in the statistics):")
    if not any(d == CHECK_DAY for d, _, _ in days):
        print("   no data for that day")
    for k, t in chk:
        print("   %s %s at %s entry %.2f stop %.2f target %.2f -> %s at %s %.2f (%s) $%+.2f" % (
            k, "LONG" if t["side"] > 0 else "SHORT", hm(t["m"]), t["entry"], t["stop"], t["target"],
            t["why"], hm(t["exit_m"]), t["exit"], "per 74 shares after costs", pnl(t["entry"], t["exit"], t["side"])))
    for d, b, _ in days:
        if d == CHECK_DAY:
            t = j2g_day(b, 12 * 60 + 23)
            if t:
                print("   j2g looked at only from 12:23 as the live watch: LONG at %s entry %.2f stop %.2f target %.2f"
                      " -> %s at %s %.2f $%+.2f" % (hm(t["m"]), t["entry"], t["stop"], t["target"], t["why"],
                                                     hm(t["exit_m"]), t["exit"], pnl(t["entry"], t["exit"], 1)))
    if len(sys.argv) > 4 and os.path.exists(sys.argv[4]):
        iex = []
        for r in json.load(open(sys.argv[4]))["bars"]:
            t = dt.datetime.fromisoformat(r["t"].replace("Z", "+00:00"))
            tn = t.astimezone(NY)
            iex.append((int(t.timestamp()), tn.hour * 60 + tn.minute, r["o"], r["h"], r["l"], r["c"], r["v"]))
        for start, lab in ((0, "the card (from the 21st bar)"), (12 * 60 + 23, "from 12:23 as the live watch")):
            t = j2g_day(iex, start)
            if t:
                print("   j2g on the live watch's IEX bars, %s: LONG at %s entry %.2f stop %.2f target %.2f -> %s at %s"
                      " %.2f" % (lab, hm(t["m"]), t["entry"], t["stop"], t["target"], t["why"], hm(t["exit_m"]), t["exit"]))
    if any(d == CHECK_DAY for d, _, _ in days):
        for k in ("j2g", "rej"):
            if not any(kk == k for kk, _ in chk):
                print("   %s: no trade that day" % k)


if __name__ == "__main__":
    main()
