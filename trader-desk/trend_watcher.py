"""THE WATCHER: a trend watcher for QQQ (Jose, 14 Dec 2026: "an agent who is just called
the watcher ... his only job is to start calculating trends in the day").

Alerts only. It places no orders and changes no rule. Every minute it reads:
  1. the trend reads the live gate uses (desk.trend_read: DAY, OPEN, F1, F2, F4), and
  2. the trend-turn reading (research/trend_turn_watch.py): a new up trend FORMING after the
     day low (rising lows under a ceiling) or a new down trend after the day high, and when
     it is CONFIRMED (close through the ceiling / floor).
It prints a line only when something changes, plus a TREND REPORT every 15 minutes (Jose, 14 Dec
2026 ~14:50: "every 15 minutes ... an update of ... where the trend is going"), and logs every line to
trader/desk/watcher.jsonl.

TREND LINE (Jose, 14 Dec 2026 ~14:55: "draw that line in your memory so that you can keep testing if it
keeps hitting that line"): from the pivot of the current intermediate trend (the low of an UP leg, the
high of a DOWN leg) the Watcher draws the line under the 5-minute lows (over the 5-minute highs) that no
low has gone through: the steepest line from the pivot that every later low sits on or above. It counts
TOUCHES (a 5-minute low within 0.15 ATR of the line, 15+ minutes apart) and says HOLDING / TESTING /
BROKEN. A dip under the line that is taken back within 10 minutes counts as a touch that held (the line is
redrawn under it); BROKEN = the last two completed 5-minute closes under the line drawn before them.

From 14 Dec ~14:57 the report comes every 5 minutes (Jose: "make it every 5 minutes").
From Tue 15 Dec 2026 ~09:15 ET it comes every 3 minutes (Jose: "change the check it does from every 5 mins to every
3 mins"): REPORT_EVERY below. The market is still read every minute (--every 60).

TREND REPORT (information only, untested; batch 104 scores this kind of read): a zigzag on today's
1-minute closes at two sizes. INTERMEDIATE trend: it turns only after a move of 0.25 x ADR20 against it;
DAY trend: 0.50 x ADR20 (ADR20 = mean high - low of the last 20 sessions). A small dip under a line
that is taken back (Jose's false break, 14 Dec 14:30) does not turn it. Each report names the price
that WOULD turn the trend.

V2 ON TRIAL (batch 104's chosen detectors, information only: it changes no gate and places no orders; it has
not passed its locked test). Appended to each 5-minute report, replayed from 09:30 over today's completed
1-minute bars at every report, so it reads the same after a restart.
  INTERMEDIATE v2: turns only when the zigzag-confirm at 0.7 x R (R = 0.25 x ADR20) and the 1-minute
  Supertrend (ATR 14, multiplier 3.0) agree; otherwise the last agreed trend is kept.
  DAY v2: turns only when the 1-minute Supertrend (14, 3.0) and BREAK WITH GRACE on the zigzag at 0.5 x R
  (R = 0.50 x ADR20; a break needs a close 0.25 x ATR5 past the line and no close back within 5 minutes) agree;
  otherwise the last agreed trend is kept.

END-OF-DAY DIARY (eod, run after the close): the day's TRUE trend legs at both levels (batch 104's answer key), what
each reader said (the old verdict, the zigzag TREND REPORT, V2 ON TRIAL) and how it did against them (agreement, lag,
captured share, false flips, one plain line per mistake). Appends a record to trader/desk/watcher_days.jsonl and a
dated section to trader/desk/watcher_diary.md. learn prints the running scoreboard over the recorded days. Both are
information only: they change no rule.

Usage: python3 trend_watcher.py [--until HH:MM] [--every 60]
       python3 trend_watcher.py eod [--date YYYY-MM-DD] [--dry]
       python3 trend_watcher.py learn [--partial]
"""
import argparse
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "research"))

import desk  # noqa: E402
import trend_turn_watch as turn  # noqa: E402

LOG = os.path.join(ROOT, "trader", "desk", "watcher.jsonl")
KEYS = ("DAY", "OPEN", "F1", "F2", "F4")

REPORT_EVERY = 3  # minutes between TREND REPORTs (was 5; Jose, 15 Dec 2026)


def verdict(r):
    """One plain word for Jose: what the day says now."""
    votes = [r[k] for k in ("DAY", "F1", "F2")]
    if all(v == "UP" for v in votes):
        return "BUYERS in control: longs only"
    if all(v == "DOWN" for v in votes):
        return "SELLERS in control: shorts only"
    return "MIXED: the reads disagree, the gate lets no new trade through on a check against it"


def candles(b, n=20, prev=None):
    """Jose's candle count (14 Dec 2026): over the last n one-minute bars, count green vs red
    candles. BUYERS = 5+ more greens, SELLERS = 5+ more reds, else EVEN. Body sizes are shown too.
    On 14 Dec it said BUYERS at 11:20-11:30 although price then fell (small greens, big reds), and
    BUYERS at 12:50 after the low (right). Information only until tested."""
    w = b[-n:]
    g = [x for x in w if x["c"] > x["o"]]
    r = [x for x in w if x["c"] < x["o"]]
    gb = sum(x["c"] - x["o"] for x in g)
    rb = sum(x["o"] - x["c"] for x in r)
    d = len(g) - len(r)
    # buffer: once BUYERS it stays until the lead falls to +1 or less (mirror for SELLERS)
    if d >= 5 or (prev == "BUYERS" and d > 1):
        st = "BUYERS"
    elif d <= -5 or (prev == "SELLERS" and d < -1):
        st = "SELLERS"
    else:
        st = "EVEN"
    return st, len(g), len(r), round(gb, 2), round(rb, 2)


def votes(b, r, side):
    """Jose 14 Dec 2026: decide with everything together. Witnesses for a turn to side (+1 up, -1 down),
    counted from the day low (up) or high (down): candle count, candle size (bodies), volume,
    the DAY read, and price vs VWAP. Returns (yes votes, total, detail)."""
    k = (min(range(len(b)), key=lambda i: b[i]["l"]) if side > 0 else max(range(len(b)), key=lambda i: b[i]["h"]))
    s = b[k:]
    g = [x for x in s if x["c"] > x["o"]]
    d = [x for x in s if x["c"] < x["o"]]
    up, dn = (g, d) if side > 0 else (d, g)
    det = {
        "count": len(up) > len(dn),
        "size": sum(abs(x["c"] - x["o"]) for x in up) > sum(abs(x["c"] - x["o"]) for x in dn),
        "volume": sum(x["v"] for x in up) > sum(x["v"] for x in dn),
        "day read": r["DAY"] == ("UP" if side > 0 else "DOWN"),
        "vwap": (r["last"] > r["vwap"]) if side > 0 else (r["last"] < r["vwap"]),
    }
    return sum(det.values()), len(det), det


def adr20(day=None):
    """Mean session high - low of the last 20 completed sessions before day (default today; 15-minute SIP bars)."""
    import datetime as _dt
    today = day or desk.core.now_ny().date()
    got = desk.data.alpaca_bars(["QQQ"], today - _dt.timedelta(days=35), today - _dt.timedelta(days=1),
                                seconds=900, feed="sip").get("QQQ") or []
    rng = []
    for d in desk.core.days_in(got)[-20:]:
        day = desk.core.regular(got, d)
        if day:
            rng.append(max(x["h"] for x in day) - min(x["l"] for x in day))
    return sum(rng) / len(rng) if rng else None


def zigzag(b, R):
    """Live zigzag on 1-minute closes. Returns dict(dir, since, pivot, pivot_time, best, flip)."""
    if not b or not R:
        return None
    hi = lo = b[0]["c"]
    hi_t = lo_t = b[0]["hm"]
    d, piv, piv_t = None, None, None
    for x in b:
        c = x["c"]
        if d is None:
            if c > hi:
                hi, hi_t = c, x["hm"]
            if c < lo:
                lo, lo_t = c, x["hm"]
            if c - lo >= R:
                d, piv, piv_t, hi, hi_t = "UP", lo, lo_t, c, x["hm"]
            elif hi - c >= R:
                d, piv, piv_t, lo, lo_t = "DOWN", hi, hi_t, c, x["hm"]
        elif d == "UP":
            if c > hi:
                hi, hi_t = c, x["hm"]
            if hi - c >= R:
                d, piv, piv_t, lo, lo_t = "DOWN", hi, hi_t, c, x["hm"]
        else:
            if c < lo:
                lo, lo_t = c, x["hm"]
            if c - lo >= R:
                d, piv, piv_t, hi, hi_t = "UP", lo, lo_t, c, x["hm"]
    if d is None:
        return {"dir": "NONE", "up_at": round(lo + R, 2), "down_at": round(hi - R, 2)}
    best = hi if d == "UP" else lo
    return {"dir": d, "pivot": round(piv, 2), "pivot_time": piv_t, "best": round(best, 2),
            "flip": round(best - R if d == "UP" else best + R, 2)}


def zz_text(name, z):
    if not z:
        return "%s n/a" % name
    if z["dir"] == "NONE":
        return "%s NOT SET YET (UP above %.2f, DOWN below %.2f)" % (name, z["up_at"], z["down_at"])
    return "%s %s since the %s %.2f at %s, %s so far %.2f, turns %s only %s %.2f" % (
        name, z["dir"], "low" if z["dir"] == "UP" else "high", z["pivot"], z["pivot_time"],
        "best" if z["dir"] == "UP" else "lowest", z["best"], "DOWN" if z["dir"] == "UP" else "UP",
        "below" if z["dir"] == "UP" else "above", z["flip"])


# ---------------------------------------------------------------- V2 ON TRIAL (batch 104, information only)
# Ported from research/run_batch104.py (supertrend, det_zz, run_batch99 five_min / ATR, Ctx.combine "hold") so the
# Watcher does not import research code at run time. Parameters: trader/research/watcher_v_next.json.
V2_ST = (14, 3.0)                        # 1-minute Supertrend: Wilder ATR 14, multiplier 3.0, hl2 basis
V2_ZZ = {"INT": (0.25, 0.7, 0.0, 0),     # zigzag-confirm: R = 0.25 x ADR20, k 0.7
         "DAY": (0.50, 0.5, 0.25, 5)}    # break with grace: R = 0.50 x ADR20, k 0.5, b 0.25 x ATR5, G 5 minutes


def v2_supertrend(b, n=14, mult=3.0):
    """Supertrend trend state (+1 / -1) at each 1-minute bar (run_batch104.supertrend)."""
    out = []
    atr = fub = flb = pc = None
    trend = 1
    for x in b:
        hh, ll, cc = x["h"], x["l"], x["c"]
        tr = hh - ll if pc is None else max(hh - ll, abs(hh - pc), abs(ll - pc))
        atr = tr if atr is None else atr + (tr - atr) / n
        hl2 = (hh + ll) / 2
        bub, blb = hl2 + mult * atr, hl2 - mult * atr
        if fub is None:
            nfub, nflb = bub, blb
        else:
            nfub = bub if (bub < fub or pc > fub) else fub
            nflb = blb if (blb > flb or pc < flb) else flb
            if trend < 0 and cc > fub:
                trend = 1
            elif trend > 0 and cc < flb:
                trend = -1
        fub, flb, pc = nfub, nflb, cc
        out.append(trend)
    return out


def v2_atr5(b):
    """5-minute ATR14 of the last COMPLETED 5-minute bar at each 1-minute close (run_batch99.five_min / ATR, today
    only: 0 before the first 5-minute bar completes). A forming 5-minute bar is not used."""
    B = []
    for i, x in enumerate(b):
        k = (x["m"] - 570) // 5
        if B and B[-1]["k"] == k:
            o = B[-1]
            o["h"], o["l"], o["c"], o["last"] = max(o["h"], x["h"]), min(o["l"], x["l"]), x["c"], i
        else:
            B.append({"k": k, "h": x["h"], "l": x["l"], "c": x["c"], "last": i})
    trs, pc, at = [], None, {}
    for j, o in enumerate(B):
        tr = o["h"] - o["l"] if pc is None else max(o["h"] - o["l"], abs(o["h"] - pc), abs(o["l"] - pc))
        pc = o["c"]
        trs = (trs + [tr])[-14:]
        done = j < len(B) - 1 or b[o["last"]]["m"] == 570 + 5 * o["k"] + 4
        if done:
            at[o["last"]] = sum(trs) / len(trs)
    out, cur = [], 0.0
    for i in range(len(b)):
        cur = at.get(i, cur)
        out.append(cur)
    return out


def v2_zz(c, A, R, k, bb=0.0, G=0):
    """Zigzag-confirm (bb = 0, G = 0) or BREAK WITH GRACE on it, on one session's 1-minute closes
    (run_batch104.det_zz). Returns +1 / -1 / 0 at each bar."""
    eps = 1e-9
    th = k * R
    out = []
    st, hi, lo, ext, pend = 0, c[0], c[0], None, None
    for i, x in enumerate(c):
        if st == 0:
            hi, lo = max(hi, x), min(lo, x)
            if x - lo >= th - eps:
                st, ext = 1, x
            elif hi - x >= th - eps:
                st, ext = -1, x
        elif pend is None:
            if (x > ext) if st == 1 else (x < ext):
                ext = x
            elif st * (ext - x) >= th + bb * A[i] - eps:
                if G == 0:
                    st, ext = -st, x
                else:
                    pend = [i, ext - st * th, x]          # start, the line, the extreme since the break
        else:
            if (x < pend[2]) if st == 1 else (x > pend[2]):
                pend[2] = x
            if (x > pend[1]) if st == 1 else (x < pend[1]):
                pend = None                                # false break: the trend is kept
                if (x > ext) if st == 1 else (x < ext):
                    ext = x
            elif i - pend[0] >= G:
                st, ext, pend = -st, pend[2], None
        out.append(st)
    return out


def v2_hold(a, b):
    """Two detectors agreeing (hold): the trend changes only when both say the same; else the last agreed trend."""
    out, s = [], 0
    for x, y in zip(a, b):
        if x == y and x != 0:
            s = x
        out.append(s)
    return out


def v2_read(b, adr, now=None):
    """Replay of today's completed regular-session 1-minute bars from 09:30. Returns {INT: (dir, since), DAY: ...,
    changes: {INT: [(hm, dir)], DAY: [...]}} or None."""
    import datetime as _dt
    if not adr:
        return None
    now = time.time() if now is None else now
    bb = []
    for x in b:
        h, mi = map(int, x["hm"].split(":"))
        m = h * 60 + mi
        ts = _dt.datetime.fromisoformat(x["t"].replace("Z", "+00:00")).timestamp()
        if 570 <= m < 960 and ts + 60 <= now:
            bb.append(dict(x, m=m))
    if not bb:
        return None
    word = {1: "UP", -1: "DOWN", 0: "NONE"}
    c = [x["c"] for x in bb]
    st = v2_supertrend(bb, *V2_ST)
    A = v2_atr5(bb)
    out = {"changes": {}}
    for lvl, (frac, k, b_, G) in V2_ZZ.items():
        zz = v2_zz(c, A, frac * adr, k, b_, G)
        v = v2_hold(zz, st)
        ch = [(bb[i]["hm"], word[v[i]]) for i in range(len(v)) if v[i] != (v[i - 1] if i else 0)]
        out["changes"][lvl] = ch
        out[lvl] = (word[v[-1]], ch[-1][0] if ch else None)
    return out


def v2_text(v):
    if not v:
        return "V2 ON TRIAL n/a"
    def one(name, d):
        return "%s NOT SET YET" % name if d[0] == "NONE" else "%s %s since %s" % (name, d[0], d[1])
    return "V2 ON TRIAL: %s, %s (info only, not yet passed)" % (one("INTERMEDIATE", v["INT"]), one("DAY", v["DAY"]))


def five_bars(b):
    """Completed-or-not 5-minute bars from 1-minute bars (clock aligned): list of dicts with t (minutes)."""
    out = {}
    for x in b:
        h, m = map(int, x["hm"].split(":"))
        k = (h * 60 + m) // 5 * 5
        o = out.get(k)
        if o is None:
            out[k] = {"t": k, "o": x["o"], "h": x["h"], "l": x["l"], "c": x["c"]}
        else:
            o["h"], o["l"], o["c"] = max(o["h"], x["h"]), min(o["l"], x["l"]), x["c"]
    return [out[k] for k in sorted(out)]


def hhmm(k):
    return "%02d:%02d" % (k // 60, k % 60)


def trend_line(b, z):
    """Line from the intermediate pivot under the 5-minute lows (UP) or over the highs (DOWN)."""
    if not z or z.get("dir") not in ("UP", "DOWN"):
        return None
    up = z["dir"] == "UP"
    B = five_bars(b)
    if len(B) < 4:
        return None
    trs = [B[0]["h"] - B[0]["l"]] + [max(x["h"] - x["l"], abs(x["h"] - p["c"]), abs(x["l"] - p["c"])) for p, x in zip(B, B[1:])]
    atr = sum(trs[-14:]) / len(trs[-14:])
    ph, pm = map(int, z["pivot_time"].split(":"))
    pk = (ph * 60 + pm) // 5 * 5
    idx = next((i for i, x in enumerate(B) if x["t"] == pk), None)
    if idx is None:
        return None
    P = B[idx]["l"] if up else B[idx]["h"]
    later = B[idx + 1:]
    done = later[:-1]                     # the last 5-minute bar may still be forming

    def fit(bars):
        sl = None
        for x in bars:
            v = x["l"] if up else x["h"]
            s1 = (v - P) / (x["t"] - pk)
            sl = s1 if sl is None else (min(sl, s1) if up else max(sl, s1))
        return sl

    if len(done) < 3:
        return None
    # BROKEN: the last two completed closes beyond the line drawn through the bars before them
    base = fit(done[:-2]) if len(done) > 2 else None
    broken = False
    if base is not None:
        lv = [P + base * (x["t"] - pk) for x in done[-2:]]
        broken = all((x["c"] < v) if up else (x["c"] > v) for x, v in zip(done[-2:], lv))
    slope = fit(done)
    now_k = later[-1]["t"]
    line_now = P + slope * (now_k + 5 - pk)
    tol = 0.15 * atr
    touches, lastt = [], None
    for x in done:
        v = x["l"] if up else x["h"]
        lv = P + slope * (x["t"] - pk)
        if abs(v - lv) <= tol and (lastt is None or x["t"] - lastt >= 15):
            touches.append(hhmm(x["t"]))
            lastt = x["t"]
    last = b[-1]["c"]
    if broken:
        status = "BROKEN (two 5-minute closes %s it)" % ("under" if up else "over")
    elif abs((later[-1]["l"] if up else later[-1]["h"]) - line_now) <= tol:
        status = "TESTING it now"
    else:
        status = "HOLDING"
    return {"dir": z["dir"], "from": round(P, 2), "from_time": hhmm(pk), "slope_per_hour": round(slope * 60, 2),
            "line_now": round(line_now, 2), "touches": touches, "status": status, "last": last}


def tl_text(t):
    if not t:
        return "TREND LINE not drawn yet"
    return "%s LINE from %.2f (%s), %+.2f an hour, now at %.2f, price %.2f, touches %d (%s), %s" % (
        "RISING" if t["dir"] == "UP" else "FALLING", t["from"], t["from_time"], t["slope_per_hour"], t["line_now"],
        t["last"], len(t["touches"]), " ".join(t["touches"]) or "none", t["status"])


def trend_report(hm, r, now, b, cs, adr):
    """The 5-minute TREND REPORT: (text, log record)."""
    zi = zigzag(b, 0.25 * adr) if adr else None
    zd = zigzag(b, 0.50 * adr) if adr else None
    try:
        tl = trend_line(b, zi)
    except Exception:
        tl = None
    try:
        v2 = v2_read(b, adr)
    except Exception:
        v2 = None
    text = "WATCHER %s TREND REPORT: QQQ %.2f, VWAP %.2f (%s) | %s | %s | %s | candles %s %d green %d red | reads %s | %s | %s" % (
        hm, r["last"], r["vwap"], "above" if r["last"] > r["vwap"] else "below",
        zz_text("INTERMEDIATE", zi), tl_text(tl), zz_text("DAY", zd), cs[0], cs[1], cs[2],
        " ".join("%s %s" % (k, now[k]) for k in KEYS), verdict(r), v2_text(v2))
    rec = {"time": hm, "kind": "report", "last": r["last"], "vwap": r["vwap"], "adr20": adr,
           "intermediate": zi, "line": tl, "day": zd, "candles": cs[0], "v2_on_trial": v2, **now}
    return text, rec


def say(text, rec):
    print(text, flush=True)
    rec.setdefault("date", turn.ny_now().strftime("%Y-%m-%d"))   # the end-of-day diary reads the log by date
    try:
        with open(LOG, "a") as f:
            f.write(json.dumps(rec) + "\n")
    except OSError:
        pass


# ---------------------------------------------------------------- END-OF-DAY DIARY (eod) and the SCOREBOARD (learn)
# Information only: it reads bars and the Watcher's log, grades what was said against the day's true trends and
# writes trader/desk/watcher_days.jsonl and trader/desk/watcher_diary.md. It changes no rule and places no orders.
# THE TRUTH is batch 104's answer key (research/run_batch104.py zz_pivots, reanchor, merge_legs, Truth), ported here
# so nothing from research/ is imported at run time: a zigzag on the session's 1-minute closes, INTERMEDIATE R = 0.25
# x ADR20 with legs of 15+ minutes, DAY R = 0.50 x ADR20 with legs of 45+ minutes (ADR20 = adr20() above).
# THE GRADES follow batch 104 section 2 with batch 104b's amended lag:
#   agreement = share of the labelled minutes (after a leg's start pivot up to and including its end pivot) where the
#     call equals the truth (NONE counts wrong);
#   per true leg: CAUGHT at the first minute j after the start pivot (up to the end pivot) where the call CHANGES to
#     the leg's direction and holds 5 minutes; lag = minutes from the pivot to j; a call already standing at the
#     pivot does not count (batch 104b); captured = the share of the pivot-to-pivot move still left at j (0 to 1);
#   false flips = changes of call to UP or DOWN that changed again within 15 minutes OR went against the true trend
#     at that minute (batch 104's own count, which needs both, is kept as ff_b104 for the research).
# A call at HH:MM is made on the close of the HH:MM bar (the log stamps it one minute later, when it was said).
# THE READERS: B3 = the old verdict (DAY, F1, F2 all UP = UP, all DOWN = DOWN, else NONE), ZZ = the live zigzag TREND
# REPORT (speaks every 5 minutes), V2 = V2 ON TRIAL (replayed over the whole day). B3 and ZZ come from the log where
# the Watcher was running and are replayed on the day's bars where it was not (desk.trend_read and zigzag() as live).
DAYS_LOG = os.path.join(ROOT, "trader", "desk", "watcher_days.jsonl")
DIARY = os.path.join(ROOT, "trader", "desk", "watcher_diary.md")
TRUTH_LEVELS = (("INT", "intermediate", 0.25, 15), ("DAY", "day", 0.50, 45))
READERS = (("B3", "the old verdict (B3)"), ("ZZ", "the zigzag TREND REPORT"), ("V2", "V2 ON TRIAL"))
HOLD, FF_WIN, EPS = 5, 15, 1e-9
WORD = {1: "UP", -1: "DOWN", 0: "NONE"}
SIGN = {"UP": 1, "DOWN": -1}


def truth_pivots(c, R):
    """run_batch104.zz_pivots: [index, +1 high / -1 low] pivots of a zigzag on closes c with reversal R."""
    piv = []
    hi = lo = c[0]
    hi_i = lo_i = 0
    d, ext, ext_i = 0, None, None
    for j in range(1, len(c)):
        x = c[j]
        if d == 0:
            if x > hi:
                hi, hi_i = x, j
            if x < lo:
                lo, lo_i = x, j
            if x - lo >= R - EPS:
                piv.append([lo_i, -1])
                d, ext, ext_i = 1, x, j
            elif hi - x >= R - EPS:
                piv.append([hi_i, 1])
                d, ext, ext_i = -1, x, j
        elif d == 1:
            if x > ext:
                ext, ext_i = x, j
            elif ext - x >= R - EPS:
                piv.append([ext_i, 1])
                d, ext, ext_i = -1, x, j
        else:
            if x < ext:
                ext, ext_i = x, j
            elif x - ext >= R - EPS:
                piv.append([ext_i, -1])
                d, ext, ext_i = 1, x, j
    if d != 0:
        piv.append([ext_i, d])
    return piv


def _reanchor(piv, j, c):
    """run_batch104.reanchor: a high to the highest close, a low to the lowest (first bar holding it), strictly
    between its neighbouring pivots."""
    lo_b = piv[j - 1][0] + 1 if j > 0 else 0
    hi_b = piv[j + 1][0] - 1 if j < len(piv) - 1 else len(c) - 1
    rng = range(lo_b, hi_b + 1)
    piv[j][0] = max(rng, key=lambda i: (c[i], -i)) if piv[j][1] > 0 else min(rng, key=lambda i: (c[i], i))


def truth_merge(piv, c, m, dmin):
    """run_batch104.merge_legs: remove legs shorter than dmin minutes, the shortest first."""
    piv = [list(p) for p in piv]
    while len(piv) >= 2:
        K = len(piv) - 1
        best = min((m[piv[k + 1][0]] - m[piv[k][0]], abs(c[piv[k + 1][0]] - c[piv[k][0]]), k) for k in range(K))
        if best[0] >= dmin:
            break
        k = best[2]
        if K == 1:
            return []
        if k == 0:
            del piv[0]
            _reanchor(piv, 0, c)
        elif k == K - 1:
            del piv[-1]
            _reanchor(piv, len(piv) - 1, c)
        else:
            del piv[k:k + 2]
            _reanchor(piv, k - 1, c)
            _reanchor(piv, k, c)
    return piv


def truth_legs(bars, R, dmin):
    """The day's true legs (batch 104 Truth for one session): list of dicts with bar indices a (start), b (end)."""
    if not bars or not R:
        return []
    c = [x["c"] for x in bars]
    m = [x["m"] for x in bars]
    piv = truth_merge(truth_pivots(c, R), c, m, dmin)
    legs = []
    for k in range(len(piv) - 1):
        a, b = piv[k][0], piv[k + 1][0]
        d = 1 if piv[k + 1][1] > 0 else -1
        legs.append({"dir": WORD[d], "d": d, "a": a, "b": b, "start_time": bars[a]["hm"], "start_price": c[a],
                     "end_time": bars[b]["hm"], "end_price": c[b], "size": round(c[b] - c[a], 2),
                     "pct": round(100.0 * (c[b] - c[a]) / c[a], 2), "minutes": m[b] - m[a]})
    return legs


def truth_labels(n, legs):
    lab = [0] * n
    for g in legs:
        for i in range(g["a"] + 1, g["b"] + 1):
            lab[i] = g["d"]
    return lab


def changes_of(bars, call, src=None):
    """[[HH:MM, word, source]] at every change of call (the first minute included when it is not NONE)."""
    out = []
    for i, v in enumerate(call):
        if v != (call[i - 1] if i else 0):
            out.append([bars[i]["hm"], WORD[v]] + ([src[i]] if src else []))
    return out


def _leg_at(legs, i):
    return next((g for g in legs if g["a"] < i <= g["b"]), None)


def grade(bars, legs, lab, call):
    """One reader on one level for one day (see the block comment above)."""
    n = len(call)
    c = [x["c"] for x in bars]
    m = [x["m"] for x in bars]
    held = [all(call[q] == call[j] for q in range(j, min(j + HOLD, n))) for j in range(n)]
    lm = [i for i in range(n) if lab[i]]
    agree = sum(1 for i in lm if call[i] == lab[i]) / float(len(lm)) if lm else None
    out_legs, mistakes = [], []
    for g in legs:
        a, b, d = g["a"], g["b"], g["d"]
        j = next((q for q in range(a + 1, b + 1) if call[q] == d and call[q - 1] != d and held[q]), None)
        tot = d * (c[b] - c[a])
        r = {"dir": g["dir"], "start_time": g["start_time"], "end_time": g["end_time"], "caught": j is not None}
        if j is None:
            r.update({"lag": None, "captured": 0.0, "called_at": None})
            mistakes.append("missed the %s leg %s %.2f -> %s %.2f (%+.2f): no new %s call that held %d minutes before"
                            " %s%s" % (g["dir"], g["start_time"], g["start_price"], g["end_time"], g["end_price"],
                                       g["size"], g["dir"], HOLD, g["end_time"],
                                       " (it stood %s already from before, which does not count)" % g["dir"]
                                       if call[a] == d else ""))
        else:
            cap = max(0.0, min(1.0, d * (c[b] - c[j]) / tot)) if tot > 0 else 0.0
            r.update({"lag": m[j] - m[a], "captured": round(cap, 3), "called_at": bars[j]["hm"],
                      "called_price": c[j]})
        out_legs.append(r)
    chg = [j for j in range(1, n) if call[j] != call[j - 1]]
    flips = []
    for k, j in enumerate(chg):
        if call[j] == 0:
            continue
        nx = chg[k + 1] if k + 1 < len(chg) else None
        rev = nx is not None and m[nx] - m[j] <= FF_WIN
        against = lab[j] != 0 and lab[j] != call[j]
        if not (rev or against):
            continue
        g = _leg_at(legs, j)
        f = {"time": bars[j]["hm"], "call": WORD[call[j]], "price": c[j], "truth": WORD[lab[j]],
             "reversed": rev, "against": against, "b104": rev and against,
             "next_time": bars[nx]["hm"] if nx is not None else None, "next_call": WORD[call[nx]] if nx is not None else None,
             "next_price": c[nx] if nx is not None else None}
        flips.append(f)
        up = call[j] > 0
        tr = (" against the true %s trend (from %s %.2f)" % (g["dir"], g["start_time"], g["start_price"])
              if against and g else "")
        if rev:
            if call[nx] == -call[j]:
                moved = "price fell back under it" if up else "price reclaimed it"
            else:
                moved = "it was dropped"
            if against:
                what = "a false break"
            elif lab[j] == call[j]:
                what = "right way, but it did not hold %d minutes" % FF_WIN
            else:
                what = "a whipsaw outside any true trend"
            mistakes.append("%s called %s at %.2f%s, %s by %s (%.2f, %d min later; the call went to %s): %s" % (
                f["time"], f["call"], c[j], tr, moved, f["next_time"], c[nx], m[nx] - m[j], f["next_call"], what))
        else:
            stood = ("it stood %d min, until %s (%s)" % (m[nx] - m[j], f["next_time"], f["next_call"])
                     if nx is not None else "it stood to the end of the bars")
            mistakes.append("%s called %s at %.2f%s; %s: a wrong call" % (f["time"], f["call"], c[j], tr, stood))
    caught = [x for x in out_legs if x["caught"]]
    lags = sorted(x["lag"] for x in caught)
    return {"agreement": round(agree, 4) if agree is not None else None, "labelled_minutes": len(lm),
            "legs": out_legs, "caught": len(caught), "n_legs": len(out_legs),
            "median_lag_caught": (lags[len(lags) // 2] if len(lags) % 2 else
                                  (lags[len(lags) // 2 - 1] + lags[len(lags) // 2]) / 2.0) if lags else None,
            "captured_mean": round(sum(x["captured"] for x in out_legs) / len(out_legs), 3) if out_legs else None,
            "false_flips": len(flips), "ff_b104": sum(1 for f in flips if f["b104"]), "flips": flips,
            "mistakes": mistakes}


def day_bars(day):
    """The day's regular-session 1-minute QQQ bars closed by now: SIP when the session ended more than 15 minutes
    ago, else IEX (the free plan serves SIP only for data older than 15 minutes). Returns (raw, bars, feed)."""
    now = int(time.time())
    feed = "sip" if now >= desk.core.ts_at(day, "16:00") + 900 else "iex"
    try:
        got = desk.data.alpaca_bars(["QQQ"], day, day, seconds=60, feed=feed).get("QQQ") or []
    except Exception:
        if feed == "iex":
            raise
        feed = "iex"
        got = desk.data.alpaca_bars(["QQQ"], day, day, seconds=60, feed=feed).get("QQQ") or []
    raw = [x for x in desk.core.regular(got, day) if x["t"] + 60 <= now]
    bars = []
    for x in raw:
        hm = desk.core.hm(x["t"])
        h, mi = map(int, hm.split(":"))
        iso = desk.core.utc_of(x["t"]).strftime("%Y-%m-%dT%H:%M:%SZ")
        bars.append({"t": iso, "ts": x["t"], "hm": hm, "m": h * 60 + mi, "o": x["o"], "h": x["h"], "l": x["l"],
                     "c": x["c"], "v": x["v"]})
    return raw, bars, feed


def _vword(r):
    v = [r.get(k) for k in ("DAY", "F1", "F2")]
    return 1 if all(x == "UP" for x in v) else (-1 if all(x == "DOWN" for x in v) else 0)


def replay_b3(day, raw):
    """The old verdict at every minute, rebuilt with desk.trend_read on the day's bars (its 1-minute fetch is served
    from the bars in hand; the 5-minute history comes from its own cache or Alpaca)."""
    orig = desk.data.alpaca_bars

    def served(symbols, start, end, seconds=300, feed="sip"):
        if seconds == 60 and start == day and end == day:
            return {s: list(raw) for s in symbols}
        return orig(symbols, start, end, seconds=seconds, feed=feed)

    out = []
    desk.data.alpaca_bars = served
    try:
        for x in raw:
            try:
                out.append(_vword(desk.trend_read("QQQ", now_ts=x["t"] + 60, day=day)))
            except Exception:
                out.append(0)
    finally:
        desk.data.alpaca_bars = orig
    return out


def replay_zz(bars, R):
    """The zigzag TREND REPORT as said every REPORT_EVERY minutes (on the bars closed by then)."""
    out, cur = [], 0
    for i, x in enumerate(bars):
        if (x["m"] + 1) % REPORT_EVERY == 0:
            z = zigzag(bars[:i + 1], R)
            cur = SIGN.get(z["dir"], 0) if z else 0
        out.append(cur)
    return out


def replay_v2(bars, adr):
    v = v2_read(bars, adr, now=time.time() + 86400)
    out = {}
    for lvl in ("INT", "DAY"):
        ch = dict(v["changes"][lvl]) if v else {}
        cur, s = 0, []
        for x in bars:
            if x["hm"] in ch:
                cur = SIGN.get(ch[x["hm"]], 0)
            s.append(cur)
        out[lvl] = s
    return out, v


def _mins(hm):
    h, mi = map(int, str(hm).split(":"))
    return h * 60 + mi


def log_of_day(day):
    """The Watcher's log records of one date. Records carry a date from 14 Dec 2026 on; older undated ones are put on
    a day by their order in the file (a new day starts when the clock goes back 3+ hours) and the dated record in
    their stretch, else (the last stretch) the log file's date."""
    try:
        lines = open(LOG).read().splitlines()
        mtime_day = desk.core.ny_of_ts(int(os.path.getmtime(LOG))).date().isoformat()
    except OSError:
        return []
    segs, cur, last = [], [], None
    for ln in lines:
        try:
            x = json.loads(ln)
            t = _mins(x["time"])
        except (ValueError, KeyError, TypeError):
            continue
        if last is not None and t < last - 180 and not x.get("date"):
            segs.append(cur)
            cur = []
        cur.append(x)
        last = t
    if cur:
        segs.append(cur)
    out = []
    for k, sg in enumerate(segs):
        dated = [x["date"] for x in sg if x.get("date")]
        sday = dated[0] if dated else (mtime_day if k == len(segs) - 1 else None)
        out += [x for x in sg if (x.get("date") or sday) == day.isoformat()]
    return out


def logged_calls(recs, bars):
    """Per bar minute: the old verdict and the zigzag reads the Watcher logged (None where it was not running).
    A record said at HH:MM read the bars closed by then, so it is the call of the HH:MM - 1 bar; it stands until the
    next one in the same run. A run starts at a start record and ends 15 minutes after its last record (the old
    15-minute summary; the report now comes every 5 minutes) or at the next start, whichever is first."""
    ev = sorted(((_mins(x["time"]), q, x) for q, x in enumerate(recs) if x.get("kind") != "turn"),
                key=lambda e: (e[0], e[1]))
    runs = []
    for t, _, x in ev:
        if not runs or x.get("kind") == "start":
            runs.append({"from": t, "end": t, "recs": []})
        runs[-1]["end"] = t
        runs[-1]["recs"].append((t, x))
    for k, run in enumerate(runs):
        run["stop"] = min(run["end"] + 15, 960, runs[k + 1]["from"] - 1 if k + 1 < len(runs) else 960)
    b3 = [None] * len(bars)
    zz = {"INT": [None] * len(bars), "DAY": [None] * len(bars)}
    for run in runs:
        st_b3, st_zz = None, {"INT": None, "DAY": None}
        recs_ = run["recs"]
        q = 0
        for i, x in enumerate(bars):
            said = x["m"] + 1
            if said < run["from"] or said > run["stop"]:
                continue
            while q < len(recs_) and recs_[q][0] <= said:
                r = recs_[q][1]
                if all(k in r for k in ("DAY", "F1", "F2")):
                    st_b3 = _vword(r)
                if r.get("kind") == "report":
                    for lvl, key in (("INT", "intermediate"), ("DAY", "day")):
                        z = r.get(key)
                        st_zz[lvl] = SIGN.get(z.get("dir"), 0) if isinstance(z, dict) else None
                q += 1
            b3[i] = st_b3
            for lvl in zz:
                zz[lvl][i] = st_zz[lvl]
    watched, cap = [], bars[-1]["m"] + 1 if bars else 960
    for run in runs:
        if run["from"] > cap:
            continue
        if watched and run["from"] <= watched[-1][1] + 1:
            watched[-1][1] = max(watched[-1][1], min(run["stop"], cap))
        else:
            watched.append([run["from"], min(run["stop"], cap)])
    return b3, zz, [[hhmm(a), hhmm(b)] for a, b in watched]


def _merge(logged, replayed):
    call = [lg if lg is not None else rp for lg, rp in zip(logged, replayed)]
    src = ["log" if lg is not None else "replay" for lg in logged]
    both = [i for i, lg in enumerate(logged) if lg is not None]
    same = sum(1 for i in both if logged[i] == replayed[i])
    return call, src, {"logged_minutes": len(both), "replay_agrees": round(same / float(len(both)), 3) if both else None}


def _pc(x):
    return "n/a" if x is None else "%.0f%%" % (100 * x)


def leg_text(g):
    return "%s %s %.2f -> %s %.2f (%+.2f, %+.2f%%, %d min)" % (
        g["dir"], g["start_time"], g["start_price"], g["end_time"], g["end_price"], g["size"], g["pct"], g["minutes"])


def diary_text(rec):
    """The short human summary of one day."""
    d = rec["day"]
    L = ["## %s QQQ%s" % (rec["date"], " (PARTIAL: bars to %s, run again after the close)" % rec["bars_to"]
                          if rec["partial"] else ""), "",
         "Open %.2f at %s, high %.2f at %s, low %.2f at %s, %s %.2f at %s. ADR20 %.2f. Bars: %s, %d minutes." % (
             d["open"], d["open_time"], d["high"], d["high_time"], d["low"], d["low_time"],
             "last" if rec["partial"] else "close", d["close"], d["close_time"], rec["adr20"], rec["feed"].upper(),
             rec["bars_n"]), "",
         "What the trends really were:"]
    for lvl, name, frac, dmin in TRUTH_LEVELS:
        T = rec["truth"][lvl]
        L.append("- %s (R %.2f, legs %d+ min): %s" % (name.capitalize(), T["R"], dmin,
                                                       "; ".join(leg_text(g) for g in T["legs"]) or "no trend leg"))
    L += ["", "What the Watcher said (log %s; minutes outside it replayed on the bars):" % (
        ", ".join("%s-%s" % tuple(w) for w in rec["log"]["watched"]) or "empty")]
    for rd, rname in READERS:
        for lvl, name, frac, dmin in TRUTH_LEVELS:
            g = rec["readers"][rd][lvl]["grades"]
            right = ["%s %s (%d min, kept %s)" % (x["dir"], x["start_time"], x["lag"], _pc(x["captured"]))
                     for x in g["legs"] if x["caught"] and x["captured"] >= 0.5]
            late = ["%s %s (%d min, kept %s)" % (x["dir"], x["start_time"], x["lag"], _pc(x["captured"]))
                    for x in g["legs"] if x["caught"] and x["captured"] < 0.5]
            miss = ["%s %s" % (x["dir"], x["start_time"]) for x in g["legs"] if not x["caught"]]
            L.append("- %s, %s: agreement %s, caught %d of %d legs. Right: %s. Late: %s. Missed: %s. Fooled: %d." % (
                rname, name, _pc(g["agreement"]), g["caught"], g["n_legs"], ", ".join(right) or "none",
                ", ".join(late) or "none", ", ".join(miss) or "none", g["false_flips"]))
            for t in g["mistakes"]:
                L.append("  - %s" % t)
    return "\n".join(L) + "\n"


def eod_main(argv):
    import datetime as _dt
    ap = argparse.ArgumentParser(prog="trend_watcher.py eod")
    ap.add_argument("--date", help="YYYY-MM-DD (New York), default today")
    ap.add_argument("--dry", action="store_true", help="print only, write nothing")
    a = ap.parse_args(argv)
    day = _dt.date.fromisoformat(a.date) if a.date else desk.core.now_ny().date()
    raw, bars, feed = day_bars(day)
    if len(bars) < 2:
        sys.exit("WATCHER EOD %s: no regular-session bars (a closed day?)" % day)
    adr = adr20(day)
    if not adr:
        sys.exit("WATCHER EOD %s: no ADR20" % day)
    partial = int(time.time()) < desk.core.ts_at(day, "16:00") or bars[-1]["m"] < 959
    hi = max(range(len(bars)), key=lambda i: (bars[i]["h"], -i))
    lo = min(range(len(bars)), key=lambda i: (bars[i]["l"], i))
    rec = {"date": day.isoformat(), "made_at": desk.core.now_ny().strftime("%Y-%m-%d %H:%M"), "partial": partial,
           "feed": feed, "bars_n": len(bars), "bars_from": bars[0]["hm"], "bars_to": bars[-1]["hm"],
           "adr20": round(adr, 4),
           "day": {"open": bars[0]["o"], "open_time": bars[0]["hm"], "high": bars[hi]["h"], "high_time": bars[hi]["hm"],
                   "low": bars[lo]["l"], "low_time": bars[lo]["hm"], "close": bars[-1]["c"],
                   "close_time": bars[-1]["hm"]},
           "truth": {}, "readers": {rd: {"name": nm} for rd, nm in READERS}}
    labs, legs = {}, {}
    for lvl, name, frac, dmin in TRUTH_LEVELS:
        legs[lvl] = truth_legs(bars, frac * adr, dmin)
        labs[lvl] = truth_labels(len(bars), legs[lvl])
        rec["truth"][lvl] = {"R": round(frac * adr, 2), "min_minutes": dmin,
                             "legs": [{k: v for k, v in g.items() if k not in ("a", "b", "d")} for g in legs[lvl]]}
    recs = log_of_day(day)
    lb3, lzz, watched = logged_calls(recs, bars)
    rep_b3 = replay_b3(day, raw)
    v2s, v2 = replay_v2(bars, adr)
    rec["log"] = {"records": len(recs), "watched": watched}
    b3, b3src, b3chk = _merge(lb3, rep_b3)
    for lvl, name, frac, dmin in TRUTH_LEVELS:
        zz, zsrc, zchk = _merge(lzz[lvl], replay_zz(bars, frac * adr))
        for rd, call, src, chk in (("B3", b3, b3src, b3chk), ("ZZ", zz, zsrc, zchk), ("V2", v2s[lvl], None, None)):
            rec["readers"][rd][lvl] = {"calls": changes_of(bars, call, src), "check": chk,
                                       "grades": grade(bars, legs[lvl], labs[lvl], call)}
    # the V2 turns the log holds (last report of the day) against the replay
    reps = [x for x in recs if x.get("kind") == "report" and x.get("v2_on_trial")]
    if reps:
        lv = reps[-1]["v2_on_trial"]["changes"]
        upto = _mins(reps[-1]["time"])
        rec["readers"]["V2"]["log_check"] = {
            lvl: {"logged": lv.get(lvl), "same_as_replay": [list(c) for c in lv.get(lvl, [])] ==
                  [list(c) for c in (v2["changes"][lvl] if v2 else []) if _mins(c[0]) < upto]}
            for lvl in ("INT", "DAY")}
    text = diary_text(rec)
    print(text)
    for rd, rname in READERS:
        for lvl, name, frac, dmin in TRUTH_LEVELS:
            r = rec["readers"][rd][lvl]
            chk = r.get("check")
            print("%s %s calls: %s%s" % (rname, name, ", ".join("%s %s" % (c[0], c[1]) for c in r["calls"]) or "none",
                                         " | logged minutes %d, replay agrees with the log on %s of them" % (
                                             chk["logged_minutes"], _pc(chk["replay_agrees"]))
                                         if chk and chk["logged_minutes"] else ""))
    if rec["readers"]["V2"].get("log_check"):
        print("V2 turns in the log vs the replay: %s" % ", ".join(
            "%s %s" % (lvl, "same" if c["same_as_replay"] else "DIFFERENT") for lvl, c in
            rec["readers"]["V2"]["log_check"].items()))
    if a.dry:
        return
    try:
        old = [ln for ln in open(DAYS_LOG).read().splitlines() if ln.strip()]
    except OSError:
        old = []
    keep = [ln for ln in old if json.loads(ln).get("date") != rec["date"]]
    with open(DAYS_LOG, "w") as f:
        f.write("".join(ln + "\n" for ln in keep) + json.dumps(rec) + "\n")
    try:
        md = open(DIARY).read()
    except OSError:
        md = "# THE WATCHER's diary\n\nOne section per day: the day's true trends and how each reader did.\n\n"
    head = "## %s QQQ" % rec["date"]
    if head in md:   # a run again (e.g. after a partial run) replaces that day's section
        a0 = md.index(head)
        a1 = md.find("\n## ", a0 + 1)
        md = md[:a0] + (md[a1 + 1:] if a1 >= 0 else "")
    with open(DIARY, "w") as f:
        f.write(md.rstrip("\n") + "\n\n" + text)
    print("written: %s (%d days), %s" % (DAYS_LOG, len(keep) + 1, DIARY))


def learn_main(argv):
    """The running scoreboard over the recorded days. Print only: it changes no rule."""
    ap = argparse.ArgumentParser(prog="trend_watcher.py learn")
    ap.add_argument("--partial", action="store_true", help="also count days recorded before the close")
    a = ap.parse_args(argv)
    try:
        days = [json.loads(ln) for ln in open(DAYS_LOG) if ln.strip()]
    except OSError:
        days = []
    left = [d["date"] for d in days if d.get("partial")]
    if not a.partial:
        days = [d for d in days if not d.get("partial")]
    print("THE WATCHER SCOREBOARD: %d day(s) %s%s (print only, it changes no rule)" % (
        len(days), ", ".join(d["date"] for d in days),
        "" if a.partial or not left else "; left out as partial: %s (use --partial)" % ", ".join(left)))
    print("lag = minutes from the true pivot to the first new call that held 5 minutes; median over all legs with a"
          " missed leg as never (batch 104), and over the caught legs")
    print("%-26s %-5s %5s %9s %9s %11s %7s %9s %8s %5s" % ("reader", "level", "days", "agreement", "lag(all)",
                                                          "lag(caught)", "caught", "captured", "ff/day", "b104"))
    for rd, rname in READERS:
        for lvl, name, frac, dmin in TRUTH_LEVELS:
            gs = [d["readers"][rd][lvl]["grades"] for d in days if rd in d.get("readers", {})]
            ag = [g["agreement"] for g in gs if g["agreement"] is not None]
            lg = [x["lag"] if x["caught"] else float("inf") for g in gs for x in g["legs"]]
            cl = sorted(x for x in lg if x != float("inf"))
            lg.sort()

            def med(v):
                if not v:
                    return "n/a"
                q = (v[(len(v) - 1) // 2] + v[len(v) // 2]) / 2.0
                return "never" if q == float("inf") else "%.0f" % q
            n = len(gs)
            print("%-26s %-5s %5d %9s %9s %11s %7s %9s %8s %5s" % (
                rname, lvl, n, _pc(sum(ag) / len(ag)) if ag else "n/a", med(lg), med(cl),
                "%d/%d" % (len(cl), len(lg)),
                _pc(sum(x["captured"] for g in gs for x in g["legs"]) / len(lg)) if lg else "n/a",
                "%.2f" % (sum(g["false_flips"] for g in gs) / float(n)) if n else "n/a",
                "%.2f" % (sum(g["ff_b104"] for g in gs) / float(n)) if n else "n/a"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--until", default="15:55")
    ap.add_argument("--every", type=int, default=60)
    a = ap.parse_args()
    last = {}
    said_turn = set()
    last_summary = ""
    last_candles = None
    try:
        adr = adr20()
    except Exception as e:  # the report still runs without the zigzag lines
        adr = None
        print("WATCHER data error (ADR20): %s" % e, flush=True)
    # do not repeat a turn already reported today (e.g. after a restart)
    try:
        today = turn.ny_now().strftime("%Y-%m-%d")
        for line in open(LOG):
            x = json.loads(line)
            if x.get("kind") == "turn" and x.get("date", today) == today:
                said_turn.add((x["dir"], x["extreme_time"], "forming" if x["stage"] == "FORMING" else "confirmed"))
    except (OSError, ValueError, KeyError):
        pass
    print("THE WATCHER started (alerts only, no orders)", flush=True)
    while turn.ny_now().strftime("%H:%M") < a.until:
        try:
            r = desk.trend_read("QQQ")
            now = {k: r[k] for k in KEYS}
            hm = r["time"]
            changed = [k for k in KEYS if last and last.get(k) != now[k]]
            if not last:
                say("WATCHER %s: QQQ %.2f, VWAP %.2f | %s | %s" % (
                    hm, r["last"], r["vwap"], " ".join("%s %s" % (k, now[k]) for k in KEYS), verdict(r)),
                    {"time": hm, "kind": "start", "last": r["last"], **now})
            elif changed:
                say("WATCHER %s: trend change %s (QQQ %.2f) | now %s" % (
                    hm, ", ".join("%s %s->%s" % (k, last[k], now[k]) for k in changed), r["last"], verdict(r)),
                    {"time": hm, "kind": "change", "last": r["last"], "changed": changed, **now})
            last = now
            b = turn.bars("QQQ")
            cs = candles(b, prev=last_candles)
            if cs[0] != last_candles:
                say("WATCHER %s: candle count %s (last 20 one-minute candles: %d green, %d red; bodies green %.2f vs red %.2f)" % (
                    hm, cs[0], cs[1], cs[2], cs[3], cs[4]),
                    {"time": hm, "kind": "candles", "state": cs[0], "green": cs[1], "red": cs[2], "gbody": cs[3], "rbody": cs[4]})
                last_candles = cs[0]
            for side, name in ((1, "UP"), (-1, "DOWN")):
                t = turn.read(b, side)
                if not t:
                    continue
                for flag, word in (("forming", "FORMING"), ("confirmed", "CONFIRMED")):
                    key = (name, t["extreme_time"], flag)
                    if t[flag] and t["steps"] >= 3 and key not in said_turn:
                        said_turn.add(key)
                        n, tot, det = votes(b, r, side)
                        say("WATCHER %s: new %s trend %s | %d steps since the day %s %.2f (%s) | %s %.2f | last %.2f | stop idea %.2f | witnesses %d of %d: %s" % (
                            t["time"], name, word, t["steps"], "low" if side > 0 else "high", t["extreme"],
                            t["extreme_time"], "ceiling" if side > 0 else "floor", t["ceiling"], t["last"],
                            t["stop_idea"], n, tot, ", ".join("%s %s" % (k2, "yes" if v else "no") for k2, v in det.items())),
                            {"date": turn.ny_now().strftime("%Y-%m-%d"), "time": t["time"], "kind": "turn", "dir": name, "stage": word, "votes": n, "of": tot, **t})
            if int(hm[-2:]) % REPORT_EVERY == 0 and hm != last_summary:
                last_summary = hm
                say(*trend_report(hm, r, now, b, cs, adr))
        except Exception as e:  # keep watching on a data error
            print("WATCHER data error: %s" % e, flush=True)
        time.sleep(a.every)
    print("THE WATCHER ended", flush=True)


if __name__ == "__main__":
    if sys.argv[1:2] == ["eod"]:
        eod_main(sys.argv[2:])
    elif sys.argv[1:2] == ["learn"]:
        learn_main(sys.argv[2:])
    else:
        main()
