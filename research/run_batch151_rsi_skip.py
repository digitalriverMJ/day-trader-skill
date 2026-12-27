#!/usr/bin/env python3
"""Batch 151: skip Card 2 the day after QQQ's 5-day RSI closes above 70. Rules: batch151_prereg.md (committed first).
Usage: python3 research/run_batch151_rsi_skip.py DATA_DIR   (output goes to trader/research/, never to git)"""
import json, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import audit_cards_rebuild as ac  # noqa: E402
import index_engine as ie  # noqa: E402

DATA = sys.argv[1]
OUT = os.path.join(ac.ROOT, "trader", "research", "batch151_out.txt")


def rsi(c, n=5):
    """Wilder RSI at each close (None until warm)."""
    out, up, dn = [None] * len(c), 0.0, 0.0
    for i in range(1, len(c)):
        d = c[i] - c[i - 1]
        u, w = max(d, 0.0), max(-d, 0.0)
        if i <= n:
            up, dn = up + u / n, dn + w / n
        else:
            up, dn = (up * (n - 1) + u) / n, (dn * (n - 1) + w) / n
        if i >= n:
            out[i] = 100.0 if dn == 0 else 100 - 100 / (1 + up / dn)
    return out


def fall(v):
    e = p = m = 0.0
    for x in v:
        e += x
        p = max(p, e)
        m = max(m, p - e)
    return m


def main():
    daily = json.load(open(os.path.join(DATA, "QQQ-daily.json")))
    adj = [r[6] for r in daily]
    R = rsi(adj)
    prev_rsi = {daily[i][0]: R[i - 1] for i in range(1, len(daily))}
    rng = random.Random(151)
    for i in rng.sample(range(60, len(daily)), 50):                        # truncation check
        assert rsi(adj[:i])[-1] == R[i - 1]
    days = ac.load(DATA, None)
    sig = ac.sigma_table(days)
    use = [i for i, x in enumerate(days) if ac.FIRST_TRADE_DAY <= x.date <= ac.LAST_TRADE_DAY and x.full]
    dates = [days[i].date for i in use]
    skip = [prev_rsi[d.isoformat()] > 70 for d in dates]
    cfg = dict(take_usd=100.0, sizing="risk100", flat_k=ac.K_1554, day_limit=750.0, mode="check", use_vwap=True, pivot=True,
               stop=("usd", 2.70), max_losses=None)
    T = [ac.sim_nb_day(days[i], sig[i], cfg)[0] for i in use]
    L = {}
    for c in (1, 2):
        L["B", c] = [sum(t["pnl0"] - 2 * c / 100.0 * t["shares"] for t in ts) for ts in T]
    qd, prev = ie.load()
    for c in (1, 2):
        _, r, ds = ie.card2_all(qd, prev, 0.0035, c / 100.0)
        m = dict(zip(ds, r))
        L["A", c] = [m.get(d, 0.0) * 1e5 for d in dates]
    out = []
    say = lambda s: (print(s), out.append(s))
    n = len(dates)
    say("days %d (%s .. %s), skipped %d (%.0f%%)" % (n, dates[0], dates[-1], sum(skip), 100 * sum(skip) / n))
    h1 = [d.year <= 2021 for d in dates]
    for (ln, c), v in L.items():
        gone = [x for x, s in zip(v, skip) if s]
        keep = [0.0 if s else x for x, s in zip(v, skip)]
        a = sum(x for x, s, h in zip(v, skip, h1) if s and h)
        b = sum(x for x, s, h in zip(v, skip, h1) if s and not h)
        say("%s %dc: all %+.0f | with skip %+.0f | skipped days %+.0f (t %.2f): to 2021 %+.0f, from 2022 %+.0f | worst fall %.0f -> %.0f"
            % (ln, c, sum(v), sum(keep), sum(gone), ac.tstat(gone), a, b, fall(v), fall(keep)))
    say("B trades %d, on skipped days %d" % (sum(map(len, T)), sum(len(t) for t, s in zip(T, skip) if s)))
    v = L["B", 2]
    real = sum(x for x, s in zip(v, skip) if not s)
    sh = [sum(v[i] for i in range(n) if not skip[(i + k) % n]) for k in (rng.randrange(1, n) for _ in range(2000))]
    beat = sum(real > x for x in sh) / len(sh)
    keep = [0.0 if s else x for x, s in zip(v, skip)]
    p = [sum(x for x, s, h in zip(v, skip, h1) if s and h) < 0 and sum(x for x, s, h in zip(v, skip, h1) if s and not h) < 0,
         fall(keep) <= 0.8 * fall(v), beat >= 0.95, sum(x for x, s in zip(L["A", 2], skip) if s) <= 0]
    say("beats %.1f%% of 2000 moved skips" % (100 * beat))
    say("rules 1-4: %s => %s" % (p, "PASS (paper lead)" if all(p) else "FAIL, closed"))
    open(OUT, "w").write("\n".join(out) + "\n")


if __name__ == "__main__":
    main()
