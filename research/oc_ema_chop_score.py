"""Score batch 148's EMA trades by day type (rules: research/oc_ema_chop_prereg.md). Research only, no orders."""
import csv
import math
import os
import statistics as st
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import oc_take_study as ots  # noqa: E402  (labels(): CHOP / TREND / OTHER, frozen definitions)

ROOT = os.path.dirname(HERE)


def t(xs):
    if len(xs) < 2 or st.stdev(xs) == 0:
        return float("nan")
    return st.mean(xs) / (st.stdev(xs) / math.sqrt(len(xs)))


def main():
    lab = ots.labels()
    rows = list(csv.DictReader(open(os.path.join(ROOT, "trader", "research", "batch148_trades.csv"))))
    by = {}
    for r in rows:
        by.setdefault((r["card"], r["mode"]), []).append(r)
    print("EMA cards by day type (batch 148 trades, $ at 2 cents a share a side). IS 2016-2022, OOS 2023-2026-12-10.")
    verdicts = []
    for (card, mode), rs in sorted(by.items()):
        print("\n== %s  mode %s" % (card, mode))
        cell = {}
        for typ in ("CHOP", "TREND", "OTHER", "ALL"):
            for per in ("IS", "OOS", "all"):
                xs = [float(r["pnl_2c"]) for r in rs
                      if (typ == "ALL" or lab.get(r["date"]) == typ)
                      and (per == "all" or (per == "IS") == (r["date"] < "2023"))]
                cell[(typ, per)] = xs
                if xs:
                    print("  %-5s %-3s n %5d won %5.1f%% $/tr %+8.2f total %+10.0f t %+5.2f" % (
                        typ, per, len(xs), 100.0 * sum(x > 0 for x in xs) / len(xs), st.mean(xs), sum(xs), t(xs)))
        if mode.upper().startswith("T100"):
            m = lambda k: st.mean(cell[k]) if cell[k] else float("nan")  # noqa: E731
            works = m(("CHOP", "IS")) > 0 and m(("CHOP", "OOS")) > 0 and t(cell[("CHOP", "all")]) >= 2
            better = m(("CHOP", "IS")) > m(("TREND", "IS")) and m(("CHOP", "OOS")) > m(("TREND", "OOS"))
            verdicts.append("%s: works on choppy days %s; better on choppy than trend days %s" % (
                card, "PASS" if works else "FAIL", "YES" if better else "NO"))
    print("\nVERDICTS (T100 mode, prereg rule):")
    for v in verdicts:
        print("  " + v)


if __name__ == "__main__":
    main()
