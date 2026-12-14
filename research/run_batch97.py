"""Batch 97: the trend gate version 2 (trader-desk/desk.py card_filter, trend_read, trend_gate as committed in
aa64a0e; trader-desk/TREND_GATE.md "Version 2") on every card that research/run_batch95.py covers, over the
same history and with batch 95's own trade generators, costs and Trend class. Research only: no orders, no
broker calls, nothing here changes desk.py, a card or a running line. THIS DEFINITION WAS WRITTEN AND
COMMITTED BEFORE THE SCRIPT WAS FIRST RUN.

THE FILTER "V2". At a trade's ENTRY time E (the start of the minute in which the entry fills, as batch 95)
only regular-session QQQ 1-minute bars that have CLOSED by E are used (TQQQ lines read QQQ, as batch 95).
  OPEN read (Jose, 14 Dec 2026): 10-minute bars from 09:30 (bucket (m - 570) // 10 of the 1-minute bars).
      Only when 09:50 <= E < 10:30: take the last two COMPLETED 10-minute bars (bucket start + 10 min <= E).
      Later high < earlier high AND later low < earlier low = DOWN; later high > earlier high AND later
      low > earlier low = UP; else NEUTRAL. A missing bucket = NEUTRAL. Outside that window NEUTRAL.
  CARD filter: batch 95's F1, F2 or F4 (run_batch95.Trend, definitions unchanged), chosen by desk.py
      card_filter (imported, not copied) applied to batch 95's card id: names containing "-mp" -> F1;
      "control", "i2c", "jb" or "46" -> F4; "o1", "lag1" or "vc-" -> F2; everything else -> F1.
      Examples: i2-noise-band-qqq F1, i2c-noise-band-qqq-control F4, v-qqq-o1 F2, i46-... F4,
      v-qqq-vc-lag1 F2, v-qqq-jb1-bb F4, m-qqq-mix-a:o1_cap25 F2, m-qqq-mix-a:card46 F4, v-qqq-o1-mp F1.
  V2: a long is DROPPED if the OPEN read OR the card filter says DOWN; a short is DROPPED if either says UP.
      Exits unchanged; a dropped trade is not replaced.
  Also reported: the OPEN read alone (no card filter), to show what the open read adds, and the card filter
  alone (must equal batch 95's line for that filter, a check).

REPORT per card (batch 95 format): trades, win %, total $, avg $ per trade, per-trade t = mean / (sample sd /
sqrt(n)); all years, 2016-2021 and 2022-2026 (TQQQ lines: their two years split at 2025-12-02). GATE (batch
95's rule): a filter helps a card only if the filtered average per trade beats the unfiltered average in BOTH
halves AND the dropped trades are net negative. Even then: a new card version, pre-registered, then paper.
Usage: python3 -I research/run_batch97.py > trader/research/batch97_out.txt
"""
import datetime as dt
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_batch95 as b95  # noqa: E402
import desk  # noqa: E402  (trader-desk is on sys.path via run_batch95)

FIDX = {"F1": 0, "F2": 1, "F4": 3}
SUMMARY = []


class TrendV2(b95.Trend):
    def __init__(self, days):
        b95.Trend.__init__(self, days)
        self.b10 = {}
        for d in sorted(days):
            if d not in self.D:
                continue
            end = 780 if b95.di.is_early_close(d) else 960
            g = {}
            for x in days[d]:
                if 570 <= x["m"] < end:
                    k = (x["m"] - 570) // 10
                    h, lo = g.get(k, (-1e18, 1e18))
                    g[k] = (max(h, x["h"]), min(lo, x["l"]))
            self.b10[d] = g

    def open_read(self, d, E):
        D = self.D.get(d)
        if D is None:
            return 0
        t930 = D["t930"]
        if not (t930 + 20 * 60 <= E < t930 + 60 * 60):
            return 0
        c = (E - t930) // 600
        a, b = self.b10[d].get(c - 2), self.b10[d].get(c - 1)
        if not (a and b):
            return 0
        return -1 if (b[0] < a[0] and b[1] < a[1]) else (1 if (b[0] > a[0] and b[1] > a[1]) else 0)


def report(cid, rows, trend, h1=None, note=""):
    """rows: [(date, entry_ts, side, dollars)]. Replaces run_batch95.report for this batch."""
    h1 = h1 or (lambda d: d.year <= 2021)
    lab = ("2016-2021", "2022-2026") if h1(dt.date(2021, 6, 1)) and not h1(dt.date(2022, 6, 1)) else \
        ("first half", "second half")
    base_id = cid.split(" ")[0]
    fname = desk.card_filter(base_id)
    fi = FIDX[fname]
    F = [(r, trend.get(r[0], r[1])[fi], trend.open_read(r[0], r[1])) for r in rows]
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

    base = line("none", rows)
    out = {"card": base_id, "filter": fname, "base": base, "f": {}}
    tests = (("V2", lambda r, cf, op: b95.kept(cf, r[2]) and b95.kept(op, r[2])),
             (fname, lambda r, cf, op: b95.kept(cf, r[2])),
             ("OPEN", lambda r, cf, op: b95.kept(op, r[2])))
    for name, fn in tests:
        keep = [r for r, cf, op in F if fn(r, cf, op)]
        drop = [r for r, cf, op in F if not fn(r, cf, op)]
        fk = line(name + " kept", keep)
        fd = line(name + " dropped", drop)
        ok = (fk[1]["n"] > 0 and fk[2]["n"] > 0 and fk[1]["avg"] > base[1]["avg"] and fk[2]["avg"] > base[2]["avg"]
              and fd[0]["n"] > 0 and fd[0]["total"] < 0)
        print("   %s gate: avg %s %+.2f vs %+.2f, %s %+.2f vs %+.2f, dropped net $%+.0f -> %s" % (
            name, lab[0], fk[1]["avg"], base[1]["avg"], lab[1], fk[2]["avg"], base[2]["avg"], fd[0]["total"],
            "PASS" if ok else "FAIL"))
        out["f"][name] = (fk, fd, ok)
    extra = [r for r, cf, op in F if b95.kept(cf, r[2]) and not b95.kept(op, r[2])]
    line("dropped by OPEN only", extra)
    for side, sname, order in ((1, "long", (1, -1, 0)), (-1, "short", (-1, 1, 0))):
        for fv in order:
            sel = [r for r, cf, op in F if r[2] == side and op == fv]
            line("  OPEN %s %s" % (sname, {1: "UP", -1: "DOWN", 0: "NEUT"}[fv]), sel)
    SUMMARY.append(out)
    print()


def summary_table():
    print("SUMMARY (per-trade $, all years; gate = batch 95's rule; CF = the card's own batch 95 filter)")
    print("%-28s %-3s %6s %8s %6s | %6s %8s %6s %-4s | %6s %8s %6s %8s %8s %9s %-4s | %6s %8s %6s %9s %-4s" % (
        "card", "CF", "n", "avg", "t", "CF n", "avg", "t", "gate", "V2 n", "avg", "t", "avg H1", "avg H2",
        "dropped$", "gate", "OPEN n", "avg", "t", "dropped$", "gate"))
    for o in SUMMARY:
        b = o["base"][0]
        c, v, p = o["f"][o["filter"]], o["f"]["V2"], o["f"]["OPEN"]
        print("%-28s %-3s %6d %+8.2f %+6.2f | %6d %+8.2f %+6.2f %-4s | %6d %+8.2f %+6.2f %+8.2f %+8.2f %+9.0f %-4s |"
              " %6d %+8.2f %+6.2f %+9.0f %-4s" % (
                  o["card"][:28], o["filter"], b["n"], b["avg"], b["t"],
                  c[0][0]["n"], c[0][0]["avg"], c[0][0]["t"], "PASS" if c[2] else "fail",
                  v[0][0]["n"], v[0][0]["avg"], v[0][0]["t"], v[0][1]["avg"], v[0][2]["avg"], v[1][0]["total"],
                  "PASS" if v[2] else "fail",
                  p[0][0]["n"], p[0][0]["avg"], p[0][0]["t"], p[1][0]["total"], "PASS" if p[2] else "fail"))
        print("%-28s unfiltered avg H1 %+.2f H2 %+.2f" % ("", o["base"][1]["avg"], o["base"][2]["avg"]))


def main():
    b95.report = report
    days = b95.b88.load()
    trend = TrendV2(days)
    print("Batch 97: trend gate version 2 (desk.py aa64a0e: OPEN read 09:50-10:30 + the card's batch 95 filter)")
    print("on every batch 95 card. Filter data QQQ 1-minute %s..%s. Per-trade dollars after each card's own costs."
          " Rules committed before the run.\n" % (min(trend.D), max(trend.D)))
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
