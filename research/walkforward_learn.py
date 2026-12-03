"""The learning loop replayed over history, walk-forward (asked by Jose on 3 Dec 2026). Research only.

Cards 2 and 46 on QQQ, 2016-2026, as the desk runs them (1 cent + $0.0035 costs). Every trade is
recorded with conditions measured from bars that closed BEFORE its entry (no peeking: volume is
counted only up to the minute before the entry). Then, year by year:
  - at the end of each year the learner learns from EVERY trade recorded so far,
  - next year it applies what it learned (skip or take each trade), and keeps recording all trades,
  - repeat. The first test year is 2019 (learning on 2016-2018).
The test years together show what learning-as-you-go would have added, on years it had not seen.
At the end it learns from everything (2016-2026): that is the version that would be carried forward.

Learners (kept simple on purpose: ~70 Card 46 trades a year cannot support a complex model):
  skip      cut each condition into thirds (cut points from the training trades); skip any third with
            at least 40 training trades, a negative average and t <= -1.5. At most 2 skip rules.
  logistic  logistic regression on all conditions (standardized on the training trades, small
            ridge penalty); take a trade only if its predicted chance of winning is at least the
            training win rate.
"""
import collections
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import compare_desk as cd  # noqa: E402
import desk_index as di  # noqa: E402

CARDS = ["i2-noise-band-qqq", "i46-narrow-range-orb-qqq"]
FIRST_TEST = 2019


def collect():
    series = cd.load_series()
    cards = {c["id"]: c for c in di.load_cards()}
    book = di.book_cfg({})
    hist, cumvol = [], collections.deque(maxlen=14)
    rows = []
    for day in series.days:
        bars = di.session_bars(series.minute_bars_for(day), day)
        if len(bars) < (150 if di.is_early_close(day) else 300):
            continue
        iso = day.isoformat()
        prev = [k for k in series.dkeys if k < iso]
        cv, s = [], 0
        for b in bars:
            s += b["v"]
            cv.append(s)
        if len(prev) >= 12 and len(hist) >= 14 and len(cumvol) >= 10:
            dp = [series.daily[k] for k in prev[-12:]]
            pc = series.daily[prev[-1]]["c"] - (series.daily.get(iso) or {}).get("div", 0.0)
            o = bars[0]["o"]
            vw = di.vwap_line(bars)
            rng = [(r["h"] - r["l"]) / r["c"] for r in dp]
            day_res = {}
            for cid in CARDS:
                day_res[cid] = di.day_result(cards[cid], day, bars, hist, pc, 0.0, dp, book, 100000.0)
            t46 = day_res["i46-narrow-range-orb-qqq"]["trades"]
            for cid in CARDS:
                for t in day_res[cid]["trades"]:
                    side = t["side"]
                    k = next(i for i, b in enumerate(bars) if b["t"] == t["entry_t"])
                    kk = k - 1
                    c_prev = bars[kk]["c"] if k > 0 else o
                    past = [x[kk] for x in cumvol if len(x) > kk] if k > 0 else []
                    agree = 0
                    if cid == "i2-noise-band-qqq" and t46 and t46[0]["entry_t"] < t["entry_t"]:
                        agree = 1 if t46[0]["side"] == side else -1
                    f = {
                        "entry_minute": k,
                        "gap_with_trade_pct": side * (o / pc - 1) * 100,
                        "move_since_open_with_trade_pct": side * (c_prev / o - 1) * 100,
                        "vwap_dist_with_trade_pct": side * (c_prev / vw[kk] - 1) * 100 if k > 0 else 0.0,
                        "prev_day_ret_with_trade_pct": side * (dp[-1]["c"] / dp[-2]["c"] - 1) * 100,
                        "five_day_ret_with_trade_pct": side * (dp[-1]["c"] / dp[-6]["c"] - 1) * 100,
                        "volatility_10d_range_pct": sum(rng[-10:]) / 10 * 100,
                        "yday_range_vs_10d": rng[-1] / (sum(rng[-10:]) / 10),
                        "volume_so_far_vs_14d": (cv[kk] / (sum(past) / len(past))) if past and sum(past) else 1.0,
                        "weekday": day.weekday(),
                        "long": 1 if side > 0 else 0,
                    }
                    if cid == "i2-noise-band-qqq":
                        f["card46_agrees"] = agree
                    rows.append({"card": cid, "date": iso, "year": day.year, "ret": t["ret"], "win": t["ret"] > 0, "f": f})
        hist.append(di.moves(bars))
        hist = hist[-30:]
        cumvol.append(cv)
    return rows


# ---------------------------------------------------------------- learners

def tstat(xs):
    n = len(xs)
    if n < 3:
        return 0.0
    m = sum(xs) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1)) or 1e-12
    return m / (sd / math.sqrt(n))


def learn_skip(train):
    rules = []
    for f in sorted(train[0]["f"]):
        vals = sorted(r["f"][f] for r in train)
        if len(set(vals)) <= 7:
            groups = [(v, v) for v in sorted(set(vals))]
        else:
            a, b = vals[len(vals) // 3], vals[2 * len(vals) // 3]
            groups = [(-1e18, a), (a, b), (b, 1e18)]
        for lo, hi in groups:
            inside = (lambda v, lo=lo, hi=hi: v == lo) if lo == hi else (lambda v, lo=lo, hi=hi: lo <= v < hi)
            xs = [r["ret"] for r in train if inside(r["f"][f])]
            if len(xs) >= 40 and sum(xs) < 0 and tstat(xs) <= -1.5:
                rules.append((tstat(xs), f, lo, hi, inside, len(xs), sum(xs) / len(xs)))
    rules.sort(key=lambda r: r[0])
    rules = rules[:2]

    def keep(r):
        return not any(rule[4](r["f"][rule[1]]) for rule in rules)
    desc = ["skip %s in [%s, %s): %d training trades, avg %+.3f%%, t %.2f" % (
        ru[1], "%.3g" % ru[2] if ru[2] > -1e17 else "-inf", "%.3g" % ru[3] if ru[3] < 1e17 else "inf",
        ru[5], ru[6] * 100, ru[0]) if ru[2] != ru[3] else
        "skip %s = %g: %d training trades, avg %+.3f%%, t %.2f" % (ru[1], ru[2], ru[5], ru[6] * 100, ru[0]) for ru in rules]
    return keep, desc


def learn_logistic(train, lam=1.0, steps=400, lr=0.1):
    feats = sorted(train[0]["f"])
    mu = {f: sum(r["f"][f] for r in train) / len(train) for f in feats}
    sd = {f: math.sqrt(sum((r["f"][f] - mu[f]) ** 2 for r in train) / len(train)) or 1.0 for f in feats}

    def x(r):
        return [1.0] + [max(-4.0, min(4.0, (r["f"][f] - mu[f]) / sd[f])) for f in feats]
    X = [x(r) for r in train]
    y = [1.0 if r["win"] else 0.0 for r in train]
    w = [0.0] * (len(feats) + 1)
    n = len(X)
    for _ in range(steps):
        g = [0.0] * len(w)
        for xi, yi in zip(X, y):
            z = sum(a * b for a, b in zip(w, xi))
            p = 1 / (1 + math.exp(-max(-30, min(30, z))))
            for j in range(len(w)):
                g[j] += (p - yi) * xi[j]
        for j in range(len(w)):
            w[j] -= lr * (g[j] / n + (lam * w[j] / n if j else 0.0))
    base = sum(y) / n

    def keep(r):
        z = sum(a * b for a, b in zip(w, x(r)))
        return 1 / (1 + math.exp(-z)) >= base
    top = sorted(zip(feats, w[1:]), key=lambda t: -abs(t[1]))[:4]
    desc = ["weights (largest): " + ", ".join("%s %+.2f" % t for t in top)]
    return keep, desc


# ---------------------------------------------------------------- the replay

def summ(xs):
    if not xs:
        return "trades    0"
    return "trades %4d win %3.0f%% avg %+.3f%% total %+7.1f%% t %5.2f" % (
        len(xs), 100.0 * sum(1 for x in xs if x > 0) / len(xs), 100 * sum(xs) / len(xs),
        (math.prod(1 + x for x in xs) - 1) * 100, tstat(xs))


def replay(rows, card):
    rs = sorted([r for r in rows if r["card"] == card], key=lambda r: r["date"])
    years = sorted({r["year"] for r in rs})
    print("\n==== %s: %d trades recorded, %d-%d" % (card, len(rs), years[0], years[-1]))
    out = {"base": [], "skip": [], "logistic": []}
    for y in [y for y in years if y >= FIRST_TEST]:
        train = [r for r in rs if r["year"] < y]
        test = [r for r in rs if r["year"] == y]
        ks, ds = learn_skip(train)
        kl, dl = learn_logistic(train)
        out["base"] += [r["ret"] for r in test]
        out["skip"] += [r["ret"] for r in test if ks(r)]
        out["logistic"] += [r["ret"] for r in test if kl(r)]
        print("  %d (learned on %d-%d, %d trades): all %s | skip %s | logistic %s" % (
            y, years[0], y - 1, len(train), summ([r["ret"] for r in test]).split(" total")[0],
            summ([r["ret"] for r in test if ks(r)]).split(" total")[0],
            summ([r["ret"] for r in test if kl(r)]).split(" total")[0]))
        for d in ds:
            print("        skip rule: " + d)
    print("  -- test years %d-%d together (each year learned only from the years before it):" % (FIRST_TEST, years[-1]))
    for k in ("base", "skip", "logistic"):
        print("     %-9s %s" % (k, summ(out[k])))
    ks, ds = learn_skip(rs)
    kl, dl = learn_logistic(rs)
    print("  -- learned from EVERYTHING (2016-2026), the version to carry forward (cannot be graded on these years):")
    for d in ds or ["no skip rule passes the bar"]:
        print("     skip: " + d)
    for d in dl:
        print("     logistic: " + d)


def main():
    rows = collect()
    for card in CARDS:
        replay(rows, card)
    print("\nTwo learners x two cards were tried; treat a small gain as possibly luck.")


if __name__ == "__main__":
    main()
