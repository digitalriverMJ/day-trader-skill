"""The families of the chart tests: where each old trade moment comes from (rule exactly as it was tested blind, or as its lesson page says) and which extra lines the picture shows."""
import json
import os

import numpy as np

import lab


class Fam:
    def __init__(self, moments, extra=None):
        self.moments, self.EXTRA = moments, extra or (lambda D, prev, k: [])


def second_peak(side):
    """Jose's M (side -1): cards/w4_peak.py turn() on one-minute candles, stop one cent over the first peak, target one height below the dip. The W is the mirror."""
    def f(Q, i):
        from w4_peak import turn
        D, seen, out = Q[i], set(), []
        h, l, c = (np.asarray(x[:384], float) for x in (D.h, D.l, D.c))
        X = (h, l, c) if side < 0 else (-l, -h, -c)
        for a in range(29, 359):
            t = turn(*X, a)
            if t and t[3:] not in seen:
                seen.add(t[3:])
                top, dip = -side * t[0], -side * t[1]
                out.append((a + 1, side, top - side * .01, dip + side * abs(top - dip), None))
        return out
    return f


def from_card(name):
    """The trades one of window 4's own cards made on the older days, as saved by the lab when it was tested blind."""
    T = {}
    f = os.path.join(lab.OUT, name + "_older.jsonl")
    for x in open(f):
        x = json.loads(x)
        T.setdefault(x["date"], []).append(x)
    return lambda Q, i: [(x["k"] + 1 if "j" not in x else x["k"], x["side"], x["stop"], x.get("take"), x.get("hold")) for x in T.get(str(Q[i].date), [])]


FAMILIES = {"m_second_peak": lambda: Fam(second_peak(-1)), "w_second_low": lambda: Fam(second_peak(1))}


def get(name):
    return Fam(from_card(name[5:])) if name.startswith("card:") else FAMILIES[name]()
