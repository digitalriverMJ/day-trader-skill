"""Shuffle test (permutation test) for same-day QQQ rules. Jose, 5 Dec 2026: "Yes" (add the shuffle test
as gate G5 for future batches; run it once, as information only, on the lines already trading).

The null world: the same days, the same opens and closes, the same daily bars (so every setup known
before the open is unchanged), but the order of the 1-minute bars inside each day is scrambled. Each
bar after the first keeps its own shape (its gap from the previous close, its high, low and close
relative to its open, and its volume); only their order changes, so any intraday pattern is gone
while the day's open, close and the size of its moves stay. The first bar of each day is kept as it is.
Every symbol (QQQ, SPY, the big five for the mix) is scrambled with the same order on a given day,
so moves that happen together still happen together.

Statistic: the mean daily account return at the desk's costs. p = (1 + shuffles at or above the real
result) / (1 + shuffles). G5 passes when p <= 0.05 (the real line beats 95% of the shuffles).

    RESEARCH_DATA=... python3 permutation_test.py [n_shuffles] [seed] [card_id ...]
    PERM_OUT=file.jsonl ... (also writes the real result and each shuffle, one JSON line each)
    python3 permutation_test.py combine file1.jsonl file2.jsonl ...   (p-values over several runs)

Runs the desk's own index book (trader-desk/desk_index.py) on the research files, every card in
index_cards/, variant_cards/ and mix_cards/ unless card ids are given. Research only: no card or
rule changes. Results print to the screen; numbers stay out of git.
"""
import json
import math
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "trader-desk"))
sys.path.insert(0, HERE)
import compare_desk as cd  # noqa: E402
import compare_mix as cmx  # noqa: E402
import desk_index as di  # noqa: E402
import desk_mix as dm  # noqa: E402


def order_keys(rng, stamps):
    """One random key per timestamp; the same key orders every symbol's bar at that minute."""
    return {t: rng.random() for t in stamps}


def shuffle_bars(bars, keys):
    """bars: dicts {t,o,h,l,c,v} of one day, sorted. Returns the scrambled day (same timestamps)."""
    if len(bars) < 3:
        return list(bars)
    first = bars[0]
    parts = []
    for p, b in zip(bars, bars[1:]):
        parts.append((keys.get(b["t"], 0.5), math.log(b["o"] / p["c"]), math.log(b["h"] / b["o"]),
                      math.log(b["l"] / b["o"]), math.log(b["c"] / b["o"]), b["v"]))
    parts.sort(key=lambda x: x[0])
    out = [dict(first)]
    c = first["c"]
    for b, (_k, g, h, lo, cc, v) in zip(bars[1:], parts):
        o = c * math.exp(g)
        c = o * math.exp(cc)
        out.append({"t": b["t"], "o": o, "h": o * math.exp(h), "l": o * math.exp(lo), "c": c, "v": v})
    return out


def shuffle_tuples(bars, rng):
    """Same scramble for the research engine's (t, o, h, l, c, v) bars of one day."""
    d = [{"t": b[0], "o": b[1], "h": b[2], "l": b[3], "c": b[4], "v": b[5]} for b in bars]
    s = shuffle_bars(d, order_keys(rng, [b["t"] for b in d]))
    return [(b["t"], b["o"], b["h"], b["l"], b["c"], b["v"]) for b in s]


def p_value(real, null):
    return (1 + sum(1 for x in null if x >= real)) / (1.0 + len(null))


class Shuffled(object):
    """Cached scrambled bars for one shuffle number: QQQ and the other symbols share each day's order."""

    def __init__(self, qqq, others, seed):
        self.qqq, self.others, self.seed, self.cache = qqq, others, seed, {}

    def _day(self, d):
        if d not in self.cache:
            rng = random.Random("%s-%s" % (self.seed, d.isoformat()))
            q = di.session_bars(self.qqq(d), d)
            keys = order_keys(rng, [b["t"] for b in q])
            self.cache[d] = {"QQQ": shuffle_bars(q, keys)}
            for s, f in self.others.items():
                self.cache[d][s] = shuffle_bars(di.session_bars(f(d), d), keys)
        return self.cache[d]

    def qqq_for(self, d):
        return self._day(d)["QQQ"]

    def other_for(self, s):
        return lambda d: self._day(d)[s]


def run(cards, series, qqq_for, others):
    s = di.Series(series.days, qqq_for, series.daily, others=others)
    s.others = others
    res, _st = di.run_days(cards, s, di.book_cfg({}))
    return {cid: (sum(r) / len(r) if r else 0.0) for cid, (r, _d) in res.items()}


def combine(paths):
    real, null = None, {}
    for p in paths:
        for line in open(p):
            r = json.loads(line)
            if r["kind"] == "real":
                real = r["mean"]
            else:
                for cid, v in r["mean"].items():
                    null.setdefault(cid, []).append(v)
    for cid in sorted(null):
        xs = sorted(null[cid])
        pv = p_value(real[cid], xs)
        print("%-36s shuffles %4d | real %+.4f%%/day | shuffles mean %+.4f%%, 95th pct %+.4f%%, max %+.4f%% | p %.3f %s"
              % (cid, len(xs), real[cid] * 100, sum(xs) / len(xs) * 100, xs[int(0.95 * (len(xs) - 1))] * 100,
                 xs[-1] * 100, pv, "G5 pass" if pv <= 0.05 else "G5 FAIL"))


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "combine":
        combine(sys.argv[2:])
        return
    out = os.environ.get("PERM_OUT")
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 200
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    want = sys.argv[3:]
    cards = [c for c in di.load_cards() if not want or c["id"] in want]
    series = cd.load_series()
    need_others = any(c["family"] == "mix" for c in cards)
    others = {s: (lambda d, m=cmx.minute_map(s): m.get(d, [])) for s in dm.OTHER_SYMBOLS} if need_others else {}
    t0 = time.time()
    real = run(cards, series, series.minute_bars_for, others)
    print("real run %.0f s" % (time.time() - t0), flush=True)
    if out:
        with open(out, "a") as f:
            f.write(json.dumps({"kind": "real", "mean": real}) + "\n")
    null = {c["id"]: [] for c in cards}
    for k in range(n):
        sh = Shuffled(series.minute_bars_for, others, "%d-%d" % (seed, k))
        r = run(cards, series, sh.qqq_for, {s: sh.other_for(s) for s in others})
        for cid, v in r.items():
            null[cid].append(v)
        if out:
            with open(out, "a") as f:
                f.write(json.dumps({"kind": "shuffle", "seed": seed, "k": k, "mean": r}) + "\n")
        if (k + 1) % 10 == 0 or k + 1 == n:
            print("after %d shuffles (%.0f s):" % (k + 1, time.time() - t0), flush=True)
            for c in cards:
                cid = c["id"]
                xs = null[cid]
                m = sum(xs) / len(xs)
                print("  %-36s real mean %+.4f%%/day | shuffles mean %+.4f%% max %+.4f%% | p %.3f %s"
                      % (cid, real[cid] * 100, m * 100, max(xs) * 100, p_value(real[cid], xs),
                         "G5 pass" if p_value(real[cid], xs) <= 0.05 else "G5 FAIL"), flush=True)


if __name__ == "__main__":
    main()
