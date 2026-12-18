#!/usr/bin/env python3
"""M journal: records every QQQ M (double top) of a day the way Jose reads it on 1-minute candles, its context, and
what a short at the neck break would have done.

Jose, Fri 18 Dec 2026 ~12:43 ET sent a chart of the day's M ("m move"), then ~12:45 ET: "for brain to start developing
the m stratergy". Idea I-20261218-M2, window 4 ("Shorts JM", the short-side lab). The M family was closed on 8 Dec
2026 (batch 69 stopping rule, about 140 versions on 5-minute bars); Jose's words reopened it for the 1-minute view.

Information only. It places no orders, reads only market data (Alpaca IEX 1-minute bars; the proxy adds the keys) and
writes only trader/desk/learn/m_journal.jsonl (with --save, de-duplicated). Rules change only as a pre-registered card
version, never from this file. Every day after the 2026-12-10 end of the backtest's hold period is forward data no
backtest has seen.

The M detector (find_ms) is a pure function of the bars given and is the SAME code the pre-registered backtest uses
(research/run_m_v2.py imports it), so the journal is the live out-of-sample record of the M v2 trials.

The M, causal, read at each bar's close (constants below, written before any test ran):
  first top T1   a bar whose high is a new high of the day. While no drop is armed, a higher high moves T1.
  middle low     the lowest low after T1. The M is armed once T1 - low >= DMIN x ATR14 (daily, the 14 sessions
                 before the day). A drop deeper than DMAX x ATR14 before the second top cancels it (not an M).
  second top     the first later bar whose high is back within TOL (fraction) of T1, at least GAP_MIN minutes after
                 T1 (sooner: it is the same top, T1 moves to the higher bar and the drop must re-arm) and at most
                 GAP_MAX minutes after (later: the M expires). The neck (middle low) is frozen at that bar. T2 = the
                 highest high from that bar to the break.
  busted         any bar above T1 x (1 + TOL) before the break: a new high, a new T1.
  neck break     the first close below the neck, at most BREAK_MAX minutes after the second-top bar (else expired).
  BB break       the first close below the neck AND below the lower Bollinger band (20 closes of the session, 2
                 population standard deviations) from the neck-break bar through BB_WAIT - 1 bars after it.
  short          at the next bar's open; stop max(T1, T2) + STOP_BUF; target 1R; else flat at 15:54. A minute that
                 touches the stop and the target counts as the stop; a minute opening beyond the stop exits at its
                 open; the target fills at the target (or the open if better).
Context recorded (known at the break): F4 (09:59 close vs yesterday's close; information only), ER over the STAIR_LEN minutes into T1
(path straightness of the climb, 1-minute grid closes), the climb's direction, T1's time, volume of the 3 bars around
T2 vs the 3 bars around T1, the stretch (T1 - VWAP) / ATR14, the depth / ATR14, which M v2 trials it would enter, and
the windows' live QQQ long entries around it (live_longs: between the tops, second top to the break, after the break;
from the trade tables and trader/desk/learn/m_journal_longs.jsonl, entries the desk relays by hand).

Usage:
  python3 trader-desk/m_journal.py [--day YYYY-MM-DD | --from YYYY-MM-DD --to YYYY-MM-DD] [--tf 1|2] [--save]
"""
import argparse
import datetime as dt
import json
import math
import os
import sys
import time
import urllib.parse
import urllib.request
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "trader", "desk", "learn", "m_journal.jsonl")
NY = ZoneInfo("America/New_York")
URL = "https://data.alpaca.markets/v2/stocks/%s/bars"

# ---------------------------------------------------------------- the M (frozen with the M v2 prereg)
DMIN = 0.10       # armed: middle low at least 0.10 x ATR14 below T1
DMAX = 0.60       # cancelled: a drop deeper than 0.60 x ATR14 before the second top
TOL = 0.0005      # second top within 0.05% of T1; a high above T1 x (1 + TOL) is a new high
GAP_MIN = 10      # minutes from T1 to the second-top bar, at least
GAP_MAX = 120     # and at most
BREAK_MAX = 60    # neck break at most 60 minutes after the second-top bar
BB_N, BB_K, BB_WAIT = 20, 2.0, 5
STOP_BUF = 0.05   # stop 5 cents above the higher top
STAIR_LEN = 120   # minutes of climb into T1 for the straightness (ER) read
FLAT = 954        # 15:54
# context and windows of the four M v2 trials (research/run_m_v2.py)
E_HI = 0.297891   # 66.67th percentile of er_t1 over every dev M with a second top; frozen by run_m_v2.py MV_DESCRIBE
TREND_W = (690, 840)   # fills 11:30..14:00
ALL_W = (600, 900)     # fills 10:00..15:00 (the W4 studies' window)
TRIALS = ("M2-TREND", "M2-TREND-VOLFADE", "M2-TREND-BB", "M2-ALL")


def hm(mn):
    return "%02d:%02d" % divmod(int(mn), 60)


def er_at(m, c, i, length=STAIR_LEN):
    """Straightness of the path into bar i: |close(i) - close L minutes earlier| / sum of |1-minute grid close
    changes| over those minutes (grid: the last close at or before each minute from 09:30). L = min(length, minutes
    since 09:30). Returns (er, up) or (None, None) at 09:30."""
    g = int(m[i]) - 570
    L = min(length, g)
    if L <= 0:
        return None, None
    grid, bi, last = [], 0, c[0]
    for k in range(g - L, g + 1):
        while bi < len(m) and m[bi] <= 570 + k:
            last = c[bi]
            bi += 1
        grid.append(last)
    path = sum(abs(grid[k] - grid[k - 1]) for k in range(1, len(grid)))
    if path <= 0:
        return 0.0, grid[-1] > grid[0]
    return abs(grid[-1] - grid[0]) / path, grid[-1] > grid[0]


def lower_bb(c, i):
    if i < BB_N - 1:
        return None
    w = c[i - BB_N + 1:i + 1]
    mu = sum(w) / BB_N
    sd = math.sqrt(sum((x - mu) ** 2 for x in w) / BB_N)
    return mu - BB_K * sd


def vwap_at(h, l, c, v, i):
    pv = sum((h[k] + l[k] + c[k]) / 3.0 * v[k] for k in range(i + 1))
    vv = sum(v[k] for k in range(i + 1))
    return pv / vv if vv > 0 else c[i]


def find_ms(m, o, h, l, c, v, atr, prev_close):
    """Every M of one session that reached a second top, in time order. m: bar start minutes since midnight (09:30 =
    570); o, h, l, c, v: lists. atr: daily ATR14 known before the day (None: no M). prev_close: yesterday's last
    regular-session close (None: F4 unknown). Uses only bars up to each decision."""
    n = len(m)
    if atr is None or atr <= 0 or n < 2:
        return []
    k59 = [i for i in range(n) if m[i] <= 599]
    f4 = None
    if prev_close is not None and k59 and m[-1] >= 600:
        f4 = 1 if c[k59[-1]] > prev_close else (-1 if c[k59[-1]] < prev_close else 0)
    out = []
    hod = -1e18
    st, t1, H1, low, low_i = "NONE", None, None, None, None
    ev = None
    for i in range(n):
        new_hod = h[i] > hod
        hod = max(hod, h[i])
        if st == "BB":
            ev["bb_bars"] += 1
            lb = lower_bb(c, i)
            if c[i] < ev["neck"] and lb is not None and c[i] < lb:
                ev["bb_i"] = i
                st = "NONE"
            elif ev["bb_bars"] >= BB_WAIT:
                st = "NONE"
            if st == "BB":
                continue
            if new_hod:
                st, t1, H1, low, low_i = "DROP", i, h[i], None, None
            continue
        if st in ("TOUCH", "BREAK") and h[i] > H1 * (1 + TOL):
            if st == "BREAK":
                ev["outcome"] = "busted (new high before the break)"
                ev["end_i"] = i
                out.append(ev)
            st, t1, H1, low, low_i = "DROP", i, h[i], None, None
            continue
        if st == "NONE":
            if new_hod:
                st, t1, H1, low, low_i = "DROP", i, h[i], None, None
            continue
        if st == "DROP":
            if h[i] > H1:
                t1, H1, low, low_i = i, h[i], None, None
                continue
            if low is None or l[i] < low:
                low, low_i = l[i], i
            if H1 - low > DMAX * atr:
                st = "NONE"
            elif H1 - low >= DMIN * atr:
                st = "TOUCH"
            continue
        if st == "TOUCH":
            if h[i] >= H1 * (1 - TOL):
                gap = m[i] - m[t1]
                if gap < GAP_MIN:
                    if h[i] >= H1:
                        t1, H1 = i, h[i]
                    st, low, low_i = "DROP", None, None
                    continue
                if gap > GAP_MAX:
                    st = "NONE"
                    continue
                er, up = er_at(m, c, t1)
                v1 = sum(v[max(0, t1 - 1):t1 + 2])
                ev = {"t1_i": t1, "t1": H1, "low_i": low_i, "neck": low, "touch_i": i, "t2": h[i], "t2_i": i,
                      "depth": H1 - low, "depth_atr": (H1 - low) / atr, "gap_min": int(gap), "atr": atr,
                      "f4": f4, "er_t1": er, "climb_up": up, "v1": v1,
                      "stretch_vwap_atr": (H1 - vwap_at(h, l, c, v, t1)) / atr,
                      "brk_i": None, "bb_i": None, "outcome": None}
                st = "BREAK"
                if c[i] < low:          # the touch bar itself closes below the neck (rare)
                    pass
                else:
                    continue
            else:
                if l[i] < low:
                    low, low_i = l[i], i
                if H1 - low > DMAX * atr:
                    st = "NONE"
                continue
        if st == "BREAK":
            if h[i] > ev["t2"]:
                ev["t2"], ev["t2_i"] = h[i], i
            if c[i] < ev["neck"]:
                ev["brk_i"] = i
                ev["outcome"] = "neck break"
                ev["end_i"] = i
                p2 = ev["t2_i"]
                ev["v2"] = sum(v[max(0, p2 - 1):min(p2 + 2, i + 1)])
                ev["vol_ratio"] = ev["v2"] / ev["v1"] if ev["v1"] > 0 else None
                lb = lower_bb(c, i)
                ev["bb_at_break"] = lb
                ev["bb_bars"] = 1
                out.append(ev)
                if lb is not None and c[i] < lb:
                    ev["bb_i"] = i
                    st = "NONE"
                elif BB_WAIT > 1:
                    st = "BB"
                else:
                    st = "NONE"
                continue
            if m[i] - m[ev["touch_i"]] > BREAK_MAX:
                ev["outcome"] = "expired (no neck break within %d minutes)" % BREAK_MAX
                ev["end_i"] = i
                out.append(ev)
                st = "NONE"
            continue
    if st == "BREAK":
        ev["outcome"] = "open at the end of the data"
        ev["end_i"] = n - 1
        out.append(ev)
    return out


def short_plan(ev, m, o, sig_i, flat=FLAT):
    """(fill index, entry, stop, target) for a short at the open after bar sig_i, or None."""
    j = sig_i + 1
    if sig_i is None or j >= len(m) or m[j] >= flat:
        return None
    P = o[j]
    S = round(max(ev["t1"], ev["t2"]) + STOP_BUF, 4)
    if P >= S:
        return None
    return j, P, S, P - (S - P)


def simulate(m, o, h, l, c, j, P, S, T, flat=FLAT):
    """The engine's rules (research/run_chop_cards.sim_trade, short side, no time exit): returns (exit index, exit
    price, why); why 'open' when the data ends before an exit (live day)."""
    for k in range(j, len(m)):
        if k > j and m[k] >= flat:
            return k, o[k], "flat"
        if h[k] >= S:
            return k, (o[k] if (k > j and o[k] >= S) else S), "stop"
        if l[k] <= T:
            return k, (o[k] if (k > j and o[k] <= T) else T), "target"
    return len(m) - 1, c[-1], "open"


def staircase(ev):
    """The trend-day morning read of the TREND trials: the climb into T1 is up and its straightness (ER over the
    STAIR_LEN minutes into T1) is in the top third of the dev Ms (E_HI). F4 is recorded, not used: 18 Dec 2026, the M
    Jose showed, came on an F4 DOWN day (a gap down, then a staircase up)."""
    return bool(E_HI is not None and ev["er_t1"] is not None and ev["er_t1"] >= E_HI and ev["climb_up"])


def trials_of(ev, m, fill_i, bb_fill_i):
    """The M v2 trials this M would enter (fill minute rules as pre-registered)."""
    out = []
    tdm = staircase(ev)
    if fill_i is not None:
        fm = m[fill_i]
        if tdm and TREND_W[0] <= fm <= TREND_W[1]:
            out.append("M2-TREND")
            if ev.get("vol_ratio") is not None and ev["vol_ratio"] < 1.0:
                out.append("M2-TREND-VOLFADE")
        if ALL_W[0] <= fm <= ALL_W[1]:
            out.append("M2-ALL")
    if bb_fill_i is not None and tdm and TREND_W[0] <= m[bb_fill_i] <= TREND_W[1]:
        out.append("M2-TREND-BB")
    return sorted(out, key=TRIALS.index)


# ---------------------------------------------------------------- live data (Alpaca IEX, same fetch as wave_journal)

def fetch_range(sym, d0, d1):
    start = dt.datetime.combine(d0, dt.time(9, 30), NY).astimezone(dt.timezone.utc)
    end = dt.datetime.combine(d1, dt.time(16, 0), NY).astimezone(dt.timezone.utc)
    bars, tok = [], None
    while True:
        q = {"timeframe": "1Min", "start": start.isoformat().replace("+00:00", "Z"),
             "end": end.isoformat().replace("+00:00", "Z"), "feed": "iex", "limit": 10000}
        if tok:
            q["page_token"] = tok
        req = urllib.request.Request(URL % sym + "?" + urllib.parse.urlencode(q),
                                     headers={"APCA-API-KEY-ID": "placeholder", "APCA-API-SECRET-KEY": "placeholder"})
        with urllib.request.urlopen(req, timeout=30) as r:
            d = json.load(r)
        bars += d.get("bars") or []
        tok = d.get("next_page_token")
        if not tok:
            break
        time.sleep(1.0)
    days = {}
    for b in bars:
        t = dt.datetime.fromisoformat(b["t"].replace("Z", "+00:00")).astimezone(NY)
        if dt.time(9, 30) <= t.time() < dt.time(16, 0):
            days.setdefault(t.date(), []).append({"m": t.hour * 60 + t.minute, "o": b["o"], "h": b["h"],
                                                  "l": b["l"], "c": b["c"], "v": b["v"]})
    return days


def to_tf(bars, tf):
    if tf == 1:
        return bars
    out = {}
    for b in bars:
        k = (b["m"] - 570) // tf
        if k not in out:
            out[k] = dict(b, m=570 + k * tf)
        else:
            x = out[k]
            x["h"], x["l"], x["c"], x["v"] = max(x["h"], b["h"]), min(x["l"], b["l"]), b["c"], x["v"] + b["v"]
    return [out[k] for k in sorted(out)]


def atr14(days, day):
    """Mean true range of the 14 sessions before `day` (regular-session high/low, previous session's last close)."""
    prev = sorted(d for d in days if d < day)
    if len(prev) < 15:
        return None
    s = prev[-15:]
    trs = []
    for q0, q in zip(s[:-1], s[1:]):
        pc = days[q0][-1]["c"]
        trs.append(max(max(b["h"] for b in days[q]), pc) - min(min(b["l"] for b in days[q]), pc))
    return sum(trs) / len(trs)


# ---------------------------------------------------------------- the desk's live long entries (Jose 18 Dec 12:57 ET
# "ms are shorts"; the desk asked for one field per M: did a long-card entry happen between the two tops or after the
# neck break?). Information only, so the brain can measure how often the long cards buy the second top of an M.
PRIVATE = os.path.join(os.path.dirname(ROOT), "day-trader-desk-files", "trader", "windows")
LONG_SOURCES = (os.path.join(ROOT, "trader", "desk", "learn", "trade_table.jsonl"),
                os.path.join(PRIVATE, "W2", "trade_table.jsonl"), os.path.join(PRIVATE, "W3", "trade_table.jsonl"))
RELAYED = os.path.join(ROOT, "trader", "desk", "learn", "m_journal_longs.jsonl")   # desk-relayed entries (local)


def live_longs(day):
    """QQQ long entries of the windows on `day`: {"m": minute or None, "px", "card", "window", "where", "src"}.
    Trade tables (closed trades) first, then entries the desk relayed by hand (time may be unknown, with the desk's
    own 'where'). Duplicates (same window, card, price) are kept once."""
    out, seen = [], set()
    for p in LONG_SOURCES:
        if not os.path.exists(p):
            continue
        for line in open(p):
            r = json.loads(line)
            if r.get("day") != day.isoformat() or r.get("symbol") != "QQQ" or r.get("side") != 1:
                continue
            t = dt.datetime.fromisoformat(r["opened"]).astimezone(NY)
            k = (r.get("window"), r.get("card"), round(float(r["entry_px"]), 2))
            if k in seen:
                continue
            seen.add(k)
            out.append({"m": t.hour * 60 + t.minute, "px": float(r["entry_px"]), "card": r.get("card"),
                        "window": r.get("window"), "where": None, "src": os.path.basename(os.path.dirname(p))})
    if os.path.exists(RELAYED):
        for line in open(RELAYED):
            r = json.loads(line)
            if r.get("day") != day.isoformat():
                continue
            k = (r.get("window"), r.get("card"), round(float(r["px"]), 2))
            if k in seen:
                continue
            seen.add(k)
            mm = None
            if r.get("t"):
                hh, mi = r["t"].split(":")
                mm = int(hh) * 60 + int(mi)
            out.append({"m": mm, "px": float(r["px"]), "card": r.get("card"), "window": r.get("window"),
                        "where": r.get("where"), "src": "relayed: " + str(r.get("source"))})
    return out


def longs_in_m(ev, m, longs):
    """Classify the live long entries against one M: before T1 (from 10 minutes before), between the tops (T1 to the
    second-top bar), second top to the break, after the neck break (within 60 minutes). A relayed entry without a time
    keeps the desk's own 'where'. Also: entries priced inside the M's top range (neck to the higher top)."""
    if not longs:
        return {"n": 0, "between_tops": 0, "t2_to_break": 0, "after_break": 0, "before_t1": 0, "time_unknown": 0,
                "in_top_range": 0, "bought_second_top": False, "entries": []}
    t1m, t2m = m[ev["t1_i"]], m[ev["t2_i"]]
    bm = m[ev["brk_i"]] if ev["brk_i"] is not None else None
    endm = m[ev["end_i"]] if ev.get("end_i") is not None else m[-1]
    top = max(ev["t1"], ev["t2"])
    res = {"n": 0, "between_tops": 0, "t2_to_break": 0, "after_break": 0, "before_t1": 0, "time_unknown": 0,
           "in_top_range": 0, "entries": []}
    for z in longs:
        w = None
        if z["m"] is None:
            w = z.get("where") or "time unknown"
            res["time_unknown"] += 1
            if not (ev["neck"] <= z["px"] <= top + 0.05):
                continue
        elif t1m - 10 <= z["m"] < t1m:
            w = "before_t1"
        elif t1m <= z["m"] <= t2m:
            w = "between_tops"
        elif t2m < z["m"] <= (bm if bm is not None else endm):
            w = "t2_to_break" if bm is not None else "after_t2 (no break)"
        elif bm is not None and bm < z["m"] <= bm + 60:
            w = "after_break"
        else:
            continue
        if w in res:
            res[w] += 1
        if "between" in str(w) and z["m"] is None:
            res["between_tops"] += 1
        if ev["neck"] <= z["px"] <= top + 0.05:
            res["in_top_range"] += 1
        res["n"] += 1
        res["entries"].append({"t": hm(z["m"]) if z["m"] is not None else None, "px": z["px"], "card": z["card"],
                               "window": z["window"], "where": w, "src": z["src"]})
    res["bought_second_top"] = bool(res["between_tops"] or res["t2_to_break"])
    return res


def journal_day(days, day, tf=1, sym="QQQ"):
    bars = days.get(day) or []
    if len(bars) < 40:
        return []
    prev = sorted(d for d in days if d < day)
    pc = days[prev[-1]][-1]["c"] if prev else None
    atr = atr14(days, day)
    B = to_tf(bars, tf)
    m, o, h, l, c, v = ([b[k] for b in B] for k in ("m", "o", "h", "l", "c", "v"))
    flat = FLAT if m[-1] >= 900 or day == dt.datetime.now(NY).date() else m[-1] - 5   # early close: 5 min before
    rows = []
    longs = live_longs(day)
    for ev in find_ms(m, o, h, l, c, v, atr, pc):
        r = {"day": day.isoformat(), "sym": sym, "tf": tf, "feed": "iex", "source": "m_journal.py",
             "t1_t": hm(m[ev["t1_i"]]), "t1": ev["t1"], "mid_low": ev["neck"], "mid_low_t": hm(m[ev["low_i"]]),
             "touch_t": hm(m[ev["touch_i"]]), "t2": ev["t2"], "t2_t": hm(m[ev["t2_i"]]),
             "top_diff": round(ev["t2"] - ev["t1"], 4), "gap_min": ev["gap_min"], "depth": round(ev["depth"], 4),
             "depth_atr": round(ev["depth_atr"], 3), "atr14": round(atr, 3), "outcome": ev["outcome"],
             "break_t": hm(m[ev["brk_i"]]) if ev["brk_i"] is not None else None,
             "break_close": c[ev["brk_i"]] if ev["brk_i"] is not None else None,
             "bb_break_t": hm(m[ev["bb_i"]]) if ev["bb_i"] is not None else None,
             "f4": ev["f4"], "er_t1": round(ev["er_t1"], 3) if ev["er_t1"] is not None else None,
             "climb_up": ev["climb_up"],
             "staircase": staircase(ev),
             "t1_hour": hm(m[ev["t1_i"]])[:2], "vol_ratio": round(ev["vol_ratio"], 3) if ev.get("vol_ratio") else None,
             "stretch_vwap_atr": round(ev["stretch_vwap_atr"], 3)}
        plan = short_plan(ev, m, o, ev["brk_i"], flat) if ev["brk_i"] is not None else None
        bbp = short_plan(ev, m, o, ev["bb_i"], flat) if ev["bb_i"] is not None else None
        r["trials"] = trials_of(ev, m, plan[0] if plan else None, bbp[0] if bbp else None)
        r["live_longs"] = longs_in_m(ev, m, longs)
        for tag, p in (("neck", plan), ("bb", bbp)):
            if not p:
                r[tag + "_short"] = None
                continue
            j, P, S, T = p
            k, xp, why = simulate(m, o, h, l, c, j, P, S, T, flat)
            q = int(min(math.floor(100.0 / (S - P) + 1e-9), math.floor(200000.0 / P)))
            r[tag + "_short"] = {"entry_t": hm(m[j]), "entry": P, "stop": S, "target": round(T, 4),
                                 "exit_t": hm(m[k]), "exit": xp, "why": why, "R": round((P - xp) / (S - P), 3),
                                 "shares": q, "usd_1c": round(q * (P - xp) - 2 * q * 0.0135, 2)}
        rows.append(r)
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--day", default=None, help="YYYY-MM-DD (default: today, New York)")
    ap.add_argument("--from", dest="d0", default=None)
    ap.add_argument("--to", dest="d1", default=None)
    ap.add_argument("--tf", type=int, default=1, choices=(1, 2))
    ap.add_argument("--save", action="store_true", help="append to trader/desk/learn/m_journal.jsonl")
    a = ap.parse_args()
    if a.d0:
        d0 = dt.date.fromisoformat(a.d0)
        d1 = dt.date.fromisoformat(a.d1) if a.d1 else dt.datetime.now(NY).date()
    else:
        d0 = d1 = dt.date.fromisoformat(a.day) if a.day else dt.datetime.now(NY).date()
    days = fetch_range("QQQ", d0 - dt.timedelta(days=30), d1)
    rows = []
    for day in sorted(d for d in days if d0 <= d <= d1):
        rows += journal_day(days, day, a.tf)
    if a.save:
        old = set()
        if os.path.exists(OUT):
            for line in open(OUT):
                x = json.loads(line)
                old.add((x["day"], x["tf"], x["t1_t"], x["touch_t"]))
        os.makedirs(os.path.dirname(OUT), exist_ok=True)
        with open(OUT, "a") as f:
            for r in rows:
                if (r["day"], r["tf"], r["t1_t"], r["touch_t"]) not in old:
                    f.write(json.dumps(r) + "\n")
    print("M journal %s..%s (%d-minute bars, IEX): %d Ms with a second top (information only, no orders)" % (
        d0, d1, a.tf, len(rows)))
    print("%-10s %-5s %-8s %-5s %-8s %-5s %-8s %4s %5s %-5s %-6s %-4s %5s %5s | %-26s | %s" % (
        "day", "T1", "top1", "low_t", "mid_low", "T2", "top2", "gap", "d/ATR", "break", "BB", "F4", "ER", "vol2/1",
        "neck-break short", "trials / live longs (between tops, T2-break, after break)"))
    for r in rows:
        s = r["neck_short"]
        ss = ("%s %.2f->%s %.2f %s %+.2fR" % (s["entry_t"], s["entry"], s["exit_t"], s["exit"], s["why"], s["R"])
              if s else "-")
        print("%-10s %-5s %-8.2f %-5s %-8.2f %-5s %-8.2f %4d %5.2f %-5s %-6s %-4s %5s %5s | %-26s | %s" % (
            r["day"], r["t1_t"], r["t1"], r["mid_low_t"], r["mid_low"], r["t2_t"], r["t2"], r["gap_min"],
            r["depth_atr"], r["break_t"] or "-", r["bb_break_t"] or "-", r["f4"],
            "%.2f" % r["er_t1"] if r["er_t1"] is not None else "-",
            "%.2f" % r["vol_ratio"] if r["vol_ratio"] else "-", ss, (",".join(r["trials"]) or "-") + " / %d,%d,%d" % (
                r["live_longs"]["between_tops"], r["live_longs"]["t2_to_break"], r["live_longs"]["after_break"])))
    br = [r for r in rows if r["neck_short"]]
    if br:
        print("neck-break shorts: %d, sum R %+.2f, wins %d, stops %d, flat %d, open %d" % (
            len(br), sum(r["neck_short"]["R"] for r in br), sum(r["neck_short"]["why"] == "target" for r in br),
            sum(r["neck_short"]["why"] == "stop" for r in br), sum(r["neck_short"]["why"] == "flat" for r in br),
            sum(r["neck_short"]["why"] == "open" for r in br)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
