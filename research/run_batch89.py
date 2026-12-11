"""Batch 89: Card 2 MP and O1 MP traded in TQQQ, and Card 2 MP with a bracket (stop and take-profit).
Jose, 10 Dec 2026 night: "make sure you do this on not just the triple Qs, but also the TQQs. You could
execute yourself. Make sure you have a bracket order and a take profit and a [stop] loss when you execute
these orders on your own." Research only. RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN.

SIGNALS: always from QQQ, exactly batch 88's Card 2 MP and O1 MP (run_batch88.py: noise band, Major's
weekly and monthly PP side filter, checks 10:00 ... 15:30 on QQQ 1-minute closes). The TQQQ lines only
change WHERE the order is filled, and the bracket. TQQQ is 3x QQQ, so QQQ distances are multiplied by 3.

VARIANTS
  C2-MP-BR  QQQ. Card 2 MP plus a bracket at every entry: stop 1.0% and take-profit 2.0% from the entry
            (the Mauricio v1 levels). It still exits at a later check when Card 2 MP wants flat or the other
            side (flip at the next minute's open). After a stop or target, a later check whose wanted
            position is long or short enters again. Flat at the close.
  C2-MP-T   TQQQ. The same entries and check exits as C2-MP-BR, filled in TQQQ at the next minute's open;
            bracket stop 3.0% and take-profit 6.0% from the TQQQ entry. Flat at the close.
  O1-MP-T   TQQQ. O1 MP's entries filled in TQQQ at the next minute's open. With qe = QQQ entry (next
            minute's open) and O1 MP's QQQ stop and target: TQQQ stop = te x (1 - side x 3 x |qe - qstop| / qe),
            take-profit = te x (1 + side x 3 x |qtarget - qe| / qe). Exits only at the stop, the target or
            the close (walked on TQQQ minutes; a minute opening through the stop exits at its open; stop
            first if one minute touches both). A later check may enter again; no new entry after 4 losers.
  Controls (rerun here, to check the engine): C2-MP and O1-MP on QQQ through the same code with no bracket /
  1x, which must equal batch 88 trade for trade.
Missing TQQQ minute: the last earlier TQQQ minute stands in (open = high = low = close = its close).

DATA: QQQ as batch 88. TQQQ 1-minute SIP split-adjusted 2024-11..2026-12 (TQQQ_DATA). TQQQ sample: days
with full sessions in both files, 2024-12-03..2026-12-10 (a short last day is dropped). QQQ C2-MP-BR is run
2016-01-04..2026-12-10 like batch 88.
SIZE AND COSTS: QQQ 1x $100,000 a trade; TQQQ $33,333 a trade (the same QQQ exposure). Each side 1 cent a
share slippage (2 cents for the cost check) plus $0.0035 a share (minimum $0.35). Statistic as batch 88
(daily P&L on traded days, t = mean / (sd / sqrt(days))).
DECISION RULE (fixed now):
  C2-MP-T and O1-MP-T go to paper on Fri 11 Dec (300 TQQQ shares, bracket orders) only if, over the TQQQ
  sample at 1 cent, the total is above 0 and t above 0, AND the total at 2 cents is above 0. Otherwise they
  do not trade and Jose is told why.
  C2-MP-BR replaces the bracketless Card 2 MP on QQQ before its first trade only if it passes batch 88's
  G1-G4 and its t is at least C2-MP's t minus 0.5. Otherwise Card 2 MP stays as tested (market orders, no
  bracket) and Jose is told.
"""
import datetime as dt
import json
import os
import statistics as st
import sys
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_batch88 as b88  # noqa: E402

dix = b88.dix
NY = ZoneInfo("America/New_York")
TQ = os.environ.get("TQQQ_DATA", "/tmp/claude-0/-home-user-day-trader-skill/05541b74-e0c0-560d-8eac-ecdef0010b25/scratchpad/nas/tqqq")
T0, T1 = dt.date(2024, 12, 3), dt.date(2026, 12, 10)
TQ_NOTIONAL = 100000.0 / 3


def load_tqqq():
    rows = {}
    for y in (2024, 2025, 2026):
        for r in json.load(open(os.path.join(TQ, f"TQQQ-1min-{y}.json"))):
            rows[r[0]] = r
    days = {}
    for ts in sorted(rows):
        r = rows[ts]
        t = dt.datetime.fromtimestamp(ts, NY)
        m = t.hour * 60 + t.minute
        if 570 <= m < 960:
            days.setdefault(t.date(), []).append({"t": ts, "m": m, "o": r[1], "h": r[2], "l": r[3], "c": r[4]})
    return {d: b for d, b in days.items() if len(b) >= 385 and b[-1]["m"] >= 954}


def align(qbars, ibars):
    by = {b["t"]: b for b in ibars}
    out, last = [], None
    for q in qbars:
        b = by.get(q["t"])
        if b is None:
            b = {"t": q["t"], "o": last["c"], "h": last["c"], "l": last["c"], "c": last["c"]} if last else None
        out.append(b)
        if b is not None:
            last = b
    return out


def card2_wants(bars, history, pc, div, pv):
    """{bar index of a check: wanted position} for Card 2 MP (batch 88 card2_trades logic)."""
    sig = dix.sigma_from(history, 14, 10)
    if not bars or not sig or pc is None or len(history) < 14:
        return None
    o, t0 = bars[0]["o"], bars[0]["t"]
    up, lo = max(o, pc - div), min(o, pc - div)
    vw = dix.vwap_line(bars)
    out = {}
    for i, b in enumerate(bars):
        m = dix.minute_of(b, t0)
        if m >= 30 and m % 30 == 0:
            s = sig.get(m)
            if s is None:
                cur = 0
            else:
                ub, lb = up * (1 + s), lo * (1 - s)
                cur = 1 if (b["c"] > ub and b["c"] > vw[i]) else (-1 if (b["c"] < lb and b["c"] < vw[i]) else 0)
                if cur and not b88.mp_ok(cur, b["c"], pv):
                    cur = 0
            out[i] = cur
    return out


def card2_exec(qbars, ib, wants, sp, tp):
    """Fill Card 2 MP's wanted positions in instrument bars ib (aligned to qbars). sp/tp: bracket fractions
    (None = no bracket). Returns trades."""
    n = len(qbars)
    trades, pos, entry, et, st_, tg = [], 0, None, None, None, None

    def close(k, px, why):
        trades.append({"side": pos, "entry": entry, "entry_t": et, "exit": px, "exit_t": ib[k]["t"], "why_exit": why})

    for k in range(n):
        b = ib[k]
        if b is None:
            continue
        # bracket legs during this minute (not on the entry minute's open, which is the fill)
        if pos and sp is not None:
            if k > ek and ((pos > 0 and b["o"] <= st_) or (pos < 0 and b["o"] >= st_)):
                close(k, b["o"], "stop")
                pos = 0
            elif (pos > 0 and b["l"] <= st_) or (pos < 0 and b["h"] >= st_):
                close(k, st_, "stop")
                pos = 0
            elif (pos > 0 and b["h"] >= tg) or (pos < 0 and b["l"] <= tg):
                close(k, max(tg, b["o"]) if pos > 0 else min(tg, b["o"]), "target")
                pos = 0
        if k == n - 1:
            if pos:
                close(k, b["c"], "close")
                pos = 0
            break
        if k in wants:
            w = wants[k]
            nb = ib[k + 1]
            if nb is None:
                continue
            if pos and w != pos:
                trades.append({"side": pos, "entry": entry, "entry_t": et, "exit": nb["o"], "exit_t": nb["t"],
                               "why_exit": "signal"})
                pos = 0
            if w and not pos:
                pos, entry, et, ek = w, nb["o"], nb["t"], k + 1
                if sp is not None:
                    st_, tg = entry * (1 - pos * sp), entry * (1 + pos * tp)
    return trades


def o1_exec(qbars, ib, history, pc, div, pv, lev):
    """O1 MP signals on QQQ, filled and walked in ib with distances x lev (batch 88 o1_trades logic)."""
    sig = dix.sigma_from(history, 14, 10)
    if not qbars or not sig or pc is None or len(history) < 14:
        return []
    o = qbars[0]["o"]
    up, lo = max(o, pc - div), min(o, pc - div)
    p = b88.O1P
    sk, tk, cap = p["stop_sigma"], p["target_sigma"], p["stop_cap_pct"] / 100.0
    t0, n = qbars[0]["t"], len(qbars)
    day = dt.datetime.fromtimestamp(t0, NY).date()
    end_ts = dix.core.ts_at(day, "15:59")
    end = max([k for k in range(n) if qbars[k]["t"] < end_ts] or [0])
    trades, losses, i = [], 0, 0
    while i < end:
        b = qbars[i]
        m = dix.minute_of(b, t0)
        s = sig.get(m)
        if losses < p["max_losses"] and 30 <= m <= p["last_check_min"] and m % 30 == 0 and s:
            ub, lb = up * (1 + s), lo * (1 - s)
            side = 1 if b["c"] > ub else -1 if b["c"] < lb else 0
            if side and not b88.mp_ok(side, b["c"], pv):
                side = 0
            if side and ib[i + 1] is not None:
                ke = i + 1
                qe = qbars[ke]["o"]
                qstop = (ub if side > 0 else lb) * (1 - side * sk * s)
                if (qe - qstop) * side > cap * qe:
                    qstop = qe - side * cap * qe
                if (qe - qstop) * side > 0.01:
                    qtgt = qe * (1 + side * tk * s)
                    te = ib[ke]["o"]
                    stop = te * (1 - side * lev * abs(qe - qstop) / qe)
                    target = te * (1 + side * lev * abs(qtgt - qe) / qe)
                    done = None
                    for k in range(ke, end + 1):
                        x = ib[k]
                        if x is None:
                            continue
                        if k > ke and ((side > 0 and x["o"] <= stop) or (side < 0 and x["o"] >= stop)):
                            done = (x["o"], x["t"], "stop", k)
                        elif (side > 0 and x["l"] <= stop) or (side < 0 and x["h"] >= stop):
                            done = (stop, x["t"], "stop", k)
                        elif (side > 0 and x["h"] >= target) or (side < 0 and x["l"] <= target):
                            done = (target, x["t"], "target", k)
                        if done:
                            break
                    if done is None:
                        done = (ib[end]["c"], ib[end]["t"] + 60, "close", end)
                    trades.append({"side": side, "entry_t": ib[ke]["t"], "entry": te, "exit_t": done[1],
                                   "exit": done[0], "why_exit": done[2]})
                    if (done[0] - te) * side < 0:
                        losses += 1
                    i = done[3] + 1
                    continue
        i += 1
    return trades


def pnl(tr, slip, notional):
    sh = int(notional / tr["entry"])
    gross = (tr["exit"] - tr["entry"]) * tr["side"] * sh
    return gross - 2 * slip * sh - 2 * max(b88.MINC, b88.COMM * sh)


def report(name, rows, notional, lo=None, hi=None, gates88=False):
    d1 = [(d, sum(pnl(t, 0.01, notional) for t in ts)) for d, ts in rows if (lo is None or d >= lo) and (hi is None or d <= hi)]
    d2 = [(d, sum(pnl(t, 0.02, notional) for t in ts)) for d, ts in rows if (lo is None or d >= lo) and (hi is None or d <= hi)]
    trades = [t for d, ts in rows if (lo is None or d >= lo) and (hi is None or d <= hi) for t in ts]
    n = len(trades)
    won = sum(1 for t in trades if pnl(t, 0.01, notional) > 0)
    f, f2 = b88.summary(d1), b88.summary(d2)
    why = {}
    for t in trades:
        why[t["why_exit"]] = why.get(t["why_exit"], 0) + 1
    print(f"{name:10s} trades {n:5d} days {f['days']:4d} won {won / max(n, 1):5.1%} total ${f['total']:10,.0f} "
          f"t {f['t']:5.2f} maxDD ${b88.maxdd(d1):9,.0f} at 2c ${f2['total']:10,.0f}  exits {why}")
    yrs = {}
    for d, x in d1:
        yrs[d.year] = yrs.get(d.year, 0) + x
    print("           by year: " + "  ".join(f"{y} {yrs[y]:+,.0f}" for y in sorted(yrs)))
    out = {"total": f["total"], "t": f["t"], "total2": f2["total"]}
    if gates88:
        h1, h2 = b88.summary(d1, None, b88.HALF - dt.timedelta(days=1)), b88.summary(d1, b88.HALF)
        l2 = b88.summary(d1, b88.LAST2)
        out["g"] = {"G1": f["total"] > 0 and f["t"] >= 2, "G2": h1["total"] > 0 and h2["total"] > 0,
                    "G3": f2["total"] > 0, "G4": l2["total"] > 0}
        print("           halves %+,.0f / %+,.0f, last 2y %+,.0f, gates %s" % (h1["total"], h2["total"], l2["total"], out["g"]))
    return out


def main():
    days = b88.load()
    tq = load_tqqq()
    dv = b88.divs()
    pvt = b88.pivot_table(days)
    hist, prev_last = [], None
    R = {k: [] for k in ("C2-MP", "C2-MP-BR", "O1-MP", "C2-MP-Q2y", "O1-MP-Q2y", "C2-MP-T", "O1-MP-T")}
    ref_bad = {"C2-MP": 0, "O1-MP": 0}
    for d in sorted(days):
        bars = days[d]
        ok = b88.START <= d <= b88.END and not dix.is_early_close(d) and len(bars) >= 385 and bars[-1]["m"] >= 954
        if ok and d in pvt and len(hist) >= 14:
            pc, div = dv.get(d, (prev_last, 0.0))
            pv, h14 = pvt[d], hist[-14:]
            wants = card2_wants(bars, h14, pc, div, pv)
            if wants is not None:
                q = bars
                c2 = card2_exec(bars, q, wants, None, None)
                c2b = card2_exec(bars, q, wants, 0.01, 0.02)
                ref = b88.card2_trades(bars, h14, pc, div, pv)
                if [(t["entry_t"], t["side"]) for t in ref] != [(t["entry_t"], t["side"]) for t in c2]:
                    ref_bad["C2-MP"] += 1
                o1 = o1_exec(bars, q, h14, pc, div, pv, 1)
                ref1 = b88.o1_trades(bars, h14, pc, div, pv)
                if [(t["entry_t"], t["side"], t["why_exit"]) for t in ref1] != [(t["entry_t"], t["side"], t["why_exit"]) for t in o1]:
                    ref_bad["O1-MP"] += 1
                for k, v in (("C2-MP", c2), ("C2-MP-BR", c2b), ("O1-MP", o1)):
                    if v:
                        R[k].append((d, v))
                if T0 <= d <= T1 and d in tq:
                    ib = align(bars, tq[d])
                    ct = card2_exec(bars, ib, wants, 0.03, 0.06)
                    ot = o1_exec(bars, ib, h14, pc, div, pv, 3)
                    for k, v in (("C2-MP-T", ct), ("O1-MP-T", ot), ("C2-MP-Q2y", c2b), ("O1-MP-Q2y", o1)):
                        if v:
                            R[k].append((d, v))
        hist.append(dix.moves(bars))
        prev_last = bars[-1]["c"]
    tdays = sorted(d for d in tq if T0 <= d <= T1)
    print("Batch 89. Engine check against batch 88 (days that differ): %s" % ref_bad)
    print("TQQQ sample %s..%s (%d full TQQQ sessions).\n" % (tdays[0], tdays[-1], len(tdays)))
    print("QQQ 2016-01-04..2026-12-10, 1x $100,000 a trade:")
    base = report("C2-MP", R["C2-MP"], 100000.0, gates88=True)
    br = report("C2-MP-BR", R["C2-MP-BR"], 100000.0, gates88=True)
    report("O1-MP", R["O1-MP"], 100000.0)
    print("\nSame days as the TQQQ sample, QQQ for comparison ($100,000 a trade):")
    report("C2-MP-BR", R["C2-MP-Q2y"], 100000.0)
    report("O1-MP", R["O1-MP-Q2y"], 100000.0)
    print("\nTQQQ ($33,333 a trade = the same QQQ exposure):")
    ct = report("C2-MP-T", R["C2-MP-T"], TQ_NOTIONAL)
    ot = report("O1-MP-T", R["O1-MP-T"], TQ_NOTIONAL)
    print()
    for name, r in (("C2-MP-T", ct), ("O1-MP-T", ot)):
        go = r["total"] > 0 and r["t"] > 0 and r["total2"] > 0
        print(f"{name}: {'GO: paper from Fri 11 Dec, 300 TQQQ, bracket' if go else 'NO GO: does not trade'}")
    go_br = all(br["g"].values()) and br["t"] >= base["t"] - 0.5
    print("C2-MP-BR: %s (t %.2f vs C2-MP t %.2f)" % ("REPLACES the bracketless Card 2 MP before its first trade" if go_br
                                                     else "NO: Card 2 MP stays as tested", br["t"], base["t"]))


if __name__ == "__main__":
    main()
