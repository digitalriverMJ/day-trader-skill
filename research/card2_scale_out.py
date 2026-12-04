"""QQQ Mauricio version 2 idea: Card 2 entries split into three parts (asked by Jose on 4 Dec 2026).
Research only; nothing here is traded.

Entry: Card 2's signal at a check (10:00, 10:30, ... 15:30), filled at the next minute's open, three equal
parts. Part 1 takes profit at +0.5%, part 2 at +1.0%; part 3 (the runner) has no target. All parts start
with a 0.5% stop; once part 1 is taken, the stop on what is left moves to the entry (break-even).
Runner exit (two versions): "check" = also leaves at a half-hour check where Card 2 no longer wants this
side (Card 2's own exit); "close" = holds to the stop or the close only. Parts 1 and 2 exit only at their
target, the stop or the close.
Re-entry (two versions): one trade a day, or a later check may enter again once every part is closed.
Same-minute rule: a minute touching the stop and a target counts as the stop. A gap through a level
fills at the minute's open. Also a sensitivity run with targets 0.3%/0.6% and 0.75%/1.5%.
QQQ 1-minute SIP bars 2016-2026, 1x equity. Costs: $0.0035 a share + 1 cent slippage per side (also 2 cents
and none).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import card2_stop_target as c2  # noqa: E402
import index_engine as ie  # noqa: E402
import run_qqq_more as rq  # noqa: E402


def scale_trade(bars, checks, i0, side, t1, t2, sp, runner_check):
    """Entry at bars[i0] open. Returns (list of (entry, exit, size), last exit index, exit kinds)."""
    n = len(bars)
    e = bars[i0][1]
    stop = e * (1 - side * sp)
    tg = {1: e * (1 + side * t1), 2: e * (1 + side * t2)}
    open_parts = {1, 2, 3}
    out, kinds, last = [], [], i0
    for j in range(i0, n):
        o, h, lo, c = bars[j][1], bars[j][2], bars[j][3], bars[j][4]
        hit_stop = (side > 0 and lo <= stop) or (side < 0 and h >= stop)
        gap_stop = j > i0 and ((side > 0 and o <= stop) or (side < 0 and o >= stop))
        if gap_stop or hit_stop:
            px = o if gap_stop else stop
            for p in sorted(open_parts):
                out.append((e, px, side / 3.0))
                kinds.append("stop%d" % p)
            return out, j, kinds
        for p in (1, 2):
            if p in open_parts:
                gap_t = j > i0 and ((side > 0 and o >= tg[p]) or (side < 0 and o <= tg[p]))
                if gap_t or (side > 0 and h >= tg[p]) or (side < 0 and lo <= tg[p]):
                    out.append((e, o if gap_t else tg[p], side / 3.0))
                    kinds.append("target%d" % p)
                    open_parts.discard(p)
                    if p == 1:
                        stop = e          # break-even on the rest
        if not open_parts:
            return out, j, kinds
        if j == n - 1:
            for p in sorted(open_parts):
                out.append((e, c, side / 3.0))
                kinds.append("close%d" % p)
            return out, j, kinds
        if runner_check and 3 in open_parts and j in checks and checks[j] != side:
            out.append((e, bars[j + 1][1], side / 3.0))
            kinds.append("check3")
            open_parts.discard(3)
            last = j + 1
            if not open_parts:
                return out, j + 1, kinds
    return out, last, kinds


def run(data, t1, t2, sp, runner_check, reenter):
    res, kinds = {}, {}
    for d, bars, checks, tg in data:
        n, k, trades = len(bars), 0, []
        for i in sorted(checks):
            if i < k or checks[i] == 0 or i + 1 >= n:
                continue
            tr, xi, ks = scale_trade(bars, checks, i + 1, checks[i], t1, t2, sp, runner_check)
            trades += tr
            for x in ks:
                kinds[x] = kinds.get(x, 0) + 1
            if not reenter:
                break
            k = xi + 1
        if trades:
            res[d] = trades
    return res, kinds


def main():
    days, prev = ie.load()
    alld = [d for d, _ in days]
    data = c2.signals(days, prev)
    print("QQQ %s to %s, %d days\n" % (alld[0], alld[-1], len(alld)))
    print("== references")
    s, rets, dates = ie.card2_all(days, prev, 0.0035, 0.01)
    rq.line("Card 2 as tested", "$0.0035 + 1 cent", alld, {d: r for d, r in zip(dates, rets) if r != 0.0})
    r1, _ = c2.run(data, 0.01, 0.02, "J2")
    rq.line("Mauricio v1 (1% stop / 2% target)", "$0.0035 + 1 cent", alld,
            {d: ie.day_return(v, 0.0035, 0.01) for d, v in r1.items()})
    for t1, t2, sp in ((0.005, 0.01, 0.005), (0.003, 0.006, 0.005), (0.0075, 0.015, 0.005)):
        print("\n== targets %.2f%% / %.2f%%, first stop %.2f%%, break-even after part 1"
              % (t1 * 100, t2 * 100, sp * 100))
        for rc in (True, False):
            for re in (False, True):
                name = "v2 runner %s, %s" % ("+check exit" if rc else "to close", "re-entry" if re else "1 a day")
                res, kinds = run(data, t1, t2, sp, rc, re)
                print("  %s: exits %s" % (name, dict(sorted(kinds.items()))))
                for label, comm, slip in rq.COSTS:
                    if label != rq.COSTS[0][0] and not (t1 == 0.005 and rc and not re):
                        continue
                    per = {d: ie.day_return(v, comm, slip) for d, v in res.items()}
                    s = rq.line(name[:34], label, alld, per)
                    if label == rq.COSTS[0][0] and t1 == 0.005:
                        print("      by year:", s["by_year"])


if __name__ == "__main__":
    main()
