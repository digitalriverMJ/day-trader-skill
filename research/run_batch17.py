"""Strategy batch 17 = library Cards 40, 42, 43, 45 (Jose, 4 Dec 2026: keep looking all day). Research only.
RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN, from the card texts (Onyx Library Shelf 6, 29 Nov 2026).
QQQ and SPY 1-minute SIP bars 2016-2026 (5-minute bars are built from them; VWAP from the 1-minute bars).

Card 40, VWAP rebound after a weak day (QuantifiedStrategies; rule printed in full on the card):
  yesterday's RSI(5) (Wilder, daily closes) below 35 AND yesterday's close in the bottom 20% of its range.
  From 10:00 to 13:00 the FIRST 5-minute bar that closes more than 0.10% below session VWAP and above the
  prior bar's high is the candidate. Buy at the next bar's open only if the candidate closed in the bottom
  40% of the day's range so far and every earlier 5-minute close was less than 1% above its VWAP; if the
  first candidate fails, skip the day. Exit at the next bar's open after a 5-minute close at least 0.025%
  above VWAP, else at the close. No stop. 1x. Control 40c: the same intraday rule on every day (no weak-day
  filter).
Card 42, third-Friday short: short at the open, cover at the close, on the third Friday of each month. 1x.
  Control 42c: the same on the other Fridays.
Card 43, lunch reversal (Vortex): drive = (11:29 close - 09:30 open) / open. +0.15% <= drive <= +1.5% ->
  short at the 11:30 minute's open; drive < -1.5% -> long; out at the 12:59 close. 1x. Controls: 43c follow
  the drive (the same trades reversed); 43a always long 11:30-12:59.
Card 45, failed opening-range break fade (JR Research; the card says two numbers must be fixed first, so
  Judgment, fixed here): range = 09:30-09:59 high/low, R = high - low. From 10:00 to 14:00, the first
  5-minute bar trading at least 0.25 R beyond the range is the break (both sides in one bar: skip the day).
  If within the next 60 minutes (12 five-minute bars, the break bar included) a 5-minute bar closes back
  inside the range, fade at the next bar's open (failed up-break -> short); stop 1 cent beyond the break's
  extreme so far; hold to the close (45t: 2R target). One trade a day. Risk 1%, at most 4x. Short side and
  long side also shown alone (the card: on Nasdaq only the short side worked). Control 45c: same entries
  and stop distances, coin-flip direction.
Same-minute rule: a minute touching the stop and the target counts as the stop.
Gates: costs $0.0035/share + 1 cent each side (also 2 cents); t >= 3 over 2016-2026; 2023+ positive with
t >= 2; beats its control; must not fail on SPY.
"""
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as cm  # noqa: E402
import index_engine as ie  # noqa: E402
import run_batch1 as b1  # noqa: E402
import run_batch3 as b3  # noqa: E402
import run_qqq_more as rq  # noqa: E402


def rsi_wilder(closes, n=5):
    out = [None] * len(closes)
    if len(closes) <= n:
        return out
    gains = [max(0.0, closes[i] - closes[i - 1]) for i in range(1, n + 1)]
    losses = [max(0.0, closes[i - 1] - closes[i]) for i in range(1, n + 1)]
    ag, al = sum(gains) / n, sum(losses) / n
    out[n] = 100.0 if al == 0 else 100 - 100 / (1 + ag / al)
    for i in range(n + 1, len(closes)):
        ch = closes[i] - closes[i - 1]
        ag = (ag * (n - 1) + max(0.0, ch)) / n
        al = (al * (n - 1) + max(0.0, -ch)) / n
        out[i] = 100.0 if al == 0 else 100 - 100 / (1 + ag / al)
    return out


def fives(bars):
    vw = ie.vwap_line(bars)
    t0 = bars[0][0]
    g = {}
    for k, b in enumerate(bars):
        g.setdefault((b[0] - t0) // 300, []).append(k)
    out = []
    for key in sorted(g):
        ks = g[key]
        out.append({"i0": ks[0], "i1": ks[-1], "t": bars[ks[0]][0], "o": bars[ks[0]][1],
                    "h": max(bars[k][2] for k in ks), "l": min(bars[k][3] for k in ks),
                    "c": bars[ks[-1]][4], "vw": vw[ks[-1]]})
    return out


def card40(days, daily, control=False):
    drow = {r[0]: i for i, r in enumerate(daily)}
    rsi = rsi_wilder([r[4] for r in daily])
    res = {}
    for d, bars in days:
        i = drow.get(d.isoformat())
        if i is None or i < 7 or rsi[i - 1] is None:
            continue
        y = daily[i - 1]
        weak = rsi[i - 1] < 35 and y[2] > y[3] and (y[4] - y[3]) / (y[2] - y[3]) <= 0.2
        if not (weak or control):
            continue
        fb = fives(bars)
        t10, t13 = cm.ts_at(d, "10:00"), cm.ts_at(d, "13:00")
        for j, f in enumerate(fb):
            if f["t"] < t10 or j == 0:
                continue
            if f["t"] >= t13:
                break
            if not (f["c"] < f["vw"] * (1 - 0.001) and f["c"] > fb[j - 1]["h"]):
                continue
            hi, lo = max(x["h"] for x in fb[:j + 1]), min(x["l"] for x in fb[:j + 1])
            pos = (f["c"] - lo) / (hi - lo) if hi > lo else 1.0
            ok = all(x["c"] < x["vw"] * 1.01 for x in fb[:j])
            if pos <= 0.4 and ok and j + 1 < len(fb):
                e = fb[j + 1]["o"]
                x = bars[-1][4]
                for k in range(j + 1, len(fb)):
                    if fb[k]["c"] >= fb[k]["vw"] * 1.00025:
                        x = fb[k + 1]["o"] if k + 1 < len(fb) else fb[k]["c"]
                        break
                res[d] = [(e, x, 1.0)]
            break
    return res


def card42(days, third=True):
    res = {}
    for d, bars in days:
        if d.weekday() != 4:
            continue
        if (15 <= d.day <= 21) == third:
            res[d] = [(bars[0][1], bars[-1][4], -1.0)]
    return res


def card43(days, kind):
    res = {}
    for d, bars in days:
        i1, i13 = rq.idx_at(bars, d, "11:30"), rq.idx_at(bars, d, "13:00")
        if i1 is None or i13 is None or i1 < 60 or i13 <= i1:
            continue
        drive = bars[i1 - 1][4] / bars[0][1] - 1
        side = -1.0 if 0.0015 <= drive <= 0.015 else 1.0 if drive < -0.015 else 0.0
        if kind == "follow":
            side = -side
        elif kind == "always":
            side = 1.0
        if side:
            res[d] = [(bars[i1][1], bars[i13 - 1][4], side)]
    return res


def card45(days, target_r=None, coin=False, seed=9):
    rng = random.Random(seed)
    res = {}
    for d, bars in days:
        i10 = rq.idx_at(bars, d, "10:00")
        if i10 is None or i10 < 25:
            continue
        H, L = max(b[2] for b in bars[:i10]), min(b[3] for b in bars[:i10])
        R = H - L
        if R <= 0:
            continue
        fb = fives(bars)
        t10, t14 = cm.ts_at(d, "10:00"), cm.ts_at(d, "14:00")
        jb, up = None, None
        for j, f in enumerate(fb):
            if f["t"] < t10:
                continue
            if f["t"] >= t14:
                break
            hu, hd = f["h"] >= H + 0.25 * R, f["l"] <= L - 0.25 * R
            if hu and hd:
                break
            if hu or hd:
                jb, up = j, hu
                break
        if jb is None:
            continue
        ext = None
        for j in range(jb, min(jb + 12, len(fb))):
            ext = max(ext or fb[j]["h"], fb[j]["h"]) if up else min(ext or fb[j]["l"], fb[j]["l"])
            back = fb[j]["c"] < H if up else fb[j]["c"] > L
            if back and j + 1 < len(fb):
                side = -1 if up else 1
                k = fb[j + 1]["i0"]
                entry = bars[k][1]
                stop = ext + 0.01 if up else ext - 0.01
                if (entry - stop) * side >= -0.01:
                    break
                if coin:
                    dist = abs(entry - stop)
                    side = rng.choice((1, -1))
                    stop = entry - side * dist
                tg = entry + side * target_r * abs(entry - stop) if target_r else None
                px, how = b3.sim_to(bars, k, b3.last_i(d, bars), side, entry, stop, tg)
                res[d] = (side, entry, stop, px, how)
                break
    return res


def show(nm, res, alld):
    hows = {}
    for v in res.values():
        hows[v[4]] = hows.get(v[4], 0) + 1
    print("  %s: %d trades, exits %s" % (nm, len(res), hows))
    rq.run_risk(nm[:30], res, alld)


def main():
    for sym in ("QQQ", "SPY"):
        days, prev = ie.load(sym)
        alld = [d for d, _ in days]
        daily = json.load(open(os.path.join(ie.ROOT, "qqq", sym + "-daily.json")))
        print("==== %s %s to %s, %d days\n" % (sym, alld[0], alld[-1], len(alld)))
        print("== Card 40 VWAP rebound after a weak day (1x)")
        b1.eq_line("40 %s weak-day filter" % sym, card40(days, daily), alld)
        b1.eq_line("40c %s control: every day" % sym, card40(days, daily, control=True), alld)
        print("== Card 42 third-Friday short (1x)")
        b1.eq_line("42 %s third Friday short" % sym, card42(days), alld)
        b1.eq_line("42c %s control: other Fridays" % sym, card42(days, third=False), alld)
        print("== Card 43 lunch reversal (1x)")
        r43 = card43(days, "fade")
        b1.eq_line("43 %s fade the drive" % sym, r43, alld)
        b1.eq_line("43 %s  short leg only" % sym, {d: v for d, v in r43.items() if v[0][2] < 0}, alld)
        b1.eq_line("43 %s  long leg only" % sym, {d: v for d, v in r43.items() if v[0][2] > 0}, alld)
        b1.eq_line("43c %s control: follow" % sym, card43(days, "follow"), alld)
        b1.eq_line("43a %s control: always long" % sym, card43(days, "always"), alld)
        print("== Card 45 failed opening-range break fade (risk 1%, <= 4x)")
        r45 = card45(days)
        show("45 %s fade, to the close" % sym, r45, alld)
        show("45 %s  short side only" % sym, {d: v for d, v in r45.items() if v[0] < 0}, alld)
        show("45 %s  long side only" % sym, {d: v for d, v in r45.items() if v[0] > 0}, alld)
        show("45t %s fade, 2R target" % sym, card45(days, target_r=2.0), alld)
        show("45c %s control: coin flip" % sym, card45(days, coin=True), alld)
        print()


if __name__ == "__main__":
    main()
