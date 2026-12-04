"""Strategy batch 27: earnings-cluster days on QQQ (Jose, 4 Dec 2026: "test the earnings cluster next").
Research only. RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN OF THIS BATCH.

Source: Chen, Cohen and Wang, "Famous Firms, Earnings Clusters, and the Stock Market" (SSRN 3685452),
read in full by Instinct (Instinct's file, entry 1; Read there, Reported here). S&P 500, 1999-2018:
the market rises on days when many FAMOUS firms will report AFTER the close (PM clusters). Cluster days =
the 3 days with the most famous-firm PM announcements in each January, April, July and October (about
12 a year). The premium: about 34 bps close to close, about 23 bps of it from 09:30 to 16:00 on the
cluster day (t about 4); AM clusters show none. "Famous" = Dow Jones earnings articles about the firm in
the previous year. The authors report a 95% overlap between clusters known in advance and after the fact.

Ours (Judgment where the paper's data is not available):
  Firms: today's Nasdaq-100 (the desk's list plus the 4 names it leaves out on volume; GOOG dropped for
    GOOGL): firms that left the index (Yahoo, Dell, ...) are missing, which loses some cluster days
    (noise), it does not pick days by later returns.
  Fame weight: a firm's average daily dollar volume (Yahoo close x volume) over the PREVIOUS calendar
    year (200+ days needed), standing in for news coverage (both are dominated by the same giants).
  Announcements: SEC 8-K Item 2.02 acceptance times in New York time (sec_earnings_fetch.py, fixed to
    New York time before this batch). PM = accepted 16:00-23:59 on a trading day; AM = before 09:30.
  Cluster size of a day = the sum of the fame weights of its PM announcers. In each Jan, Apr, Jul and Oct
    the 3 trading days with the largest size (ties at third place all kept).
  Actual filing dates are used (after the fact); big firms announce their dates weeks ahead.
E1  long QQQ at the 09:30 open, sell at the close, on PM cluster days. 1x. Yahoo daily open/close
    (checked against our 1-minute data in batch 26), Jan 2005 - Nov 2026.
Sensitivity (all must be positive for a pass): E1-5 top 5 days; E1-1 top 1 day; E1-09:31 (1-minute
    bars 2016-2026, entry at the 09:31 bar's open, a more realistic fill).
Information: E1b days when one of the 3 most famous firms of the year reports after the close (the
    paper's lighter variant); the overnight leg before cluster days (not tradable); E1 by period
    2005-2015 / 2016-2026 / 2019-2026 (after the paper's sample).
Travel: E1 on SPY (the paper's market).
Controls: C-AM (top 3 AM cluster days, same months; the paper finds no premium); C-other (every other
    day of Jan, Apr, Jul and Oct, long); C-random (3 random trading days of each such month, seed 27);
    C-offmonths (top 3 PM cluster days of Feb, May, Aug and Nov).
Power check, written before the run: QQQ's open-to-close spread is about 1.1-1.3% a day. About 260
    cluster days 2005-2026: a true 23 bps edge gives an expected t of about 3.1; 2023+ has about 47
    days, expected t about 1.3. So the 2023+ gate (t >= 2) will most likely fail even if the effect is
    real; if E1 fails only there, it is recorded as an underpowered near miss, not proposed (Jose decides
    on gates).
Gates (unchanged): costs $0.0035/share + 1 cent each side (also 2 cents); t >= 3 over the full sample;
    2016-2026 positive; 2023+ positive with t >= 2; beats C-AM, C-other and C-random; positive on SPY.
"""
import collections
import datetime
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import index_engine as ie  # noqa: E402
import run_batch26 as b26  # noqa: E402
import run_qqq_more as rq  # noqa: E402

ROOT = ie.ROOT
START, END = datetime.date(2005, 1, 1), datetime.date(2026, 11, 30)
SEASON = (1, 4, 7, 10)
OFF = (2, 5, 8, 11)


def fame_weights(names):
    w = collections.defaultdict(dict)          # year -> {sym: weight}
    for s in names:
        p = os.path.join(ROOT, "yahoo", s + ".json")
        if not os.path.exists(p):
            continue
        by = collections.defaultdict(list)
        for ds, r in json.load(open(p)).items():
            if r[5]:
                by[int(ds[:4])].append(r[3] * r[5])
        for yr, xs in by.items():
            if len(xs) >= 200:
                w[yr + 1][s] = sum(xs) / len(xs)
    return w


def announcers(earn, cal, session):
    out = collections.defaultdict(set)
    for s, rows in earn.items():
        for ds, t in rows:
            d = datetime.date.fromisoformat(ds)
            if d not in cal:
                continue
            if (session == "PM" and t >= "16:00:00") or (session == "AM" and t < "09:30:00"):
                out[d].add(s)
    return out


def cluster_days(ann, w, cal_sorted, months, k):
    size = {d: sum(w.get(d.year, {}).get(s, 0.0) for s in syms) for d, syms in ann.items()}
    by = collections.defaultdict(list)
    for d in cal_sorted:
        if d.month in months and size.get(d, 0.0) > 0:
            by[(d.year, d.month)].append(d)
    pick = set()
    for days in by.values():
        days.sort(key=lambda d: -size[d])
        if len(days) > k:
            cut = size[days[k - 1]]
            days = [d for d in days if size[d] >= cut]
        pick |= set(days)
    return pick


def longs(days, px):
    return {d: [(px[d][0], px[d][3], 1.0)] for d in sorted(days) if d in px and START <= d <= END}


def show(nm, res, alld):
    for label, slip in (("$0.0035 + 1 cent", 0.01), ("$0.0035 + 2 cents", 0.02)):
        per = {d: ie.day_return(v, 0.0035, slip) for d, v in res.items()}
        if not per:
            print("  %s: no trades" % nm)
            return
        s = rq.line(nm, label, alld, per)
        if slip == 0.01:
            parts = []
            for lab, keep in (("2005-15", lambda d: d.year <= 2015), ("2016+", lambda d: d.year >= 2016),
                              ("2019+", lambda d: d.year >= 2019)):
                xs = [per[d] for d in sorted(per) if keep(d)]
                parts.append("%s t %.2f (%d)" % (lab, rq.tstat(xs), len(xs)))
            print("      %s; by year: %s" % ("; ".join(parts), s.get("by_year")))


def main():
    q, spy = b26.yd("QQQ"), b26.yd("SPY")
    cal_sorted = sorted(d for d in q if d <= END)
    cal = set(cal_sorted)
    alld = [d for d in cal_sorted if d >= START]
    earn = json.load(open(os.path.join(ROOT, "sec", "earnings_ndx.json")))
    w = fame_weights(sorted(earn))
    pm, am = announcers(earn, cal, "PM"), announcers(earn, cal, "AM")
    print("Firms %d; PM announcement days %d, AM %d; QQQ %s to %s (%d days)\n"
          % (len(earn), len(pm), len(am), alld[0], alld[-1], len(alld)))
    for yr in (2005, 2016, 2026):
        top = sorted(w.get(yr, {}).items(), key=lambda kv: -kv[1])[:5]
        print("  fame weights %d (previous year's dollar volume), top 5: %s"
              % (yr, ", ".join("%s %.1fbn" % (s, v / 1e9) for s, v in top)))
    e1 = cluster_days(pm, w, cal_sorted, SEASON, 3)
    rng = random.Random(27)
    rand = set()
    by = collections.defaultdict(list)
    for d in alld:
        if d.month in SEASON:
            by[(d.year, d.month)].append(d)
    for days in by.values():
        rand |= set(rng.sample(days, min(3, len(days))))
    top3 = {yr: set(s for s, _ in sorted(v.items(), key=lambda kv: -kv[1])[:3]) for yr, v in w.items()}
    e1b = {d for d, syms in pm.items() if syms & top3.get(d.year, set())}
    other = {d for d in alld if d.month in SEASON and d not in e1}
    print()
    runs = [("E1 PM clusters, top 3, QQQ", longs(e1, q)),
            ("E1-5 top 5 days", longs(cluster_days(pm, w, cal_sorted, SEASON, 5), q)),
            ("E1-1 top 1 day", longs(cluster_days(pm, w, cal_sorted, SEASON, 1), q)),
            ("E1b a top-3 firm reports after close", longs(e1b, q)),
            ("E1 on SPY (travel)", longs(e1, spy)),
            ("C-AM top 3 AM clusters", longs(cluster_days(am, w, cal_sorted, SEASON, 3), q)),
            ("C-other other season days", longs(other, q)),
            ("C-random 3 random season days", longs(rand, q)),
            ("C-offmonths top 3, Feb/May/Aug/Nov", longs(cluster_days(pm, w, cal_sorted, OFF, 3), q))]
    for nm, res in runs:
        print("  %s: %d days" % (nm, len(res)))
        show(nm, res, alld)
    print("\n== information: the overnight leg before E1's days (previous close to the open; not tradable)")
    prev_of = {cal_sorted[i]: cal_sorted[i - 1] for i in range(1, len(cal_sorted))}
    xs = [q[d][0] / q[prev_of[d]][3] - 1 for d in sorted(runs[0][1]) if prev_of.get(d) in q]
    print("  overnight before cluster days: avg %+.3f%% t %.2f (%d)" % (100 * sum(xs) / len(xs), rq.tstat(xs), len(xs)))
    print("\n== E1-09:31: 1-minute QQQ 2016-2026, entry at the 09:31 bar's open, exit at the close")
    days, _ = ie.load("QQQ")
    mins = dict(days)
    res = {d: [(mins[d][1][1], mins[d][-1][4], 1.0)] for d in sorted(e1) if d in mins}
    rq.line("E1-09:31 1-minute", "$0.0035 + 1 cent", [d for d, _ in days],
            {d: ie.day_return(v, 0.0035, 0.01) for d, v in res.items()})


if __name__ == "__main__":
    main()
