"""Meta-labeling, first pass: which conditions KNOWN AT THE ENTRY come before Card 46's wins?

Asked by Jose on 3 Dec 2026. Every Card 46 trade (the card as it runs, 1 cent + $0.0035 costs)
gets features measured with bars that closed BEFORE the entry minute, and a label (win = the
trade made money after costs). Patterns are looked for on 2016-2022 only; 2023-2026 is the
hold-out that decides whether a pattern is real.

Method: each feature is cut into three equal groups (terciles) using the TRAINING trades only.
A feature counts only if the best and worst groups differ in training AND the same order holds in
the hold-out. Then the single best condition and the best pair of conditions are chosen on
training and checked on the hold-out. With 12 features, some will look good by luck.
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import compare_desk as cd  # noqa: E402
import desk_index as di  # noqa: E402

SPLIT = "2023-01-01"


def collect():
    series = cd.load_series()
    card = [c for c in di.load_cards() if c["id"] == "i46-narrow-range-orb-qqq"][0]
    book = di.book_cfg({})
    hist, vol5 = [], []
    rows = []
    for day in series.days:
        bars = di.session_bars(series.minute_bars_for(day), day)
        if len(bars) < (150 if di.is_early_close(day) else 300):
            continue
        iso = day.isoformat()
        prev = [k for k in series.dkeys if k < iso]
        if len(prev) >= 12 and len(hist) >= 14:
            dp = [series.daily[k] for k in prev[-12:]]
            pc = series.daily[prev[-1]]["c"] - (series.daily.get(iso) or {}).get("div", 0.0)
            res = di.day_result(card, day, bars, hist, pc, 0.0, dp, book, 100000.0)
            if res["trades"]:
                t = res["trades"][0]
                side = t["side"]
                k = next(i for i, b in enumerate(bars) if b["t"] == t["entry_t"])
                o = bars[0]["o"]
                vw = di.vwap_line(bars)
                kk = max(0, k - 1)                                   # last bar closed before entry
                sig = di.sigma_from(hist, 14, 10)
                s_m = sig.get(kk + 1)
                ub, lb = max(o, pc) * (1 + (s_m or 0)), min(o, pc) * (1 - (s_m or 0))
                c_prev = bars[kk]["c"] if k > 0 else o
                rng = [(r["h"] - r["l"]) / r["c"] for r in dp]
                ok, why = di.armed(dp)
                feats = {
                    "gap_with_trade_pct": side * (o / pc - 1) * 100,
                    "entry_minute": k,
                    "band_width_pct": res["info"]["stretch"] / o * 100,
                    "yday_range_vs_10d": rng[-1] / (sum(rng[-10:]) / 10),
                    "prev_day_ret_with_trade_pct": side * (dp[-1]["c"] / dp[-2]["c"] - 1) * 100,
                    "five_day_ret_with_trade_pct": side * (dp[-1]["c"] / dp[-6]["c"] - 1) * 100,
                    "volatility_10d_range_pct": sum(rng[-10:]) / 10 * 100,
                    "vwap_dist_with_trade_pct": side * (c_prev / vw[kk] - 1) * 100 if k > 0 else 0.0,
                    "noise_band_margin_pct": (side * (c_prev - (ub if side > 0 else lb)) / o * 100) if s_m else 0.0,
                    "open_volume_vs_14d": (sum(b["v"] for b in bars[:5]) / (sum(vol5[-14:]) / len(vol5[-14:])))
                    if vol5 else 1.0,
                    "weekday": day.weekday(),
                    "nr7": 1 if "NR7" in (why or []) else 0,
                }
                rows.append({"date": iso, "side": side, "ret": t["ret"], "win": t["ret"] > 0, "f": feats})
        hist.append(di.moves(bars))
        hist = hist[-30:]
        vol5.append(sum(b["v"] for b in bars[:5]))
    return rows


def stat(rs):
    if not rs:
        return (0, 0.0, 0.0)
    return (len(rs), 100.0 * sum(1 for r in rs if r["win"]) / len(rs), 100.0 * sum(r["ret"] for r in rs) / len(rs))


def tstat(xs):
    n = len(xs)
    if n < 3:
        return 0.0
    m = sum(xs) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1)) or 1e-12
    return m / (sd / math.sqrt(n))


def main():
    rows = collect()
    tr = [r for r in rows if r["date"] < SPLIT]
    ho = [r for r in rows if r["date"] >= SPLIT]
    print("Card 46 trades: training %d (win %.1f%%, avg %+.3f%%), hold-out %d (win %.1f%%, avg %+.3f%%)" % (
        len(tr), stat(tr)[1], stat(tr)[2], len(ho), stat(ho)[1], stat(ho)[2]))
    conds = []
    print("\nFeature by thirds (cut points from TRAINING only): win%% / avg per trade, training | hold-out")
    for f in sorted(rows[0]["f"]):
        vals = sorted(r["f"][f] for r in tr)
        if f in ("weekday", "nr7"):
            groups = sorted(set(vals))
            cuts = None
        else:
            cuts = (vals[len(vals) // 3], vals[2 * len(vals) // 3])
            groups = ("low", "mid", "high")

        def g(r, f=f, cuts=cuts):          # bind this feature now, not the loop's last one
            v = r["f"][f]
            if cuts is None:
                return v
            return "low" if v < cuts[0] else ("mid" if v < cuts[1] else "high")
        line = []
        for gr in groups:
            a = stat([r for r in tr if g(r) == gr])
            b = stat([r for r in ho if g(r) == gr])
            line.append("%s: %3.0f%%/%+.2f%% n%d | %3.0f%%/%+.2f%% n%d" % (gr, a[1], a[2], a[0], b[1], b[2], b[0]))
            conds.append((f, gr, g))
        print("  %-30s %s" % (f + (" (cuts %.3g, %.3g)" % cuts if cuts else ""), "   ".join(line)))

    def keep(rs, cs):
        return [r for r in rs if all(c[2](r) == c[1] for c in cs)]

    print("\nSingle conditions chosen on TRAINING (best avg, at least 80 trades), checked on hold-out:")
    singles = []
    for c in conds:
        a = keep(tr, [c])
        if len(a) >= 80:
            singles.append((sum(r["ret"] for r in a) / len(a), c))
    singles.sort(key=lambda x: -x[0])
    for _, c in singles[:6]:
        a, b = keep(tr, [c]), keep(ho, [c])
        print("  %-38s train win %3.0f%% avg %+.3f%% n %3d t %.2f | hold-out win %3.0f%% avg %+.3f%% n %3d t %.2f" % (
            "%s = %s" % (c[0], c[1]), stat(a)[1], stat(a)[2], len(a), tstat([r["ret"] for r in a]),
            stat(b)[1], stat(b)[2], len(b), tstat([r["ret"] for r in b])))
    print("\nBest PAIR of conditions chosen on TRAINING (at least 50 trades), checked on hold-out:")
    pairs = []
    for i in range(len(conds)):
        for j in range(i + 1, len(conds)):
            if conds[i][0] == conds[j][0]:
                continue
            a = keep(tr, [conds[i], conds[j]])
            if len(a) >= 50:
                pairs.append((sum(r["ret"] for r in a) / len(a), conds[i], conds[j]))
    pairs.sort(key=lambda x: -x[0])
    for _, c1, c2 in pairs[:5]:
        a, b = keep(tr, [c1, c2]), keep(ho, [c1, c2])
        print("  %-62s train win %3.0f%% avg %+.3f%% n %3d | hold-out win %3.0f%% avg %+.3f%% n %3d" % (
            "%s=%s & %s=%s" % (c1[0], c1[1], c2[0], c2[1]), stat(a)[1], stat(a)[2], len(a), stat(b)[1], stat(b)[2], len(b)))
    print("\nConditions tried: %d single, %d pairs. Expect some to look good by luck; only the hold-out counts." % (
        len(conds), len(pairs)))
    json.dump(rows, open(os.path.join(cd.ROOT, "card46_preconditions.json"), "w"))


if __name__ == "__main__":
    main()
