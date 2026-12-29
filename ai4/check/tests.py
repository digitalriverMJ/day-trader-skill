"""Does the test runner refuse what it must, and let real skill through? On made-up markets where the truth is known."""
import datetime as D
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.realpath(__file__)), ".."))
import importlib.util as U
P = os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "tests.py")
SP = U.spec_from_file_location("runner", P); T = U.module_from_spec(SP); SP.loader.exec_module(T)


def market(n, up=0., skill=0., seed=1):
    """n days of random minutes. up: percent a day of drift. skill: how much the first half hour leans the rest of the day."""
    g, out, d, c = np.random.default_rng(seed), [], D.date(2016, 1, 4), 100.
    last = None
    for _ in range(n):
        s = g.normal(up / 390, .045, (390, 5)) / 5 ** .5
        s += up / 390 * (1 / 5 - 1 / 5 ** .5)
        if skill:
            s[31:] += np.sign(s[:30].sum()) * skill / 360 / 5
        p = c * np.exp(np.cumsum(s.ravel()) / 100).reshape(390, 5)
        o = np.concatenate([[c], p[:-1, 4]])
        bars = [[float(o[i]), float(max(o[i], p[i].max())), float(min(o[i], p[i].min())), float(p[i, 4]), 1000] for i in range(390)]
        if last:
            out.append((d, bars, last))
        last, c = bars, bars[-1][3]
        d += D.timedelta(days=3 if d.weekday() == 4 else 1)
    return out


LONG = "def decide(b,p,y):\n    return {'side':1,'stop':1} if len(b)==1 and not p else None\n"
TIGHT = "def decide(b,p,y):\n    return {'side':1,'stop':.3} if len(b)==30 and not p else None\n"
READ = "def decide(b,p,y):\n    return {'side':1 if b[-1][4]>b[0][1] else -1,'stop':.8} if len(b)==30 and not p else None\n"
BET = "def decide(b,p,y):\n    return {'side':1,'stop':.05,'take':.06} if not p else None\n"


def run(name, source, days, ideas=1, hidden=False):
    T.days = lambda years: days
    a = time.time()
    r = T.judge(*T.play(source, None), ideas, hidden)
    if hidden: assert set(r) == {"passed", "means"}, r
    print("%-52s %-6s %s (%.0f s)" % (name, "PASS" if r["passed"] else "fail", {k: v for k, v in r.items() if k in (
        "days", "per_dollar", "luck", "luck_against_them", "bar", "percent_a_day_summed", "open_to_flat_percent", "means")}, time.time() - a), flush=True)


W = sys.argv[1:]
if "a" in W:
    run("always long, market rising 0.25% a day", LONG, market(700, up=.25))
    run("always long, tight stop, same market", TIGHT, market(700, up=.25))
if "b" in W:
    run("a rule that reads the first half hour, real skill", READ, market(700, skill=.35))
    run("the same rule as idea 40", READ, market(700, skill=.35), ideas=40)
    run("the same rule, no skill in the market", READ, market(700))
if "c" in W:
    a, b = D.date(2023, 1, 3), D.date(2023, 1, 4)
    tab = {x[0]: np.array([m[:4] for m in x[1]]) for x in market(260)}
    k = sorted(tab)
    L = lambda d, g: dict(day=d, r=g, pct=g * .5, at=30, side=1, stop=.5, take=None, held=None)
    g = [1.3] * 50 + [-1.0] * 50
    for name, tr in (("100 trades on one day", [L(k[9], x) for x in g]), ("the same 100 on two days", [L(k[9 + i // 50], x) for i, x in enumerate(g)]),
                     ("the same 100 on 100 days", [L(k[2 * i], x) for i, x in enumerate(g)]), ("100 days, all gains from three days", [L(k[2 * i], 40 if i < 3 else -.5) for i in range(100)])):
        r = T.judge(tr, tab)
        print("%-52s %-6s days %d, luck %s" % (name, "PASS" if r["passed"] else "fail", r["days"], r["luck"]))
    tab2 = [L(k[2 * i], x) for i, x in enumerate([-1.0] * 90 + [11.0] * 10)]
    r = T.judge(tab2, tab); print("%-52s %-6s fall %s, gain %s" % ("90 losses, then 10 big wins", "PASS" if r["passed"] else "fail", r["worst_fall_r"], r["total_r"]))
    run("hidden half year: a losing rule", TIGHT, market(107, up=-.3), hidden=True)
    run("hidden half year: a rule with 0 trades", "def decide(b,p,y):\n    return None\n", market(107), hidden=True)
