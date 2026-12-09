"""Strategy batch 75: S27-1 pre-earnings lottery run-up, stocks LONG ONLY (scout run 23, slot 7 third lap).
Research only. RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN OF THIS BATCH.

Sources (Reported, search snippets): Nguyen and Truong, J. Business Finance and Accounting 53(1) 2026: stocks
with the largest market-adjusted return around their four earnings announcements of the prior year (EA_MAXRET,
top decile) beat the bottom decile by about 85 bp over the 10 days before the next announcement. Liu, Wang,
Yu and Zhao, JFE 2020: lottery-like stocks beat others by about 52 bp in the 5 days before announcements and
give it back after. Not found: whether the run-up is earned in the day session or overnight; the long-only
part; costs. Our rule only trades the day session (flat every night), so if the run-up lives overnight this
line cannot capture it; the information line on overnight moves shows where it lives.

QQQ-free stock rule (Judgment, every number fixed now):
Events: SEC 8-K Item 2.02 acceptance times in New York time (ROOT/sec/earnings.json for Sample A,
  ROOT/sec/earnings_ndx.json for Sample B). Filings less than 45 calendar days after the previous filing of
  the same stock join its cluster, and the cluster's LAST filing is the report (pre-announcements and
  updates come first). Event session E: filed 16:00-23:59 -> the next trading session after the filing
  date; filed before 09:30 -> the filing date if it is a session, else the next session; filed 09:30-15:59
  -> event skipped. Actual filing dates are used (companies announce their dates weeks ahead).
Reaction of an event = stock adjusted close E / adjusted close E-1 - 1, minus the same for QQQ (daily bars;
  ROOT/daily for Sample A, ROOT/qqq/*-daily.json for Sample B and QQQ). EA_MAX of an event = the largest
  reaction among the stock's previous four events (all four needed).
Groups: high = EA_MAX at or above the 80th percentile of the EA_MAX values of all events in the sample whose
  E falls in the 365 calendar days before the first trading session of this event (E-5), at least 40
  values; low = at or below the 20th percentile. Sample B (ten stocks) uses 730 days, at least 40 values.
Trade (H): on each of sessions E-5, E-4, E-3, E-2, E-1 buy at the 09:35 bar's open and sell at the open of
  the 15:55 bar. For an after-close reporter E-1 is the report day itself: flat before the release. No stop,
  no target. Each day's result = the day's trades split evenly (1x the account in total). Early-close days
  skipped.
Sample A (main): the no-hindsight top-100 list (ROOT/top100_by_day.json; a stock-session counts only if the
  stock is on that morning's list and has a full 5-minute day from 09:30), 5-minute bars Nov 2021 to Dec 2026
  (with four prior events needed, trades start in late 2022).
Sample B (travel): the ten biggest Nasdaq-100 stocks at the start of 2016 (as in batch 25), 1-minute bars
  2016-2026.
Lines and controls:
 ALL     every event with an EA_MAX, same sessions (plain: G3 requires H to beat it on t; is it the lottery
         sort, or just "buy before earnings"?).
 random  (G3 control) for every high event, 5 sessions of the same stock drawn from E-40 to E+40 outside
         E-5 to E+5 (on the list, full day); 20 seeds, mean.
 info    LOW (the low group, same sessions); H at E-15 to E-11; H at E-10 to E-1 (the JBFA window);
         the average overnight move (prior close to 09:35, no costs) on H sessions and ALL sessions.
Costs $0.0035 a share (35 cent minimum) + 1 cent each side (also 2 cents).
Gates: G1 t >= 3 (Sample A, 1 cent); G2 2023+ positive with t >= 2; G3 beats random and ALL, positive at
  2 cents; G4 Sample B H positive at 1 cent; G6 positive at 2x commission + 2 cents. D1 / D2 / D3.
Power check, written now (Judgment): about 1,000 to 1,500 high-group stock-sessions in Sample A; the papers'
  spread is a top-minus-bottom figure over 5 to 10 days, so the long leg's day-session part may be a few bp a
  day against about 2 to 4 bp of costs. A t of 3 needs a much larger effect; expect at best a near miss.
"""
import bisect
import datetime
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as cm  # noqa: E402
import cost_stress as cs  # noqa: E402
import index_engine as ie  # noqa: E402
import run_batch25 as b25  # noqa: E402
import run_batch47 as b47  # noqa: E402
import run_batch48 as b48  # noqa: E402
import run_batch64 as b64  # noqa: E402

ROOT = ie.ROOT
CLUSTER = 45
SEEDS = 20
D = datetime.date.fromisoformat
PREV = {}


def calendar():
    rows = json.load(open(os.path.join(ROOT, "qqq", "QQQ-daily.json")))
    cal = [D(r[0]) for r in rows]
    adj = {D(r[0]): r[6] for r in rows}
    return cal, {d: i for i, d in enumerate(cal)}, adj


def event_sessions(raw, cal, idx):
    kept = []
    for ds, tm in sorted(raw):
        d = D(ds)
        if kept and (d - kept[-1][0]).days < CLUSTER:
            kept[-1] = (d, tm)
        else:
            kept.append((d, tm))
    out = []
    for d, tm in kept:
        if "09:30:00" <= tm < "16:00:00":
            continue
        j = bisect.bisect_left(cal, d)
        if tm >= "16:00:00" and j < len(cal) and cal[j] == d:
            j += 1
        if 5 <= j < len(cal):
            out.append(j)
    return out


def ea_events(raw, cal, idx, adj_s, adj_q):
    """[(E index, EA_MAX or None)] for one stock."""
    es = event_sessions(raw, cal, idx)
    reac = []
    for j in es:
        a, b = cal[j], cal[j - 1]
        if a in adj_s and b in adj_s and adj_s[b] > 0:
            reac.append(adj_s[a] / adj_s[b] - adj_q[a] / adj_q[b])
        else:
            reac.append(None)
    out = []
    for k, j in enumerate(es):
        prev = reac[max(0, k - 4):k]
        out.append((j, max(prev) if len(prev) == 4 and None not in prev else None))
    return out


def groups(ev_by_sym, cal, days_back):
    pool = sorted((cal[j], ea) for lst in ev_by_sym.values() for j, ea in lst if ea is not None)
    pd_ = [p[0] for p in pool]
    out = {}
    for sym, lst in ev_by_sym.items():
        for j, ea in lst:
            if ea is None:
                continue
            d0 = cal[j - 5]
            lo_i, hi_i = bisect.bisect_left(pd_, d0 - datetime.timedelta(days=days_back)), bisect.bisect_left(pd_, d0)
            vals = sorted(p[1] for p in pool[lo_i:hi_i])
            if len(vals) < 40:
                continue
            p80, p20 = vals[int(0.8 * (len(vals) - 1))], vals[int(0.2 * (len(vals) - 1))]
            g = "H" if ea >= p80 else "L" if ea <= p20 else "M"
            out.setdefault(sym, []).append((j, g))
    return out


def sessions_of(day_bars, members=None, sym=None):
    """{date: (entry, exit, overnight)} for full days: buy the 09:35 bar open, sell the 15:55 bar open."""
    out, last, last_d = {}, None, None
    for d, bars in day_bars:
        pc = last if last_d is not None and PREV.get(d) == last_d else None
        last, last_d = bars[-1][4], d
        if d in cm.EARLY or (members is not None and sym not in members.get(d, ())):
            continue
        ts = [b[0] for b in bars]
        i0 = bisect.bisect_left(ts, cm.ts_at(d, "09:35"))
        i1 = bisect.bisect_left(ts, cm.ts_at(d, "15:55"))
        if i0 >= len(bars) or i1 >= len(bars) or ts[i0] != cm.ts_at(d, "09:35") or ts[i1] != cm.ts_at(d, "15:55"):
            continue
        e = bars[i0][1]
        out[d] = (e, bars[i1][1], (e / pc - 1) if pc else None)
    return out


def add(res, d, e, x):
    res.setdefault(d, []).append((e, x))


def weight(res):
    return {d: [(e, x, 1.0 / len(v)) for e, x in v] for d, v in res.items()}


def build(sym, grp, sess, cal, lines, ctl, over):
    for j, g in grp:
        win = [cal[j - k] for k in range(5, 0, -1)]
        for d in win:
            if d in sess:
                e, x, ov = sess[d]
                add(lines["ALL"], d, e, x)
                if ov is not None:
                    over["ALL"].append(ov)
                if g == "H":
                    add(lines["H"], d, e, x)
                    if ov is not None:
                        over["H"].append(ov)
                if g == "L":
                    add(lines["LOW"], d, e, x)
        if g != "H":
            continue
        for k in range(15, 10, -1):
            if j - k >= 0 and cal[j - k] in sess:
                add(lines["E15"], cal[j - k], *sess[cal[j - k]][:2])
        for k in range(10, 0, -1):
            if j - k >= 0 and cal[j - k] in sess:
                add(lines["W10"], cal[j - k], *sess[cal[j - k]][:2])
        pool = [cal[i] for i in range(max(0, j - 40), min(len(cal), j + 41)) if abs(i - j) > 5 and cal[i] in sess]
        for s in range(SEEDS):
            rng = random.Random("b75-%s-%d-%d" % (sym, j, s))
            for d in rng.sample(pool, min(5, len(pool))):
                add(ctl[s], d, *sess[d][:2])


def run_sample(name, syms, raw_by_sym, daily_of, loader, members, cal, idx, adj_q, days_back):
    ev = {}
    for s in syms:
        adj_s = daily_of(s)
        if s in raw_by_sym and adj_s:
            ev[s] = ea_events(raw_by_sym[s], cal, idx, adj_s, adj_q)
    grp = groups(ev, cal, days_back)
    lines = {k: {} for k in ("H", "ALL", "LOW", "E15", "W10")}
    ctl = [{} for _ in range(SEEDS)]
    over = {"H": [], "ALL": []}
    for s in sorted(grp):
        db = loader(s)
        if not db:
            continue
        build(s, grp[s], sessions_of(db, members, s), cal, lines, ctl, over)
    n_h = sum(1 for v in grp.values() for _j, g in v if g == "H")
    print("==== %s: %d stocks with events, %d high-group events" % (name, len(grp), n_h))
    return lines, ctl, over


def main():
    cal, idx, adj_q = calendar()
    PREV.update({cal[i]: cal[i - 1] for i in range(1, len(cal))})
    _c, cal_prev = b25.calendar()
    top = json.load(open(os.path.join(ROOT, "top100_by_day.json")))
    mem = {D(k): set(s for s in v if not (s == "GOOG" and "GOOGL" in v)) for k, v in top.items()}
    syms_a = sorted(set().union(*mem.values()))
    raw_a = json.load(open(os.path.join(ROOT, "sec", "earnings.json")))
    raw_b = json.load(open(os.path.join(ROOT, "sec", "earnings_ndx.json")))

    def daily_a(s):
        p = os.path.join(ROOT, "daily", s + ".json")
        if not os.path.exists(p):
            return {}
        return {D(r[0]): r[6] for r in json.load(open(p)) if r[6]}

    def daily_b(s):
        return {D(r[0]): r[6] for r in json.load(open(os.path.join(ROOT, "qqq", s + "-daily.json")))}

    la, ca, oa = run_sample("Sample A (top-100 list, 5-minute)", syms_a, raw_a, daily_a,
                            lambda s: b25.load_s5(s, cal_prev)[0], mem, cal, idx, adj_q, 365)
    lb, _cb, _ob = run_sample("Sample B (ten biggest of 2016, 1-minute)", b25.BIG10, raw_b, daily_b,
                              lambda s: ie.load(s)[0], None, cal, idx, adj_q, 730)
    da = set(d for v in la.values() for d in v) | set(d for c in ca for d in c)
    db_ = set(d for v in lb.values() for d in v)
    alla = [d for d in cal if min(da) <= d <= max(da) and d not in cm.EARLY]
    allb = [d for d in cal if min(db_) <= d <= max(db_) and d not in cm.EARLY]
    name = "S27-1 H pre-earnings, high EA_MAX, E-5 to E-1"
    print("\n==== Sample A, %s to %s, %d trading days (days without a trade count as zero)" % (alla[0], alla[-1], len(alla)))
    res = weight(la["H"])
    line = b47.show_1x("A " + name, res, alla)
    plain = b47.show_1x("  ALL events, same sessions (plain)", weight(la["ALL"]), alla)
    tots, ts = [], []
    for c in ca:
        f = b64.qstats(weight(c), alla)[0]
        tots.append(f.get("total_pct", 0.0)); ts.append(f.get("t", 0.0))
    ctl = {0.01: ({"total_pct": sum(tots) / SEEDS, "t": sum(ts) / SEEDS}, None, None)}
    print("  %-50s 1 c | mean of %d seeds: total %+7.1f%% t %5.2f" % ("  control: random sessions, same stocks", SEEDS,
                                                                        sum(tots) / SEEDS, sum(ts) / SEEDS))
    b47.show_1x("  info: LOW group, same sessions", weight(la["LOW"]), alla)
    b47.show_1x("  info: H at E-15 to E-11", weight(la["E15"]), alla)
    b47.show_1x("  info: H at E-10 to E-1", weight(la["W10"]), alla)
    for k in ("H", "ALL"):
        v = oa[k]
        print("  info: overnight (prior close to 09:35, no costs), %-3s sessions %5d | average %+.1f bp"
              % (k, len(v), 1e4 * sum(v) / len(v) if v else 0.0))
    print("  stock-sessions: H %d, ALL %d" % (sum(len(v) for v in la["H"].values()), sum(len(v) for v in la["ALL"].values())))
    print("\n==== Sample B, %s to %s" % (allb[0], allb[-1]))
    sb = b47.show_1x("  B travel: H, ten biggest of 2016", weight(lb["H"]), allb)
    b47.show_1x("  info: B ALL events", weight(lb["ALL"]), allb)
    g6 = cs.g6("S27-1 H", res)
    print("\n==== gates (G5 only for a D1 line)")
    b48.verdict(name, line, ctl, sb[0.01][0]["total_pct"] > 0, g6, plain=plain)


if __name__ == "__main__":
    main()
