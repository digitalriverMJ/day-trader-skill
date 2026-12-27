#!/usr/bin/env python3
"""The one fair test of desk-jb1-smooth. Written and committed before any result on the data used here.
Step 1 (`others SYMBOL`, then `judge`): SPY, IWM and DIA, 1 Apr 2016 to 25 Dec 2024, where nobody has looked at this rule.
  PASS needs ALL: (a) at least 2 of 3 above zero after costs, (b) the three together above zero, (c) longs together above
  zero AND shorts together above zero, (d) dollars a trade, all three together, above the SAME DAYS entered at the 10:00 open in
  the direction of the 09:30 to 10:00 move with the same 1% stop, bank and exit. (d) asks whether JB-1's signal adds anything
  to a smooth morning; without it this is only the two smooth cards again.
Step 2 (`qqq`, only after a PASS): QQQ older years (2016-17 are fresh, 2018 on are not) must beat 95% of random-timing copies (G4).
Step 3 (`sealed`, only after step 2): one look at QQQ from 26 Dec 2024: above zero, and at least 2 of 3 random cuts of the
  hidden weeks alone above zero, longs and shorts reported apart. The desk has seen JB-1's ordinary trades in those years.
A FAIL at any step ends it. Full lab costs. LEARNER_DATA = bar folder. State: trader/research/learner/jb1_smooth/ (outside git)."""
import json, math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lab, credibility as C, callfam as F  # noqa: E402
CARD, OUT = os.path.join(HERE, "cards", "desk_jb1_smooth.py"), os.path.join(lab.OUT, "jb1_smooth")


def st(v):
    v = np.array(v, float)
    return "n %4d net $%+7.0f $%+6.2f a trade t %+.2f" % (len(v), v.sum(), v.mean() if len(v) else 0, v.mean() / v.std(ddof=1) * math.sqrt(len(v)) if len(v) > 1 else 0)


def both(sym):
    src = lab.DATA
    days = [d for d in C.load(sym, src) if d.date < lab.SEALED_FROM]
    T = lab.run(CARD, days)
    at = {d.date.isoformat(): i for i, d in enumerate(days)}
    ctl = []
    for t in T:
        D = days[at[str(t["date"])]]
        side = 1 if D.c[F.K] > D.o[0] else -1
        x = lab.fill(D, F.K + 1, {"side": side, "stop": float(D.c[F.K]) * (1 - side * F.STOP), "take": None, "hold": None})
        if x:
            ctl.append(x["net"])
    return days, T, ctl


def main():
    cmd = sys.argv[1]
    os.makedirs(OUT, exist_ok=True)
    if not lab.committed(CARD) or not lab.committed(os.path.abspath(__file__)):
        raise SystemExit("refused: commit the card and this test first")
    if cmd == "others":
        s = sys.argv[2]
        _, T, ctl = both(s)
        json.dump({"T": [(str(t["date"]), t["side"], t["net"]) for t in T], "ctl": ctl}, open(os.path.join(OUT, s + ".json"), "w"))
        print(s, st([t["net"] for t in T]), "| longs", st([t["net"] for t in T if t["side"] > 0]), "| shorts", st([t["net"] for t in T if t["side"] < 0]), "| 10:00 entry", st(ctl))
    elif cmd == "judge":
        R = {s: json.load(open(os.path.join(OUT, s + ".json"))) for s in ("SPY", "IWM", "DIA")}
        A = [x for r in R.values() for x in r["T"]]
        ctl = [x for r in R.values() for x in r["ctl"]]
        g = {"a": sum(sum(x[2] for x in r["T"]) > 0 for r in R.values()) >= 2, "b": sum(x[2] for x in A) > 0,
             "c": all(sum(x[2] for x in A if x[1] == s) > 0 for s in (1, -1)), "d": np.mean([x[2] for x in A]) > np.mean(ctl)}
        print("together", st([x[2] for x in A]), "| longs", st([x[2] for x in A if x[1] > 0]), "| shorts", st([x[2] for x in A if x[1] < 0]), "| 10:00 entry", st(ctl))
        g = {k: bool(v) for k, v in g.items()}
        json.dump(all(g.values()), open(os.path.join(OUT, "step1.json"), "w"))
        print("STEP 1", g, "PASS" if all(g.values()) else "FAIL: stop here")
    elif cmd == "qqq":
        if json.load(open(os.path.join(OUT, "step1.json"))) is not True:
            raise SystemExit("refused: step 1 did not pass")
        days, T, ctl = both("QQQ")
        R = lab.random_timing(T, days, F and lab.load_card(CARD).MINUTES, after=False)   # as it was run
        b = sum(x < sum(t["net"] for t in T) for x in R) / len(R)
        for n, f in (("all", lambda t: 1), ("2016-17 fresh", lambda t: str(t["date"]) < "2018"), ("longs", lambda t: t["side"] > 0), ("shorts", lambda t: t["side"] < 0)):
            print("QQQ %-14s %s" % (n, st([t["net"] for t in T if f(t)])))
        print("10:00 entry", st(ctl), "| beats %.0f%% of random-timing copies" % (100 * b), "| copies", {k: [round(x, 2) for x in v] for k, v in lab.overlap(T).items() if lab.is_copy(v)})
        json.dump(bool(b >= .95), open(os.path.join(OUT, "step2.json"), "w"))
        print("STEP 2", "PASS" if b >= .95 else "FAIL: stop here")
    elif cmd == "sealed":
        p = os.path.join(OUT, "sealed.json")
        if json.load(open(os.path.join(OUT, "step2.json"))) is not True or os.path.exists(p):
            raise SystemExit("refused: step 2 did not pass, or the one look is used")
        json.dump("looked", open(p, "w"))
        T = [t for t in lab.run(CARD, C.load("QQQ", lab.DATA)) if str(t["date"]) >= lab.SEALED_FROM.isoformat()]
        wk = {}
        import datetime as dt
        for t in T:
            w = dt.date.fromisoformat(str(t["date"])).isocalendar()[:2]
            wk[w] = wk.get(w, 0) + t["net"]
        W = sorted(wk)
        q = np.random.default_rng(11).permutation(len(W)) % 3
        cuts = [sum(wk[w] for w, i in zip(W, q) if i == j) for j in range(3)]
        n = [t["net"] for t in T]
        ok = sum(n) > 0 and sum(c > 0 for c in cuts) >= 2
        print("SEALED", st(n), "| longs", st([t["net"] for t in T if t["side"] > 0]), "| shorts", st([t["net"] for t in T if t["side"] < 0]), "| cuts", [round(c) for c in cuts], "PASS" if ok else "FAIL")


if __name__ == "__main__":
    main()
