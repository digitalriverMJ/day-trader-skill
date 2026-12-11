"""Batch 88: Major's pivots (weekly, monthly, quarterly floor pivots from his thinkorswim study) on QQQ.
Jose, 10 Dec 2026 night: "we want to run the tests, the pivot tests that you propose ... from 2016 forward
to today's date ... if we get a good hit there, then I want you to make 2 versions, the original card 2 and
01, to carry on trading how they trade. And then I want a new offshoot version of Major's pivots. So call
them card 2 MP and 01 version MP". Research only. RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN.
Nothing here changes Card 2, O1 or any running line.

Data: QQQ 1-minute SIP bars (raw prices) 2016-01-04 to 2026-12-10: the research files (to 2026-12-02)
plus Alpaca SIP 1-minute bars for 2026-12-03..2026-12-10 (QQQ_EXT file). Session 09:30-15:59.
Early-close days are not traded (they still count for the pivots). Days with fewer than 385 bars skipped.

THE PIVOTS (Major's study, classic floor pivots). For a period (calendar week Mon-Fri, calendar month,
calendar quarter) take the PREVIOUS period's high H, low L and last close C from the session bars:
  PP = (H + L + C) / 3; R1 = 2PP - L; S1 = 2PP - H; R2 = PP + (H - L); S2 = PP - (H - L);
  R3 = H + 2(PP - L); S3 = L - 2(H - PP); R4 = R2 + (H - L); S4 = S2 - (H - L).
The levels are fixed for the whole current period. No pivots until a full previous period exists.

VARIANTS
  C2      Card 2 as the desk runs it (desk_index noise_band_day rules: sigma 14 days, bands from
          max/min(open, prev close - dividend), checks 10:00 ... 15:30, long above UB and VWAP, short
          below LB and VWAP, change at the next minute's open, flat at the close). Rebuilt here and
          checked against desk_index.noise_band_day trade for trade.
  C2-MP   Signal 1 on Card 2: at each check a long is allowed only if the check close is above BOTH the
          weekly PP and the monthly PP; a short only if below both. Otherwise the wanted position is flat.
  O1      O1 as the desk runs it (desk_index band_stop_target_day, card v-qqq-o1 params: no VWAP, stop
          band line -/+ 0.24 sigma capped 0.3%, target 1.5 sigma, max 4 losers, last check 15:30).
          Copied here with a filter hook and checked against the desk function trade for trade.
  O1-MP   Signal 1 on O1: the same weekly-PP and monthly-PP condition at the check.
  P2      Signal 2, pivot breakout on 5-minute bars (bar k starts 09:30 + 5k). Signal bars start 10:00
          to 15:25; entry at the next 5-minute bar's open. LONG: the bar closes above weekly R1, the bar
          before closed at or below R1, and the close is above session VWAP. SHORT: closes below weekly
          S1, the bar before at or above S1, close below VWAP. Stop 0.10% back inside the line
          (R1 x 0.999 / S1 x 1.001). Target the next line (R2 / S2). One trade a day (first signal).
          Skip if the entry is already past the stop or the target.
  P3      Signal 3, bounce where lines stack: a weekly line w (any of the 9) with at least one monthly or
          quarterly line within 0.15% of w forms a zone [lowest, highest of w and those lines]. LONG:
          the previous 5-minute close is above the zone top, the bar's low comes to within 0.05% above
          the top or into the zone but not more than 0.30% below the zone bottom, and the bar closes
          above the top. SHORT: mirror. Stop 0.10% beyond the far side of the zone. Target the weekly
          PP; skip if the PP is not at least 1R past the entry. Several zones: longs use the highest
          qualifying zone, shorts the lowest. Same time window, entry and one trade a day as P2.
  P2-O    Signal 4 on P2: longs only if the day's 09:30 open is above the weekly PP, shorts only below.
  P3-O    Signal 4 on P3.
Exits for P2/P3: walked on 1-minute bars from the entry minute; a minute opening through the stop exits
at its open; stop first if one minute touches both; target fills at the target; otherwise out at the
open of the 15:55 minute.

SIZE AND COSTS: every trade 1x a $100,000 account (shares = int(100000 / entry)), the same for all
variants so originals and MP versions compare fairly. Costs each side: slippage 1 cent a share (2 cents
for G3) plus $0.0035 a share commission (minimum $0.35).

STATISTIC: daily P&L in dollars on days with at least one trade; t = mean / (sample sd / sqrt(days)).
GATES (all at 1 cent unless said): G1 total > 0 and t >= 2 over 2016-01-04..2026-12-10; G2 both halves
positive (2016-2020, 2021-2026-12-10); G3 total > 0 at 2 cents; G4 the last two years
(2024-12-11..2026-12-10) positive. For C2-MP and O1-MP also G5: the MP t is at least the original's t
over the full period (an offshoot that is weaker than its parent is not a "good hit").
DECISION RULE (fixed now): C2-MP passing G1-G5 becomes paper card v-qqq-card2-mp; O1-MP passing G1-G5
becomes v-qqq-o1-mp; Card 2 and O1 keep trading unchanged. P2/P3/P2-O/P3-O passing G1-G4 are only
proposed to Jose. Eight variants are tested, so one t near 2 can come by luck.
"""
import datetime as dt
import json
import os
import statistics as st
import sys
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "trader-desk"))
import desk_index as dix  # noqa: E402

NY = ZoneInfo("America/New_York")
DATA = os.environ.get("RESEARCH_DATA", "/tmp/claude-0/-home-user-day-trader-skill/05541b74-e0c0-560d-8eac-ecdef0010b25/scratchpad/nas")
EXT = os.environ.get("QQQ_EXT", "/tmp/claude-0/-home-user-day-trader-skill/05541b74-e0c0-560d-8eac-ecdef0010b25/scratchpad/qqq_ext/QQQ-1min-2026-ext.json")
START, END = dt.date(2016, 1, 4), dt.date(2026, 12, 10)
HALF = dt.date(2021, 1, 1)
LAST2 = dt.date(2024, 12, 11)
EQ, COMM, MINC = 100000.0, 0.0035, 0.35
O1P = {"stop_sigma": 0.24, "target_sigma": 1.5, "stop_cap_pct": 0.3, "max_losses": 4, "vwap": False,
       "last_check_min": 360}
VARS = ["C2", "C2-MP", "O1", "O1-MP", "P2", "P2-O", "P3", "P3-O"]


def load():
    rows = {}
    for y in range(2016, 2027):
        for r in json.load(open(os.path.join(DATA, "qqq", f"QQQ-1min-{y}.json"))):
            rows[r[0]] = r
    if os.path.exists(EXT):
        for r in json.load(open(EXT)):
            rows.setdefault(r[0], r)
    days = {}
    for ts in sorted(rows):
        r = rows[ts]
        t = dt.datetime.fromtimestamp(ts, NY)
        m = t.hour * 60 + t.minute
        if 570 <= m < 960:
            days.setdefault(t.date(), []).append({"t": ts, "m": m, "o": r[1], "h": r[2], "l": r[3], "c": r[4],
                                                  "v": r[5] or 0})
    return days


def divs():
    d = json.load(open(os.path.join(DATA, "qqq", "QQQ-daily.json")))
    out = {}
    for i in range(1, len(d)):
        r0, r1 = d[i - 1], d[i]
        div = 0.0
        if r0[6] and r1[6]:
            f = (r0[6] / r0[4]) / (r1[6] / r1[4])
            if f < 0.9999:
                div = r0[4] * (1 - f)
        out[dt.date.fromisoformat(r1[0])] = (r0[4], div)
    return out


def piv(h, lo, c):
    p = (h + lo + c) / 3
    r = h - lo
    return {"PP": p, "R1": 2 * p - lo, "S1": 2 * p - h, "R2": p + r, "S2": p - r, "R3": h + 2 * (p - lo),
            "S3": lo - 2 * (h - p), "R4": p + 2 * r, "S4": p - 2 * r}


def pivot_table(days):
    """{day: {"w": levels, "m": levels, "q": levels}} from the previous calendar week/month/quarter."""
    keyf = {"w": lambda d: d.isocalendar()[:2], "m": lambda d: (d.year, d.month),
            "q": lambda d: (d.year, (d.month - 1) // 3)}
    agg = {k: {} for k in keyf}
    order = sorted(days)
    for d in order:
        b = days[d]
        h, lo, c = max(x["h"] for x in b), min(x["l"] for x in b), b[-1]["c"]
        for k, f in keyf.items():
            a = agg[k].setdefault(f(d), [h, lo, c])
            a[0], a[1], a[2] = max(a[0], h), min(a[1], lo), c
    out = {}
    for k, f in keyf.items():
        keys = sorted(agg[k])
        prev = {keys[i]: keys[i - 1] for i in range(1, len(keys))}
        for d in order:
            pk = prev.get(f(d))
            if pk is not None:
                out.setdefault(d, {})[k] = piv(*agg[k][pk])
    return {d: v for d, v in out.items() if len(v) == 3}


def mp_ok(side, close, pv):
    w, m = pv["w"]["PP"], pv["m"]["PP"]
    return (close > w and close > m) if side > 0 else (close < w and close < m)


# ---------------------------------------------------------------- Card 2 / C2-MP

def card2_trades(bars, history, pc, div, pv=None):
    sig = dix.sigma_from(history, 14, 10)
    if not bars or not sig or pc is None or len(history) < 14:
        return []
    o, t0 = bars[0]["o"], bars[0]["t"]
    up, lo = max(o, pc - div), min(o, pc - div)
    vw = dix.vwap_line(bars)
    target, cur = [], 0
    for i, b in enumerate(bars):
        m = dix.minute_of(b, t0)
        if m >= 30 and m % 30 == 0:
            s = sig.get(m)
            if s is None:
                cur = 0
            else:
                ub, lb = up * (1 + s), lo * (1 - s)
                cur = 1 if (b["c"] > ub and b["c"] > vw[i]) else (-1 if (b["c"] < lb and b["c"] < vw[i]) else 0)
                if cur and pv is not None and not mp_ok(cur, b["c"], pv):
                    cur = 0
        target.append(cur)
    return dix.positions_to_trades(bars, target, True)[0]


# ---------------------------------------------------------------- O1 / O1-MP (copy of desk_index.band_stop_target_day + filter)

def o1_trades(bars, history, pc, div, pv=None):
    sig = dix.sigma_from(history, 14, 10)
    if not bars or not sig or pc is None or len(history) < 14:
        return []
    o = bars[0]["o"]
    up, lo = max(o, pc - div), min(o, pc - div)
    p = O1P
    sk, tk, cap = p["stop_sigma"], p["target_sigma"], p["stop_cap_pct"] / 100.0
    t0, n = bars[0]["t"], len(bars)
    day = dt.datetime.fromtimestamp(t0, NY).date()
    end_ts = dix.core.ts_at(day, "15:59")
    end = max([k for k in range(n) if bars[k]["t"] < end_ts] or [0])
    trades, losses, i = [], 0, 0
    while i < end:
        b = bars[i]
        m = dix.minute_of(b, t0)
        s = sig.get(m)
        if losses < p["max_losses"] and 30 <= m <= p["last_check_min"] and m % 30 == 0 and s:
            ub, lb = up * (1 + s), lo * (1 - s)
            side = 1 if b["c"] > ub else -1 if b["c"] < lb else 0
            if side and pv is not None and not mp_ok(side, b["c"], pv):
                side = 0
            if side:
                ke = i + 1
                entry, et = bars[ke]["o"], bars[ke]["t"]
                stop = (ub if side > 0 else lb) * (1 - side * sk * s)
                if (entry - stop) * side > cap * entry:
                    stop = entry - side * cap * entry
                if (entry - stop) * side > 0.01:
                    target = entry * (1 + side * tk * s)
                    done = None
                    for k in range(ke, end + 1):
                        x = bars[k]
                        if k > ke and ((side > 0 and x["o"] <= stop) or (side < 0 and x["o"] >= stop)):
                            done = (x["o"], x["t"], "stop", k)
                        elif (side > 0 and x["l"] <= stop) or (side < 0 and x["h"] >= stop):
                            done = (stop, x["t"], "stop", k)
                        elif (side > 0 and x["h"] >= target) or (side < 0 and x["l"] <= target):
                            done = (target, x["t"], "target", k)
                        if done:
                            break
                    if done is None:
                        done = (bars[end]["c"], bars[end]["t"] + 60, "close", end)
                    trades.append({"side": side, "entry_t": et, "entry": entry, "exit_t": done[1], "exit": done[0],
                                   "why_exit": done[2]})
                    if (done[0] - entry) * side < 0:
                        losses += 1
                    i = done[3] + 1
                    continue
        i += 1
    return trades


# ---------------------------------------------------------------- P2 / P3 on 5-minute bars

def fives(bars):
    vw = dix.vwap_line(bars)
    g = {}
    for k, b in enumerate(bars):
        g.setdefault((b["m"] - 570) // 5, []).append(k)
    out = []
    for key in sorted(g):
        ks = g[key]
        out.append({"m": 570 + 5 * key, "k0": ks[0], "o": bars[ks[0]]["o"], "h": max(bars[k]["h"] for k in ks),
                    "l": min(bars[k]["l"] for k in ks), "c": bars[ks[-1]]["c"], "vw": vw[ks[-1]]})
    return out


def walk(bars, k0, side, entry, stop, target):
    for k in range(k0, len(bars)):
        x = bars[k]
        if x["m"] >= 955:
            return x["o"], x["t"], "time"
        if k > k0 and ((side > 0 and x["o"] <= stop) or (side < 0 and x["o"] >= stop)):
            return x["o"], x["t"], "stop"
        if (side > 0 and x["l"] <= stop) or (side < 0 and x["h"] >= stop):
            return stop, x["t"], "stop"
        if (side > 0 and x["h"] >= target) or (side < 0 and x["l"] <= target):
            return max(target, x["o"]) if side > 0 else min(target, x["o"]), x["t"], "target"
    x = bars[-1]
    return x["c"], x["t"] + 60, "time"


def zones(pv):
    others = list(pv["m"].values()) + list(pv["q"].values())
    out = []
    for w in pv["w"].values():
        mt = [x for x in others if abs(x - w) <= 0.0015 * w]
        if mt:
            out.append((min([w] + mt), max([w] + mt)))
    return out


def pivot_trade(bars, pv, kind, open_side):
    fb = fives(bars)
    W = pv["w"]
    side_ok = 0
    if open_side:
        side_ok = 1 if bars[0]["o"] > W["PP"] else (-1 if bars[0]["o"] < W["PP"] else 99)
    zs = zones(pv) if kind == "P3" else []
    for j in range(1, len(fb) - 1):
        f, pf = fb[j], fb[j - 1]
        if f["m"] < 600 or f["m"] > 925:
            continue
        cand = []
        if kind == "P2":
            if f["c"] > W["R1"] and pf["c"] <= W["R1"] and f["c"] > f["vw"]:
                cand.append((1, W["R1"] * 0.999, W["R2"]))
            if f["c"] < W["S1"] and pf["c"] >= W["S1"] and f["c"] < f["vw"]:
                cand.append((-1, W["S1"] * 1.001, W["S2"]))
        else:
            longs = [z for z in zs if pf["c"] > z[1] and f["l"] <= z[1] * 1.0005 and f["l"] >= z[0] * 0.997
                     and f["c"] > z[1]]
            shorts = [z for z in zs if pf["c"] < z[0] and f["h"] >= z[0] * 0.9995 and f["h"] <= z[1] * 1.003
                      and f["c"] < z[0]]
            if longs:
                z = max(longs, key=lambda z: z[1])
                cand.append((1, z[0] * 0.999, W["PP"]))
            if shorts:
                z = min(shorts, key=lambda z: z[0])
                cand.append((-1, z[1] * 1.001, W["PP"]))
        if open_side:
            cand = [c for c in cand if c[0] == side_ok]
        if not cand:
            continue
        side, stop, target = cand[0]
        nx = fb[j + 1]
        entry = nx["o"]
        if (entry - stop) * side <= 0.01 or (target - entry) * side <= 0:
            continue
        if kind == "P3" and (target - entry) * side < (entry - stop) * side:
            continue
        px, xt, why = walk(bars, nx["k0"], side, entry, stop, target)
        return [{"side": side, "entry_t": bars[nx["k0"]]["t"], "entry": entry, "exit_t": xt, "exit": px,
                 "why_exit": why}]
    return []


# ---------------------------------------------------------------- scoring

def pnl(tr, slip):
    sh = int(EQ / tr["entry"])
    gross = (tr["exit"] - tr["entry"]) * tr["side"] * sh
    cost = 2 * slip * sh + 2 * max(MINC, COMM * sh)
    return gross - cost


def summary(daily, lo=None, hi=None):
    xs = [v for d, v in daily if (lo is None or d >= lo) and (hi is None or d <= hi)]
    if len(xs) < 2:
        return {"days": len(xs), "total": sum(xs), "t": 0.0}
    sd = st.stdev(xs)
    return {"days": len(xs), "total": sum(xs), "t": st.mean(xs) / (sd / len(xs) ** 0.5) if sd else 0.0}


def maxdd(daily):
    peak = cum = dd = 0.0
    for _, v in daily:
        cum += v
        peak = max(peak, cum)
        dd = min(dd, cum - peak)
    return dd


def main():
    days = load()
    dv = divs()
    pvt = pivot_table(days)
    order = sorted(days)
    hist, prev_last = [], None
    res = {v: [] for v in VARS}
    mism = {"C2": 0, "O1": 0}
    for d in order:
        bars = days[d]
        early = dix.is_early_close(d)
        ok = START <= d <= END and not early and len(bars) >= 385 and bars[-1]["m"] >= 954
        if ok and d in pvt and len(hist) >= 14:
            pc, div = dv.get(d, (prev_last, 0.0))
            pv = pvt[d]
            h14 = hist[-14:]
            out = {"C2": card2_trades(bars, h14, pc, div), "C2-MP": card2_trades(bars, h14, pc, div, pv),
                   "O1": o1_trades(bars, h14, pc, div), "O1-MP": o1_trades(bars, h14, pc, div, pv),
                   "P2": pivot_trade(bars, pv, "P2", False), "P2-O": pivot_trade(bars, pv, "P2", True),
                   "P3": pivot_trade(bars, pv, "P3", False), "P3-O": pivot_trade(bars, pv, "P3", True)}
            # check the rebuilt originals against the desk's own functions
            ref2 = dix.noise_band_day({"params": {"check_every_min": 30, "sigma_days": 14}}, bars, h14, pc, div)[0]
            if [(t["entry_t"], t["side"]) for t in ref2] != [(t["entry_t"], t["side"]) for t in out["C2"]]:
                mism["C2"] += 1
            sig = dix.sigma_from(h14, 14, 10)
            o = bars[0]["o"]
            ref1 = dix.band_stop_target_day(bars, sig, max(o, pc - div), min(o, pc - div), dix.vwap_line(bars),
                                            O1P, True)[0]
            if [(t["entry_t"], t["side"], t["why_exit"]) for t in ref1] != \
               [(t["entry_t"], t["side"], t["why_exit"]) for t in out["O1"]]:
                mism["O1"] += 1
            for v in VARS:
                if out[v]:
                    res[v].append((d, out[v]))
        hist.append(dix.moves(bars))
        prev_last = bars[-1]["c"]
    print("Batch 88: Major's pivots on QQQ, %s..%s. Check against desk code, days that differ: %s" % (START, END, mism))
    print("1x $100,000 a trade; daily P&L on traded days; costs 1c (2c for G3) + $0.0035/share each side.\n")
    verdict = {}
    for v in VARS:
        rows = res[v]
        d1 = [(d, sum(pnl(t, 0.01) for t in ts)) for d, ts in rows]
        d2 = [(d, sum(pnl(t, 0.02) for t in ts)) for d, ts in rows]
        trades = [t for _, ts in rows for t in ts]
        n = len(trades)
        won = sum(1 for t in trades if pnl(t, 0.01) > 0)
        full = summary(d1)
        h1, h2 = summary(d1, None, HALF - dt.timedelta(days=1)), summary(d1, HALF)
        l2 = summary(d1, LAST2)
        g = {"G1": full["total"] > 0 and full["t"] >= 2, "G2": h1["total"] > 0 and h2["total"] > 0,
             "G3": summary(d2)["total"] > 0, "G4": l2["total"] > 0}
        verdict[v] = (g, full["t"])
        lo_ = [pnl(t, 0.01) for t in trades if t["side"] > 0]
        sh_ = [pnl(t, 0.01) for t in trades if t["side"] < 0]
        print(f"{v:6s} trades {n:5d} days {full['days']:5d} won {won / max(n, 1):5.1%} total ${full['total']:11,.0f} "
              f"t {full['t']:5.2f} maxDD ${maxdd(d1):10,.0f}")
        print(f"       2016-20 ${h1['total']:10,.0f} (t {h1['t']:5.2f})  2021-26 ${h2['total']:10,.0f} (t {h2['t']:5.2f})"
              f"  last 2y ${l2['total']:9,.0f} (t {l2['t']:5.2f})  at 2c ${summary(d2)['total']:10,.0f}")
        print(f"       longs n {len(lo_)} ${sum(lo_):,.0f}   shorts n {len(sh_)} ${sum(sh_):,.0f}")
        yrs = {}
        for d, x in d1:
            yrs[d.year] = yrs.get(d.year, 0) + x
        print("       by year: " + "  ".join(f"{y} {yrs[y]:+,.0f}" for y in sorted(yrs)))
        print("       gates: " + " ".join(f"{k} {'pass' if ok else 'FAIL'}" for k, ok in g.items()) + "\n")
    for mp, base in (("C2-MP", "C2"), ("O1-MP", "O1")):
        g, t = verdict[mp]
        g5 = t >= verdict[base][1]
        allp = all(g.values()) and g5
        print(f"{mp}: G5 (t {t:.2f} vs {base} t {verdict[base][1]:.2f}) {'pass' if g5 else 'FAIL'} -> "
              f"{'PASS: make the MP card' if allp else 'NO PASS: no MP card'}")
    for v in ("P2", "P2-O", "P3", "P3-O"):
        g, _ = verdict[v]
        print(f"{v}: {'PASS (propose to Jose)' if all(g.values()) else 'NO PASS'}")


if __name__ == "__main__":
    main()
