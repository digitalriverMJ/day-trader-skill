#!/usr/bin/env python3
"""Self-test of the Learner lab. Needs the bar files; writes only to a temporary folder, never to W4's ledger.
Checks: (1) a card cannot reach later bars, (2) the seal, (3) walk() against a plain minute-by-minute loop, (4) the
market read against research/chop_reader.py itself, (5) coin-flip cards fail, (6) a planted edge passes, (7) a copy
of an existing card is caught, (8) the ledger notices a changed line."""
import datetime as dt
import json
import os
import random
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, ".."))
os.chdir(os.path.join(HERE, "..", ".."))
import lab  # noqa: E402

T = tempfile.mkdtemp()
lab.OUT, lab.LEDGER = T, os.path.join(T, "ledger.jsonl")
COIN = '''import random
ID, WHY, MINUTES = "coin%d", "coin flip", range(30, 330, 30)
def signal(d):
    s = random.Random("%d|%%s|%%d" %% (d.date, d.k)).choice((1, -1))
    p = d.c[-1]
    return {"side": s, "stop": p - s * 0.004 * p}
'''


def card(name, text, chart="clock rule: no chart size", looked="first half"):
    if looked:
        text += "\nLOOKED = %r\n" % looked
    if chart:
        text += "\nCHART = %r\n" % chart
    p = os.path.join(T, name + ".py")
    open(p, "w").write(text)
    return p


def slow(D, k, side, stop, take, hold):
    for j in range(k, 390):
        if j >= lab.K_FLAT or (hold and j >= k + hold):
            return j, float(D.o[j])
        if j > k and side * (D.o[j] - stop) <= 0:
            return j, float(D.o[j])
        if side * ((D.l[j] if side > 0 else D.h[j]) - stop) <= 0:
            return j, float(stop)
        if take is not None and side * ((D.h[j] if side > 0 else D.l[j]) - take) >= 0:
            return j, float(max(take, D.o[j]) if side > 0 else min(take, D.o[j]))


def main():
    full = lab.load(True)
    days = [d for d in full if d.date < lab.SEALED_FROM]
    assert days and days[-1].date < lab.SEALED_FROM <= full[-1].date
    x = lab.cut(days[50], 100, days[:50])
    assert len(x.c) == 101 and x.c.base is None and x.prev[-1].date < x.date
    print("1-2 ok: no later bars in a card's hands; %d older days, %d sealed" % (len(days), len(full) - len(days)))
    rng = random.Random(1)
    for _ in range(20000):
        D, k, s = rng.choice(full), rng.randrange(1, 361), rng.choice((1, -1))
        p, a, b = float(D.o[k]), rng.uniform(.0005, .01), rng.uniform(.0005, .01)
        arg = (D, k, s, p * (1 - s * a), rng.choice((None, p * (1 + s * b))), rng.choice((None, 15, 60)))
        assert lab.walk(*arg)[:2] == slow(*arg), (D.date, arg[1:], lab.walk(*arg), slow(*arg))
    print("3 ok: 20,000 random trades leave at the same bar and price as the plain loop")
    import chop_reader as cr
    cr.rng_median = lambda *a: None
    n = 0
    for D in rng.sample(full, 150):
        t0 = int(dt.datetime.combine(D.date, dt.time(9, 30), lab.NY).timestamp())
        bars = [{"t": t0 + 60 * i, "o": float(D.o[i]), "h": float(D.h[i]), "l": float(D.l[i]), "c": float(D.c[i]),
                 "v": float(D.v[i])} for i in range(390)]
        for at in range(30, 361, 30):
            r = cr.read_at(bars, D.date, (dt.datetime(2020, 1, 1, 9, 30) + dt.timedelta(minutes=at)).time(), "replay")
            want = r["label"] + (" " + r["drift"] if r["label"] == "CURRENT" else "")
            assert lab.read(D, at - 1 + rng.randrange(0, 30)) == want, (D.date, at, want)
            n += 1
    print("4 ok: %d market reads equal chop_reader.py" % n)
    go = lambda p: lab.cmd_basics(p) and lab.cmd_test(p)
    assert not any(go(card("coin%d" % i, COIN % (i, i))) for i in range(4))
    print("5 ok: 4 coin-flip cards all fail")
    # planted edge: rewrite the days so that the hour after 11:00 follows the 10:59 bar's direction
    import numpy as np
    for D in full:
        s = 1 if D.c[89] >= D.o[89] else -1
        ramp = np.zeros(390)
        ramp[90:150] = np.linspace(0, s * 0.004 * D.c[89], 60)
        ramp[150:] = ramp[149]
        for f in ("o", "h", "l", "c"):
            setattr(D, f, getattr(D, f) + ramp)
    real = lab.load
    lab.load = lambda sealed=False: full if sealed else days
    for bad in (None, 3):                                          # says nothing; or names a size without having studied 1, 3, 5 and 15
        try:
            lab.cmd_test(card("nochart", COIN % (99, 99), bad))
            raise AssertionError("a card without a studied chart size was accepted")
        except SystemExit as e:
            assert "CHART" in str(e), e
    assert not lab.rows() or all(r["id"] != "coin99" for r in lab.rows())
    print("9 ok: a new card must say it is a clock rule or show all four chart sizes")
    for bad in (None, "a little"):
        try:
            lab.cmd_test(card("nolook", COIN % (98, 98), looked=bad))
            raise AssertionError("a card that does not say what was looked at was accepted")
        except SystemExit as e:
            assert "LOOKED" in str(e), e
    print("10 ok: a new card must say which days were looked at before the rule was fixed")
    plant = card("plant", '''ID, WHY, MINUTES = "plant", "planted", range(29, 330, 30)
def signal(d):
    if d.k != 89: return None
    s = 1 if d.c[-1] >= d.o[-1] else -1
    return {"side": s, "stop": d.c[-1] - s * 0.004 * d.c[-1], "hold": 60}
''')
    assert go(plant)

    # the same edge taken away from HALF on: G1 to G5 let it through on the first half's profit, the clean half must stop it
    keep = [(D, D.o, D.h, D.l, D.c) for D in days]
    for D in days:
        if D.date >= lab.HALF:
            s = 1 if D.c[89] >= D.o[89] else -1
            ramp = np.zeros(390)
            ramp[90:150] = np.linspace(0, s * 0.004 * D.c[89], 60)
            ramp[150:] = ramp[149]
            D.o, D.h, D.l, D.c = D.o - ramp, D.h - ramp, D.l - ramp, D.c - ramp
    text = open(plant).read().split("\nCHART")[0].split("\nLOOKED")[0]
    for name, said in (("half0", "none"), ("half1", "first half")):
        assert not go(card(name, text.replace('"plant"', '"%s"' % name), looked=said))
        g = [r for r in lab.rows() if r["kind"] == "test"][-1]["gates"]
        assert g == dict(G1=True, G2=True, G3=True, G4=True, G5=True, G6=False), g
    for D, D.o, D.h, D.l, D.c in keep:
        pass
    print("11 ok: an edge that died in 2020 passes the old gates and is stopped by the clean half")

    ev = {1: [], -1: []}                                          # no edge: the first 0.4% move is followed and faded on made-up days
    r, fake = np.random.default_rng(5), []
    for i in range(1200):
        D = lab.Day()
        c = 100 * np.exp(np.cumsum(r.normal(0, .0004, 390)))
        D.date, D.k, D.prev, D.c, D.o = dt.date(2000, 1, 3) + dt.timedelta(days=i), 389, None, c, np.r_[100, c[:-1]]
        D.h, D.l = np.maximum(D.o, D.c), np.minimum(D.o, D.c)
        fake.append(D)
        hit = np.flatnonzero(abs(c[29:330] / 100 - 1) > .004)
        if len(hit):
            k = 29 + int(hit[0])
            for w in ev:
                s = w if c[k] > 100 else -w
                ev[w].append(lab.fill(D, k + 1, {"side": s, "stop": c[k] * (1 - s * .006), "take": None, "hold": None}))
    beat = lambda w, after: sum(x < sum(t["net"] for t in ev[w]) for x in lab.random_timing(ev[w], fake, range(29, 360), after=after)) / lab.N_RANDOM
    assert beat(1, False) < .02 and beat(-1, False) > .98, "the old copies should be unfair both ways"
    assert .05 < beat(1, True) < .95 and .05 < beat(-1, True) < .95, (beat(1, True), beat(-1, True))
    print("12 ok: with no edge, following or fading an event no longer looks bad or good by itself")

    def refused(f, *a):
        try:
            f(*a)
        except SystemExit:
            return True
    n = len(lab.rows())
    assert refused(lab.cmd_test, card("skip", text.replace('"plant"', '"skip"')))                       # never went through basics
    few = card("few", text.replace('"plant"', '"few"').replace("if d.k != 89:", "if d.k != 89 or d.date.day != 3 or d.date.month > 6:"))
    assert len(lab.rows()) == n and not lab.cmd_basics(few) and refused(lab.cmd_test, few) and refused(lab.cmd_basics, few)
    b = [r for r in lab.rows() if r["kind"] == "basics"]
    assert lab.tries() == len(b) and not any(r["id"] == "few" and r["kind"] == "test" for r in lab.rows())   # basics + test = one try
    print("13 ok: no test without basics, one go an idea, and basics plus test count as one try")
    assert refused(lab.cmd_sealed, plant)                         # not committed
    lab.committed = lambda p: True
    assert refused(lab.cmd_sealed, os.path.join(T, "coin0.py"))   # failed the older years
    assert refused(lab.cmd_confirm, plant, "x", True, "y")        # sealed years not seen yet
    lab.cmd_sealed(plant)
    assert refused(lab.cmd_sealed, plant) and not lab.may_trade(lab.sha(plant))
    lab.cmd_confirm(plant, "selftest", True, "none")
    assert lab.may_trade(lab.sha(plant))
    # 14: a card flat in the hidden years goes on WATCH, cannot trade, and gets one recheck on fresh days only
    flat, was, real_run = card("flat", text.replace('"plant"', '"flat"')), lab.load, lab.run
    assert go(flat)
    H = [d.date.isoformat() for d in full if d.date >= lab.SEALED_FROM]
    f_ = lambda ds, a, b: [{"date": x, "net": a if i % 2 else b, "net2": a if i % 2 else b, "gross": 0.0, "read": "MIXED"} for i, x in enumerate(ds)]
    old = [t for t in real_run(flat, days)]
    lab.run = lambda p, d: old + f_(H[:100], 100.0, -97.0)
    lab.cmd_sealed(flat)
    w = [r for r in lab.rows() if r["kind"] == "sealed"][-1]
    assert w["gates"] == {"S1": True, "S2": True, "S3": False} and not w["pass"], w["gates"]
    assert refused(lab.cmd_confirm, flat, "x", True, "y") and not lab.may_trade(lab.sha(flat)) and refused(lab.cmd_recheck, plant)
    assert refused(lab.cmd_recheck, flat) and not any(r["kind"] == "recheck" for r in lab.rows())          # no fresh trades yet
    later = [lab.Day() for _ in range(30)]
    for i, D in enumerate(later):
        D.date = dt.date(2099, 1, i + 1)
    lab.load = lambda sealed=False: full + later if sealed else days
    lab.run = lambda p, d: old + f_(H[:100], 100.0, -97.0) + f_([D.date.isoformat() for D in later], 100.0, 20.0)
    lab.cmd_recheck(flat)
    assert [r for r in lab.rows() if r["kind"] == "recheck"][-1]["pass"] and refused(lab.cmd_recheck, flat) and not lab.may_trade(lab.sha(flat))
    lab.cmd_confirm(flat, "selftest", True, "none")
    assert lab.may_trade(lab.sha(flat))
    lab.WATCHED = {"flat"}                     # a card Jose put on watch: no trading without its recheck, even when confirmed
    keep, lab.rows = lab.rows, lambda: [r for r in keep() if r["kind"] != "recheck"]
    assert not lab.may_trade(lab.sha(flat))
    lab.rows = keep
    assert lab.may_trade(lab.sha(flat))
    lab.WATCHED = set()
    lab.run, lab.load = real_run, was
    print("14 ok: flat in the hidden years = WATCH, no trading, one recheck with 30 fresh trades")
    lab.cmd_ledger()
    lab.load = real
    print("6 ok: a planted edge passes; one sealed look only; no trading before the blind rebuild")
    import csv
    import gzip
    old = [{"date": r[1], "k": int(r[2]), "side": int(r[3])} for r in csv.reader(gzip.open(lab.EXISTING, "rt"))
           if r[0] == "card2"]
    assert lab.is_copy(lab.overlap(old)["card2"])
    print("7 ok: a copy of Card 2 is caught")
    L = open(lab.LEDGER).read()
    open(lab.LEDGER, "w").write(L.replace("coin flip", "coin flop", 1))
    try:
        lab.verify()
        raise AssertionError("changed ledger not noticed")
    except SystemExit:
        print("8 ok: a changed ledger line is noticed")
    print("ALL OK")


if __name__ == "__main__":
    main()
