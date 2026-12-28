"""How often each rule of round 10 speaks; lab.py's own copy check on those entries. No result of any trade is read."""
import multiprocessing as mp
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ideas10 as I  # noqa: E402
import ideas11 as J  # noqa: E402
import ideas13 as K  # noqa: E402
import lab  # noqa: E402

SPAN = {"range30": (30, 150), "close_decides": (59, 60), "spent_bell": (4, 5), "quitters": (4, 5), "hurt_giant": (4, 5), "puts_settle": (329, 330), "day_count": (4, 5), "buyback": (4, 5), "trend_turn": (4, 5), "weekly_calls": (4, 5), "call_crowd": (4, 5), "caught_buyers": (30, 31), "caught_bears": (30, 31), "turned": (225, 226)}          # every other rule speaks at 10:00
NAMES = ["spent_bell", "waits_for_four", "europe_both", "shelves", "lenders", "quitters", "no_leaners", "range30", "close_decides", "hurt_giant", "puts_settle", "day_count", "sold_at_the_high"]


D = []


def one(name):
    out, f = [], getattr(next(m for m in (I, J, K) if hasattr(m, name)), name)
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
