#!/usr/bin/env python3
"""Fed press-conference reversal test. Rules: research/fed_presser_prereg.md. No orders. LEARNER_DATA = bar folder.
Usage: fed_presser.py register | run. Output outside git: trader/research/fed_presser_out.txt"""
import csv
import math
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path[:0] = [os.path.join(HERE, "learner"), os.path.join(REPO, "trader-desk")]
import lab  # noqa: E402

RES = os.path.join(REPO, "trader", "research")


def one(D):
    m = float(D.c[299]) / float(D.c[269]) - 1.0            # 14:29 close over 13:59 close
    if m == 0:
        return None
    side, p = (-1 if m > 0 else 1), float(D.c[299])
    return lab.fill(D, 300, {"side": side, "stop": p * (1 - side * 0.01), "take": None, "hold": 60})


def at(t, c):
    return t["net"] - 2 * (c - lab.COST) * t["q"]


def line(name, T):
    x = np.array([t["net"] for t in T])
    if len(x) < 3:
        return "%s: %d trades, net $%+.0f" % (name, len(x), x.sum())
    return "%s: %d trades, net $%+.0f, at 2c $%+.0f, at 5c $%+.0f, $%+.2f each, won %.0f%%, t %.2f" % (
        name, len(x), x.sum(), sum(at(t, .02) for t in T), sum(at(t, .05) for t in T), x.mean(), 100 * np.mean(x > 0),
        x.mean() / x.std(ddof=1) * math.sqrt(len(x)))


def main(cmd):
    import trial_ledger as tl
    if cmd == "register":
        pre = subprocess.run(["git", "log", "-1", "--format=%h", "--", "research/fed_presser_prereg.md"], cwd=REPO,
                             capture_output=True, text=True).stdout.strip()
        tl.register("fed-presser", "against-1430", "fed-presser", "QQQ reverses the statement move during the press "
                    "conference", origin="ai", settings=1, window="DESK", commit=pre)
        return print("registered, prereg", pre)
    with open(os.path.join(RES, "day_cards.csv")) as f:
        fed = [r["date"] for r in csv.DictReader(f) if r["pre_fomc"] in ("1", "1.0", "True")]
    ev = {d for d in fed if d >= "2019" or d[5:7] in ("03", "06", "09", "12")}
    days = {d.date.isoformat(): d for d in lab.load(sealed=True)}
    L = ["FED PRESS CONFERENCE TEST", "events %d, with bars %d, missing %s" % (
        len(ev), len(ev & set(days)), sorted(ev - set(days)))]
    T = [t for t in (one(days[d]) for d in sorted(ev & set(days))) if t]
    O = [t for t in (one(D) for d, D in days.items() if d not in set(fed)) if t]
    net = sum(t["net"] for t in T)
    rng, by, tot = np.random.default_rng(20261226), {}, np.zeros(2000)
    for t in O:
        by.setdefault(t["date"][:4], []).append(t["net"])
    for y, v in by.items():
        k = sum(t["date"][:4] == y for t in T)
        tot += [rng.choice(v, k, replace=False).sum() for _ in range(2000)]
    beat = float(np.mean(tot < net))
    x = np.array([t["net"] for t in T])
    tt = x.mean() / x.std(ddof=1) * math.sqrt(len(x))
    A, B = [t for t in T if t["date"] < "2022"], [t for t in T if t["date"] >= "2022"]
    ok = (net > 0 and sum(at(t, .05) for t in T) > 0 and tt >= 2 and beat >= .95 and
          sum(t["net"] for t in A) > 0 and sum(t["net"] for t in B) > 0)
    L += [line("all", T), line("2016-2021", A), line("2022-2026", B),
          line("Powell to 15 May 2026", [t for t in T if "2018-02-05" <= t["date"] <= "2026-05-15"]),
          line("after 15 May 2026", [t for t in T if t["date"] > "2026-05-15"]), line("ordinary days", O),
          "beats %.1f%% of random ordinary days" % (100 * beat), "VERDICT: " + ("SUPPORTED" if ok else "NOT SUPPORTED")]
    print("\n".join(L))
    with open(os.path.join(RES, "fed_presser_out.txt"), "w") as f:
        f.write("\n".join(L) + "\n")
    tl.result(tl.trial_id("fed-presser", "against-1430"), list(x), "PASS" if ok else "FAIL",
              dates=[t["date"] for t in T], note="net %+.0f, t %.2f, beats %.3f" % (net, tt, beat))


if __name__ == "__main__":
    main(sys.argv[1])
