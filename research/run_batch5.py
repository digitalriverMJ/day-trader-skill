"""Strategy batch 5 (Jose, 4 Dec 2026: keep looking all day). Research only.
RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN. QQQ (and the five biggest Nasdaq stocks of 2016) 1-minute
SIP bars 2016-2026. 1x equity, open/entry to the close (15:59; 12:59 on early-close days), no stop.

Gates (all must pass): costs $0.0035/share + 1 cent each side (also 2 cents); t >= 3 over 2016-2026;
2023+ hold-out positive with t >= 2; beats its control.

M2. Yesterday's big move, today's reversal (short-term reversal; Judgment on the numbers). Yesterday's
    close-to-close return of QQQ (dividend-adjusted).
    M2L: yesterday <= -2% -> long at today's 09:30 open, out at the close.
    M2S: yesterday >= +2% -> short at the open, out at the close.
    M2b: three down closes in a row -> long at the open, out at the close.
    Control M2c: long open to close on every day (the short side's control is its negative).
M3. Big-five breadth at 10:00 (Judgment). AAPL, GOOGL, MSFT, AMZN, META (the five biggest Nasdaq stocks at
    the start of 2016, no hindsight). At 10:00, each stock's 09:59 close vs its own 09:30 open:
    all five up -> long QQQ at the 10:00 minute's open, out at the close; all five down -> short.
    M3m: four or more of five agree (same rule).
    Control M3c: QQQ's own 09:59 close vs its open, on every day, same entry and exit.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import index_engine as ie  # noqa: E402
import run_batch1 as b1  # noqa: E402
import run_qqq_more as rq  # noqa: E402

BIG5 = ("AAPL", "GOOGL", "MSFT", "AMZN", "META")


def prev_returns(daily):
    """{date: list of earlier close-to-close returns, most recent last} (dividend-adjusted via adjusted close)."""
    out = {}
    for i in range(4, len(daily)):
        rets = []
        for k in (i - 3, i - 2, i - 1):
            a, b = daily[k - 1], daily[k]
            pa, pb = (a[6], b[6]) if a[6] and b[6] else (a[4], b[4])
            rets.append(pb / pa - 1)
        out[daily[i][0]] = rets
    return out


def reversal(days, daily, kind):
    pr = prev_returns(daily)
    res = {}
    for d, bars in days:
        r = pr.get(d.isoformat())
        if r is None:
            continue
        side = 0
        if kind == "M2L" and r[-1] <= -0.02:
            side = 1
        elif kind == "M2S" and r[-1] >= 0.02:
            side = -1
        elif kind == "M2b" and all(x < 0 for x in r):
            side = 1
        elif kind == "M2c":
            side = 1
        if side:
            res[d] = [(bars[0][1], bars[-1][4], float(side))]
    return res


def sign_at_10(bars, d):
    i10 = rq.idx_at(bars, d, "10:00")
    if i10 is None or i10 < 20:
        return None, None
    c, o = bars[i10 - 1][4], bars[0][1]
    return (1 if c > o else -1 if c < o else 0), i10


def breadth(days, need=5, control=False):
    signs = {}
    if not control:
        for sym in BIG5:
            sd, _ = ie.load(sym)
            for d, bars in sd:
                s, _ = sign_at_10(bars, d)
                if s is not None:
                    signs.setdefault(d, []).append(s)
    res = {}
    for d, bars in days:
        s, i10 = sign_at_10(bars, d)
        if s is None:
            continue
        if control:
            side = s
        else:
            ss = signs.get(d, [])
            if len(ss) < 5:
                continue
            up, dn = sum(1 for x in ss if x > 0), sum(1 for x in ss if x < 0)
            side = 1 if up >= need else -1 if dn >= need else 0
        if side:
            res[d] = [(bars[i10][1], bars[-1][4], float(side))]
    return res


def main():
    days, prev = ie.load()
    alld = [d for d, _ in days]
    daily = json.load(open(os.path.join(ie.ROOT, "qqq", "QQQ-daily.json")))
    print("QQQ %s to %s, %d days\n" % (alld[0], alld[-1], len(alld)))
    print("== M2. Yesterday's big move, today's reversal (1x, open to close)")
    for kind, nm in (("M2L", "M2L after a -2% day: long"), ("M2S", "M2S after a +2% day: short"),
                     ("M2b", "M2b after 3 down days: long"), ("M2c", "M2c control: long every day")):
        b1.eq_line(nm, reversal(days, daily, kind), alld)
    print("\n== M3. Big-five breadth at 10:00 -> QQQ to the close (1x)")
    b1.eq_line("M3 all five agree", breadth(days, 5), alld)
    b1.eq_line("M3m four of five agree", breadth(days, 4), alld)
    b1.eq_line("M3c control: QQQ's own 10:00 sign", breadth(days, control=True), alld)


if __name__ == "__main__":
    main()
