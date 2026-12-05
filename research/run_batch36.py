"""Strategy batch 36: buy after the short-sale circuit breaker (Rule 201) is triggered (Strategy Scout
run 1, slot 1, candidate S1-5; Jose, 5 Dec 2026: "ok test the next one while we wait").
Research only. RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN OF THIS BATCH.

Source (Reported, abstract, OFR working-paper page and snippets; full text not read here):
Barardehi, Bird, Karolyi and Ruchti (2025), "Are Short-Selling Restrictions Effective?", Management
Science 71(5) 3829-3851 (OFR Working Paper 23-08, 2023). SEC Rule 201 triggers when a stock falls 10%
or more from the previous day's close; short sales are then allowed only above the national best bid
for the rest of that day and the next. Comparing stocks just past the trigger with stocks just short
of it, triggered stocks show less short selling and higher returns, and the price effect does not
reverse (Reported). The paper gives no trading rule (not found). Everything below is our translation
(Judgment).

Power check run before these rules were written (counts only, no returns): 2,425 first touches of -10%
on the top-100 list (Nov 2021-2026, on 773 days) and 162 on the 13 stocks (2016-2026).

R201 (the gated line), top-100 no-hindsight list (ROOT/top100_by_day.json), 5-minute split-adjusted
     bars, LONG ONLY. Prior close = the previous trading day's last regular bar's close. A stock-day is
     skipped if its open / prior close is outside 0.6-1.6 (data and split guard). Trigger = the first
     bar from the 09:30 bar to the 15:00 bar (to the 12:00 bar on 1 p.m. early-close days) whose low
     <= 0.90 x prior close. Buy at the next bar's open; sell at the last regular bar's close. No stop.
     One trade per stock per day, 1/10 of the account each, at most 10 a day (taken in trigger-time
     order, ties alphabetically).
Costs: $0.0035 a share (0.35 minimum) + 1 cent slippage each side (also 2 cents), via ie.day_return.

Controls (written before the run):
 C8    the same rule with a -8% trigger (0.92 x prior close), all stocks that reach it (no hindsight:
       stocks that later reach -10% are included, entered at their -8% touch).
 Crand for each R201 trade, a random other member of the same day's list (seed 36) bought at the same
       bar's open and sold at the close, 1/10 each.
Travel: R201 on the 13 large Nasdaq stocks (AAPL MSFT AMZN GOOGL META NVDA TSLA AMD INTC GILD CMCSA CSCO
       AMGN; survivors) with 1-minute bars 2016-2026: trigger minute from 09:30 to 15:00, buy at the next
       minute's open, same sizing and exit.
Information (no gates): a stop at the day's low so far minus 1 cent (exit at the stop, or at a bar's
open if it opens below); intraday falls only (open above -10%); triggers before 12:00 versus after;
a -12% trigger; C8 on the 13 stocks.

Gates for R201, written before the run:
 G1  t >= 3 over Nov 2021-2026 at 1 cent (daily account returns, every list day counted).
 G2  2023-2026 positive with t >= 2.
 G3  beats BOTH controls (C8 and Crand) on total return and t (1 cent); positive at 2 cents.
 G4  the 13-stock travel line positive at 1 cent.
Decision rules:
 D1  Passing G1-G4: PROPOSED to Jose as a new stock shadow card (nothing more).
 D2  Positive at 1 cent but missing a gate: near miss, recorded, not proposed.
 D3  Not positive at 1 cent, or not above both controls: failed, kept with its cause.
 One idea in the tally.
"""
import collections
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as cm  # noqa: E402
import index_engine as ie  # noqa: E402
import run_stock_5min as rs  # noqa: E402

COMM = 0.0035
SLIPS = (0.01, 0.02)
SIZE, CAP = 0.1, 10
SEED = 36
NCAND = 8
STOCKS = ("AAPL", "MSFT", "AMZN", "GOOGL", "META", "NVDA", "TSLA", "AMD", "INTC", "GILD", "CMCSA", "CSCO", "AMGN")


def day_trades(bars, pc, last_k, level, stop=False, intraday_only=False):
    """One stock-day. bars: regular bars in time order; last_k: index of the last bar allowed to trigger.
    Returns (trigger index, entry, exit) or None."""
    if not pc or not 0.6 < bars[0][1] / pc < 1.6:
        return None
    if intraday_only and bars[0][1] <= level * pc:
        return None
    low = None
    for k in range(min(last_k, len(bars) - 2) + 1):
        b = bars[k]
        low = b[3] if low is None else min(low, b[3])
        if b[3] <= level * pc:
            e = bars[k + 1][1]
            x = bars[-1][4]
            if stop:
                sp = round(low - 0.01, 2)
                for nb in bars[k + 1:]:
                    if nb[1] <= sp:
                        x = nb[1]
                        break
                    if nb[3] <= sp:
                        x = sp
                        break
            return k, e, x
    return None


def cap_day(cands):
    """cands: [(trigger key, sym, entry, exit)] -> at most CAP trades of SIZE, in trigger order."""
    cands.sort(key=lambda t: (t[0], t[1]))
    return [(e, x, SIZE) for _k, _s, e, x in cands[:CAP]]


def show(name, res, alld):
    out = {}
    ntr = sum(len(v) for v in res.values())
    for slip in SLIPS:
        per = {d: ie.day_return(v, COMM, slip) for d, v in res.items()}
        daily = [per.get(d, 0.0) for d in alld]
        f = ie.stats(daily, alld)
        b = [d for d in alld if d.year >= 2023]
        sb = ie.stats([per.get(d, 0.0) for d in b], b)
        out[slip] = (f, sb)
        print("  %-50s %d c | days %4d trades %5d | total %+8.1f%% t %5.2f maxDD %5.1f%% | 2023+ %+7.1f%% t %5.2f"
              % (name, round(slip * 100), len(res), ntr, f["total_pct"], f["t"], f["max_dd_pct"],
                 sb["total_pct"], sb["t"]))
    return out


def regular_5min(iso, raw):
    bars = [b for b in raw if 0 <= rs.slot(iso, b) < 78]
    if not bars or rs.slot(iso, bars[0]) != 0:
        return None
    if len(bars) < (40 if cm.pdate(iso) in cm.EARLY else 70):
        return None
    return bars


def top100():
    top = json.load(open(os.path.join(ie.ROOT, "top100_by_day.json")))
    alld = sorted(cm.pdate(k) for k in top)
    syms = sorted({s for v in top.values() for s in v})
    variants = {"R201": (0.90, False, False), "C8": (0.92, False, False), "stop": (0.90, True, False),
                "intraday": (0.90, False, True), "m12": (0.88, False, False)}
    found = {k: collections.defaultdict(list) for k in variants}   # date -> [(key, sym, e, x)]
    slots_of = {}                                                    # (date, sym) -> trigger slot (R201)
    for s in syms:
        dd = rs.days_of(s)
        pc = None
        for iso in dd:
            bars = regular_5min(iso, dd[iso])
            if bars is None:
                continue
            d = cm.pdate(iso)
            if iso in top and s in top[iso]:
                last_k = 30 if d in cm.EARLY else 66
                last_k = max(k for k, b in enumerate(bars) if rs.slot(iso, b) <= last_k)
                for name, (lev, stp, intra) in variants.items():
                    t = day_trades(bars, pc, last_k, lev, stp, intra)
                    if t:
                        k, e, x = t
                        key = rs.slot(iso, bars[k])
                        found[name][d].append((key, s, e, x))
                        if name == "R201":
                            slots_of[(d, s)] = rs.slot(iso, bars[k + 1])
            pc = bars[-1][4]
    res = {name: {d: cap_day(list(v)) for d, v in f.items()} for name, f in found.items()}
    # entries actually taken by R201 (after the cap), for the random control
    taken = []
    for d, v in found["R201"].items():
        for key, s, _e, _x in sorted(v, key=lambda t: (t[0], t[1]))[:CAP]:
            taken.append((d, s, slots_of[(d, s)], key))
    rng = random.Random(SEED)
    requests = collections.defaultdict(list)     # sym -> [(trade index, rank, date, slot)]
    for i, (d, s, sl, _key) in enumerate(sorted(taken)):
        others = [m for m in top[d.isoformat()] if m != s]
        rng.shuffle(others)
        for rank, m in enumerate(others[:NCAND]):
            requests[m].append((i, rank, d, sl))
    answers = collections.defaultdict(dict)      # trade index -> {rank: (e, x)}
    for m, reqs in requests.items():
        dd = rs.days_of(m)
        for i, rank, d, sl in reqs:
            iso = d.isoformat()
            if iso not in dd:
                continue
            bars = regular_5min(iso, dd[iso])
            if bars is None:
                continue
            at = [b for b in bars if rs.slot(iso, b) == sl]
            if at:
                answers[i][rank] = (at[0][1], bars[-1][4])
    crand = collections.defaultdict(list)
    for i, (d, s, sl, key) in enumerate(sorted(taken)):
        a = answers.get(i, {})
        if a:
            e, x = a[min(a)]
            crand[d].append((e, x, SIZE))
    res["Crand"] = dict(crand)
    early, late = collections.defaultdict(list), collections.defaultdict(list)
    for d, v in found["R201"].items():
        for key, s, e, x in sorted(v, key=lambda t: (t[0], t[1]))[:CAP]:
            (early if key < 30 else late)[d].append((e, x, SIZE))
    res["before12"], res["after12"] = dict(early), dict(late)
    return res, alld


def stocks13(qdays):
    found = {"R201": collections.defaultdict(list), "C8": collections.defaultdict(list)}
    for s in STOCKS:
        days, _ = ie.load(s)
        pc = None
        for d, bars in days:
            end = cm.ts_at(d, "12:01" if d in cm.EARLY else "15:01")
            last_k = max(k for k, b in enumerate(bars) if b[0] < end)
            for name, lev in (("R201", 0.90), ("C8", 0.92)):
                t = day_trades(bars, pc, last_k, lev)
                if t:
                    k, e, x = t
                    found[name][d].append((bars[k][0], s, e, x))
            pc = bars[-1][4]
    return {name: {d: cap_day(list(v)) for d, v in f.items()} for name, f in found.items()}


def main():
    res, alld = top100()
    print("\n==== top-100 list, 5-minute, %s to %s, %d days" % (alld[0], alld[-1], len(alld)))
    main_ = show("R201 buy after a -10% touch, sell at the close", res["R201"], alld)
    c8 = show("  control C8: same at -8%", res["C8"], alld)
    cr = show("  control Crand: random member, same bar", res["Crand"], alld)
    show("  info: stop at the day's low - 1 cent", res["stop"], alld)
    show("  info: intraday falls only (open above -10%)", res["intraday"], alld)
    show("  info: triggers before 12:00", res["before12"], alld)
    show("  info: triggers 12:00 and later", res["after12"], alld)
    show("  info: -12% trigger", res["m12"], alld)
    qdays = [d for d, _ in ie.load("QQQ")[0]]
    r13 = stocks13(qdays)
    print("\n==== 13 stocks, 1-minute, %s to %s" % (qdays[0], qdays[-1]))
    trav = show("R201 on the 13 stocks (travel)", r13["R201"], qdays)
    show("  info: C8 on the 13 stocks", r13["C8"], qdays)
    f, b = main_[0.01]
    g1 = f["t"] >= 3
    g2 = b["total_pct"] > 0 and b["t"] >= 2
    g3 = all(f["total_pct"] > c[0.01][0]["total_pct"] and f["t"] > c[0.01][0]["t"] for c in (c8, cr)) \
        and main_[0.02][0]["total_pct"] > 0
    g4 = trav[0.01][0]["total_pct"] > 0
    if g1 and g2 and g3 and g4:
        v = "D1 PASS: propose to Jose as a new stock shadow card"
    elif f["total_pct"] <= 0 or any(f["total_pct"] <= c[0.01][0]["total_pct"] for c in (c8, cr)):
        v = "D3 FAIL"
    else:
        v = "D2 near miss: recorded, not proposed"
    print("\n==== gates\n  R201: G1 %s | G2 %s | G3 %s | G4 %s -> %s"
          % tuple(["pass" if g else "FAIL" for g in (g1, g2, g3, g4)] + [v]))


if __name__ == "__main__":
    main()
