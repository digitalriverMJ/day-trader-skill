"""Batch 97b: the trend gate version 2 WITH THE DAY READ (trader-desk/desk.py trend_read and trend_gate as
committed in 98fca63; trader-desk/TREND_GATE.md "Version 2", DAY read) on every card that research/run_batch95.py
covers, over the same history and with batch 95's own trade generators, costs and Trend class. Research only:
no orders, no broker calls, nothing here changes desk.py, a card or a running line. Batch 97
(research/run_batch97.py, commit 0d2aebe) tested the aa64a0e rule (OPEN read + card filter); this script adds the
DAY read. THIS DEFINITION WAS WRITTEN AND COMMITTED BEFORE THE SCRIPT WAS FIRST RUN.

At a trade's ENTRY time E (the start of the minute in which the entry fills, as batch 95) only regular-session
QQQ 1-minute bars that have CLOSED by E are used (TQQQ lines read QQQ, as batch 95). 10-minute bars: bucket
(m - 570) // 10 of the 1-minute bars from 09:30; a 10-minute bar is COMPLETED when its start + 10 min <= E;
the completed bars are the buckets that have bars, in time order (a bucket with no 1-minute bar is skipped).
  DAY read (Jose, 14 Dec 2026), all day, every card: needs >= 3 completed 10-minute bars, else NEUTRAL.
      hi_i = index of the completed bar with the day's highest high (the latest if tied); lo_i = index of the
      bar with the lowest low (the latest if tied); len = number of completed bars. DOWN if hi_i > lo_i AND
      hi_i <= len - 3 AND both of the last two completed bars have highs < the day high. UP if lo_i > hi_i AND
      lo_i <= len - 3 AND both of the last two completed bars have lows > the day low. Else NEUTRAL.
  OPEN read (as batch 97): only when 09:50 <= E < 10:30, the last two completed 10-minute bars: later high <
      earlier high AND later low < earlier low = DOWN; both higher = UP; else NEUTRAL. A missing bucket =
      NEUTRAL. Outside that window NEUTRAL.
  CARD filter: batch 95's F1, F2 or F4 (run_batch95.Trend, definitions unchanged), chosen by desk.py card_filter
      (imported) on batch 95's card id, as batch 97.
  V2 (full live rule, 98fca63): checks = the card filter (but F4 is skipped when DAY is not NEUTRAL) + DAY +
      OPEN. A long is DROPPED if any check says DOWN; a short is DROPPED if any check says UP. Exits unchanged;
      a dropped trade is not replaced.
  Also reported: DAY alone, OPEN alone, the card filter alone (must equal batch 95's line, a check) and V2a =
  the batch 97 rule (OPEN + card filter, no DAY), for comparison.

REPORT per card (batch 95 format): trades, win %, total $, avg $ per trade, per-trade t = mean / (sample sd /
sqrt(n)); all years, 2016-2021 and 2022-2026 (TQQQ lines: their two years split at 2025-12-02). GATE (batch
95's rule): a filter helps a card only if the filtered average per trade beats the unfiltered average in BOTH
halves AND the dropped trades are net negative. Even then: a new card version, pre-registered, then paper.
Usage: python3 -I research/run_batch97b.py > trader/research/batch97b_out.txt
"""
import datetime as dt
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_batch95 as b95  # noqa: E402
import run_batch97 as b97  # noqa: E402
import desk  # noqa: E402  (trader-desk is on sys.path via run_batch95)

SUMMARY = []


class TrendDay(b97.TrendV2):
    def day_read(self, d, E):
        D = self.D.get(d)
        if D is None:
            return 0
        c = (E - D["t930"]) // 600
        g = self.b10[d]
        m10 = [g[k] for k in sorted(g) if k <= c - 1]
        n = len(m10)
        if n < 3:
            return 0
        hi_i = max(range(n), key=lambda i: (m10[i][0], i))
        lo_i = min(range(n), key=lambda i: (m10[i][1], -i))
        hi, lo = m10[hi_i][0], m10[lo_i][1]
        if hi_i > lo_i and hi_i <= n - 3 and all(x[0] < hi for x in m10[-2:]):
            return -1
        if lo_i > hi_i and lo_i <= n - 3 and all(x[1] > lo for x in m10[-2:]):
            return 1
        return 0


def report(cid, rows, trend, h1=None, note=""):
    """rows: [(date, entry_ts, side, dollars)]. Replaces run_batch95.report for this batch."""
    h1 = h1 or (lambda d: d.year <= 2021)
    lab = ("2016-2021", "2022-2026") if h1(dt.date(2021, 6, 1)) and not h1(dt.date(2022, 6, 1)) else \
        ("first half", "second half")
    base_id = cid.split(" ")[0]
    fname = desk.card_filter(base_id)
    fi = b97.FIDX[fname]
    F = [(r, trend.get(r[0], r[1])[fi], trend.open_read(r[0], r[1]), trend.day_read(r[0], r[1])) for r in rows]
    nl = sum(1 for r in rows if r[2] > 0)
    print("   %d trades (%d long, %d short)%s; card filter (desk.py card_filter): %s" % (
        len(rows), nl, len(rows) - nl, note, fname))
    print("   %-18s %-66s | %-10s %-41s | %s" % ("", "all years", "", lab[0], lab[1]))

    def line(tag, sel):
        a = b95.stats([r[3] for r in sel])
        x = b95.stats([r[3] for r in sel if h1(r[0])])
        y = b95.stats([r[3] for r in sel if not h1(r[0])])
        print("   %-18s %s | %s | %s" % (tag, b95.f_all(a), b95.f_half(x), b95.f_half(y)))
        return a, x, y

    def v2(r, cf, op, dy):
        cf_used = not (fname == "F4" and dy != 0)
        return (not cf_used or b95.kept(cf, r[2])) and b95.kept(dy, r[2]) and b95.kept(op, r[2])

    base = line("none", rows)
    out = {"card": base_id, "filter": fname, "base": base, "f": {}}
    tests = (("V2", v2),
             ("DAY", lambda r, cf, op, dy: b95.kept(dy, r[2])),
             ("OPEN", lambda r, cf, op, dy: b95.kept(op, r[2])),
             (fname, lambda r, cf, op, dy: b95.kept(cf, r[2])),
             ("V2a", lambda r, cf, op, dy: b95.kept(cf, r[2]) and b95.kept(op, r[2])))
    for name, fn in tests:
        keep = [r for r, cf, op, dy in F if fn(r, cf, op, dy)]
        drop = [r for r, cf, op, dy in F if not fn(r, cf, op, dy)]
        fk = line(name + " kept", keep)
        fd = line(name + " dropped", drop)
        ok = (fk[1]["n"] > 0 and fk[2]["n"] > 0 and fk[1]["avg"] > base[1]["avg"] and fk[2]["avg"] > base[2]["avg"]
              and fd[0]["n"] > 0 and fd[0]["total"] < 0)
        print("   %s gate: avg %s %+.2f vs %+.2f, %s %+.2f vs %+.2f, dropped net $%+.0f -> %s" % (
            name, lab[0], fk[1]["avg"], base[1]["avg"], lab[1], fk[2]["avg"], base[2]["avg"], fd[0]["total"],
            "PASS" if ok else "FAIL"))
        out["f"][name] = (fk, fd, ok)
    for side, sname, order in ((1, "long", (1, -1, 0)), (-1, "short", (-1, 1, 0))):
        for fv in order:
            sel = [r for r, cf, op, dy in F if r[2] == side and dy == fv]
            line("  DAY %s %s" % (sname, {1: "UP", -1: "DOWN", 0: "NEUT"}[fv]), sel)
    SUMMARY.append(out)
    print()


def summary_table():
    print("SUMMARY (per-trade $, all years; gate = batch 95's rule; CF = the card's own batch 95 filter;"
          " V2 = full 98fca63 rule)")
    print("%-28s %-3s %6s %8s %6s | %6s %8s %6s %-4s | %6s %8s %6s %-4s | %6s %8s %6s %8s %8s %9s %-4s" % (
        "card", "CF", "n", "avg", "t", "DAY n", "avg", "t", "gate", "OPEN n", "avg", "t", "gate",
        "V2 n", "avg", "t", "avg H1", "avg H2", "dropped$", "gate"))
    for o in SUMMARY:
        b = o["base"][0]
        dy, p, v = o["f"]["DAY"], o["f"]["OPEN"], o["f"]["V2"]
        print("%-28s %-3s %6d %+8.2f %+6.2f | %6d %+8.2f %+6.2f %-4s | %6d %+8.2f %+6.2f %-4s |"
              " %6d %+8.2f %+6.2f %+8.2f %+8.2f %+9.0f %-4s" % (
                  o["card"][:28], o["filter"], b["n"], b["avg"], b["t"],
                  dy[0][0]["n"], dy[0][0]["avg"], dy[0][0]["t"], "PASS" if dy[2] else "fail",
                  p[0][0]["n"], p[0][0]["avg"], p[0][0]["t"], "PASS" if p[2] else "fail",
                  v[0][0]["n"], v[0][0]["avg"], v[0][0]["t"], v[0][1]["avg"], v[0][2]["avg"], v[1][0]["total"],
                  "PASS" if v[2] else "fail"))
        print("%-28s unfiltered avg H1 %+.2f H2 %+.2f; DAY dropped $%+.0f; OPEN dropped $%+.0f" % (
            "", o["base"][1]["avg"], o["base"][2]["avg"], dy[1][0]["total"], p[1][0]["total"]))


def main():
    b95.report = report
    days = b95.b88.load()
    trend = TrendDay(days)
    print("Batch 97b: trend gate version 2 with the DAY read (desk.py 98fca63: card filter, F4 skipped when DAY")
    print("has a direction, + DAY all day + OPEN 09:50-10:30) on every batch 95 card. Filter data QQQ 1-minute"
          " %s..%s.\nPer-trade dollars after each card's own costs. Rules committed before the run.\n"
          % (min(trend.D), max(trend.D)))
    sys.stdout.flush()
    b95.desk_route(days, trend)
    sys.stdout.flush()
    b95.b88_route(days, trend)
    sys.stdout.flush()
    del days
    print("RESEARCH ROUTE\n")
    b95.vc_route(trend)
    b95.mretest_route(trend)
    b95.jb_route(trend)
    b95.bb_route(trend)
    b95.mtouch_route(trend)
    b95.new_cards_route(trend)
    summary_table()


if __name__ == "__main__":
    main()
