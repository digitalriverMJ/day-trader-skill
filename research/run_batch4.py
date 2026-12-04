"""Strategy batch 4 (Jose, 4 Dec 2026: keep looking all day). Research only.
RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN. QQQ 1-minute SIP bars 2016-2026.
Theme (Judgment): our two survivors (Card 2 noise band, Card 46 narrow range) both trade a move OUT of
quiet or normal noise. These test the same idea at other times of the day.

Gates (all must pass): costs $0.0035/share + 1 cent each side (also 2 cents); t >= 3 over 2016-2026;
2023+ hold-out positive with t >= 2; beats its control.

L3. Quiet first hour, then breakout. First-hour range (09:30-10:29) at most half its average over the
    previous 10 days. From 10:30 to 15:00 the first 1-minute close above the first-hour high -> long at
    the next minute's open (below the low -> short). Stop at the other side of the first-hour range
    (L3m: its midpoint). Ride to the close. One trade a day. Risk 1%, at most 4x.
    Control L3c: the same breakout on every day (no quiet filter).
L7. Strong opening drive. ADR = mean daily high-low of the previous 14 days. At 10:00: the move since the
    open is at least 0.4 ADR and the 10:00 price is in the top 20% of the 09:30-09:59 range (down: bottom
    20%) -> enter with the move at the 10:00 minute's open; stop at the other end of that range; ride to
    the close. Risk 1%, at most 4x.
    Control L7c: every day, in the direction of the first 30 minutes, same stop.
L9. Quiet midday, then breakout. Midday range 11:30-13:29 at most 0.35 ADR. From 13:30 to 15:00 the first
    1-minute close beyond it -> enter at the next minute's open; stop at the other side; ride to the
    close. Risk 1%, at most 4x. Control L9c: the same on every day.
Same-minute rule: a minute touching the stop and a target counts as the stop.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as cm  # noqa: E402
import index_engine as ie  # noqa: E402
import run_batch3 as b3  # noqa: E402
import run_qqq_more as rq  # noqa: E402


def idx_range(bars, d, a, b):
    ta, tb = cm.ts_at(d, a), cm.ts_at(d, b)
    return [k for k, x in enumerate(bars) if ta <= x[0] < tb]


def breakout(bars, d, hi, lo, start, stop_end, mid=False):
    """First 1-minute close beyond [lo, hi] between start and stop_end; returns a trade tuple or None."""
    ts, te = cm.ts_at(d, start), cm.ts_at(d, stop_end)
    end = b3.last_i(d, bars)
    for k in range(len(bars) - 1):
        if bars[k][0] < ts:
            continue
        if bars[k][0] >= te or k + 1 > end:
            return None
        c = bars[k][4]
        if c > hi or c < lo:
            side = 1 if c > hi else -1
            entry = bars[k + 1][1]
            stop = (hi + lo) / 2 if mid else (lo if side > 0 else hi)
            if (entry - stop) * side <= 0.01:
                return None
            px, how = b3.sim_to(bars, k + 1, end, side, entry, stop, None)
            return (side, entry, stop, px, how)
    return None


def quiet_first_hour(days, mid=False, control=False):
    res, hist = {}, []
    for d, bars in days:
        ks = idx_range(bars, d, "09:30", "10:30")
        if len(ks) < 50 or d in cm.EARLY:
            continue
        hi, lo = max(bars[k][2] for k in ks), min(bars[k][3] for k in ks)
        rng = hi - lo
        if len(hist) >= 10 and (control or rng <= 0.5 * sum(hist[-10:]) / 10):
            t = breakout(bars, d, hi, lo, "10:30", "15:00", mid)
            if t:
                res[d] = t
        hist.append(rng)
    return res


def drive(days, daily, control=False):
    drow = {r[0]: i for i, r in enumerate(daily)}
    res = {}
    for d, bars in days:
        i = drow.get(d.isoformat())
        i10 = rq.idx_at(bars, d, "10:00")
        if i is None or i < 15 or i10 is None or i10 < 20:
            continue
        adr = sum(daily[k][2] - daily[k][3] for k in range(i - 14, i)) / 14.0
        o, c = bars[0][1], bars[i10 - 1][4]
        hi, lo = max(b[2] for b in bars[:i10]), min(b[3] for b in bars[:i10])
        if hi - lo <= 0 or c == o:
            continue
        side = 1 if c > o else -1
        pos = (c - lo) / (hi - lo)
        if not control and not (abs(c - o) >= 0.4 * adr and (pos >= 0.8 if side > 0 else pos <= 0.2)):
            continue
        entry = bars[i10][1]
        stop = lo if side > 0 else hi
        if (entry - stop) * side <= 0.01:
            continue
        px, how = b3.sim_to(bars, i10, b3.last_i(d, bars), side, entry, stop, None)
        res[d] = (side, entry, stop, px, how)
    return res


def quiet_midday(days, daily, control=False):
    drow = {r[0]: i for i, r in enumerate(daily)}
    res = {}
    for d, bars in days:
        i = drow.get(d.isoformat())
        if i is None or i < 15 or d in cm.EARLY:
            continue
        adr = sum(daily[k][2] - daily[k][3] for k in range(i - 14, i)) / 14.0
        ks = idx_range(bars, d, "11:30", "13:30")
        if len(ks) < 100:
            continue
        hi, lo = max(bars[k][2] for k in ks), min(bars[k][3] for k in ks)
        if not control and hi - lo > 0.35 * adr:
            continue
        t = breakout(bars, d, hi, lo, "13:30", "15:00")
        if t:
            res[d] = t
    return res


def show(nm, res, alld):
    hows = {}
    for v in res.values():
        hows[v[4]] = hows.get(v[4], 0) + 1
    print("  %s: %d trades, exits %s" % (nm, len(res), hows))
    rq.run_risk(nm[:30], res, alld)


def main():
    days, prev = ie.load()
    alld = [d for d, _ in days]
    daily = json.load(open(os.path.join(ie.ROOT, "qqq", "QQQ-daily.json")))
    print("QQQ %s to %s, %d days\n" % (alld[0], alld[-1], len(alld)))
    print("== L3. Quiet first hour, then breakout (risk 1%, <= 4x)")
    show("L3 stop at the other side", quiet_first_hour(days), alld)
    show("L3m stop at the midpoint", quiet_first_hour(days, mid=True), alld)
    show("L3c control: every day", quiet_first_hour(days, control=True), alld)
    print("\n== L7. Strong opening drive (risk 1%, <= 4x)")
    show("L7 strong drive", drive(days, daily), alld)
    show("L7c control: every day", drive(days, daily, control=True), alld)
    print("\n== L9. Quiet midday, then breakout (risk 1%, <= 4x)")
    show("L9 quiet midday", quiet_midday(days, daily), alld)
    show("L9c control: every day", quiet_midday(days, daily, control=True), alld)


if __name__ == "__main__":
    main()
