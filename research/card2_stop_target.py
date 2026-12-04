"""Card 2 with a fixed 2:1 stop and target (asked by Jose on 4 Dec 2026). Research only: the paper
Card 2 keeps its tested exits.

Card 2 as tested (index_engine.card2_all): checks at 10:00, 10:30, ...; long above the upper noise band
and VWAP, short below the lower band and VWAP, flat otherwise; changes at the next minute's open; flat at
the close. 1x equity.
Versions (Judgment on the details):
  J1 = Jose's: enter on Card 2's signal at a check; exit ONLY at the stop (entry -/+ 1%), the target
       (entry +/- 2%) or the close. One trade a day.
  J2 = J1, but after an exit it may enter again at a later check if Card 2 signals again.
  OV = Card 2 as tested (half-hour exits and flips) plus the same 1% stop and 2% target on top; after a
       stop or target it may re-enter at a later check.
Also 0.5%/1% and 0.75%/1.5% stop/target as a sensitivity check. A minute touching both the stop and the
target counts as the stop. A gap through a level fills at the minute's open.
QQQ 1-minute SIP bars 2016-2026. Costs: $0.0035 a share + 1 cent slippage per side (also 2 cents and none).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import index_engine as ie  # noqa: E402
import run_qqq_more as rq  # noqa: E402


def signals(days, prev):
    """Per day: (bars, {check minute index i: wanted position}) using Card 2's own rule."""
    hist, out = [], []
    for d, bars in days:
        o, t0 = bars[0][1], bars[0][0]
        moves = {(b[0] - t0) // 60 + 1: abs(b[4] / o - 1) for b in bars}
        ds = d.isoformat()
        if len(hist) >= 14 and ds in prev:
            sig = {}
            for m in moves:
                vals = [h[m] for h in hist[-14:] if m in h]
                if len(vals) >= 10:
                    sig[m] = sum(vals) / len(vals)
            pc, div = prev[ds]
            tg = ie.card2_targets(bars, sig, pc, div)
            checks = {i: tg[i] for i, b in enumerate(bars)
                      if ((b[0] - t0) // 60 + 1) >= 30 and ((b[0] - t0) // 60 + 1) % 30 == 0}
            out.append((d, bars, checks, tg))
        hist.append(moves)
    return out


def walk(bars, k, side, entry, sp, tp, stop_at_check=None):
    """From minute k on: returns (exit price, exit index, how). stop_at_check(i) -> True to exit at i+1 open."""
    st = entry * (1 - side * sp)
    tg = entry * (1 + side * tp)
    n = len(bars)
    for i in range(k, n):
        o, h, lo = bars[i][1], bars[i][2], bars[i][3]
        if i > k:
            if (side > 0 and o <= st) or (side < 0 and o >= st):
                return o, i, "stop"
            if (side > 0 and o >= tg) or (side < 0 and o <= tg):
                return o, i, "target"
        if (side > 0 and lo <= st) or (side < 0 and h >= st):
            return st, i, "stop"
        if (side > 0 and h >= tg) or (side < 0 and lo <= tg):
            return tg, i, "target"
        if i == n - 1:
            return bars[i][4], i, "close"
        if stop_at_check and stop_at_check(i):
            return bars[i + 1][1], i + 1, "check"
    return bars[-1][4], n - 1, "close"


def run(data, sp, tp, mode):
    res, hows = {}, {}
    for d, bars, checks, tg in data:
        trades, k, n = [], 0, len(bars)
        order = sorted(checks)
        while True:
            nxt = next((i for i in order if i >= k and checks[i] != 0 and i + 1 < n), None)
            if nxt is None:
                break
            side = 1 if checks[nxt] > 0 else -1
            entry = bars[nxt + 1][1]
            chk = None
            if mode == "OV":
                chk = (lambda i, s=side: i in checks and checks[i] != s and i + 1 < len(bars))  # noqa: E731
            px, xi, how = walk(bars, nxt + 1, side, entry, sp, tp, chk)
            trades.append((entry, px, float(side)))
            hows[how] = hows.get(how, 0) + 1
            if mode == "J1" or how == "close":
                break
            k = xi if how == "check" else xi + 1
            if how == "check":
                # Card 2 itself: the check at xi-1 decided; a flip enters at the same open
                want = checks.get(xi - 1, 0)
                if want != 0:
                    k = xi - 1
                    order = [i for i in order if i >= k]
                else:
                    k = xi
        if trades:
            res[d] = trades
    return res, hows


def main():
    days, prev = ie.load()
    alld = [d for d, _ in days]
    data = signals(days, prev)
    print("QQQ %s to %s, %d days\n" % (alld[0], alld[-1], len(alld)))
    print("== Card 2 as tested (reference)")
    for label, comm, slip in rq.COSTS:
        s, rets, dates = ie.card2_all(days, prev, comm, slip)
        rq.line("Card 2 as tested", label, alld, {d: r for d, r in zip(dates, rets) if r != 0.0})
    for sp, tp in ((0.01, 0.02), (0.005, 0.01), (0.0075, 0.015)):
        print("\n== stop %.2f%% / target %.2f%%" % (sp * 100, tp * 100))
        for mode, name in (("J1", "J1 Jose: stop/target/close, 1 a day"), ("J2", "J2 Jose + re-entry at checks"),
                           ("OV", "OV Card 2 exits + stop/target")):
            res, hows = run(data, sp, tp, mode)
            ts = [t for v in res.values() for t in v]
            w = sum(1 for e, x, s in ts if (x - e) * s > 0)
            print("  %s: %d trades, %.0f%% win, exits %s" % (name, len(ts), 100.0 * w / max(1, len(ts)), hows))
            for label, comm, slip in rq.COSTS:
                per = {d: ie.day_return(v, comm, slip) for d, v in res.items()}
                s = rq.line(name[:2], label, alld, per)
                if label == rq.COSTS[0][0] and sp == 0.01:
                    print("      by year:", s["by_year"])


if __name__ == "__main__":
    main()
