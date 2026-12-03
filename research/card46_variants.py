"""Card 46 variants and a walk-forward "self-learning" selector, QQQ 1-minute SIP bars.

Asked by Jose on 3 Dec 2026: can Card 46 be adjusted so that a confirmation known BEFORE the
entry (like Card 2 agreeing) improves it? The running Card 46 shadow test is NOT changed:
these are research variants only.

Rules fixed before the run (pre-registered):
- Training years 2016-2022. Hold-out 2023-01-01 to 2026-12-02: never used to pick anything.
- Costs: 1 cent slippage each side + $0.0035 a share (minimum $0.35). Sizing: risk 1% of equity
  at the stop, at most 4x (Card 46's sizing). Daily account returns, no trade = 0.
- Every filter uses only bars that have CLOSED before the entry. No look-ahead.
- Selection metric: t-statistic of daily returns over the training years, at least 100 trades.
- Walk-forward selector ("self-learning"): for each year 2019-2026, pick the variant with the best
  t over ALL earlier years (at least 60 trades), trade it blind for that year, repeat.

Variant grid (1,080 variants):
  stretch multiplier   0.5, 0.75, 1.0, 1.25, 1.5    (bands = open +/- multiplier x stretch)
  entry window ends    10:00, 10:30, 11:00
  armed on             narrow (NR4/NR7/inside, the card), NR7 only, every day
  entry                touch   = buy-stop at the band (the card)
                       close   = a minute CLOSES beyond the band, enter at the next minute's open
                       vwap    = close, and that close is on the same side of VWAP
                       noise   = close, and beyond Card 2's noise band at that minute
                       gap     = close, and the day opened in the same direction (gap up for longs)
                       card2   = a band was touched, then Card 2's own check (10:00, 10:30, ...)
                                 says the same side: enter at the next minute's open
  stop                 band (the other band, the card) or open (today's open: half the distance)
  trail                1R behind the best price once 1R up (the card), or none
Exit: stop, trail, or 15:59.
"""
import json
import math
import multiprocessing as mp
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import compare_desk as cd  # noqa: E402
import desk_index as di  # noqa: E402

SPLIT = "2023-01-01"
COSTS = {"slip": 0.01, "comm": 0.0035, "min": 0.35, "equity": 100000.0}
STRETCH = (0.5, 0.75, 1.0, 1.25, 1.5)
WINDOW = (30, 60, 90)            # bars after 09:30: 10:00, 10:30, 11:00
ARMED = ("narrow", "nr7", "all")
ENTRY = ("touch", "close", "vwap", "noise", "gap", "card2")
STOP = ("band", "open")
TRAIL = (True, False)
BASE = (1.0, 60, "narrow", "touch", "band", True)
DAYS = []


def build():
    series = cd.load_series()
    hist = []
    out = []
    for i, day in enumerate(series.days):
        bars = di.session_bars(series.minute_bars_for(day), day)
        if len(bars) < (150 if di.is_early_close(day) else 300):
            continue
        iso = day.isoformat()
        prev = [k for k in series.dkeys if k < iso]
        if len(prev) >= 12 and len(hist) >= 14:
            dp = [series.daily[k] for k in prev[-12:]]
            ok, why = di.armed(dp)
            stretch = sum(min(r["h"] - r["o"], r["o"] - r["l"]) for r in dp[-10:]) / 10
            pc = series.daily[prev[-1]]["c"] - (series.daily.get(iso) or {}).get("div", 0.0)
            o = bars[0]["o"]
            sig = di.sigma_from(hist, 14, 10)
            vw = di.vwap_line(bars)
            flat = di.core.ts_at(day, "12:59" if di.is_early_close(day) else "15:59")
            last = len(bars) - 1
            while last > 0 and bars[last]["t"] >= flat:
                last -= 1
            up_a, lo_a = max(o, pc), min(o, pc)
            ub = [up_a * (1 + sig[k + 1]) if (k + 1) in sig else None for k in range(len(bars))]
            lb = [lo_a * (1 - sig[k + 1]) if (k + 1) in sig else None for k in range(len(bars))]
            out.append({"d": iso, "O": [b["o"] for b in bars], "H": [b["h"] for b in bars],
                        "L": [b["l"] for b in bars], "C": [b["c"] for b in bars], "vw": vw,
                        "ub": ub, "lb": lb, "last": last, "stretch": stretch, "open": o,
                        "narrow": ok, "nr7": "NR7" in (why or []), "gap": (o > pc) - (o < pc)})
        hist.append(di.moves(bars))
        hist = hist[-30:]
    return out


def card2_pos(d, k):
    c, ub, lb, v = d["C"][k], d["ub"][k], d["lb"][k], d["vw"][k]
    if ub is None:
        return 0
    return 1 if (c > ub and c > v) else (-1 if (c < lb and c < v) else 0)


def walk(d, k0, side, entry, stop, trail, same_minute):
    O, H, L, C = d["O"], d["H"], d["L"], d["C"]
    r0 = abs(entry - stop)
    best = entry
    for i in range(k0, d["last"] + 1):
        if i > k0 or not same_minute:
            if (side > 0 and O[i] <= stop) or (side < 0 and O[i] >= stop):
                return O[i]
        if (side > 0 and L[i] <= stop) or (side < 0 and H[i] >= stop):
            return stop
        if trail:
            if side > 0:
                best = max(best, H[i])
                if best - entry >= r0:
                    stop = max(stop, best - r0)
            else:
                best = min(best, L[i])
                if entry - best >= r0:
                    stop = min(stop, best + r0)
    return C[d["last"]]


def sim(d, v):
    mult, win, armed, entry_mode, stop_mode, trail = v
    if armed == "narrow" and not d["narrow"]:
        return None
    if armed == "nr7" and not d["nr7"]:
        return None
    s = d["stretch"] * mult
    if s <= 0:
        return None
    o = d["open"]
    up, dn = o + s, o - s
    H, L, C, O = d["H"], d["L"], d["C"], d["O"]
    side = k_entry = px = None
    same_minute = False
    if entry_mode == "touch":
        for k in range(min(win, len(H))):
            hu, hd = H[k] >= up, L[k] <= dn
            if hu and hd:
                return None
            if hu or hd:
                side = 1 if hu else -1
                px = max(up, O[k]) if side > 0 else min(dn, O[k])
                k_entry, same_minute = k, True
                break
    elif entry_mode == "card2":
        touched = 0
        for k in range(min(win, len(H) - 1)):
            if not touched:
                hu, hd = H[k] >= up, L[k] <= dn
                if hu and hd:
                    return None
                touched = 1 if hu else (-1 if hd else 0)
            m = k + 1
            if touched and m >= 30 and m % 30 == 0 and card2_pos(d, k) == touched:
                side, k_entry, px = touched, k + 1, O[k + 1]
                break
    else:
        for k in range(min(win, len(H) - 1)):
            cu, cd_ = C[k] > up, C[k] < dn
            if not (cu or cd_):
                continue
            sd = 1 if cu else -1
            if entry_mode == "vwap" and not ((C[k] > d["vw"][k]) if sd > 0 else (C[k] < d["vw"][k])):
                return None
            if entry_mode == "noise":
                b = d["ub"][k] if sd > 0 else d["lb"][k]
                if b is None or not ((C[k] > b) if sd > 0 else (C[k] < b)):
                    return None
            if entry_mode == "gap" and d["gap"] != sd:
                return None
            side, k_entry, px = sd, k + 1, O[k + 1]
            break
    if side is None:
        return None
    stop = (dn if side > 0 else up) if stop_mode == "band" else o
    if (side > 0 and px <= stop) or (side < 0 and px >= stop):
        return None
    x = walk(d, k_entry, side, px, stop, trail, same_minute)
    e, xx = px + side * COSTS["slip"], x - side * COSTS["slip"]
    eq = COSTS["equity"]
    shares = min(4.0 * eq / e, 0.01 * eq / abs(px - stop))
    pnl = side * (xx - e) * shares - 2 * max(COSTS["min"], COSTS["comm"] * shares)
    return pnl / eq


def run_variant(v):
    rets = []
    for d in DAYS:
        r = sim(d, v)
        rets.append(r)
    return v, rets


def tstat(xs):
    n = len(xs)
    if n < 2:
        return 0.0
    m = sum(xs) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1)) or 1e-12
    return m / (sd / math.sqrt(n))


def block(dates, rets, lo=None, hi=None):
    sel = [(d, r) for d, r in zip(dates, rets) if (lo is None or d >= lo) and (hi is None or d < hi)]
    daily = [0.0 if r is None else r for _, r in sel]
    tr = [r for _, r in sel if r is not None]
    eq = pk = 1.0
    mdd = 0.0
    for r in daily:
        eq *= 1 + r
        pk = max(pk, eq)
        mdd = max(mdd, 1 - eq / pk)
    return {"trades": len(tr), "win": round(100.0 * sum(1 for r in tr if r > 0) / len(tr), 1) if tr else 0,
            "avg_pct": round(100 * sum(tr) / len(tr), 3) if tr else 0, "total_pct": round((eq - 1) * 100, 1),
            "t": round(tstat(daily), 2), "max_dd_pct": round(mdd * 100, 1)}


def name(v):
    return "x%.2f win%s %s %s stop=%s %s" % (v[0], {30: "10:00", 60: "10:30", 90: "11:00"}[v[1]], v[2], v[3], v[4],
                                            "trail" if v[5] else "no-trail")


def main():
    global DAYS
    DAYS = build()
    dates = [d["d"] for d in DAYS]
    grid = [(a, b, c, e, f, g) for a in STRETCH for b in WINDOW for c in ARMED for e in ENTRY for f in STOP for g in TRAIL]
    print("days", len(DAYS), "variants", len(grid), flush=True)
    with mp.Pool(4) as pool:
        results = dict(pool.map(run_variant, grid, chunksize=8))
    rows = []
    for v, rets in results.items():
        tr = block(dates, rets, None, SPLIT)
        ho = block(dates, rets, SPLIT, None)
        rows.append((v, tr, ho))
    base = [r for r in rows if r[0] == BASE][0]
    print("\nBASE (Card 46 as it runs): train %s | HOLD-OUT %s" % (base[1], base[2]))
    ok = [r for r in rows if r[1]["trades"] >= 100]
    ok.sort(key=lambda r: -r[1]["t"])
    print("\nTop 15 by TRAINING t (2016-2022), with their untouched HOLD-OUT (2023-2026):")
    for v, tr, ho in ok[:15]:
        print("  %-52s train t %5.2f win %4.1f%% avg %+.3f%% n %4d | hold-out t %5.2f win %4.1f%% avg %+.3f%% n %4d total %+.1f%%"
              % (name(v), tr["t"], tr["win"], tr["avg_pct"], tr["trades"], ho["t"], ho["win"], ho["avg_pct"],
                 ho["trades"], ho["total_pct"]))
    # by entry mode, everything else as the card
    print("\nOne change at a time from the card (entry mode), train | hold-out:")
    for e in ENTRY:
        v = (1.0, 60, "narrow", e, "band", True)
        r = [x for x in rows if x[0] == v][0]
        print("  %-8s train t %5.2f win %4.1f%% avg %+.3f%% n %4d | hold-out t %5.2f win %4.1f%% avg %+.3f%% n %4d"
              % (e, r[1]["t"], r[1]["win"], r[1]["avg_pct"], r[1]["trades"], r[2]["t"], r[2]["win"],
                 r[2]["avg_pct"], r[2]["trades"]))
    # walk-forward selector
    wf_dates, wf_rets, picks = [], [], []
    for y in range(2019, 2027):
        lo, hi = "%d-01-01" % y, "%d-01-01" % (y + 1)
        best, best_t = None, -1e9
        for v, rets in results.items():
            b = block(dates, rets, None, lo)
            if b["trades"] >= 60 and b["t"] > best_t:
                best, best_t = v, b["t"]
        picks.append((y, name(best), round(best_t, 2)))
        for d, r in zip(dates, results[best]):
            if lo <= d < hi:
                wf_dates.append(d)
                wf_rets.append(r)
    print("\nWalk-forward 'self-learning' selector: each January it picks the best variant on all earlier years")
    for p in picks:
        print("  %d uses %s (t %.2f on earlier years)" % p)
    print("  RESULT 2019-2026: %s" % block(wf_dates, wf_rets))
    print("  BASE   2019-2026: %s" % block(dates, results[BASE], "2019-01-01", None))
    print("  WF     hold-out 2023-2026: %s" % block(wf_dates, wf_rets, SPLIT, None))
    print("  BASE   hold-out 2023-2026: %s" % base[2])
    n_pos = sum(1 for r in rows if r[1]["trades"] >= 100 and r[2]["t"] >= 2)
    print("\nVariants with >=100 training trades: %d. Of them, hold-out t >= 2: %d (luck alone gives about %d)."
          % (len(ok), n_pos, round(len(ok) * 0.023)))
    out = os.path.join(cd.ROOT, "card46_variants.json")
    json.dump([{"variant": name(v), "train": tr, "holdout": ho} for v, tr, ho in rows], open(out, "w"))
    print("all variants: %s" % out)


if __name__ == "__main__":
    main()
