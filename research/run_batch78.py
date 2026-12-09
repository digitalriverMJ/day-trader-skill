"""Strategy batch 78: S28-1 lag 1, confirmation on instruments batch 76 never used (Jose, 9 Dec 2026:
"test the lag 1 vol-control version on fresh data").
Research only. RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN OF THIS BATCH.

Why this test: in batch 76 the pre-registered line was lag 2 (D2). Lag 1 was an info line there and looked
strong from 2023 on QQQ only. That was seen after the fact, so it proves nothing by itself. The 1-minute data
ends 2 Dec 2026, so there is no new period yet. The fresh test is on instruments never looked at with this
signal: IWM and DIA (1-minute, 2016-2026). SPY lag 1 is shown as information only (SPY moves with QQQ).
QQQ lag 1 is repeated as the reference (already seen).

Rule (copied from batch 76, only the lag changes; nothing else is tuned):
Exposure X(s) from SPY daily adjusted closes (ROOT/yahoo/SPY.json): for L in {21, 63}, sigma_L = standard
  deviation of the last L daily log returns through day s x sqrt(252); X_L = min(1.25, 0.10 / sigma_L);
  X(s) = the average of X_21 and X_63.
Flow on day t: F(t) = X(t-1) - X(t-2). It uses closes through t-1 only, so it is known before day t opens.
Signal: |F(t)| at or above the 80th percentile of |F| on all earlier days (expanding, at least 250 values).
Trade: on a signal day, at the open of the 15:30 minute buy if F > 0, sell short if F < 0; exit at the close
  of the day's last minute. No stop, no target. Early-close days skipped. 1x the account.
  Costs $0.0035 a share + 1 cent each side (also 2 cents).

Confirmation test (fixed now; all five must hold):
 C1 IWM and DIA each positive over the full period at 1 cent.
 C2 IWM and DIA each positive in 2023+ at 1 cent (the years where QQQ showed it).
 C3 each beats the mean of its 20 random-side seeds (same days and times) on total and t.
 C4 each positive at 2 cents.
 C5 the combined line (half IWM, half DIA, same days) has t >= 2 at 1 cent.
Verdict: all five -> CONFIRMED on fresh instruments: worth a forward shadow (information only); not a card,
  not approved; a card would still need the usual gates and Jose's yes.
  C1 and C2 hold but not all five -> PARTLY: recorded, a shadow only if Jose wants it.
  Otherwise -> NOT CONFIRMED: the QQQ 2023+ lag 1 result is recorded as hindsight and closed.
Information: by year, without the 5 best days, G6 (2x commission + 2 cents) for each instrument.
"""
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cost_stress as cs  # noqa: E402
import index_engine as ie  # noqa: E402
import run_batch47 as b47  # noqa: E402
import run_batch64 as b64  # noqa: E402
import run_batch76 as b76  # noqa: E402

LAG = 1
SEEDS = 20


def random_ctl(days, fl, tag, alld):
    tots, ts = [], []
    for s in range(SEEDS):
        f = b64.qstats(b76.run(days, fl, "random", random.Random("b78-%s-%d" % (tag, s)))[0], alld)[0]
        tots.append(f.get("total_pct", 0.0)); ts.append(f.get("t", 0.0))
    mt, mtt = sum(tots) / SEEDS, sum(ts) / SEEDS
    print("  %-50s 1 c | mean of %d seeds: total %+7.1f%% t %5.2f" % ("  control: same days, random side", SEEDS, mt, mtt))
    return mt, mtt


def info(name, res):
    per = {d: ie.day_return(v, b47.COMM, 0.01) for d, v in res.items()}
    yrs = {}
    for d, r in per.items():
        yrs[d.year] = yrs.get(d.year, 0.0) + r
    print("  info: by year (sum, 1 c): " + " ".join("%d %+.1f%%" % (y, 100 * v) for y, v in sorted(yrs.items())))
    return per


def one(sym, fl, fresh=True):
    days, _p = ie.load(sym)
    res, alld = b76.run(days, fl)
    n_long = sum(1 for v in res.values() if v[0][2] > 0)
    print("\n==== %s%s %s to %s, %d days; signal days traded %d (%d long, %d short)"
          % (sym, "" if fresh else " (already seen, reference)", alld[0], alld[-1], len(alld), len(res), n_long,
             len(res) - n_long))
    line = b47.show_1x("S28-1 lag 1, 15:30 to close, %s" % sym, res, alld)
    ctl = random_ctl(days, fl, sym, alld)
    per = info(sym, res)
    top5 = set(sorted(per, key=per.get, reverse=True)[:5])
    b47.show_1x("  info: without its 5 best days", {d: v for d, v in res.items() if d not in top5}, alld)
    g6 = cs.g6("S28-1 lag 1 %s" % sym, res)
    return res, alld, line, ctl, g6


def main():
    dates, X = b76.exposure()
    fl = b76.flows(dates, X, LAG)
    out = {}
    for sym in ("IWM", "DIA"):
        out[sym] = one(sym, fl)
    one("SPY", fl, fresh=False)
    one("QQQ", fl, fresh=False)

    both = sorted(set(out["IWM"][1]) & set(out["DIA"][1]))
    comb = {}
    for d in both:
        a, b = out["IWM"][0].get(d), out["DIA"][0].get(d)
        if a and b:
            comb[d] = [(a[0][0], a[0][1], 0.5 * a[0][2]), (b[0][0], b[0][1], 0.5 * b[0][2])]
    print("\n==== combined: half IWM, half DIA, %d signal days with both" % len(comb))
    cl = b47.show_1x("  combined IWM + DIA", comb, both)

    print("\n==== confirmation test (rules fixed before the run)")
    c = {}
    c["C1"] = all(out[s][2][0.01][0]["total_pct"] > 0 for s in out)
    c["C2"] = all(out[s][2][0.01][1]["total_pct"] > 0 for s in out)
    c["C3"] = all(out[s][2][0.01][0]["total_pct"] > out[s][3][0] and out[s][2][0.01][0]["t"] > out[s][3][1]
                  for s in out)
    c["C4"] = all(out[s][2][0.02][0]["total_pct"] > 0 for s in out)
    c["C5"] = cl[0.01][0]["t"] >= 2
    print("  " + " | ".join("%s %s" % (k, "pass" if v else "FAIL") for k, v in c.items()))
    print("  G6 (info): " + " | ".join("%s %s" % (s, "pass" if out[s][4] else "FAIL") for s in out))
    if all(c.values()):
        v = "CONFIRMED on fresh instruments: worth a forward shadow (information only); not a card, not approved"
    elif c["C1"] and c["C2"]:
        v = "PARTLY: recorded; a shadow only if Jose wants it"
    else:
        v = "NOT CONFIRMED: the QQQ 2023+ lag 1 result is recorded as hindsight and closed"
    print("  S28-1 lag 1 -> " + v)


if __name__ == "__main__":
    main()
