"""Strategy batch 7 (Jose, 4 Dec 2026: keep looking all day). Research only.
RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN. QQQ + AAPL, GOOGL, MSFT, AMZN, META 1-minute SIP bars.
Why (Judgment): in batches 5 and 6, "the big five agree" helped twice (M3, N3). Here it is tried as a
filter on the two cards we trade. A filter counts only if it helps in BOTH 2016-2022 and 2023+.

P1. Card 2, new entries only: at a half-hour check where Card 2 opens a position (or flips), it enters only
    if at least 4 of the big five are on the same side of their own VWAP at that minute's close (long:
    above). A position already held follows Card 2's own rule. Otherwise unchanged (1x, next-minute fill).
P1h. Card 2, every check: the position is held only while at least 4 of 5 agree (else flat until the next
    check that agrees).
P2. Card 46 (long and short, risk 1%, at most 4x): the trade is kept only if, at the close of the minute
    before the entry minute, at least 4 of the big five are on the trade's side of their own 09:30 open.
    An entry in the first minute (no earlier minute) is kept.
Costs $0.0035/share + 1 cent each side.

N4 (CHOSEN AFTER SEEING BATCH 6, so it has NO clean hold-out; shown only to see if the two parts stack and
    it can only be judged on new data): N2 (stop at 10% of the 14-day range, no target) on the N3 days
    (at least 4 of the big five's first 5-minute candles the same colour as QQQ's).
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import card2_stop_target as c2  # noqa: E402
import common as cm  # noqa: E402
import index_engine as ie  # noqa: E402
import run_batch1 as b1  # noqa: E402
import run_batch6 as b6  # noqa: E402
import run_card36_46 as rc  # noqa: E402
import run_qqq_more as rq  # noqa: E402

BIG5 = b6.BIG5


def stock_sides(check_ts):
    """{ts: [sign vs VWAP per stock]} and {ts: [sign vs open per stock]} at the given minute timestamps
    (a minute's bar with start ts; its close is the value)."""
    vw_side, op_side = {}, {}
    for sym in BIG5:
        sd, _ = ie.load(sym)
        for d, bars in sd:
            want = check_ts.get(d)
            if not want:
                continue
            vw = ie.vwap_line(bars)
            o = bars[0][1]
            for k, b in enumerate(bars):
                if b[0] in want:
                    vw_side.setdefault(b[0], []).append((b[4] > vw[k]) - (b[4] < vw[k]))
                    op_side.setdefault(b[0], []).append((b[4] > o) - (b[4] < o))
    return vw_side, op_side


def agree(sides, ts, side):
    ss = sides.get(ts, [])
    return len(ss) == 5 and sum(1 for s in ss if s == side) >= 4


def card2_filtered(data, vw_side, hold):
    per0, per1 = {}, {}
    for d, bars, checks, tg in data:
        out, cur, last = [], 0.0, 0
        for i in range(len(bars)):
            if i in checks:
                want = checks[i]
                ts = bars[i][0]
                if want == 0:
                    cur = 0.0
                elif hold:
                    cur = want if agree(vw_side, ts, 1 if want > 0 else -1) else 0.0
                elif want != cur:
                    cur = want if agree(vw_side, ts, 1 if want > 0 else -1) else 0.0
            out.append(cur)
        t0 = ie.run_positions(bars, tg, "next_open")
        t1 = ie.run_positions(bars, out, "next_open")
        if t0:
            per0[d] = ie.day_return(t0, 0.0035, 0.01)
        if t1:
            per1[d] = ie.day_return(t1, 0.0035, 0.01)
    return per0, per1


def card46_with_minute(days, daily):
    seen = {}
    orig = rc.sim

    def spy(bars, k, *a, **kw):
        seen[bars[0][0]] = k
        return orig(bars, k, *a, **kw)
    rc.sim = spy
    try:
        res = rc.card46_days(days, daily)
    finally:
        rc.sim = orig
    bars_of = dict(days)
    return {d: (v, seen.get(bars_of[d][0][0])) for d, v in res.items()}


def main():
    days, prev = ie.load()
    alld = [d for d, _ in days]
    daily = json.load(open(os.path.join(ie.ROOT, "qqq", "QQQ-daily.json")))
    print("QQQ %s to %s, %d days\n" % (alld[0], alld[-1], len(alld)))
    data = c2.signals(days, prev)
    c46 = card46_with_minute(days, daily)
    want = {}
    for d, bars, checks, tg in data:
        want.setdefault(d, set()).update(bars[i][0] for i in checks)
    for d, (v, k) in c46.items():
        if k:
            want.setdefault(d, set()).add(dict(days)[d][k - 1][0])
    vw_side, op_side = stock_sides(want)

    print("== P1. Card 2 with big-five agreement (>= 4 of 5 on its side of their own VWAP)")
    base, p1 = card2_filtered(data, vw_side, hold=False)
    _, p1h = card2_filtered(data, vw_side, hold=True)
    for nm, per in (("Card 2 as tested", base), ("P1 entries need agreement", p1), ("P1h held only while agree", p1h)):
        rq.line(nm, "$0.0035 + 1 cent", alld, per)
        b1.split_line("   " + nm, per, alld, lambda d: True)

    print("\n== P2. Card 46 with big-five agreement (>= 4 of 5 on its side of their own open)")
    allr = {d: v for d, (v, k) in c46.items()}
    kept, dropped = {}, {}
    days_d = dict(days)
    for d, (v, k) in c46.items():
        ok = k == 0 or agree(op_side, days_d[d][k - 1][0], v[0])
        (kept if ok else dropped)[d] = v
    for nm, res in (("Card 46 as tested", allr), ("P2 kept (agree)", kept), ("P2 dropped (don't)", dropped)):
        r, dts, _ = rc.account(res, 0.0035, 0.01)
        per = dict(zip(dts, r))
        print("  %s: %d trades" % (nm, len(res)))
        rq.line(nm, "$0.0035 + 1 cent", alld, per)
        b1.split_line("   " + nm, per, alld, lambda d: True)

    print("\n== N4 (post-hoc, no clean hold-out): N2 on N3 days")
    yes, no = b6.agree_days(days)
    n2 = b6.atr_stop(days, daily)
    b6.show("N4 N2 on agree days", {d: v for d, v in n2.items() if d in yes}, alld)
    b6.show("N4c N2 on the other days", {d: v for d, v in n2.items() if d in no}, alld)


if __name__ == "__main__":
    main()
