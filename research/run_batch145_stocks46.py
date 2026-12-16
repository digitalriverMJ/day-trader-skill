"""Batch 145: CAN CARD 46/46C ON NASDAQ STOCKS BE ADJUSTED TOWARD $200 A DAY? (stocks desk, research only)

Jose, Wed 16 Dec 2026 ~14:07 ET (passed on by the Trading Desk session): "The test is we need to be banking $200 a
day. So either you start looking for new strategies to make it work, or start perfecting the strategy we have now
mathematically, start adjusting and see what works." In batch 143's preliminary run (77 of 112 Sample A files) Card
46/46C at +$400 was the only card on stocks near a pass. This batch tries a SMALL fixed grid of adjustments, chooses
one on the early years only and tests it once on the later years (walk-forward). Research only: no orders, no account
or broker calls, no downloads (it reads batch 143's files). Nothing here changes trader-desk/ or a live card.
THESE RULES, THE GRID, THE CHOICE RULE AND THE PASS CRITERIA WERE WRITTEN AND COMMITTED BEFORE THE FIRST RUN, and
before batch 143's full (non-preliminary) results were seen. Later changes are labelled AMENDMENTS.

BASE: Card 46/46C exactly as batch 143 (research/run_batch143_stocks.py: data, stock-days, prep_day, engine with no
daily limit and re-entry after any exit, $100 risk at the other band, flat 15:54, costs $0.0035 a share (min $0.35)
+ 1 cent a side). Sample A = batch 143 Sample A (the 10 biggest Nasdaq-100 stocks of each year).
THE GRID (3 x 2 x 2 x 2 = 24 variants):
  take    P200 / P400 / PNONE (sim modes of research/run_batch108.py: +$200 per line, +$400 per line, no take; the
          +$200 arm, lock +$100 and 0.5% trail run below every take). (P100 was worse than P400 for every card in
          batch 143's preliminary run and is not repeated.)
  window  10:30 (the card) / 10:00 (band touches only on bars starting before 10:00).
  side    both / long only (an engine run with only the long touches).
  stocks  ALL (the year's 10) / BEST5: from 2017 on, the 5 of the year's 10 with the highest Card 46 $ (this variant,
          2x costs) over the earlier years 2016..year-1 in which they were in the list (no record = $0; ties by
          symbol); 2016 uses ALL (no earlier record). No future data is used.
THE DESK DAY (what Jose would bank): every stock of the day traded by the variant together, one account, minute by
  minute: a new entry is refused when today's realised loss so far (trades closed at or before that minute, at 2x
  costs) + $100 > $750 (the desk's daily limit). Day $ = the sum of the taken trades, at 2x costs.
CHOICE (dev years only): the variant with the highest average desk-day $ over 2016-2021 (every trading day, no trade
  = $0), at 2x costs. Ties by the grid order above.
TEST (once, on the chosen variant): check 2022-2023 and hold-out 2024-2026, at 2x costs.
  T1 hold-out average desk day > 0;   T2 check average desk day > 0;   T3 hold-out per-trade t >= 2 (at 1x costs);
  T4 moving block bootstrap of the hold-out desk days (blocks of 20, 2,000 draws, seed 145): share > 0 >= 0.90.
  PASSES = T1..T4. A pass is a candidate for a SHADOW on paper, never live, and only with Jose's and Major's words.
THE $200 GOAL (reported, not a gate): per variant and period, the share of desk days >= +$200, the average, the worst
  day and the 5th percentile; and for the chosen variant the risk per trade that would make its hold-out average
  $200 a day if everything scaled linearly (Judgment: it does not, fills and the $750 limit change; shown only to say
  how far away the goal is).
ALL 24 variants are printed for every period, chosen or not. Output to reports/batch145_stocks46.md (outside git).
Usage: B143_DATA=<scratchpad>/b143 python3 -I research/run_batch145_stocks46.py

AMENDMENTS: none.
"""
import os
import random
import statistics as st
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import run_batch143_stocks as b143  # noqa: E402

SEED = 145
TAKES = ("P200", "P400", "PNONE")
WINDOWS = ("1030", "1000")
SIDES = ("both", "long")
STOCKS = ("ALL", "BEST5")
DEV = ("2016-01-01", "2021-12-31")
CHECK = ("2022-01-01", "2023-12-31")
HOLD = ("2024-01-01", "2099-12-31")
LIMIT, RISK = 750.0, 100.0
REPORT = os.path.join(REPO, "reports", "batch145_stocks46.md")


def collect():
    """Trades of every (take, window, side) on every Sample A stock-day, with entry and exit minutes."""
    b143._imports()
    sim = b143.engine()
    card = b143.card_of("c46")
    card["sym"] = "QQQ"
    out = []
    nsd = 0
    for sym, sess, daily, want in b143.iter_sample("A"):
        for d, D in b143.stock_days(sym, sess, daily, want):
            nsd += 1
            allev = list(D["ev"].get("orb") or [])
            B = D["B"]
            for win in WINDOWS:
                ev = allev if win == "1030" else [x for x in allev if B[x[0]]["m"] < 600]
                for side in SIDES:
                    D["ev"]["orb"] = ev if side == "both" else [x for x in ev if x[1] > 0]
                    for tk in TAKES:
                        lg = []
                        sim([card], b143.fs.no_gate, [D], tk, lg)
                        for x in lg:
                            out.append({"d": d.isoformat(), "s": sym, "y": d.year, "tk": tk, "win": win,
                                        "side_m": side, "em": B[x["e"]]["m"], "xm": B[x["j"]]["m"], "side": x["side"],
                                        "P": x["P"], "q": x["q"], "x": x["x"], "g": x["pnl"]})
            D["ev"]["orb"] = allev
    return out, nsd


def net(t, mult):
    return t["g"] - b143.cost(t["q"], t["P"], t["x"], mult)


def best5(trs, year_list):
    """{year: set of symbols} for BEST5 (2016 = all)."""
    out = {}
    for y, names in sorted(year_list.items()):
        if y == 2016:
            out[y] = set(names)
            continue
        score = {s: 0.0 for s in names}
        for t in trs:
            if t["y"] < y and t["s"] in score:
                score[t["s"]] += net(t, 2.0)
        out[y] = set(sorted(names, key=lambda s: (-score[s], s))[:5])
    return out


def desk_days(trs, cal):
    """{date: $} with the $750 limit applied in entry order across the day's stocks (2x costs)."""
    byd = {}
    for t in trs:
        byd.setdefault(t["d"], []).append(t)
    out, taken = {}, []
    for d in cal:
        xs = sorted(byd.get(d, []), key=lambda t: (t["em"], t["s"]))
        tot = 0.0
        closed = []
        for t in xs:
            lost = -sum(net(c, 2.0) for c in closed if c["xm"] <= t["em"])
            if max(0.0, lost) + RISK > LIMIT:
                continue
            closed.append(t)
            taken.append(t)
            tot += net(t, 2.0)
        out[d] = tot
    return out, taken


def tstat(xs):
    if len(xs) < 2:
        return 0.0
    sd = st.stdev(xs)
    return (sum(xs) / len(xs)) / (sd / len(xs) ** 0.5) if sd else 0.0


def boot(vals, rng, block=20, n=2000):
    N = len(vals)
    if not N:
        return float("nan")
    b = min(block, N)
    nb = -(-N // b)
    pos = 0
    for _ in range(n):
        tot = 0.0
        for _k in range(nb):
            s0 = rng.randrange(0, N - b + 1)
            tot += sum(vals[s0:s0 + b])
        pos += tot > 0
    return pos / float(n)


def per(days, taken, lo, hi):
    ds = [v for d, v in days.items() if lo <= d <= hi]
    tr = [net(t, 1.0) for t in taken if lo <= t["d"] <= hi]
    n = len(ds) or 1
    return {"days": len(ds), "avg": sum(ds) / n, "hit": sum(1 for v in ds if v >= 200) / float(n),
            "worst": min(ds) if ds else 0.0, "p5": sorted(ds)[len(ds) // 20] if ds else 0.0, "n": len(tr),
            "t": tstat(tr), "vals": ds}


def main():
    trs, nsd = collect()
    cal = [d.isoformat() for d in b143.trading_calendar() if b143.START <= d <= b143.END]
    years = b143.TOP10
    L = ["# Batch 145: Card 46/46C on Nasdaq stocks, adjusted toward $200 a day (walk-forward)", "",
         "Research only. Pre-registered in research/run_batch145_stocks46.py. Sample A stock-days %d. Desk day = all the "
         "day's stocks in one account, $750 limit, 2x costs." % nsd, "",
         "| variant | dev avg $/day | dev >=200 | check avg | check >=200 | hold avg | hold >=200 | hold worst | "
         "hold t (1x) | trades dev/check/hold |", "|---|---|---|---|---|---|---|---|---|---|"]
    res = {}
    for tk in TAKES:
        for win in WINDOWS:
            for side in SIDES:
                base = [t for t in trs if t["tk"] == tk and t["win"] == win and t["side_m"] == side]
                for stk in STOCKS:
                    if stk == "ALL":
                        sel = base
                    else:
                        b5 = best5(base, years)
                        sel = [t for t in base if t["s"] in b5[t["y"]]]
                    days, taken = desk_days(sel, cal)
                    first = min(days) if days else None
                    days = {d: v for d, v in days.items() if first and d >= min(t["d"] for t in sel or [{"d": d}])}
                    key = (tk, win, side, stk)
                    r = {"dev": per(days, taken, *DEV), "check": per(days, taken, *CHECK),
                         "hold": per(days, taken, *HOLD)}
                    res[key] = r
                    L.append("| %s | %+.1f | %.1f%% | %+.1f | %.1f%% | %+.1f | %.1f%% | %+.0f | %.2f | %d/%d/%d |" % (
                        " ".join(key), r["dev"]["avg"], 100 * r["dev"]["hit"], r["check"]["avg"],
                        100 * r["check"]["hit"], r["hold"]["avg"], 100 * r["hold"]["hit"], r["hold"]["worst"],
                        r["hold"]["t"], r["dev"]["n"], r["check"]["n"], r["hold"]["n"]))
    order = [(tk, w, s, k) for tk in TAKES for w in WINDOWS for s in SIDES for k in STOCKS]
    chosen = max(order, key=lambda k: (res[k]["dev"]["avg"], -order.index(k)))
    r = res[chosen]
    b = boot(r["hold"]["vals"], random.Random(SEED))
    T = {"T1": r["hold"]["avg"] > 0, "T2": r["check"]["avg"] > 0, "T3": r["hold"]["t"] >= 2, "T4": b >= 0.90}
    L += ["", "CHOSEN on dev 2016-2021 only (Verified): %s, dev avg %+.1f a day" % (" ".join(chosen), r["dev"]["avg"]),
          "Test: check avg %+.1f a day; hold-out avg %+.1f a day, %.1f%% of days >= +$200, worst %+.0f, 5th pct %+.0f, "
          "trade t %.2f, bootstrap %.3f" % (r["check"]["avg"], r["hold"]["avg"], 100 * r["hold"]["hit"],
                                            r["hold"]["worst"], r["hold"]["p5"], r["hold"]["t"], b),
          "Gates: %s -> %s" % (" ".join("%s %s" % (k, "Y" if v else "n") for k, v in T.items()),
                               "PASSES (shadow candidate only)" if all(T.values()) else "FAILS")]
    if r["hold"]["avg"] > 0:
        L.append("Judgment: linear scaling to $200 a day would need about $%.0f risk a trade (not a proposal; fills "
                 "and the $750 limit do not scale)." % (RISK * 200.0 / r["hold"]["avg"]))
    else:
        L.append("Judgment: the chosen variant does not make money in the hold-out, so no risk level reaches $200 a day.")
    os.makedirs(os.path.dirname(REPORT), exist_ok=True)
    with open(REPORT, "w") as f:
        f.write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
