"""How often each rule of round 10 speaks; lab.py's own copy check on those entries. No result of any trade is read."""
import multiprocessing as mp
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ideas10 as I  # noqa: E402
import lab  # noqa: E402

SPAN = {"late_extreme": (210, 330), "wild_breakout": (1, 60), "range30": (30, 150), "trapped": (239, 240), "raw_fear": (120, 121), "close_decides": (59, 60),
        "night_buyers": (14, 15), "night_swap": (4, 5), "rate_shock": (4, 5), "spent_bell": (4, 5), "quitters": (4, 5)}
NAMES = ["late_extreme", "wild_breakout", "trapped", "fund_door", "even_selling", "night_swap", "raw_fear", "rate_shock", "night_buyers", "spent_bell",
         "waits_for_four", "europe_both", "shelves", "lenders", "quitters", "no_leaners", "range30", "close_decides"]


D = []


def one(name):
    out, f = [], getattr(I, name)
    for i in range(1, len(D)):
        prev = D[:i]
        for k in range(*SPAN.get(name, (29, 30))):
            s = f(lab.cut(D[i], k, prev))
            if s:
                out.append({"date": D[i].date.isoformat(), "k": k + 1, "side": s["side"]})
                break
    return name, out


if __name__ == "__main__":
    names = sys.argv[1:] or NAMES
    D = lab.load()
    with mp.Pool(4) as p:
        for n, o in p.imap(one, names):
            a = sum(t["date"] < "2020-07-01" for t in o)
            v = lab.overlap(o)
            z = sorted(((x[0], x[1], c) for c, x in v.items()), reverse=True)[:2]
            print("%-15s before July 2020 %4d | to Dec 2024 %4d | sell %3.0f%% | %s | %s | shared with: %s" % (n, a, len(o), 100 * sum(
                t["side"] < 0 for t in o) / max(1, len(o)), "ok " if a >= 45 and len(o) >= 100 else "FEW", "COPY of " + "/".join(c for c in v if lab.is_copy(v[c])) if any(map(lab.is_copy, v.values())) else "no copy", ", ".join(
                    "%s %.0f%% (chance %.0f%%)" % (c, 100 * q, 100 * r) for q, r, c in z)), flush=True)
