"""Strategy batch 69: the M strategy, part 3: four rule sets from the worldwide report (RS-1 to RS-4) and the
equal-highs measurement. Research only. RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN OF THIS BATCH.
Run after the close on 8 Dec 2026 at Jose's request ("yes run them all now").

Source: reports/Double top M strategy worldwide.md, section "Four rule sets for Mauricio" (all Judgment, written
from Reported sources before any test). That section is the rule text; this docstring repeats it in short and
fixes the points it left open (marked FIXED NOW, Judgment, set before any run).

SHARED. QQQ 1-minute SIP bars 2016-2026 rebuilt into 5-minute bars (bar k starts 09:30 + 5k); early-close days
skipped; SPY for travel. Signals at a 5-minute close; execution on 1-minute bars. Market entry = the 1-minute
open after the signal bar ends. Sell stop at S: first minute whose low reaches S, filled at min(S, open). Sell
limit at L: first minute whose high reaches L + 1 cent, filled at max(L, open). Exits: a minute opening beyond
the stop exits at its open; stop first if stop and target are in one minute; target at the target (or the open
if better); flat at the 15:55 minute's open; one trade a day per line. FIXED NOW: in the fill minute of a stop
or limit order the stop counts but the target does not (order inside the minute unknown).
Indicators: ATR14 = Wilder ATR of 5-minute bars carried across sessions (FIXED NOW: the value through the bar
before the signal bar); average body = mean |close - open| of the previous 20 five-minute bars (carried);
slot volume norm = mean volume of the same 5-minute slot over the previous 20 full sessions (at least 10).
Batch 64's M (run_batch64.py docstring): P1 (09:45-14:00, day high, two lower highs), B0, Jose's neck rule,
armed at drop D, second-peak touch within 0.05% of P1 at least 6 bars after P1, neck frozen at the touch,
peak2 = highest high since the touch (frozen at the break), a close above P1 x 1.004 ends the day.
H = max(P1, peak2) - neck. Costs $0.0035 a share + 1 cent each side (also 2 cents). 1x the account.
Choice: per rule set, the version with the highest t at 1 cent on 2016-2022 ONLY with at least 40 trades there.
Control: for each trade a random short on the same day at a random 1-minute bar from the signal time to the
end of that rule set's entry window, same stop and target distances in %, same time-stop rule; 20 seeds, mean.
Gates: G1 t >= 3 at 1 cent; G2 2023+ positive with t >= 2; G3 beats the control and positive at 2 cents; G4 SPY
positive; G6 positive at 2x commission + 2 cents; G5 shuffle only for a D1 line. D1 / D2 / D3 as before.

RS-1 weak return to the neck. M as batch 64, D in {0.20, 0.30, 0.50%}. Break: the first 5-minute close below the
  frozen neck after the touch; it qualifies only if close <= neck - 0.10 x ATR14 and its volume >= 1.2x its
  slot norm, else no trade that day. Return bar: the first later bar with high >= neck x (1 - 0.05%), close
  below the neck, close in the lower half of its own range, volume below the break bar's. Cancel before entry:
  any 5-minute close above the neck, or the low reaching the target. Entry a: next open after the return bar;
  entry b: sell stop 1 cent below the return bar's low, live 10 minutes (cancelled if price reaches the stop
  first). Stop: return-bar high + 0.10%. Target i: neck - 0.5H; ii: neck - 1.0H. Skip if reward < risk at the
  planned entry. Time stop: if not ahead by 0.5R at any minute in the first 30 minutes, out at the next open.
  Entries 10:30-15:00. 12 versions. Information: the chosen version without the two volume tests; 66b's line.
RS-2 M at the first-hour high, failing 10:30-11:30. IB = 09:30-10:29 high and low; the IB-high bar must start by
  10:10. Overshoot: the first bar starting 10:30-11:25 with high >= IB high + 1 cent (if the first trade above
  comes later, no trade). Valley = lowest low from the IB-high bar to the bar before the overshoot; IB high -
  valley >= D x IB high, D in {0.15, 0.30%}. Version plain; version Plus One (the overshoot bar or the next
  closes at or above the IB high). Veto: a close above IB high x 1.004 first. Confirmation: a 5-minute close
  below the IB high; FIXED NOW: plain from the overshoot bar itself through 6 bars after it; Plus One from the
  bar after the close-above bar through 6 bars after it. Entry: sell stop 1 cent below the confirmation bar's
  low, live 10 minutes, fills 10:30-12:00 only. Stop: FIXED NOW: the highest high from 10:30 through the
  confirmation bar + 0.05%, and the sell stop is cancelled if price reaches that stop first. Target: IB
  midpoint (information: IB low). Skip if reward < risk. Time stop: out at the 13:00 minute's open. 4 versions.
RS-3 sweep of equal highs, sharp break, limit sell. Swing high: a 5-minute bar whose high is above the two bars
  each side (known two bars later). SH1 then SH2 at least 6 bars apart, |SH2 - SH1| <= T x SH1, T in {0.02,
  0.05%}; EQH = the higher, the day's high when SH2 is confirmed; neck = lowest low between; EQH - neck >=
  0.15%. Sweep: a bar starting 10:00-11:25, after SH2's confirmation and before any close below the neck, with
  high >= EQH + 1 cent (a trade above EQH outside the window ends that setup). Sweep high = highest high since.
  Shift level = lowest low from SH2's bar to the bar before the sweep. Break: FIXED NOW: the sweep bar or one of
  the next 6 bars closes below the shift level with body >= 1.5x the average body; veto a close above EQH x
  1.004 first; else no trade. Entry f: if the bar before the break bar has its low above the high of the bar
  after it, sell limit at that gap's midpoint (placed when the bar after closes; cancelled if that bar trades
  above the sweep high); no gap, no trade. Entry r: sell limit at the shift level (placed when the break bar
  closes). Each limit lives 30 minutes, fills by 12:00, cancelled if price trades above the sweep high or
  reaches the target first. Stop: sweep high + 0.02%. Target: entry - 2R. 4 versions.
RS-4 neck break with Brandt's stop. M as batch 64, D in {0.20, 0.30, 0.50%}. c5: the first 5-minute close below
  the neck after the touch, body >= 1.5x the average body and volume >= 1.5x its slot norm, else no trade.
  c15: the first 15-minute bar (09:30, 09:45, ...) ending after the touch that closes below the neck. Entry:
  next open. Stop LDR: if at least half the confirming bar's range is below the neck, its high + 1 cent; else
  the high + 1 cent of the last 5-minute bar whose low was above the neck. Stop open: the confirming bar's open
  + 1 cent. Either stop is widened to at least 0.05% above the entry. Target neck - 1.0H; skip if reward <
  risk. Entries 10:30-15:00. 12 versions. Information: E3 (plain close below the neck, stop halfway between the
  neck and P1, same target) on this engine.
MEASUREMENT (information, no trade). FIXED NOW, a symmetric version of the report's check (measuring equal highs
  from the touch would start them at the level itself): first per day of each class, SH1 a confirmed swing high
  starting 09:45-14:00 that was the day high, SH2 a later confirmed swing high (at least 6 bars after, confirmed
  by 15:00), nothing above max(SH1, SH2) in between, dip between at least 0.20%. Class equal: SH2 within 0.05%
  of SH1; class lower: SH2 0.15% to 0.40% below SH1. Recorded: whether a later bar (to 15:55) trades 1 cent
  above SH2, 0.10% above SH2, and 1 cent above max(SH1, SH2). Also: the share of batch 64 Ms (D 0.20%) whose
  confirmed neck break is followed by a 5-minute close above max(P1, peak2) (busted; Bulkowski: 36% daily).
STOPPING RULE (from the report): about 140 M versions will have been tried. If none of RS-1 to RS-4 has a
  positive 2016-2022 with t >= 2 that stays positive from 2023, record the M family as closed in the ledger.
Not run (Judgment): the information splits and the 0.5%-risk sizing line (with stops near 0.1% it is capped at
1x on most days, so it would mostly repeat the main line).
"""
import bisect
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as cm  # noqa: E402
import cost_stress as cs  # noqa: E402
import index_engine as ie  # noqa: E402
import run_batch47 as b47  # noqa: E402
import run_batch48 as b48  # noqa: E402
import run_batch64 as b64  # noqa: E402
import run_batch65 as b65  # noqa: E402
import run_batch66 as b66  # noqa: E402

TOUCH, BREAK, PAD = 0.0005, 0.004, 0.001
P1A, P1B, CHOP = 3, 54, 6
SEEDS = 20
LAST5 = 77  # the 5-minute bar starting 15:55


# ------------------------------------------------------------------ data
def contexts(sym):
    days, _prev = ie.load(sym)
    out, slot = [], {}
    atr, pclose, bodies = None, None, []
    for d, bars in days:
        b5 = b64.five_min(bars)
        ok = d not in cm.EARLY and len(bars) >= 300
        atrs, avgb, norms = [], [], []
        for i, x in enumerate(b5):
            tr = x[2] - x[3] if pclose is None else max(x[2] - x[3], abs(x[2] - pclose), abs(x[3] - pclose))
            atr = tr if atr is None else (atr * 13 + tr) / 14.0
            pclose = x[4]
            atrs.append(atr)
            avgb.append(sum(bodies) / 20.0 if len(bodies) == 20 else None)
            bodies.append(abs(x[4] - x[1]))
            if len(bodies) > 20:
                bodies.pop(0)
            h = slot.get(i, [])
            norms.append(sum(h) / len(h) if len(h) >= 10 else None)
        if ok:
            out.append({"d": d, "bars": bars, "b5": b5, "atr": atrs, "avgb": avgb, "norm": norms,
                        "ts1": [x[0] for x in bars], "ek": b65.exit_index(bars, d, 1)})
            for i, x in enumerate(b5):
                slot[i] = (slot.get(i, []) + [x[5]])[-20:]
    return out, [d for d, _ in days]


# ------------------------------------------------------------------ execution (short side)
def manage(bars1, e, px, stop, tgt, ek, fill_kind, ts=None):
    R = stop - px
    best = px
    for j in range(e, len(bars1)):
        o, h, lo = bars1[j][1], bars1[j][2], bars1[j][3]
        if j >= ek:
            return o, "time"
        if ts:
            if ts[0] == "r30" and j == e + 30 and (px - best) < 0.5 * R:
                return o, "tstop"
            if ts[0] == "t" and j >= ts[1]:
                return o, "tstop"
        if j > e and o >= stop:
            return o, "stop"
        if h >= stop:
            return stop, "stop"
        if lo <= tgt and not (j == e and fill_kind == "intra"):
            return (min(o, tgt) if j > e else tgt), "target"
        best = min(best, lo)
    return bars1[-1][4], "time"


def fill_sell_stop(bars1, start, S, cancel_at, last_t, n=10):
    for j in range(start, min(start + n, len(bars1))):
        x = bars1[j]
        if x[0] > last_t or x[1] >= cancel_at:
            return None
        if x[3] <= S:
            return j, min(S, x[1])
        if x[2] >= cancel_at:
            return None
    return None


def fill_sell_limit(bars1, start, L, cancel_above, cancel_below, last_t, n=30):
    for j in range(start, min(start + n, len(bars1))):
        x = bars1[j]
        if x[0] > last_t or x[1] >= cancel_above:
            return None
        if x[2] >= L + 0.01:
            return j, max(L, x[1])
        if x[2] >= cancel_above or x[3] <= cancel_below:
            return None
    return None


def rec(px, xx, how, stop, tgt, t, ts, wend):
    return {"entry": px, "exit": xx, "how": how, "stop": stop, "tgt": tgt, "t": t, "ts": ts, "wend": wend}


# ------------------------------------------------------------------ the M (batch 64) with RS-1 / RS-4 / bust
def m_scan(c, D, style, o):
    b = c["b5"]
    n = min(len(b), LAST5)
    hi = [x[2] for x in b]
    dayhi, m = [], -1e18
    for x in hi:
        m = max(m, x); dayhi.append(m)
    p1k, armed, touch, broke = None, False, None, None
    P1 = B0 = neck = peak2 = None
    tgt = bvol = lvl = None
    for i in range(n):
        x = b[i]
        k = i - 2
        if not armed and P1A <= k <= P1B and hi[k] >= dayhi[k] and hi[k + 1] < hi[k] and hi[k + 2] < hi[k]:
            p1k, P1, B0, broke, touch = k, hi[k], b64.base_b0(b, k), None, None
            neck = min(y[3] for y in b[k + 1:i + 1])
            if neck <= B0:
                p1k = None
                continue
            armed = (P1 - neck) >= D * P1
            continue
        if p1k is None:
            continue
        if not armed:
            if x[2] > P1:
                p1k = None
                continue
            neck = min(neck, x[3])
            if neck <= B0:
                p1k = None
                continue
            armed = (P1 - neck) >= D * P1
            continue
        if style == "BUST" and broke is not None:
            if x[4] > lvl:
                return {"broke": True, "bust": True}
            continue
        if x[4] > P1 * (1 + BREAK):
            return None
        if touch is None:
            if x[2] >= P1 * (1 - TOUCH):
                if i - p1k < CHOP:
                    p1k, armed = None, False
                    continue
                touch, peak2 = i, x[2]
                continue
            neck = min(neck, x[3])
            if neck <= B0:
                p1k, armed = None, False
            continue
        if broke is None and x[2] > peak2:
            peak2 = x[2]
        H = max(P1, peak2) - neck
        if style == "BUST":
            if x[4] < neck:
                broke, lvl = i, max(P1, peak2)
            continue
        if style == "RS1":
            if broke is None:
                if x[4] < neck:
                    broke, bvol = i, x[5]
                    tgt = neck - o["m"] * H
                    if o["vol"]:
                        a, nm = c["atr"][i - 1], c["norm"][i]
                        if not (x[4] <= neck - 0.10 * a and nm and x[5] >= 1.2 * nm):
                            return None
                continue
            if x[4] > neck or x[3] <= tgt:
                return None
            if (x[2] >= neck * (1 - TOUCH) and x[4] < neck and x[4] <= (x[2] + x[3]) / 2.0
                    and (not o["vol"] or x[5] < bvol)):
                stop = x[2] * (1 + PAD)
                if o["entry"] == "a":
                    return {"i": i, "type": "mkt", "stop": stop, "tgt": tgt, "widen": False}
                return {"i": i, "type": "sstop", "S": x[3] - 0.01, "stop": stop, "tgt": tgt}
            continue
        if style == "RS4":
            conf = o["conf"]
            if x[4] >= neck:
                continue
            if conf == "c15":
                if (i + 1) % 3 != 0:
                    continue
                cs0 = i - 2
                co, ch, cl = b[cs0][1], max(y[2] for y in b[cs0:i + 1]), min(y[3] for y in b[cs0:i + 1])
            else:
                cs0 = i
                co, ch, cl = x[1], x[2], x[3]
                if conf == "c5":
                    ab, nm = c["avgb"][i], c["norm"][i]
                    if not (ab and nm and (x[1] - x[4]) >= 1.5 * ab and x[5] >= 1.5 * nm):
                        return None
            if o["stop"] == "mid":
                stop = (P1 + neck) / 2.0
            elif o["stop"] == "open":
                stop = co + 0.01
            elif (neck - cl) >= 0.5 * (ch - cl):
                stop = ch + 0.01
            else:
                j = next((j for j in range(cs0 - 1, p1k, -1) if b[j][3] > neck), None)
                stop = (b[j][2] if j is not None else ch) + 0.01
            return {"i": i, "type": "mkt", "stop": stop, "tgt": neck - H, "widen": o["stop"] != "mid"}
    if style == "BUST" and broke is not None:
        return {"broke": True, "bust": False}
    return None


def m_line(c, D, style, o):
    s = m_scan(c, D, style, o)
    if not s or "i" not in s:
        return None
    d, bars1, ts1, ek = c["d"], c["bars"], c["ts1"], c["ek"]
    t_sig = c["b5"][s["i"]][0] + 300
    e = bisect.bisect_left(ts1, t_sig)
    if e >= ek:
        return None
    t1030, t1500 = cm.ts_at(d, "10:30"), cm.ts_at(d, "15:00")
    stop, tgt = s["stop"], s["tgt"]
    if s["type"] == "mkt":
        if not (t1030 <= ts1[e] <= t1500):
            return None
        px = bars1[e][1]
        if s["widen"]:
            stop = max(stop, px * 1.0005)
        if px >= stop or px <= tgt or (px - tgt) < (stop - px):
            return None
        fk = "open"
    else:
        S = s["S"]
        if S >= stop or S <= tgt or (S - tgt) < (stop - S):
            return None
        f = fill_sell_stop(bars1, e, S, stop, t1500)
        if not f or ts1[f[0]] < t1030:
            return None
        e, px = f
        if px <= tgt:
            return None
        fk = "intra"
    tsk = "r30" if style == "RS1" else None
    xx, how = manage(bars1, e, px, stop, tgt, ek, fk, ("r30",) if tsk else None)
    return rec(px, xx, how, stop, tgt, t_sig, tsk, "15:00")


# ------------------------------------------------------------------ RS-2
def rs2(c, D, plus, tkind="mid"):
    b, d = c["b5"], c["d"]
    if len(b) < 30:
        return None
    IBH = max(x[2] for x in b[:12]); IBL = min(x[3] for x in b[:12])
    kib = next(k for k in range(12) if b[k][2] == IBH)
    if kib > 8:
        return None
    o = next((k for k in range(12, len(b)) if b[k][2] >= IBH + 0.01), None)
    if o is None or o > 23:
        return None
    if IBH - min(x[3] for x in b[kib:o]) < D * IBH:
        return None
    if plus:
        ca = next((k for k in (o, o + 1) if b[k][4] >= IBH), None)
        if ca is None:
            return None
        start, end = ca + 1, ca + 6
    else:
        start, end = o, o + 6
    conf = None
    for k in range(o, min(end, len(b) - 1) + 1):
        if b[k][4] > IBH * (1 + BREAK):
            return None
        if k >= start and b[k][4] < IBH:
            conf = k
            break
    if conf is None:
        return None
    S = b[conf][3] - 0.01
    stop = max(x[2] for x in b[12:conf + 1]) * 1.0005
    tgt = (IBH + IBL) / 2.0 if tkind == "mid" else IBL
    if S >= stop or S <= tgt or (S - tgt) < (stop - S):
        return None
    bars1, ts1, ek = c["bars"], c["ts1"], c["ek"]
    t_sig = b[conf][0] + 300
    f = fill_sell_stop(bars1, bisect.bisect_left(ts1, t_sig), S, stop, cm.ts_at(d, "12:00"))
    if not f or ts1[f[0]] < cm.ts_at(d, "10:30"):
        return None
    e, px = f
    if px <= tgt:
        return None
    k13 = bisect.bisect_left(ts1, cm.ts_at(d, "13:00"))
    xx, how = manage(bars1, e, px, stop, tgt, ek, "intra", ("t", k13))
    return rec(px, xx, how, stop, tgt, t_sig, "t13", "12:00")


# ------------------------------------------------------------------ RS-3
def is_swing(hi, s):
    return s >= 2 and s + 2 < len(hi) and hi[s] > max(hi[s - 2], hi[s - 1], hi[s + 1], hi[s + 2])


def rs3_entry(c, st, bk, entry):
    b, d = c["b5"], c["d"]
    bars1, ts1, ek = c["bars"], c["ts1"], c["ek"]
    swh = st["swh"]
    if entry == "f":
        if bk + 1 >= len(b) or not (b[bk - 1][3] > b[bk + 1][2]) or b[bk + 1][2] > swh:
            return None
        L = (b[bk - 1][3] + b[bk + 1][2]) / 2.0
        t_place = b[bk + 1][0] + 300
    else:
        L = st["shift"]
        t_place = b[bk][0] + 300
    stop = swh * 1.0002
    if L >= stop:
        return None
    ptgt = L - 2 * (stop - L)
    f = fill_sell_limit(bars1, bisect.bisect_left(ts1, t_place), L, swh + 0.01, ptgt, cm.ts_at(d, "12:00"))
    if not f:
        return None
    e, px = f
    R = stop - px
    if R <= 0:
        return None
    tgt = px - 2 * R
    xx, how = manage(bars1, e, px, stop, tgt, ek, "intra", None)
    return rec(px, xx, how, stop, tgt, t_place, None, "12:00")


def rs3(c, T, entry):
    b = c["b5"]
    n = min(len(b), LAST5)
    hi = [x[2] for x in b]
    swings, dayhi, st = [], -1e18, None
    for i in range(n):
        x = b[i]
        dayhi = max(dayhi, x[2])
        if st is not None and st["sw"] is None and i > st["conf"]:
            if x[2] >= st["eqh"] + 0.01:
                if 6 <= i <= 23:
                    st.update(sw=i, swh=x[2], shift=min(y[3] for y in b[st["s2"]:i]))
                else:
                    st = None
            elif x[4] < st["neck"]:
                st = None
        if st is not None and st["sw"] is not None:
            if i > st["sw"] + 6:
                return None
            st["swh"] = max(st["swh"], x[2])
            if x[4] > st["eqh"] * (1 + BREAK):
                return None
            ab = c["avgb"][i]
            if ab and x[4] < st["shift"] and (x[1] - x[4]) >= 1.5 * ab:
                return rs3_entry(c, st, i, entry)
            continue
        s = i - 2
        if is_swing(hi, s):
            for s1, h1 in reversed(swings):
                if s - s1 < 6:
                    continue
                eqh = max(h1, hi[s])
                if abs(hi[s] - h1) > T * h1 or eqh < dayhi:
                    continue
                neck = min(y[3] for y in b[s1 + 1:s])
                if eqh - neck < 0.0015 * eqh:
                    continue
                st = {"eqh": eqh, "neck": neck, "s2": s, "conf": i, "sw": None}
                break
            swings.append((s, hi[s]))
    return None


# ------------------------------------------------------------------ measurement
def eq_measure(c):
    b = c["b5"]
    n = min(len(b), LAST5)
    hi = [x[2] for x in b]
    dayhi, m = [], -1e18
    for x in hi:
        m = max(m, x); dayhi.append(m)
    out, swings = {}, []
    for i in range(4, min(n, 67)):
        s = i - 2
        if not is_swing(hi, s):
            continue
        for s1, h1 in reversed(swings):
            if s - s1 < 6 or not (3 <= s1 <= 54) or h1 < dayhi[s1]:
                continue
            top = max(h1, hi[s])
            if max(hi[s1:i + 1]) > top:
                continue
            if (h1 - min(y[3] for y in b[s1 + 1:s])) < 0.002 * h1:
                break
            g = (h1 - hi[s]) / h1
            cls = "equal" if abs(g) <= 0.0005 else ("lower" if 0.0015 <= g <= 0.004 else None)
            if cls and cls not in out:
                later = b[i + 1:LAST5]
                out[cls] = (any(y[2] >= hi[s] + 0.01 for y in later), any(y[2] >= hi[s] * 1.001 for y in later),
                            any(y[2] >= top + 0.01 for y in later))
            break
        swings.append((s, hi[s]))
    return out


def measurement(C):
    print("\n==== MEASUREMENT: are equal highs run later the same day? (QQQ, information only)")
    agg = {}
    for c in C:
        per = "2016-22" if c["d"].year < 2023 else "2023+"
        for cls, v in eq_measure(c).items():
            for key in ((cls, "all"), (cls, per)):
                a = agg.setdefault(key, [0, 0, 0, 0])
                a[0] += 1
                for j in range(3):
                    a[j + 1] += v[j]
    for cls in ("equal", "lower"):
        for per in ("all", "2016-22", "2023+"):
            a = agg.get((cls, per), [0, 0, 0, 0])
            nn = max(a[0], 1)
            print("  %-6s second high, %-7s | days %4d | later trades 1c above SH2 %5.1f%% | 0.10%% above SH2 %5.1f%% | "
                  "1c above the higher top %5.1f%%" % (cls, per, a[0], a[1] / nn * 100, a[2] / nn * 100, a[3] / nn * 100))
    nb = nbust = 0
    for c in C:
        r = m_scan(c, 0.002, "BUST", {})
        if r and r.get("broke"):
            nb += 1
            nbust += r["bust"]
    print("  busted Ms (batch 64 M, D 0.20%%): %d neck breaks, %d closed back above max(P1, peak2) the same day = %.1f%%"
          " (Bulkowski, daily charts: 36%%)" % (nb, nbust, nbust / max(nb, 1) * 100))


# ------------------------------------------------------------------ running and judging
def collect(C, fn, *args):
    res, tr = {}, {}
    for c in C:
        t = fn(c, *args)
        if t:
            res[c["d"]] = [(t["entry"], t["exit"], -1.0)]
            tr[c["d"]] = t
    return res, tr


def control(C, tr, alld, tag):
    byd = {c["d"]: c for c in C}
    tots, ts = [], []
    for s in range(SEEDS):
        rng = random.Random("b69-%s-%d" % (tag, s))
        res = {}
        for d, t in tr.items():
            c = byd[d]
            bars1, ts1, ek = c["bars"], c["ts1"], c["ek"]
            a, z = bisect.bisect_left(ts1, t["t"]), bisect.bisect_right(ts1, cm.ts_at(d, t["wend"]))
            if a >= min(z, ek):
                continue
            k = rng.randrange(a, min(z, ek))
            px = bars1[k][1]
            sd, td = t["stop"] / t["entry"] - 1, 1 - t["tgt"] / t["entry"]
            tsx = ("r30",) if t["ts"] == "r30" else (("t", bisect.bisect_left(ts1, cm.ts_at(d, "13:00"))) if t["ts"] == "t13" else None)
            xx, _h = manage(bars1, k, px, px * (1 + sd), px * (1 - td), ek, "open", tsx)
            res[d] = [(px, xx, -1.0)]
        f = b64.qstats(res, alld)[0]
        tots.append(f.get("total_pct", 0.0)); ts.append(f.get("t", 0.0))
    mt, mtt = sum(tots) / SEEDS, sum(ts) / SEEDS
    print("  %-50s 1 c | mean of %d seeds: total %+7.1f%% t %5.2f" % ("  control: random shorts at/after the signal", SEEDS, mt, mtt))
    return {0.01: ({"total_pct": mt, "t": mtt}, None, None)}


def choose(title, C, alld, versions):
    """versions: list of (label, fn, args). Returns (label, fn, args, res, tr) of the chosen one, or None."""
    print("\n==== %s: all versions, 2016-2022 only (the choosing period), 1 cent" % title)
    best = None
    for label, fn, args in versions:
        res, tr = collect(C, fn, *args)
        n_a = sum(1 for d in res if d.year < 2023)
        sa = b64.qstats(res, alld)[2]
        print("  %-44s | trades 2016-22 %4d (all %4d) | total %+6.1f%% t %5.2f"
              % (label, n_a, len(res), sa.get("total_pct", 0.0), sa.get("t", 0.0)))
        if n_a >= 40 and sa and (best is None or sa["t"] > best[5]):
            best = (label, fn, args, res, tr, sa["t"])
    if best is None:
        print("  no version with 40+ trades in 2016-2022: information only")
    return best


def judge(title, best, C, alld, S, sdays, tag):
    label, fn, args, res, tr, t_a = best
    name = "%s %s" % (title, label)
    print("\n-- chosen: %s (2016-22 t %.2f)" % (name, t_a))
    line = b47.show_1x(name, res, alld)
    ctl = control(C, tr, alld, tag)
    n = max(len(tr), 1)
    print("  exits: target %.0f%% | stop %.0f%% | time stop %.0f%% | 15:55 %.0f%%"
          % tuple(sum(1 for t in tr.values() if t["how"] == h) / n * 100 for h in ("target", "stop", "tstop", "time")))
    sres, _s = collect(S, fn, *args)
    sline = b47.show_1x("  SPY travel: same rule", sres, sdays)
    g6 = cs.g6(name, res)
    return name, line, ctl, sline[0.01][0]["total_pct"] > 0, g6, b64.qstats(res, alld)


def main():
    C, alld = contexts("QQQ")
    S, sdays = contexts("SPY")
    print("==== QQQ %s to %s, %d days" % (alld[0], alld[-1], len(alld)))
    measurement(C)
    out, stopping = [], []

    v1 = [("D %.2f%% entry %s target %.1fH" % (D * 100, en, m), m_line, (D, "RS1", {"vol": True, "entry": en, "m": m}))
          for D in (0.002, 0.003, 0.005) for en in ("a", "b") for m in (0.5, 1.0)]
    v2 = [("D %.2f%% %s" % (D * 100, "Plus One" if p else "plain"), rs2, (D, p, "mid"))
          for D in (0.0015, 0.003) for p in (False, True)]
    v3 = [("T %.2f%% entry %s" % (T * 100, en), rs3, (T, en)) for T in (0.0002, 0.0005) for en in ("f", "r")]
    v4 = [("D %.2f%% %s stop %s" % (D * 100, cf, sp), m_line, (D, "RS4", {"conf": cf, "stop": sp}))
          for D in (0.002, 0.003, 0.005) for cf in ("c5", "c15") for sp in ("ldr", "open")]
    for title, vers, tag in (("RS-1 weak return", v1, "rs1"), ("RS-2 first-hour high M", v2, "rs2"),
                             ("RS-3 equal-high sweep", v3, "rs3"), ("RS-4 neck break, Brandt stop", v4, "rs4")):
        best = choose(title, C, alld, vers)
        if best is None:
            stopping.append((title, False))
            continue
        r = judge(title, best, C, alld, S, sdays, tag)
        out.append(r[:5])
        full, b23, a1622 = r[5]
        stopping.append((title, a1622.get("total_pct", 0) > 0 and a1622.get("t", 0) >= 2 and b23.get("total_pct", 0) > 0))
        label, fn, args = best[0], best[1], best[2]
        if tag == "rs1":
            o = dict(args[2]); o["vol"] = False
            b47.show_1x("  info: same without the two volume tests", collect(C, m_line, args[0], "RS1", o)[0], alld)
            b66.E4_STOP = "retest"
            c66 = b66.contexts("QQQ", 5)
            b47.show_1x("  info: batch 66b's line rerun (E4 retest stop, A, 5-min, 0.20%)",
                        b66.collect(c66[0], 0.002, "E4", 5, "A")[0], c66[1])
        if tag == "rs2":
            b47.show_1x("  info: IB low as the target", collect(C, rs2, args[0], args[1], "low")[0], alld)
        if tag == "rs4":
            b47.show_1x("  info: E3 on this engine (plain break, halfway stop)",
                        collect(C, m_line, args[0], "RS4", {"conf": "plain", "stop": "mid"})[0], alld)
    print("\n==== gates (G5 only for a D1 line)")
    for name, line, ctl, travel, g6 in out:
        b48.verdict(name, line, ctl, travel, g6)
    print("\n==== stopping rule: a chosen line positive on 2016-22 with t >= 2 AND positive from 2023")
    for title, ok in stopping:
        print("  %-36s %s" % (title, "meets it" if ok else "does not"))
    if not any(ok for _t, ok in stopping):
        print("  -> none meets it: per the report, record the M family as closed in the ledger")


if __name__ == "__main__":
    main()
