"""Stock-basket cards that need only daily open and close, LONG ONLY (Jose's stock rule). Research only.

Low-beta basket (Hendershott, Livdan & Rosch, JFE 2020, from summaries: Reported): beta is priced
  NEGATIVELY from open to close. Each morning rank stocks by beta to QQQ (close-to-close returns over
  the previous 250 days, at least 120: window ASSUMED, Judgment); buy the lowest-beta group at the open,
  sell at the close, equal weights.
Card 8 (Liu, Liu, Wang, Zhou, Zhu, SSRN 2730304): buy the stocks with the LOWEST overnight return
  (yesterday's close to today's open) at the open, sell at the close. Long leg only.
Groups: bottom fifth of the list, and the 3 most extreme names (the desk's 3-a-day plan).
Baselines: every stock in the list open-to-close, and QQQ open-to-close.

Lists:
  N97   the desk's frozen 97 Nasdaq-100 names, 2016-2026 (TODAY's list: leans toward winners)
  TOP100 each day, the 100 NASD names with the highest 14-day dollar volume (a Nasdaq-100 look-alike
        chosen only with what was known that morning: the fair check on N97's hindsight)
  NASD  every Nasdaq common stock 2022-2026 incl. delisted names, filtered each day: price > $5 and
        14-day average volume > 1M shares (the desk's rules). Split days are skipped.
Costs per stock trade: $0.0035 a share + 1 cent slippage, each side.
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.environ.get("RESEARCH_DATA", os.path.join("trader", "research"))
COMM, SLIP = 0.0035, 0.01


def load_n97():
    cfg = json.load(open(os.path.join(os.path.dirname(HERE), "trader-desk", "desk.example.json")))
    out = {}
    for s in cfg["universe"] + ["QQQ"]:
        rows = json.load(open(os.path.join(ROOT, "s5", "daily", s + ".json")))
        out[s] = [(r[0], r[1], r[4], r[4], r[5]) for r in rows]          # date, open, close, adj close, volume
    return out


def load_nasd():
    uni = [u["symbol"] for u in json.load(open(os.path.join(ROOT, "universe.json")))]
    out = {}
    for s in uni:
        p = os.path.join(ROOT, "daily", s + ".json")
        if os.path.exists(p):
            out[s] = [(r[0], r[1], r[4], r[6] or r[4], r[5]) for r in json.load(open(p))]
    q = json.load(open(os.path.join(ROOT, "qqq", "QQQ-daily.json")))
    out["QQQ"] = [(r[0], r[1], r[4], r[6] or r[4], r[5]) for r in q if r[0] >= "2021-10-01"]
    return out


def panel(data):
    """Per date: {sym: (open, close, overnight_ret, beta, avg_vol14)} using only earlier days for beta/volume."""
    q = {r[0]: r for r in data["QQQ"]}
    qd = [r[0] for r in data["QQQ"]]
    qret = {qd[i]: q[qd[i]][3] / q[qd[i - 1]][3] - 1 for i in range(1, len(qd))}
    by = {}
    for s, rows in data.items():
        if s == "QQQ":
            continue
        rets = []
        for i in range(1, len(rows)):
            d, o, c, a, v = rows[i]
            pd, po, pc, pa, pv = rows[i - 1]
            split = abs((a / c) / (pa / pc) - 1) > 0.02 if c and pc else True
            if i >= 15 and not split and o > 0 and pc > 0:
                beta = None
                if len(rets) >= 120:
                    xs = rets[-250:]
                    mx = sum(x[0] for x in xs) / len(xs)
                    my = sum(x[1] for x in xs) / len(xs)
                    var = sum((x[0] - mx) ** 2 for x in xs)
                    beta = sum((x[0] - mx) * (x[1] - my) for x in xs) / var if var else None
                vol14 = sum(r[4] for r in rows[i - 14:i]) / 14
                by.setdefault(d, {})[s] = (o, c, o / pc - 1, beta, vol14, pc)
            if pd in qret and not split and pa:
                rets.append((qret.get(d, 0.0), a / pa - 1)) if d in qret else None
    qoc = {r[0]: r[2] / r[1] - 1 for r in data["QQQ"]}
    return by, qoc


def net(o, c):
    return (c - SLIP) / (o + SLIP) - 1 - 2 * COMM / o


def tstat(xs):
    n = len(xs)
    m = sum(xs) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1)) or 1e-12
    return m / (sd / math.sqrt(n))


def summary(name, rets, dates):
    eq = pk = 1.0
    mdd = 0.0
    yrs = {}
    for r, d in zip(rets, dates):
        eq *= 1 + r
        pk = max(pk, eq)
        mdd = max(mdd, 1 - eq / pk)
        yrs.setdefault(d[:4], []).append(r)
    ho = [r for r, d in zip(rets, dates) if d >= "2025-01-01"]
    by = " ".join("%s %+.0f%%" % (y, (math.prod(1 + x for x in v) - 1) * 100) for y, v in sorted(yrs.items()))
    print("  %-38s days %4d avg/day %+.3f%% t %5.2f total %+8.1f%% maxDD %5.1f%% | 2025+ t %5.2f | %s" % (
        name, len(rets), 100 * sum(rets) / len(rets), tstat(rets), (eq - 1) * 100, mdd * 100, tstat(ho), by))


def run(label, data, start, use_filter):
    by, qoc = panel(data)
    dates = sorted(d for d in by if d >= start)
    lines = {k: [] for k in ("all", "lowbeta5", "lowbeta3", "highbeta5", "on_loser5", "on_loser3", "on_winner5", "qqq")}
    ds = []
    for d in dates:
        u = {s: v for s, v in by[d].items() if not use_filter or (v[5] > 5 and v[4] > 1e6)}
        if use_filter == "top100":                       # 100 most-traded by 14-day dollar volume, known that morning
            u = dict(sorted(u.items(), key=lambda kv: -kv[1][4] * kv[1][5])[:100])
        if len(u) < 15 or d not in qoc:
            continue
        ds.append(d)
        allr = {s: net(v[0], v[1]) for s, v in u.items()}
        lines["all"].append(sum(allr.values()) / len(allr))
        b = sorted((v[3], s) for s, v in u.items() if v[3] is not None)
        on = sorted((v[2], s) for s, v in u.items())
        n5 = max(3, len(u) // 5)
        avg = lambda names: sum(allr[s] for s in names) / len(names) if names else 0.0
        lines["lowbeta5"].append(avg([s for _, s in b[:max(3, len(b) // 5)]]))
        lines["lowbeta3"].append(avg([s for _, s in b[:3]]))
        lines["highbeta5"].append(avg([s for _, s in b[-max(3, len(b) // 5):]]))
        lines["on_loser5"].append(avg([s for _, s in on[:n5]]))
        lines["on_loser3"].append(avg([s for _, s in on[:3]]))
        lines["on_winner5"].append(avg([s for _, s in on[-n5:]]))
        lines["qqq"].append(qoc[d])
    print("== %s, %s to %s (%d days)" % (label, ds[0], ds[-1], len(ds)))
    names = {"all": "every stock, open->close (baseline)", "lowbeta5": "LOW-BETA basket, lowest fifth",
             "lowbeta3": "LOW-BETA, 3 lowest", "highbeta5": "high-beta fifth (comparison)",
             "on_loser5": "CARD 8 overnight losers, lowest fifth", "on_loser3": "CARD 8, 3 biggest overnight losers",
             "on_winner5": "overnight winners fifth (comparison)", "qqq": "QQQ open->close, no costs"}
    for k, v in lines.items():
        summary(names[k], v, ds)


def main():
    run("N97: desk's 97 Nasdaq-100 names", load_n97(), "2016-01-01", False)
    nasd = load_nasd()
    run("NASD: all Nasdaq stocks, price > $5, avg volume > 1M, delisted included", nasd, "2022-07-01", True)
    run("TOP100: the 100 most-traded Nasdaq stocks each day (no hindsight)", nasd, "2022-07-01", "top100")


if __name__ == "__main__":
    main()
