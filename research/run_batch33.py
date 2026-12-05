"""Strategy batch 33: Brian Shannon's anchored VWAP after an earnings gap, Nasdaq stocks, LONG ONLY
(Jose, 5 Dec 2026: "ok test 4 and 5 next"; test 4 of the report "Classic traders and their indicators",
its rule #26). Research only. RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN OF THIS BATCH.

Source (Reported, from search summaries; Shannon's book and site could not be read here): an anchored
VWAP is the volume-weighted average price counted from a chosen event (here the opening print of an
earnings gap) instead of from today's open. Shannon buys pullbacks to it while price holds above it and
the short trend (his 5-day average) is up. Every number below is Judgment.

Universe and data: the NO-HINDSIGHT list (the 100 most-traded Nasdaq stocks known each morning,
top100_by_day.json, Nov 2021 - Dec 2026), split-adjusted 5-minute bars (s5/), earnings = an 8-K with
Item 2.02 on SEC EDGAR (sec/earnings.json): filed after 16:00 -> the next session reacts, before 09:30
-> that session, during the session -> skipped (as run_earnings_orb).

Anchor: an earnings reaction day E whose 09:30 open is at least +3% above the previous close (a gap UP;
the stock rule is long only). The anchored VWAP starts with E's 09:30 bar: sum of typical price
((high + low + close) / 3) x volume over sum of volume, every 5-minute bar from there on.
Trade days: the 20 sessions after E (E+1 .. E+20; the latest qualifying anchor if two overlap), only
when that morning the stock is on the list and yesterday's close is above the average of the last 5
closes (Shannon's 5-day average).
A1 (the rule): a "pullback bar" is a 5-minute bar from the 09:35 bar to the bar closing at 15:00 whose
    low comes within 0.2% of the anchored VWAP (low <= AVWAP x 1.002) while it CLOSES above the anchored
    VWAP and above today's session VWAP (both counted through that bar). A buy stop then sits 1 cent above
    that bar's high for the next 3 bars; it fills at the stop, or at a bar's open if the bar opens above
    it. A newer pullback bar replaces the order; a close below the anchored VWAP cancels it. Stop: 1 cent
    under the pullback bar's low (the last higher low). A bar that opens below the stop exits at its
    open; one trading down to it exits at the stop (on the entry bar too: we cannot see the order inside
    a 5-minute bar, so the stop is assumed hit). Else out at the last bar's close. One trade per stock
    per day.
Controls (A1 must beat both):
 C1 the same rule anchored on gaps of +3% or more that were NOT earnings days, same stocks and list.
 C2 buy at the 10:00 bar's open on the same stock-days A1 traded, sell at the close (no stop): does the
    pullback entry add anything beyond picking post-earnings days?
Information: C3 buy at 10:00 on every eligible window day (the post-earnings drift itself); A1 in days
    1-5 vs 6-20 after the gap; gaps of 5%+; the average R (R = entry - stop).
Travel (G4): the same rule on the 13 large Nasdaq stocks with 1-minute bars 2016-2026 (qqq/, raw prices,
    put into 5-minute bars; earnings from sec/earnings_ndx.json; windows that cross a share split are
    skipped). These 13 were picked with hindsight, so this is only a travel check.
Each day's result = equal-weight average of that day's trades (1x the account, split evenly); days
without a trade count as 0. Costs: $0.0035 a share + 1 cent slippage each side (also 2 cents).

Gates for A1, written before the run:
 G1  t >= 3 on daily account returns, Nov 2021 - Dec 2026, 1 cent.
 G2  2023-2026 positive with t >= 2.
 G3  a higher average net return per trade AND a higher daily t than C1 and than C2 (1 cent); still
     positive at 2 cents.
 G4  positive on the 13-stock travel set (1 cent).
Power: if A1 has fewer than 150 trades, it is recorded as underpowered, with no verdict.
Decision rules:
 D1  A1 passes G1-G4: propose to Jose a new long-only stock card (shadow first).
 D2  A1 positive at 1 cent but missing a gate: near miss, recorded, not proposed.
 D3  A1 not positive at 1 cent, or below either control per trade: failed, kept with its cause.
 Counts as one idea in the tally.

POST-HOC NOTE (written after the first run; no rule changed): control C2 is NOT a valid control. Its
stock-days are the days on which A1 triggered, and A1 often triggers after 10:00, so choosing them uses
price action from later in the day (hindsight). Its large result cannot be traded. C3 (every eligible
window day, bought at 10:00) is the clean baseline.
"""
import collections
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as cm  # noqa: E402
import index_engine as ie  # noqa: E402
import run_earnings_orb as eo  # noqa: E402
import run_stock_5min as rs  # noqa: E402

ROOT = rs.ROOT
COMM = 0.0035
GAP, NEAR, WAIT, LAST_SIG, WINDOW = 0.03, 0.002, 3, 65, 20
TRAVEL = ["AAPL", "AMD", "AMGN", "AMZN", "CMCSA", "CSCO", "GILD", "GOOGL", "INTC", "META", "MSFT", "NVDA", "TSLA"]


def net(e, x, slip):
    return (x - slip) / (e + slip) - 1 - 2 * COMM / e


def tstat(xs):
    n = len(xs)
    if n < 3:
        return 0.0
    m = sum(xs) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1))
    return m / (sd / math.sqrt(n)) if sd else 0.0


def avwap_trade(d, bars, pv0, v0):
    """One stock-day. pv0, v0: anchored sums before today. Returns (entry, exit, stop, how, bar) or None."""
    spv = sv = 0.0
    apv, av = pv0, v0
    pend = None                     # [buy stop, protective stop, last bar it may fill]
    n = len(bars)
    for k in range(n):
        o, h, lo, c, v = bars[k][1], bars[k][2], bars[k][3], bars[k][4], bars[k][5]
        if pend is not None:
            if k > pend[2]:
                pend = None
            elif h >= pend[0]:
                entry, stop = max(pend[0], o), pend[1]
                if entry <= stop:
                    return None
                for j in range(k, n):
                    if j > k and bars[j][1] <= stop:
                        return entry, bars[j][1], stop, "gap", k
                    if bars[j][3] <= stop:
                        return entry, stop, stop, "stop", k
                return entry, bars[-1][4], stop, "close", k
        tp = (h + lo + c) / 3.0
        spv += tp * v
        sv += v
        apv += tp * v
        av += v
        if sv <= 0 or av <= 0:
            continue
        svw, avw = spv / sv, apv / av
        if pend is not None and c < avw:
            pend = None
        s = rs.slot(d, bars[k])
        if 1 <= s <= LAST_SIG and k + 1 < n and lo <= avw * (1 + NEAR) and c > avw and c > svw:
            pend = [h + 0.01, lo - 0.01, k + WAIT]
    return None


def ten_oclock(d, bars):
    b = next((x for x in bars if rs.slot(d, x) == 6), None)
    return (b[1], bars[-1][4]) if b else None


def scan(days, edays, member_ok, split_idx=()):
    """days: OrderedDict iso date -> 5-minute bars. Returns {line: [(date, entry, exit, stop, how, offset)]}."""
    keys = list(days)
    n = len(keys)
    closes = [days[k][-1][4] for k in keys]
    pv = [sum((b[2] + b[3] + b[4]) / 3.0 * b[5] for b in days[k]) for k in keys]
    vv = [sum(b[5] for b in days[k]) for k in keys]
    gap = [None] * n
    for i in range(1, n):
        b0 = days[keys[i]][0]
        if rs.slot(keys[i], b0) == 0 and closes[i - 1] > 0:
            gap[i] = b0[1] / closes[i - 1] - 1
    out = {"A1": [], "C1": [], "C2": [], "C3": [], "events": 0, "c1_events": 0}
    for kind in ("earn", "other"):
        idx = [i for i in range(1, n) if gap[i] is not None and gap[i] >= GAP and ((keys[i] in edays) == (kind == "earn"))]
        out["events" if kind == "earn" else "c1_events"] += len(idx)
        last_a = {}
        for a in idx:
            for t in range(a + 1, min(n, a + WINDOW + 1)):
                last_a[t] = a
        for t, a in sorted(last_a.items()):
            d = keys[t]
            if t < 6 or not member_ok(d):
                continue
            if any(a - 5 <= s <= t for s in split_idx):
                continue
            if not closes[t - 1] > sum(closes[t - 5:t]) / 5.0:
                continue
            bars = days[d]
            if len(bars) < 40 or rs.slot(d, bars[0]) != 0:
                continue
            x = avwap_trade(d, bars, sum(pv[a:t]), sum(vv[a:t]))
            if kind == "earn":
                ten = ten_oclock(d, bars)
                if ten:
                    out["C3"].append((d, ten[0], ten[1], None, "close", t - a))
                if x:
                    out["A1"].append((d, x[0], x[1], x[2], x[3], t - a))
                    if ten:
                        out["C2"].append((d, ten[0], ten[1], None, "close", t - a))
            elif x:
                out["C1"].append((d, x[0], x[1], x[2], x[3], t - a))
    return out


def merge(acc, part):
    for k, v in part.items():
        if isinstance(v, list):
            acc.setdefault(k, []).extend(v)
        else:
            acc[k] = acc.get(k, 0) + v


def show(name, trades, alld, slip=0.01):
    if not trades:
        print("  %-50s no trades" % name)
        return None
    per = collections.defaultdict(list)
    for t in trades:
        per[t[0]].append(net(t[1], t[2], slip))
    daily = [sum(per[d]) / len(per[d]) if d in per else 0.0 for d in alld]
    late = [x for d, x in zip(alld, daily) if d >= "2023-01-01"]
    eq = peak = 1.0
    dd = 0.0
    for x in daily:
        eq *= 1 + x
        peak = max(peak, eq)
        dd = max(dd, 1 - eq / peak)
    nets = [net(t[1], t[2], slip) for t in trades]
    rr = [(t[2] - slip - t[1] - slip - 2 * COMM) / (t[1] - t[3]) for t in trades if t[3] is not None and t[1] > t[3]]
    lq = 1.0
    for x in late:
        lq *= 1 + x
    s = {"n": len(trades), "avg": sum(nets) / len(nets), "t": tstat(daily), "total": 100 * (eq - 1),
         "late_total": 100 * (lq - 1), "late_t": tstat(late)}
    print("  %-50s %d c | trades %5d win %3.0f%% avg %+.3f%%%s | account %+7.1f%% t %5.2f maxDD %5.1f%% | 2023+ %+7.1f%% t %5.2f"
          % (name, round(slip * 100), len(trades), 100.0 * sum(1 for x in nets if x > 0) / len(nets), 100 * s["avg"],
             " avgR %+.3f" % (sum(rr) / len(rr)) if rr else "", s["total"], s["t"], 100 * dd, s["late_total"], s["late_t"]))
    return s


def five_from_1min(d, b1):
    t0 = cm.ts_at(d, "09:30")
    out = []
    for b in b1:
        start = t0 + 300 * ((b[0] - t0) // 300)
        if out and out[-1][0] == start:
            x = out[-1]
            x[2], x[3], x[4], x[5] = max(x[2], b[2]), min(x[3], b[3]), b[4], x[5] + b[5]
        else:
            out.append([start, b[1], b[2], b[3], b[4], b[5]])
    return out


def main():
    top = json.load(open(os.path.join(ROOT, "top100_by_day.json")))
    earn = json.load(open(os.path.join(ROOT, "sec", "earnings.json")))
    members = collections.defaultdict(set)
    for d, syms in top.items():
        for s in syms:
            members[s].add(d)
    alld = sorted(top)
    acc = {}
    for sym in sorted(members):
        days = rs.days_of(sym)
        if len(days) < 30:
            continue
        edays = eo.reaction_days(earn.get(sym, []), list(days))
        merge(acc, scan(days, edays, lambda d, s=sym: d in members[s]))
    print("NO-HINDSIGHT LIST %s to %s (%d days, %d symbols): earnings gap-up anchors %d, non-earnings gap-up anchors %d"
          % (alld[0], alld[-1], len(alld), len(members), acc["events"], acc["c1_events"]))
    res = {}
    for slip in (0.01, 0.02):
        print("\n== costs $0.0035 + %d cent(s) a side" % round(slip * 100))
        res[("A1", slip)] = show("A1 anchored-VWAP pullback after earnings gap", acc["A1"], alld, slip)
        res[("C1", slip)] = show("C1 same rule, non-earnings gaps", acc["C1"], alld, slip)
        res[("C2", slip)] = show("C2 buy 10:00 on A1's stock-days, hold to close", acc["C2"], alld, slip)
        if slip == 0.01:
            show("info C3 buy 10:00 every eligible window day", acc["C3"], alld, slip)
            show("info A1 days 1-5 after the gap", [t for t in acc["A1"] if t[5] <= 5], alld, slip)
            show("info A1 days 6-20 after the gap", [t for t in acc["A1"] if t[5] > 5], alld, slip)
            hows = collections.Counter(t[4] for t in acc["A1"])
            print("      A1 exits: %s" % dict(hows))

    print("\n== travel: 13 large Nasdaq stocks, 1-minute bars 2016-2026 in 5-minute bars (picked with hindsight)")
    endx = json.load(open(os.path.join(ROOT, "sec", "earnings_ndx.json")))
    qdays, _ = ie.load("QQQ")
    tall = [d.isoformat() for d, _ in qdays]
    tacc = {}
    for sym in TRAVEL:
        raw, _ = ie.load(sym)
        days = collections.OrderedDict((d.isoformat(), five_from_1min(d, b)) for d, b in raw)
        keys = list(days)
        splits = [i for i in range(1, len(keys)) if days[keys[i]][0][1] / days[keys[i - 1]][-1][4] < 0.55]
        if splits:
            print("  %s: share splits detected on %s (windows across them skipped)" % (sym, [keys[i] for i in splits]))
        edays = eo.reaction_days(endx.get(sym, []), keys)
        merge(tacc, scan(days, edays, lambda d: True, splits))
    print("  earnings gap-up anchors %d" % tacc["events"])
    tr = show("A1 on the 13 large stocks", tacc["A1"], tall, 0.01)
    show("info C2 on the 13 large stocks", tacc["C2"], tall, 0.01)

    print("\n== gates")
    a, c1, c2 = res[("A1", 0.01)], res[("C1", 0.01)], res[("C2", 0.01)]
    a2 = res[("A1", 0.02)]
    if not a or a["n"] < 150:
        print("  A1: %s trades -> underpowered, no verdict" % (a["n"] if a else 0))
        return
    g1 = a["t"] >= 3
    g2 = a["late_total"] > 0 and a["late_t"] >= 2
    g3 = all(c and a["avg"] > c["avg"] and a["t"] > c["t"] for c in (c1, c2)) and a2["avg"] > 0
    g4 = bool(tr) and tr["total"] > 0
    if g1 and g2 and g3 and g4:
        v = "D1 PASS: propose a new long-only stock card (shadow first)"
    elif a["avg"] <= 0 or any(c and a["avg"] <= c["avg"] for c in (c1, c2)):
        v = "D3 FAIL"
    else:
        v = "D2 near miss: recorded, not proposed"
    print("  A1: G1 %s | G2 %s | G3 %s | G4 %s -> %s" % tuple(["pass" if g else "FAIL" for g in (g1, g2, g3, g4)] + [v]))


if __name__ == "__main__":
    main()
