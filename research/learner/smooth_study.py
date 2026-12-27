#!/usr/bin/env python3
"""Jose's task, 27 Dec 2026 (relayed by the desk): the 10:00 day call with our cards, and long days with low chop.
BACKTEST ONLY. Written and committed before any result. OLDER YEARS ONLY (2018-01-01 to 2024-12-25): the sealed years are
not touched here. Common exit for every entry: 1% stop from the signal price, bank at 1R, out 15:54, full costs (lab engine).
Parts:
 2 CONTROLS for card w4-smooth-long (itself judged by `lab.py test`): a) call LONG + choppy + up; b) smooth + up, any call;
   c) long at 10:00 on every called day. The card must beat all three in R a trade. Also its result split by whether
   w4-open-impulse traded that day.
 3 FILTER FAMILY on other windows' entries decided at 10:00 or later (k >= 29 closed): same way as the call vs opposite;
   the same split on smooth mornings; longs shown separately. This measures the ENTRIES under one common exit, not those
   cards' real P&L. Judged on card2, o1 and jb1 only (Bonferroni, 3 tests): keeping only call-agreeing entries must beat
   randomly dropping the same number of entries (2000 draws) at p < 0.05/3 on mean net per entry. Others shown for information.
 4 EXIT TEST on my live cards (w4-open-impulse, w4-gap-confirm-0945): a trade still open at the 10:00 open on a called day
   is closed at the 10:00 open if the call disagrees with its side, against holding as now. PASS needs: more net in total
   AND in 2018-20 AND in 2021-24, AND beats closing the same number of randomly chosen open trades at 10:00 (2000 draws)
   at p < 0.05. One try.
 5 HINDSIGHT, NOT TRADEABLE: a 'smooth up day' labelled after the fact (10:00 -> 15:54 open up AND that path's efficiency
   above its 60-session median) bought at 10:00 with the common exit: the size of the prize, and how much of it the card's
   days catch.
Usage: python3 smooth_study.py"""
import gzip, csv, datetime as dt, math, os, random, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lab  # noqa: E402
SC = lab.load_card(os.path.join(HERE, "cards", "w4_smooth_long.py"))
K, START = 29, dt.date(2018, 1, 1)


def common(D, k, side):
    """Entry decided on closed bar k, filled at the open of k+1, common exit."""
    p = float(D.c[k])
    return lab.fill(D, k + 1, {"side": side, "stop": p * (1 - side * 0.01), "take": None, "hold": None})


def stats(v):
    v = np.array(v, float)
    n = len(v)
    if n < 2:
        return "n %d" % n
    return "n %4d  net $%+8.0f  $%+6.2f a trade (%+.3f R)  t %+.2f" % (n, v.sum(), v.mean(), v.mean() / 100, v.mean() / v.std(ddof=1) * math.sqrt(n))


def per(rows):  # rows (date, net)
    a = [x for d, x in rows if d.year <= 2020]
    b = [x for d, x in rows if d.year > 2020]
    return "2018-20 $%+.0f | 2021-24 $%+.0f" % (sum(a), sum(b))


def main():
    days = lab.load()
    tab = SC._table()
    idx = {d.date: i for i, d in enumerate(days)}
    info = {}
    for i, D in enumerate(days):
        if D.date < START or i < 60 or D.date not in tab:
            continue
        med = float(np.median([SC.eff(p) for p in days[i - 60:i]]))
        e = SC.eff(D)
        up = float(D.c[K]) > float(D.o[0])
        # hindsight path efficiency 10:00 -> 15:54 open
        def peff(X):
            c = X.c[30:lab.K_FLAT].astype(float)
            path = float(np.abs(np.diff(np.r_[X.o[30], c])).sum())
            return abs(float(X.o[lab.K_FLAT]) - float(X.o[30])) / path if path > 0 else 0.0
        hmed = float(np.median([peff(p) for p in days[i - 60:i]]))
        info[D.date] = dict(i=i, long=tab[D.date] >= 0, side=1 if tab[D.date] >= 0 else -1, smooth=e > med, up=up,
                            hind=(D.o[lab.K_FLAT] > D.o[30]) and peff(D) > hmed)
    print("called older-year days 2018-2024: %d" % len(info))
    imp = {t["date"] for t in lab.run(os.path.join(HERE, "cards", "w4_open_impulse.py"), days)}

    print("\n== PART 2: card and controls (entry at the 10:00 open, long)")
    groups = {"CARD long+smooth+up": lambda z: z["long"] and z["smooth"] and z["up"],
              "a) long+CHOPPY+up": lambda z: z["long"] and not z["smooth"] and z["up"],
              "b) smooth+up, any call": lambda z: z["smooth"] and z["up"],
              "c) long every called day": lambda z: True}
    res = {}
    for g, f in groups.items():
        rows = []
        for d, z in info.items():
            if f(z):
                t = common(days[z["i"]], K, 1)
                if t:
                    rows.append((d, t["net"]))
        res[g] = rows
        print("  %-26s %s | %s" % (g, stats([x for _, x in rows]), per(rows)))
    card = res["CARD long+smooth+up"]
    print("  card on days the opening card traded:     ", stats([x for d, x in card if d.isoformat() in imp]))
    print("  card on days the opening card sat out:    ", stats([x for d, x in card if d.isoformat() not in imp]))
    m = {g: np.mean([x for _, x in r]) for g, r in res.items()}
    print("  beats all three controls in $ a trade:", all(m["CARD long+smooth+up"] > m[g] for g in m if not g.startswith("CARD")))

    print("\n== PART 3: other windows' entries at 10:00 or later, common exit (measures entries, not those cards' P&L)")
    ent = {}
    with gzip.open(lab.EXISTING, "rt") as fh:
        for c, d, k, s in csv.reader(fh):
            d, k, s = dt.date.fromisoformat(d), int(k), int(s)
            if d in info and K <= k < lab.K_LAST_ENTRY - 1:
                ent.setdefault(c, []).append((d, k, s))
    rng = random.Random(11)
    for c in sorted(ent, key=lambda x: (x not in ("card2", "o1", "jb1"), x)):
        R = []
        for d, k, s in ent[c]:
            t = common(days[info[d]["i"]], k, s)
            if t:
                R.append((d, s, s == info[d]["side"], info[d]["smooth"], t["net"]))
        if len(R) < 20:
            continue
        allv = np.array([r[4] for r in R])
        ag = np.array([r[2] for r in R])
        line = "  %-9s%s all: %s\n" % (c, " *" if c in ("card2", "o1", "jb1") else "  ", stats(allv))
        line += "      agree:    %s\n      opposite: %s\n" % (stats(allv[ag]), stats(allv[~ag]))
        sm = np.array([r[3] for r in R])
        line += "      smooth+agree: %s\n      smooth+opp:   %s\n" % (stats(allv[sm & ag]), stats(allv[sm & ~ag]))
        lg = np.array([r[1] == 1 for r in R])
        line += "      longs agree: %s | longs opp: %s\n" % (stats(allv[lg & ag]), stats(allv[lg & ~ag]))
        keep, n = allv[ag].mean(), int(ag.sum())
        draws = [allv[rng.sample(range(len(allv)), n)].mean() for _ in range(2000)]
        p = (np.sum(np.array(draws) >= keep) + 1) / 2001
        line += "      keep-agree vs random drop: p %.4f%s" % (p, ("  (judged: needs < %.4f)" % (0.05 / 3)) if c in ("card2", "o1", "jb1") else "  (information)")
        print(line)

    print("\n== PART 4: exit test on my live cards (close at the 10:00 open if the call disagrees)")
    tot = {"2018-20": [0.0, 0.0], "2021-24": [0.0, 0.0]}
    cand = []
    for f in ("w4_open_impulse.py", "w4_gap_confirm_0945.py"):
        for t in lab.run(os.path.join(HERE, "cards", f), days):
            d = dt.date.fromisoformat(t["date"])
            if d not in info or not (t["k"] < 30 <= t["j"]):
                if d in info:
                    tot["2018-20" if d.year <= 2020 else "2021-24"][0] += t["net"]
                    tot["2018-20" if d.year <= 2020 else "2021-24"][1] += t["net"]
                continue
            D = days[info[d]["i"]]
            x = float(D.o[30])
            sold = t["q"] * (x if t["side"] > 0 else t["px"])
            alt = t["side"] * (x - t["px"]) * t["q"] - 2 * lab.COST * t["q"] - lab.FEE * sold
            cand.append((f, d, t["net"], alt, t["side"] != info[d]["side"]))
    for f, d, hold, alt, dis in cand:
        p = "2018-20" if d.year <= 2020 else "2021-24"
        tot[p][0] += hold
        tot[p][1] += alt if dis else hold
    gain = sum(alt - hold for _, _, hold, alt, dis in cand if dis)
    n = sum(1 for c in cand if c[4])
    diffs = np.array([alt - hold for _, _, hold, alt, _ in cand])
    rd = [diffs[rng.sample(range(len(diffs)), n)].sum() for _ in range(2000)]
    p = (np.sum(np.array(rd) >= gain) + 1) / 2001
    for k, (h, a) in tot.items():
        print("  %s: hold as now $%+.0f | close if the call disagrees $%+.0f" % (k, h, a))
    print("  trades open at 10:00: %d, call disagreed on %d; change $%+.0f; random-close p %.4f" % (len(diffs), n, gain, p))
    ok = gain > 0 and all(a > h for h, a in tot.values()) and p < 0.05
    print("  EXIT TEST:", "PASS" if ok else "FAIL")

    print("\n== PART 5: HINDSIGHT, NOT TRADEABLE")
    H = []
    for d, z in info.items():
        if z["hind"]:
            t = common(days[z["i"]], K, 1)
            if t:
                H.append((d, t["net"]))
    hd = {d for d, _ in H}
    cd = {d for d, _ in card}
    print("  perfect 'smooth up day' label, long at 10:00:", stats([x for _, x in H]))
    print("  card days that were hindsight smooth-up days: %d of %d (%.0f%%); hindsight days caught: %.0f%%" % (
        len(cd & hd), len(cd), 100 * len(cd & hd) / max(1, len(cd)), 100 * len(cd & hd) / max(1, len(hd))))


if __name__ == "__main__":
    main()
