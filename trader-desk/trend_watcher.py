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

Usage: python3 trend_watcher.py [--until HH:MM] [--every 60]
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


def adr20():
    """Mean session high - low of the last 20 completed sessions (15-minute SIP bars)."""
    import datetime as _dt
    today = desk.core.now_ny().date()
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
    try:
        with open(LOG, "a") as f:
            f.write(json.dumps(rec) + "\n")
    except OSError:
        pass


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
            if int(hm[-2:]) % 5 == 0 and hm != last_summary:
                last_summary = hm
                say(*trend_report(hm, r, now, b, cs, adr))
        except Exception as e:  # keep watching on a data error
            print("WATCHER data error: %s" % e, flush=True)
        time.sleep(a.every)
    print("THE WATCHER ended", flush=True)


if __name__ == "__main__":
    main()
