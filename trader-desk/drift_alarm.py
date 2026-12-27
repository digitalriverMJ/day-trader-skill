#!/usr/bin/env python3
"""Drift alarm: is a card still behaving like its backtest, or has something changed?

Jose, Thu 17 Dec 2026 (rank 3 of the learning loop, reports/Self learning trading agent loop.md). It READS the trade
table (trader/desk/learn/trade_table.jsonl) and the backtest trades (trader/research/drift_baselines.json, made by
research/drift_baselines.py) and prints a status per card. It never pauses, changes or closes anything: an ALARM
only produces the question "pause this card?", and Jose and Major decide.

How it works, per card (all windows together, and each window on its own):
  1. The backtest says what one trade of this card looks like (its list of R results, R = $ / risk at the stop).
  2. CUSUM: after each live trade, add how far that trade fell short of the backtest average, minus a small
     allowance k (a quarter of the backtest's spread); never let the running total drop below zero. Good trades
     shrink it, a long run of below-normal trades builds it up.
  3. The alarm level is NOT a fixed number of standard deviations (trade results are not bell-shaped). It is found
     by replaying the card's own backtest trades 5,000 times in random order: WATCH = a level pure backtest luck
     passes 5% of the time, ALARM = 1% of the time, over the same number of trades.
  4. Two windows: the last 20 trades ("weather", a quick warning) and the last 100 ("climate", the card has
     really changed; until a card has 100 live trades it uses all of them). Under 5 live trades: too few to say
     anything. A big drop (about 0.5R a trade) shows within 20 to 30 trades; a small one (about 0.2R) can take
     well over 100, so the luck percentile is shown as an early hint.
  Also shown: live average R vs the backtest's, and where the live average sits among 5,000 random backtest
  samples of the same size (a percentile under 5 means the live run is worse than 95% of what the backtest
  produces by luck).
Limits (say them with any alarm): paper fills are kinder than real ones; the backtest uses 1 cent a share a side
and the $100-risk desk; cards with no backtest trades are listed as "no baseline" and not judged.

Usage: python3 drift_alarm.py [--window W1] [--card ID] [--seed 17] [--no-save]
Writes trader/desk/learn/drift_status.json (outside git) unless --no-save.
"""
import argparse
import datetime
import json
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TABLE = os.path.join(ROOT, "trader", "desk", "learn", "trade_table.jsonl")
BASE = os.path.join(ROOT, "trader", "research", "drift_baselines.json")
STATUS = os.path.join(ROOT, "trader", "desk", "learn", "drift_status.json")
SIMS = 5000
SHORT_N, LONG_N, MIN_N = 20, 100, 5
K_SD = 0.25
# live card names that differ from the backtest's card ids
ALIASES = {"card2": "i2-noise-band-qqq", "control": "i2c-noise-band-qqq-control", "v1": "v-qqq-mauricio-v1",
           "o1": "v-qqq-o1", "jb-1": "v-qqq-jb1-bb", "jb1": "v-qqq-jb1-bb",
           "card46": "i46c-narrow-range-orb-qqq-reentry", "46c": "i46c-narrow-range-orb-qqq-reentry",
           "i46-narrow-range-orb-qqq": "i46c-narrow-range-orb-qqq-reentry"}


def real(t):
    """A real paper fill: every source except a replay (window 6's rows came by message and carry another source text)."""
    return bool(t.get("source")) and not str(t["source"]).startswith("replay")


def load_table(window=None, card=None):
    if not os.path.exists(TABLE):
        return []
    rows = []
    with open(TABLE) as f:
        for line in f:
            if not line.strip():
                continue
            r = json.loads(line)
            if not real(r) or r.get("R") is None:
                continue
            if window and r["window"] != window:
                continue
            if card and r["card"] != card:
                continue
            rows.append(r)
    rows.sort(key=lambda r: r["opened"])
    return rows


def load_base():
    if not os.path.exists(BASE):
        raise SystemExit("no backtest baselines yet: run python3 research/drift_baselines.py first")
    return json.load(open(BASE))["cards"]


def base_id(card, base):
    if card in base:
        return card
    return ALIASES.get(str(card).lower()) if ALIASES.get(str(card).lower()) in base else None


def mean(xs):
    return sum(xs) / len(xs)


def sd(xs):
    m = mean(xs)
    return (sum((x - m) ** 2 for x in xs) / max(len(xs) - 1, 1)) ** 0.5


def cusum_max(xs, mu, k):
    s = top = 0.0
    for x in xs:
        s = max(0.0, s + (mu - x) - k)
        top = max(top, s)
    return top


def levels(bR, n, rng):
    """(watch, alarm) CUSUM levels and the sorted means of SIMS random n-trade samples of the backtest."""
    mu, k = mean(bR), K_SD * sd(bR)
    tops, means = [], []
    for _ in range(SIMS):
        xs = [rng.choice(bR) for _ in range(n)]
        tops.append(cusum_max(xs, mu, k))
        means.append(mean(xs))
    tops.sort()
    means.sort()
    return tops[int(0.95 * SIMS)], tops[int(0.99 * SIMS)], means


def judge(live, bR, rng):
    n = len(live)
    out = {"n": n, "live_avg_R": round(mean(live), 3) if live else None, "base_avg_R": round(mean(bR), 3),
           "base_n": len(bR), "live_won_pct": round(100.0 * sum(1 for x in live if x > 0) / n, 1) if n else None,
           "base_won_pct": round(100.0 * sum(1 for x in bR if x > 0) / len(bR), 1)}
    if n < MIN_N:
        out["status"] = "too few (%d live trades, needs %d)" % (n, MIN_N)
        return out
    mu, k = mean(bR), K_SD * sd(bR)
    worst = "ok"
    for name, L in (("short", SHORT_N), ("long", LONG_N)):
        xs = live[-L:]
        if name == "long" and n < SHORT_N:
            out[name] = "not yet (%d of %d trades)" % (n, LONG_N)
            continue
        w, a, means = levels(bR, len(xs), rng)
        c = cusum_max(xs, mu, k)
        st = "ALARM" if c > a else ("watch" if c > w else "ok")
        pct = 100.0 * sum(1 for m in means if m <= mean(xs)) / len(means)
        out[name] = {"trades": len(xs), "cusum": round(c, 3), "watch_at": round(w, 3), "alarm_at": round(a, 3),
                     "status": st, "avg_R": round(mean(xs), 3), "luck_percentile": round(pct, 1)}
        if st == "ALARM" or (st == "watch" and worst == "ok"):
            worst = st
    long_alarm = isinstance(out.get("long"), dict) and out["long"]["status"] == "ALARM"
    short_alarm = isinstance(out.get("short"), dict) and out["short"]["status"] == "ALARM"
    if long_alarm:
        m = out["long"]["trades"]
        out["status"] = ("ALARM (%s %d trades): %s. Question for Jose and Major: pause it?" % (
            "last" if m >= LONG_N else "all", m,
            "the card has changed" if m >= LONG_N else "a strong sign, though fewer than %d trades" % LONG_N))
    elif short_alarm:
        out["status"] = "ALARM (last 20 trades only): a bad stretch so far; watch, check fills and stops"
    else:
        out["status"] = worst
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--window")
    ap.add_argument("--card")
    ap.add_argument("--seed", type=int, default=17)
    ap.add_argument("--no-save", action="store_true")
    a = ap.parse_args()
    rng = random.Random(a.seed)
    base = load_base()
    rows = load_table(a.window, a.card)
    now = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
    print("Drift alarm %s: %d live paper trades in the trade table; backtest trades for %d cards" % (
        now, len(rows), len(base)))
    groups = {}
    for r in rows:
        groups.setdefault(("ALL", r["card"]), []).append(r)
        groups.setdefault((r["window"], r["card"]), []).append(r)
    result = {"t": now, "seed": a.seed, "cards": {}}
    for (w, card), rs in sorted(groups.items(), key=lambda x: (x[0][1], x[0][0] != "ALL", x[0][0])):
        bid = base_id(card, base)
        key = "%s %s" % (w, card)
        if not bid:
            result["cards"][key] = {"n": len(rs), "status": "no baseline (no backtest trades for this card)"}
            print("  %-4s %-34s n=%3d  no baseline: not judged" % (w, str(card)[:34], len(rs)))
            continue
        j = judge([r["R"] for r in rs], base[bid]["R"], rng)
        j["baseline"] = bid
        result["cards"][key] = j
        extra = ""
        for nm in ("short", "long"):
            v = j.get(nm)
            if isinstance(v, dict):
                extra += "  %s %d: cusum %.2f (watch %.2f, alarm %.2f) %s, luck pct %.0f" % (
                    nm, v["trades"], v["cusum"], v["watch_at"], v["alarm_at"], v["status"], v["luck_percentile"])
        print("  %-4s %-34s n=%3d  live avg R %s vs backtest %+.3f (%d trades); won %s%% vs %.0f%%  -> %s%s" % (
            w, str(card)[:34], j["n"], "%+.3f" % j["live_avg_R"] if j["live_avg_R"] is not None else "n/a",
            j["base_avg_R"], j["base_n"], "%.0f" % j["live_won_pct"] if j["live_won_pct"] is not None else "n/a",
            j["base_won_pct"], j["status"], extra))
    if not a.no_save:
        os.makedirs(os.path.dirname(STATUS), exist_ok=True)
        with open(STATUS, "w") as f:
            json.dump(result, f, indent=1)
        print("Saved %s" % STATUS)
    print("Reports only: nothing is paused or changed. An ALARM is a question for Jose and Major.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
