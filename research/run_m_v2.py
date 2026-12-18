"""M v2: the M-top short on 1-minute bars, reopened by Jose (Fri 18 Dec 2026 ~12:45 ET: "for brain to start developing
the m stratergy", after his chart "m move" of the day's QQQ M). Window 4 "Shorts JM" (QQQ, paper, same day, short
only; job: offset the long cards when they buy tops). Family `m-top`, idea I-20261218-M2.

History (cited in the prereg, not repeated): the M family was CLOSED on 8 Dec 2026 by the batch 69 stopping rule after
about 140 versions (batch 64: 60, batch 66: 24, batch 66b: 24, batch 69: 32), all on 5-minute bars with P1 confirmed
by two lower 5-minute highs, a fixed drop of 0.20/0.30/0.50%, at least 30 minutes between the peaks, entries 10:30 to
15:00: early touch FAIL, two red candles about flat, neck break E3 (5-minute close, stop halfway, measured-move target)
about flat, RS-2 FAIL, RS-4 (neck break, breakout-bar stop at the candle's open) D2 near miss far below t 3. Also tried:
the 11 Dec M-touch quick look and its real-time rerun (look-ahead found, t -2.57), batch 55 double-top limit retest.
Every prior try is counted in the family DSR (prereg: 150 prior tries + 4 = N 154).

What is new here (and only this is tested):
  1. the M on 1-minute bars, sized by the day's ATR14 (middle low 0.10 to 0.60 ATR14 below the first top), 10 to 120
     minutes between the tops: the fast Ms Jose sees on 1- and 2-minute candles, which the 5-minute M could not see;
  2. the short on the first 1-MINUTE close below the neck, stop 5 cents above the higher top, target 1R;
  3. the trend-day context: a straight climb into the first top (top third of dev Ms by ER over 120 minutes), fills
     11:30..14:00;
  4. on that context: a volume fade on the second top (1-minute bars) and a close under the lower Bollinger 20/2 band
     on the break (Jose's chart).
The M detector is trader-desk/m_journal.py find_ms (the live journal uses the same code).

Research only, shadow: no orders, no broker or Alpaca trading calls, no change to any card, window, runner or scheduled
task. Windows 1, 2 and 3 stay FROZEN. A PASS is only a candidate for a draft card for window 4 (Major first, shadow).

Reused, not edited: research/run_candle_exhaust.py (setup: QQQ 1-minute SIP through run_batch88 with the 1-minute
volume, the 2,664 trade days 2016-04-01..2026-12-10 of the batch 149 engine; day labels) and through it
research/run_chop_cards.py (the minute simulator, stop first, 1 cent + $0.0035 a share a side judged, 2 cents
information, $100 risk capped at floor(200,000 / entry), one trade at a time, flat 15:54 or 5 minutes before an early
close, the vector re-score, the random-entry control drawn at or after the real fill minute only, ATR14) and
research/run_desk_chop_exit.py (t, 20-day block bootstrap t, periods dev 2016-04-01..2021-12-31, check 2022-2023,
hold 2024-01-01..2026-12-10).

Modes:
  MV_DESCRIBE=1  dev days only, no $: Ms per year, shape distributions, and E_HI = the 66.67th percentile of er_t1
                 over every dev M with a second top (frozen into trader-desk/m_journal.py before scoring).
  MV_SMOKE=1     counts only (trades per period per trial), no $.
  MV_LIVE=YYYY-MM-DD  the frozen rule on that day's Alpaca IEX bars (data only), via m_journal.
  (none)         the pre-registered scoring run (prereg trader/research/m_v2/prereg.md, outside git; sha256 below).

Usage: RESEARCH_DATA=<data dir> nice -n 10 python3 -I research/run_m_v2.py > trader/research/m_v2/out.txt
"""
import csv
import datetime as dt
import hashlib
import json
import os
import sys
from collections import Counter, defaultdict

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "trader-desk"))
import run_candle_exhaust as ce  # noqa: E402
import m_journal as mj  # noqa: E402

cc = ce.cc
dce = cc.dce
REPO = os.path.dirname(HERE)
RES = os.path.join(REPO, "trader", "research")
OUTDIR = os.path.join(RES, "m_v2")
PREREG = os.path.join(OUTDIR, "prereg.md")
PREREG_SHA256 = "47474b2ade0bf9ed504f4e77893ede83f4d8fe048fb3ded5c0579acc5c74d785"
SEED = 20261218
DEV_END = dt.date(2021, 12, 31)
HOLD = ce.HOLD
TRIALS = mj.TRIALS
PRIOR_M_TRIES = 150   # batches 64 (60) + 66 (24) + 66b (24) + 69 (32) + 11 Dec quick look and rerun (9) + batch 55 (1)
NEWBASE = os.path.join(RES, "newbase_trades.csv")
EV = {}


# ---------------------------------------------------------------- the Ms of every session

def day_arrays(d):
    x = cc.X[d]
    return ([int(v) for v in x["m"]], x["o"].tolist(), x["h"].tolist(), x["l"].tolist(), x["c"].tolist(),
            x["v"].tolist())


def events(d):
    if d not in EV:
        i = cc.SESS.index(d)
        pc = cc.X[cc.SESS[i - 1]]["c"][-1] if i > 0 else None
        m, o, h, l, c, v = day_arrays(d)
        EV[d] = mj.find_ms(m, o, h, l, c, v, cc.X[d]["ATR14"], float(pc) if pc is not None else None)
    return EV[d]


def sigs(days, trial):
    out = {}
    for d in days:
        x = cc.X[d]
        m, o = [int(v) for v in x["m"]], x["o"].tolist()
        L = []
        for ev in events(d):
            if ev["brk_i"] is None:
                continue
            p = mj.short_plan(ev, m, o, ev["brk_i"], x["F"])
            q = mj.short_plan(ev, m, o, ev["bb_i"], x["F"]) if ev["bb_i"] is not None else None
            tr = mj.trials_of(ev, m, p[0] if p else None, q[0] if q else None)
            if trial not in tr:
                continue
            use, kb = (q, ev["bb_i"]) if trial == "M2-TREND-BB" else (p, ev["brk_i"])
            jf, P, S, T = use
            info = {"t1_m": m[ev["t1_i"]], "t1": ev["t1"], "t2": ev["t2"], "neck": ev["neck"], "gap": ev["gap_min"],
                    "depth_atr": round(ev["depth_atr"], 3), "er": round(ev["er_t1"] or 0, 3),
                    "vr": round(ev.get("vol_ratio") or -1, 3), "f4": ev["f4"]}
            L.append((jf, -1, P, S, T, False, kb, info))
        if L:
            out[d] = sorted(L, key=lambda z: z[0])
    return out


def all_trades():
    return {t: cc.run_trades(sigs(cc.DATES, t), HOLD) for t in TRIALS}


# ---------------------------------------------------------------- Step A: describe (dev only, no $)

def describe():
    ce.setup()
    dev = [d for d in cc.DATES if d <= DEV_END]
    print("STEP A (dev days only: %d, %s..%s). No check or hold day is read. No $." % (len(dev), dev[0], dev[-1]))
    evs = [(d, ev) for d in dev for ev in events(d)]
    ers = [ev["er_t1"] for _d, ev in evs if ev["er_t1"] is not None]
    e_hi = float(np.percentile(ers, 100 * 2 / 3.0))
    print("Ms with a second top: %d (%.1f a year); with a neck break: %d; busted: %d; expired: %d" % (
        len(evs), len(evs) / 5.75, sum(ev["brk_i"] is not None for _d, ev in evs),
        sum(str(ev["outcome"]).startswith("busted") for _d, ev in evs),
        sum(str(ev["outcome"]).startswith("expired") for _d, ev in evs)))
    print("E_HI = 66.67th percentile of er_t1 over these %d Ms (numpy linear) = %.6f" % (len(ers), e_hi))
    print("   er_t1 quantiles 10/25/50/75/90: %s" % " ".join("%.3f" % np.percentile(ers, q) for q in (10, 25, 50, 75, 90)))
    for k, nm in (("depth_atr", "depth / ATR14"), ("gap_min", "minutes T1 to the second top"),
                  ("stretch_vwap_atr", "(T1 - VWAP) / ATR14")):
        a = [ev[k] for _d, ev in evs]
        print("   %-30s quantiles 10/25/50/75/90: %s" % (nm, " ".join("%.3f" % np.percentile(a, q)
                                                                          for q in (10, 25, 50, 75, 90))))
    br = [(d, ev) for d, ev in evs if ev["brk_i"] is not None]
    vr = [ev["vol_ratio"] for _d, ev in br if ev.get("vol_ratio") is not None]
    print("   neck breaks: volume fade (v2 < v1) %.1f%%; BB close within %d bars %.1f%%; F4 UP %.1f%%" % (
        100.0 * np.mean([x < 1 for x in vr]), mj.BB_WAIT, 100.0 * np.mean([ev["bb_i"] is not None for _d, ev in br]),
        100.0 * np.mean([ev["f4"] == 1 for _d, ev in br])))
    hrs = Counter(int(cc.X[d]["m"][ev["brk_i"]]) // 60 for d, ev in br)
    print("   neck breaks by hour: %s" % " ".join("%02d:%d" % (h_, hrs[h_]) for h_ in sorted(hrs)))
    yrs = Counter(d.year for d, _ev in br)
    print("   neck breaks per year: %s" % " ".join("%d:%d" % (y, yrs[y]) for y in sorted(yrs)))


# ---------------------------------------------------------------- scoring (frozen rule)

def frozen_ok():
    assert mj.E_HI is not None and PREREG_SHA256 is not None, "rules not frozen"
    h = hashlib.sha256(open(PREREG, "rb").read()).hexdigest()
    assert h == PREREG_SHA256, "prereg changed since the code froze it (%s)" % h


def smoke():
    frozen_ok()
    ce.setup()
    print("SMOKE (counts only, no $): trade days %d (%s..%s); E_HI %.6f" % (len(cc.DATES), cc.DATES[0], cc.DATES[-1],
                                                                           mj.E_HI))
    for name, tr in all_trades().items():
        print("   %-18s trades %5d days %4d per period %s vector re-score %s" % (
            name, len(tr), len({t["d"] for t in tr}), [sum(1 for t in tr if cc.pidx(t["d"]) == i) for i in range(3)],
            "same" if cc.recheck(tr, HOLD, False) else "DIFF"))


def t1_labels():
    lab = {}
    for r in csv.DictReader(open(ce.LABELS_CSV)):
        lab[dt.date.fromisoformat(r["date"])] = {"1": "TREND-UP", "-1": "TREND-DOWN"}.get(r["T1"], "no T1 trend")
    return np.array([lab.get(d, "NA") for d in cc.DATES])


def desk_series():
    D = ce.desk_series()
    lg = defaultdict(float)
    for r in csv.DictReader(open(NEWBASE)):
        if r["side"] == "1":
            lg[dt.date.fromisoformat(r["date"])] += float(r["usd"])
    D["NEWBASE longs"] = np.array([lg.get(d, 0.0) for d in cc.DATES])
    return D


def _stats(a):
    roll = np.convolve(a, np.ones(20), "valid") if len(a) >= 20 else np.array([a.sum()])
    return "total $%+9.0f | worst day $%+7.0f | worst 20-day $%+8.0f | maxDD $%7.0f | t %+5.2f" % (
        a.sum(), a.min(), roll.min(), cc.maxdd_daily(a), dce.tstat(a))


def desk_check(name, tr, a, DS, longs):
    hm = cc.pmask(2)
    on = a != 0
    out = {}
    print("  %s" % name)
    for k in ("W1 TAKE", "W2 TAKE", "W3 v3", "DESK", "NEWBASE longs"):
        b = DS[k]
        c_all = float(np.corrcoef(a, b)[0, 1]) if a.std() > 0 and b.std() > 0 else float("nan")
        c_on = float(np.corrcoef(a[on], b[on])[0, 1]) if on.sum() > 2 and a[on].std() > 0 else float("nan")
        out["corr " + k] = (c_all, c_on)
        print("   (a) corr with %-13s all days %+.3f | days the short traded %+.3f (n %d)" % (k, c_all, c_on, on.sum()))
    for per, m in (("hold", hm), ("all", np.ones(len(a), bool))):
        print("   (b) %-4s DESK          %s" % (per, _stats(DS["DESK"][m])))
        print("   (b) %-4s DESK + short  %s" % (per, _stats(DS["DESK"][m] + a[m])))
        print("   (b) %-4s short alone   %s" % (per, _stats(a[m])))
        out["desk " + per] = {"desk": float(DS["DESK"][m].sum()), "with": float((DS["DESK"][m] + a[m]).sum()),
                              "desk_maxdd": cc.maxdd_daily(DS["DESK"][m]),
                              "with_maxdd": cc.maxdd_daily(DS["DESK"][m] + a[m])}
    for k in ("DESK", "NEWBASE longs"):
        for per, m in (("all", np.ones(len(a), bool)), ("hold", hm)):
            b = DS[k][m]
            s = a[m]
            cut = np.percentile(b, 10)
            w = b <= cut
            print("   (c) worst 10%% of %-13s days (%s, n %d, cut $%+.0f): desk $%+.0f | short $%+.0f, traded on %d "
                  "of them, $/worst day %+.2f | short on the other days $/day %+.2f" % (
                      k, per, w.sum(), cut, b[w].sum(), s[w].sum(), (s[w] != 0).sum(), s[w].mean(), s[~w].mean()))
            out["worst10 %s %s" % (k, per)] = {"n": int(w.sum()), "short": float(s[w].sum()),
                                                "traded": int((s[w] != 0).sum())}
    # (d) the days the long cards bought near the top: NEWBASE long entries from 10 minutes before T1 to the short's fill
    for per in ("all", "hold"):
        n = 0
        lu = su = 0.0
        nl = 0
        for t in tr:
            if per == "hold" and cc.pidx(t["d"]) != 2:
                continue
            near = [z for z in longs.get(t["d"], []) if t["info"]["t1_m"] - 10 <= z[0] <= t["m"]]
            if not near:
                continue
            n += 1
            nl += len(near)
            lu += sum(z[1] for z in near)
            su += t["pnl"]
        print("   (d) %-4s shorts on Ms where a NEWBASE long entered from 10 min before T1 to the short's fill: %d "
              "(longs %d) | those longs $%+.0f | the shorts $%+.0f | net $%+.0f" % (per, n, nl, lu, su, lu + su))
        out["near_top " + per] = {"shorts": n, "longs": nl, "longs_usd": lu, "shorts_usd": su}
    return out


def main():
    frozen_ok()
    ce.setup()
    os.makedirs(OUTDIR, exist_ok=True)
    LAB = ce.day_labels()
    T1L = t1_labels()
    print("M v2 (prereg trader/research/m_v2/prereg.md sha256 %s). Trade days %d (%s..%s). 1 cent + $0.0035 a share a "
          "side judged; 2 cents information. Seed %d. E_HI %.6f (frozen from dev, no $)." % (
              PREREG_SHA256[:12], len(cc.DATES), cc.DATES[0], cc.DATES[-1], SEED, mj.E_HI))
    print("Frozen M (trader-desk/m_journal.py): DMIN %.2f DMAX %.2f ATR14, TOL %.4f, gap %d..%d min, break within %d "
          "min, BB %d/%g within %d bars, stop top + %.2f, target 1R, flat 15:54." % (
              mj.DMIN, mj.DMAX, mj.TOL, mj.GAP_MIN, mj.GAP_MAX, mj.BREAK_MAX, mj.BB_N, mj.BB_K, mj.BB_WAIT,
              mj.STOP_BUF))
    print("Day labels (day_labels.csv, split only): %s" % dict(Counter(LAB.tolist())))
    T = all_trades()
    verdicts = {}
    for name in TRIALS:
        tr = T[name]
        a, a2 = cc.daily_of(tr), cc.daily_of(tr, "pnl2")
        line, per = cc.summary(name, a, a2, tr)
        p = os.path.join(OUTDIR, name + "_daily.csv")
        with open(p, "w") as f:
            f.write("date,pnl\n")
            for d, v in zip(cc.DATES, a):
                f.write("%s,%.6f\n" % (d.isoformat(), v))
        with open(os.path.join(OUTDIR, name + "_trades.csv"), "w") as f:
            f.write("date,t1_time,entry_min,entry,stop,target,shares,exit_min,exit,why,pnl_1c,pnl_2c,t1,t2,neck,gap,"
                    "depth_atr,er,vol_ratio,f4\n")
            for t in tr:
                i = t["info"]
                f.write("%s,%s,%s,%.4f,%.4f,%.4f,%d,%s,%.4f,%s,%.4f,%.4f,%.4f,%.4f,%.4f,%d,%.3f,%.3f,%.3f,%s\n" % (
                    t["d"].isoformat(), mj.hm(i["t1_m"]), mj.hm(t["m"]), t["P"], t["S"], t["T"], t["q"],
                    mj.hm(t["xm"]), t["x"], t["why"], t["pnl"], t["pnl2"], i["t1"], i["t2"], i["neck"], i["gap"],
                    i["depth_atr"], i["er"], i["vr"], i["f4"]))
        t = dce.tstat(a)
        bt = dce.boot_t(a, np.random.default_rng(SEED)) if a.std() > 0 else float("nan")
        if tr:
            cm, cf = cc.control(tr, HOLD, False, np.random.default_rng(SEED))
            p95 = float(np.percentile(cm, 95))
        else:
            cm, cf, p95 = np.zeros(1), np.zeros(1), 0.0
        hold_m = a[cc.pmask(2)].mean()
        prank = 100.0 * float(np.mean(cm < hold_m))
        fails = []
        if not all(x > 0 for x in per):
            fails.append("mean not > 0 in every period")
        if not (t >= 3):
            fails.append("t < 3")
        if not (bt >= 3):
            fails.append("bootstrap t < 3")
        if not hold_m > p95:
            fails.append("hold <= random-entry p95")
        v = "FAIL" if fails else "PASS"
        print("=" * 20, name, v, ("(" + "; ".join(fails) + ")") if fails else "")
        print("   " + line)
        print("   bootstrap t %.2f | random-entry short control (200 runs, same day, count, stop and target distances, "
              "same exits, entry minute drawn in [real fill minute, 15:00], never before the signal): hold mean avg "
              "%+.2f, p95 %+.2f; card hold %+.2f at percentile %.1f; control full-sample avg %+.2f" % (
                  bt, cm.mean(), p95, hold_m, prank, cf.mean()))
        print("   exits %s | vector re-score %s" % (dict(Counter(x["why"] for x in tr)),
                                                    "same" if cc.recheck(tr, HOLD, False) else "DIFFERENT"))
        per_t = [dce.tstat(a[cc.pmask(i)]) for i in range(3)]
        print("   t by period: dev %+.2f check %+.2f hold %+.2f" % tuple(per_t))
        yrs = Counter(x["d"].year for x in tr)
        print("   trades per year: %s (mean %.1f)" % (" ".join("%d:%d" % (y, yrs[y]) for y in sorted(
            {d.year for d in cc.DATES})), len(tr) / (len(cc.DATES) / 252.0)))
        bytype = {}
        for ty in ("TREND", "CHOP", "OTHER"):
            mk = LAB == ty
            bytype[ty] = {"days": int(mk.sum()), "trades": sum(1 for x in tr if LAB[cc.DIX[x["d"]]] == ty),
                          "mean": float(a[mk].mean()) if mk.any() else 0.0,
                          "t": dce.tstat(a[mk]) if mk.sum() > 2 else float("nan"),
                          "per": [float(a[mk & cc.pmask(i)].mean()) if (mk & cc.pmask(i)).any() else 0.0
                                  for i in range(3)]}
            b = bytype[ty]
            print("   %-5s days %4d trades %4d $/day %+7.2f t %+5.2f | dev %+7.2f check %+7.2f hold %+7.2f" % (
                ty, b["days"], b["trades"], b["mean"], b["t"], *b["per"]))
        for ty in ("TREND-UP", "TREND-DOWN"):
            mk = T1L == ty
            ntr = [x for x in tr if T1L[cc.DIX[x["d"]]] == ty]
            print("   %-10s (info) days %4d trades %4d $ %+8.0f $/day %+7.2f" % (
                ty, mk.sum(), len(ntr), sum(x["pnl"] for x in ntr), a[mk].mean() if mk.any() else 0.0))
        for i in range(3):
            pt = [x for x in tr if cc.pidx(x["d"]) == i]
            print("      %-5s trades %4d won %5.1f%% $%+8.0f" % (dce.PNAMES[i], len(pt), 100.0 * sum(
                x["pnl"] > 0 for x in pt) / max(1, len(pt)), sum(x["pnl"] for x in pt)))
        verdicts[name] = {"verdict": v, "fails": fails, "csv": os.path.relpath(p, REPO), "trades": len(tr),
                          "per_day": per, "t": t, "t_by_period": per_t, "boot_t": bt, "ctrl_p95": p95,
                          "ctrl_pct": prank, "by_type": bytype, "maxdd": cc.maxdd_daily(a),
                          "per_year": {str(y): yrs[y] for y in sorted(yrs)},
                          "trades_per_year": len(tr) / (len(cc.DATES) / 252.0)}
        print()
        sys.stdout.flush()
    print("VERDICTS")
    for k in TRIALS:
        print("   %-18s %s%s" % (k, verdicts[k]["verdict"], "" if not verdicts[k]["fails"] else
                                 " (" + "; ".join(verdicts[k]["fails"]) + ")"))
    print()
    DS = desk_series()
    longs = defaultdict(list)
    for r in csv.DictReader(open(NEWBASE)):
        if r["side"] == "1":
            hh, mm = r["entry_time"].split(":")
            longs[dt.date.fromisoformat(r["date"])].append((int(hh) * 60 + int(mm), float(r["usd"]), r["line"]))
    print("DESK-OFFSET CHECK (information only, not a trial). Desk series as research/run_candle_exhaust.desk_series; "
          "NEWBASE longs = %s side 1." % os.path.relpath(NEWBASE, REPO))
    for name in TRIALS:
        verdicts[name]["desk"] = desk_check(name, T[name], cc.daily_of(T[name]), DS, longs)
    with open(os.path.join(OUTDIR, "verdicts.json"), "w") as f:
        json.dump(verdicts, f, indent=1, default=float)
    print("Research only, shadow. Windows 1-3 stay frozen; a PASS is only a draft card for window 4, Major first.")


# ---------------------------------------------------------------- the frozen rule on one live day (IEX, data only)

def live(day):
    d = dt.date.fromisoformat(day)
    days = mj.fetch_range("QQQ", d - dt.timedelta(days=30), d)
    rows = mj.journal_day(days, d, 1)
    print("M v2 frozen rule on %s (Alpaca IEX 1-minute bars; the backtest uses SIP). E_HI %s" % (day, mj.E_HI))
    for r in rows:
        print(json.dumps(r))
    for name in TRIALS:
        got = [r for r in rows if name in r["trials"]]
        usd = 0.0
        for r in got:
            s = r["bb_short"] if name == "M2-TREND-BB" else r["neck_short"]
            usd += s["usd_1c"]
            print("   %-18s short %s %.2f stop %.2f target %.2f -> %s %.2f (%s) %+.2fR $%+.2f" % (
                name, s["entry_t"], s["entry"], s["stop"], s["target"], s["exit_t"], s["exit"], s["why"], s["R"],
                s["usd_1c"]))
        if not got:
            print("   %-18s no trade" % name)
        else:
            print("   %-18s day $%+.2f (1 cent + $0.0035 a side, $100 risk sizing)" % (name, usd))


if __name__ == "__main__":
    if os.environ.get("MV_DESCRIBE"):
        describe()
    elif os.environ.get("MV_SMOKE"):
        smoke()
    elif os.environ.get("MV_LIVE"):
        live(os.environ["MV_LIVE"])
    else:
        main()
