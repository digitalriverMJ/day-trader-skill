"""Strategy batch 25: Card 2, Mauricio v1 and O1 on the biggest Nasdaq stocks (asked by Jose, 4 Dec 2026:
"30 of the biggest companies in the NASDAQ ... backtest and see how we do"). Research only.
RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN OF THIS BATCH.

Done before: Card 2 failed on NVDA alone (run_nvda_cards.py: long only t 1.66) and on the five biggest
Nasdaq stocks of 2016 as a basket (batch 15: long only t 0.80, 2023+ negative). Mauricio v1 and O1 have
never been run on stocks.

The rules exactly as on QQQ, LONG ONLY (stock rule: a short signal means flat / no entry):
  C2  Card 2: noise band (sigma per minute of the day = mean |move from the open| over the previous 14
      days, 10 of 14 needed), VWAP agrees, checks at 10:00, 10:30, ..., the change is made at the next
      bar's open, flat at the close.
  V1  Mauricio v1: Card 2's entries; exits only at a 1% stop, a 2% target or the close; a later check may
      enter again (research J2).
  O1  O1: no VWAP rule; checks 10:00 to 15:30; stop 0.24 sigma past the band line, at most 0.3% from the
      entry; target 1.5 sigma; exits only at the stop, the target or the close; re-entries; none after 4
      losing trades in a day.
  A bar touching the stop and the target counts as the stop; a bar opening through the stop fills at
  its open.
Sample A (main): each morning the 30 most-traded Nasdaq stocks (14-day dollar volume known that morning,
  price above $5: ROOT/top100_by_day.json, no hindsight; "most traded" is used because no point-in-time
  market-cap list is on hand, and it is mostly the giants). GOOG is dropped when GOOGL is on the list (one
  company), then the first 30 are taken. 5-minute split-adjusted bars (ROOT/s5), Nov 2021 to Dec 2026.
  Previous close = the previous session's last 5-minute close (dividends ignored); a day is used only if
  the previous market session is in the data. Each stock 1/30 of the account (all 30 at once = 1x).
  On 5-minute bars, the 10:00 check uses the bar closing at 10:00 and fills at the open of the bar
  starting at 10:00 (the same price the 1-minute rule uses). Stops and targets are judged on 5-minute
  highs and lows (both in one bar = stop, which leans against the rule). The close = the last 5-minute
  bar's close.
Sample B (travel): the ten biggest Nasdaq-100 stocks at the start of 2016 (AAPL, GOOGL, MSFT, AMZN, META,
  INTC, CMCSA, CSCO, GILD, AMGN; no hindsight; as in batch 13), 1-minute bars 2016-2026, each 1/10 of the
  account. On a split day the previous close is not split-adjusted (as in batch 15; noted, not fixed).
Control (both samples): buy each name at the 09:30 open and sell at the close, same weights, every day.
Information only (the stock rule does not allow it): the same rules long and short.
Check first: the code here must reproduce Card 2, v1 (J2) and O1 (1x) on QQQ 1-minute bars exactly.
Gates for a rule to pass on stocks: costs $0.0035/share + 1 cent each side (also 2 cents); Sample A
t >= 3; 2023+ positive with t >= 2; beats its control (higher t than the control, and positive at 2
cents); Sample B positive.
"""
import datetime
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import card2_stop_target as c2  # noqa: E402
import common as cm  # noqa: E402
import index_engine as ie  # noqa: E402
import run_batch24 as b24  # noqa: E402
import run_batch3 as b3  # noqa: E402
import run_qqq_more as rq  # noqa: E402

ROOT = ie.ROOT
BIG10 = ("AAPL", "GOOGL", "MSFT", "AMZN", "META", "INTC", "CMCSA", "CSCO", "GILD", "AMGN")
N_A = 30
RULES = ("C2", "V1", "O1")
NAMES = {"C2": "Card 2", "V1": "Mauricio v1", "O1": "O1", "CTL": "control: open to close"}


def mi(b, t0, bm):
    """Minute of the day at this bar's close (1-minute bars: 1 for 09:30; 5-minute bars: 5 for 09:30)."""
    return (b[0] - t0) // 60 + bm


def day_sig(hist, moves):
    sig, last = {}, hist[-14:]
    for m in moves:
        vals = [h[m] for h in last if m in h]
        if len(vals) >= 10:
            sig[m] = sum(vals) / len(vals)
    return sig


def c2_targets(bars, sig, up, lo, bm, long_only):
    vw = ie.vwap_line(bars)
    t0, out, cur = bars[0][0], [], 0.0
    for i, b in enumerate(bars):
        m = mi(b, t0, bm)
        if m >= 30 and m % 30 == 0:
            s = sig.get(m)
            if s is None:
                cur = 0.0
            else:
                ub, lb = up * (1 + s), lo * (1 - s)
                if b[4] > ub and b[4] > vw[i]:
                    cur = 1.0
                elif b[4] < lb and b[4] < vw[i] and not long_only:
                    cur = -1.0
                else:
                    cur = 0.0
        out.append(cur)
    return out


def o1_day(d, bars, sig, up, lo, bm, long_only):
    t0, end = bars[0][0], b3.last_i(d, bars)
    trades, losses, i = [], 0, 0
    while i < end:
        b = bars[i]
        m = mi(b, t0, bm)
        s = sig.get(m)
        if losses < 4 and 30 <= m <= 360 and m % 30 == 0 and s:
            ub, lb = up * (1 + s), lo * (1 - s)
            side = 1 if b[4] > ub else -1 if b[4] < lb else 0
            if side < 0 and long_only:
                side = 0
            if side:
                ke = i + 1
                entry = bars[ke][1]
                stop = (ub if side > 0 else lb) * (1 - side * 0.24 * s)
                if (entry - stop) * side > 0.003 * entry:
                    stop = entry - side * 0.003 * entry
                if (entry - stop) * side > 0.01:
                    target = entry * (1 + side * 1.5 * s)
                    px, kx = b24.sim_k(bars, ke, end, side, entry, stop, target, 0.0)
                    trades.append((entry, px, float(side)))
                    if (px - entry) * side < 0:
                        losses += 1
                    i = kx + 1
                    continue
        i += 1
    return trades


def run_symbol(days, prev, bm, long_only):
    """{rule: {date: [(entry, exit, +-1.0)]}} for one symbol; CTL = open to close."""
    hist = []
    out = {k: {} for k in RULES + ("CTL",)}
    for d, bars in days:
        o, t0 = bars[0][1], bars[0][0]
        moves = {mi(b, t0, bm): abs(b[4] / o - 1) for b in bars}
        ds = d.isoformat()
        if len(hist) >= 14 and ds in prev:
            sig = day_sig(hist, moves)
            pc = prev[ds][0] - prev[ds][1]
            up, lo = max(o, pc), min(o, pc)
            tg = c2_targets(bars, sig, up, lo, bm, long_only)
            tr = ie.run_positions(bars, tg, "next_open")
            if tr:
                out["C2"][d] = tr
            checks = {i: tg[i] for i, b in enumerate(bars) if mi(b, t0, bm) >= 30 and mi(b, t0, bm) % 30 == 0}
            v1, _ = c2.run([(d, bars, checks, tg)], 0.01, 0.02, "J2")
            if v1:
                out["V1"][d] = v1[d]
            ot = o1_day(d, bars, sig, up, lo, bm, long_only)
            if ot:
                out["O1"][d] = ot
            out["CTL"][d] = [(bars[0][1], bars[-1][4], 1.0)]
        hist.append(moves)
    return out


def reproduce_on_qqq():
    days, prev = ie.load("QQQ")
    mine = run_symbol(days, prev, 1, False)
    _, c2r, c2d = ie.card2_all(days, prev, 0.0035, 0.01)
    ref_c2 = {d: r for d, r in zip(c2d, c2r) if r != 0.0}
    my_c2 = {d: ie.day_return(v, 0.0035, 0.01) for d, v in mine["C2"].items()}
    ok_c2 = set(ref_c2) <= set(my_c2) and all(abs(my_c2[d] - ref_c2.get(d, 0.0)) < 1e-12 for d in my_c2)
    ref_v1, _ = c2.run(c2.signals(days, prev), 0.01, 0.02, "J2")
    ref_o1 = b24.ob(days, prev, lev=1.0)
    print("  reproduces on QQQ 1-minute: Card 2 %s, Mauricio v1 %s, O1 %s"
          % (ok_c2, mine["V1"] == ref_v1, mine["O1"] == ref_o1))
    return mine, [d for d, _ in days]


def calendar():
    days, _ = ie.load("QQQ")
    cal = [d for d, _ in days]
    return cal, {cal[i]: cal[i - 1] for i in range(1, len(cal))}


def load_s5(sym, cal_prev):
    by = {}
    for y in range(2021, 2027):
        p = os.path.join(ROOT, "s5", "%s-%d.json" % (sym, y))
        if os.path.exists(p):
            for b in json.load(open(p)):
                by.setdefault(cm.ny_date(b[0]), []).append(b)
    days, prev, last = [], {}, None
    for d in sorted(by):
        bars = sorted(by[d])
        ok = len(bars) >= (36 if d in cm.EARLY else 70) and bars[0][0] == cm.ts_at(d, "09:30")
        if not ok:
            last = None
            continue
        if last and cal_prev.get(d) == last[0]:
            prev[d.isoformat()] = (last[1], 0.0)
        days.append((d, bars))
        last = (d, bars[-1][4])
    return days, prev


def members_a():
    top = json.load(open(os.path.join(ROOT, "top100_by_day.json")))
    out = {}
    for ds, names in top.items():
        lst = [s for s in names if not (s == "GOOG" and "GOOGL" in names)]
        out[datetime.date.fromisoformat(ds)] = set(lst[:N_A])
    return out


def portfolio(per_sym, w, slip):
    """per_sym: {sym: {date: trades}} -> {date: account return}, each name at weight w."""
    per = {}
    for res in per_sym.values():
        for d, trades in res.items():
            per[d] = per.get(d, 0.0) + ie.day_return([(e, x, s * w) for e, x, s in trades], 0.0035, slip)
    return per


def report(title, by_rule, w, alld):
    print("\n== %s" % title)
    for rule in RULES + ("CTL",):
        for label, slip in (("$0.0035 + 1 cent", 0.01), ("$0.0035 + 2 cents", 0.02)):
            s = rq.line("%s LONG" % NAMES[rule] if rule != "CTL" else NAMES[rule], label, alld,
                        portfolio(by_rule[rule], w, slip))
            if slip == 0.01:
                print("      by year: %s" % s.get("by_year"))


def sample_a(long_only):
    cal, cal_prev = calendar()
    mem = members_a()
    names = sorted(set().union(*mem.values()))
    by_rule = {k: {} for k in RULES + ("CTL",)}
    missing = []
    for sym in names:
        days, prev = load_s5(sym, cal_prev)
        if not days:
            missing.append(sym)
            continue
        res = run_symbol(days, prev, 5, long_only)
        for k in by_rule:
            by_rule[k][sym] = {d: v for d, v in res[k].items() if sym in mem.get(d, ())}
    alld = sorted(set(d for v in by_rule["CTL"].values() for d in v))
    return by_rule, alld, names, missing


def sample_b(long_only):
    by_rule = {k: {} for k in RULES + ("CTL",)}
    alld = set()
    for sym in BIG10:
        days, prev = ie.load(sym)
        res = run_symbol(days, prev, 1, long_only)
        for k in by_rule:
            by_rule[k][sym] = res[k]
        alld |= set(res["CTL"])
    return by_rule, sorted(alld)


def main():
    print("Batch 25: Card 2, Mauricio v1 and O1 on the biggest Nasdaq stocks (long only; long+short as information)\n")
    _, qd = reproduce_on_qqq()
    print("\n== reference: QQQ 1-minute 2016-2026, 1x, long only")
    qdays, qprev = ie.load("QQQ")
    qlong = run_symbol(qdays, qprev, 1, True)
    for rule in RULES:
        rq.line("%s QQQ LONG" % NAMES[rule], "$0.0035 + 1 cent", qd, portfolio({"QQQ": qlong[rule]}, 1.0, 0.01))
    by_rule, alld, names, missing = sample_a(True)
    print("\nSample A: %d names ever in the daily top 30, %d without 5-minute data %s; %s to %s, %d days"
          % (len(names), len(missing), missing[:10], alld[0], alld[-1], len(alld)))
    report("Sample A: the 30 most-traded Nasdaq stocks each morning, 5-minute bars, 1/30 each", by_rule,
           1.0 / N_A, alld)
    ls, _, _, _ = sample_a(False)
    print("\n   information only, long and short (not allowed for stocks):")
    for rule in RULES:
        rq.line("%s LONG+SHORT A" % NAMES[rule], "$0.0035 + 1 cent", alld, portfolio(ls[rule], 1.0 / N_A, 0.01))
    by_b, alld_b = sample_b(True)
    report("Sample B: the ten biggest Nasdaq-100 stocks of 2016, 1-minute bars 2016-2026, 1/10 each", by_b,
           0.1, alld_b)
    print("\n   per stock, 1 cent, long only (each at 1/10):")
    for rule in RULES:
        for sym in BIG10:
            rq.line("%s %s" % (NAMES[rule], sym), "$0.0035 + 1 cent", alld_b,
                    portfolio({sym: by_b[rule][sym]}, 0.1, 0.01))
    lb, _ = sample_b(False)
    print("\n   information only, long and short (not allowed for stocks):")
    for rule in RULES:
        rq.line("%s LONG+SHORT B" % NAMES[rule], "$0.0035 + 1 cent", alld_b, portfolio(lb[rule], 0.1, 0.01))


if __name__ == "__main__":
    main()
