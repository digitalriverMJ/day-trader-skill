"""Developing value-area short (DVA-SHORT): short the first 1-minute close below TODAY's developing value area low.
Window 4 "Shorts JM" candidate (QQQ, paper, same day, short only). Family `dva-short`, idea I-20261218-DVA.

Who asked: Jose, Fri 18 Dec 2026 ~16:50 ET, "Ok" to "Do you want me to run the developing value-area short test?".
Source: a reel Jose shared (@jmktradingclub, 14 Dec 2026; Reported): an anchored session volume profile that updates
every candle, 70% value area, "once price breaks below the value band ... look for shorts". The reel's futures row
size and expected move do not carry over; batch 81's $0.05 rows are used.

Research only, shadow: no orders, no broker or Alpaca trading calls, no change to any card, window, runner, gate or
scheduled task. Windows 1, 2 and 3 stay FROZEN. A PASS is only a candidate for a DRAFT card for window 4 (Major
first, shadow first).

Reused, not edited:
  research/run_batch81.py        rows_from_bars, value_area ($0.05 rows, 70%, CBOT two-row method)
  research/run_candle_exhaust.py setup (QQQ 1-minute SIP with volume, the 2,664 trade days 2016-04-01..2026-12-10),
                                 day labels, desk series files; through it research/run_chop_cards.py (minute
                                 simulator, stop first, 1 cent + $0.0035 a share a side, $100 risk capped at
                                 floor(200,000 / entry), flat 15:54, random-entry control at or after the fill)
  research/run_desk_chop_exit.py t-stat, 20-day block bootstrap t, periods
  research/run_batch137.py       RT.day_dir: window 1's G4 read (below the 09:30 open, below VWAP, 5-minute EMA50
                                 falling) on research/run_batch95.Trend
  research/run_downday_shorts.py desk_check (desk-offset check); research/run_m_v2.py desk_series (+ NEWBASE longs)
  trader-desk/trial_ledger.py    describe, deflate (DSR)

The developing value area at the close of bar j uses every bar from 09:30 through bar j inclusive, built
incrementally (each bar's rows added in time order: the same numbers as rows_from_bars on all bars so far; the smoke
mode checks this on sample days).

Modes (env DVA_MODE):
  smoke    counts only (signals and trades per period per trial, incremental vs batch 81 check), no $.
  step_a   the stop choice on DEV days only (POC vs MID, higher dev t), no check or hold day is read.
  live     the frozen rule on the live days in a downloaded bars file (DVA_BARS=<json>), information only.
  (none)   the pre-registered scoring run (prereg trader/research/dva_short/prereg.md, outside git; sha256 below).

Usage: RESEARCH_DATA=<data dir> nice -n 10 python3 -I research/run_dva_short.py > trader/research/dva_short/out.txt
"""
import datetime as dt
import hashlib
import json
import os
import sys
from collections import Counter

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "trader-desk"))
import run_candle_exhaust as ce  # noqa: E402
import run_batch81 as b81  # noqa: E402
import run_downday_shorts as dds  # noqa: E402
import run_m_v2 as mv2  # noqa: E402
import trial_ledger as tl  # noqa: E402

cc = ce.cc
dce = cc.dce
b137 = dce.b144.b137
b95 = b137.b95
REPO = os.path.dirname(HERE)
OUTDIR = os.path.join(REPO, "trader", "research", "dva_short")
PREREG = os.path.join(OUTDIR, "prereg.md")
PREREG_SHA256 = "0d2658a3e822315180c38e0084e106a01ede2c90277b3420a845f1a66fff2690"
SEED = 20261218
HOLD = 10 ** 6          # no time exit: stop, target or the 15:54 flat
SIG0, SIG1 = 629, 929   # signal bars 10:29 .. 15:29 (fills 10:30 .. 15:30)
PCT = 0.70
SLIP10 = 0.10           # 10 cent entry slippage (information and pass condition 6)
N_FAMILY = 380          # prereg: 22 prior value-area tries + 355 short-side tries today + 3 this study
TRIALS = ("DVA-SHORT", "DVA-SHORT-TREND")
STOPS = ("POC", "MID")
DEV = 0
PATHS = {}
G = {}


# ---------------------------------------------------------------- the developing value area

def va_path(m, o, h, l, c, v, F):
    """[(j, minute, close, VAL, VAH, POC)] for every signal bar j (minute SIG0..SIG1, next bar before the flat)."""
    vol, out = {}, []
    n = len(m)
    for j in range(n):
        for r, x in b81.rows_from_bars([(0, o[j], h[j], l[j], c[j], v[j])]).items():
            vol[r] = vol.get(r, 0.0) + x
        if m[j] < SIG0:
            continue
        if m[j] > SIG1 or j + 1 >= n or m[j + 1] >= F:
            break
        va = b81.value_area(vol, PCT)
        if va:
            out.append((j, m[j], c[j], va["val"], va["vah"], va["poc"]))
    return out


def day_lists(x):
    return ([int(q) for q in x["m"]], x["o"].tolist(), x["h"].tolist(), x["l"].tolist(), x["c"].tolist(),
            x["v"].tolist())


def path(d):
    if d not in PATHS:
        x = cc.X[d]
        PATHS[d] = va_path(*day_lists(x), x["F"])
    return PATHS[d]


def g4(trend_rt, t930, d, m_fill, side):
    """Window 1's G4 read for a NEW entry at the open of minute m_fill (batch 137 RT.day_dir)."""
    return trend_rt.day_dir({"d": d}, t930 + (m_fill - 570) * 60, side)


def stop_of(rule, side, val, vah, poc):
    if rule == "POC":
        return poc
    return val + 0.5 * (vah - val) if side < 0 else vah - 0.5 * (vah - val)


def first_signal(pth, m, side, trend_ok=None):
    for k, (j, mm, c, val, vah, poc) in enumerate(pth):
        if side < 0 and not c < val:
            continue
        if side > 0 and not c > vah:
            continue
        if trend_ok is not None and not trend_ok(m[j + 1]):
            continue
        return k, (j, mm, c, val, vah, poc)
    return None, None


def plan(pth, m, o, side, rule, trend_ok=None):
    """(fill_j, side, P, S, T, limit, signal_j, info) for the first signal of the day, or None."""
    k, sg = first_signal(pth, m, side, trend_ok)
    if sg is None:
        return None
    j, mm, c, val, vah, poc = sg
    P = o[j + 1]
    S = stop_of(rule, side, val, vah, poc)
    R = side * (P - S)
    T = P + side * R
    info = {"sig_m": mm, "close": round(c, 4), "val": round(val, 4), "vah": round(vah, 4), "poc": round(poc, 4),
            "first_bar": k == 0}
    return (j + 1, side, P, S, T, False, j, info)


def sigs(days, trial, rule, side=-1):
    out = {}
    for d in days:
        x = cc.X[d]
        m, o = [int(q) for q in x["m"]], x["o"].tolist()
        ok = None
        if trial.endswith("TREND"):
            t930 = G["trend"].D[d]["t930"]
            ok = (lambda mf, d=d, t930=t930: g4(G["rt"], t930, d, mf, side))
        p = plan(path(d), m, o, side, rule, ok)
        if p is not None:
            out[d] = [p]
    return out


def trades(days, trial, rule, side=-1):
    tr = cc.run_trades(sigs(days, trial, rule, side), HOLD)
    for t in tr:
        t["pnl10"] = t["pnl"] - SLIP10 * t["q"]
    return tr


# ---------------------------------------------------------------- setup

def setup():
    ce.setup()
    raw = ce.RAW["raw"]
    G["trend"] = b95.Trend(raw)
    G["rt"] = b137.RT(G["trend"], {})
    assert all(d in G["trend"].D for d in cc.DATES)


def frozen_ok():
    assert PREREG_SHA256 is not None, "rules not frozen"
    h = hashlib.sha256(open(PREREG, "rb").read()).hexdigest()
    assert h == PREREG_SHA256, "prereg changed since the code froze it (%s)" % h


def dev_days():
    return [d for d in cc.DATES if cc.pidx(d) == DEV]


def step_a(quiet=False):
    """The stop choice on dev days only: the higher dev t of daily $ (0 on no-trade days); exact tie -> POC."""
    dev = dev_days()
    dm = cc.pmask(DEV)
    res = {}
    for rule in STOPS:
        tr = trades(dev, "DVA-SHORT", rule)
        a = cc.daily_of(tr)[dm]
        res[rule] = (len(tr), 100.0 * sum(t["pnl"] > 0 for t in tr) / max(1, len(tr)), float(a.mean()),
                     dce.tstat(a), Counter(t["why"] for t in tr))
    pick = "MID" if res["MID"][3] > res["POC"][3] else "POC"
    if not quiet:
        print("STEP A (dev days only: %d, %s..%s). DVA-SHORT, judged 1 cent + $0.0035 a side. No check or hold day "
              "is read." % (len(dev), dev[0], dev[-1]))
        for rule in STOPS:
            n, won, mean, t, ex = res[rule]
            print("   stop %-3s trades %5d won %5.1f%% $/dev day %+7.3f dev t %+5.2f exits %s" % (
                rule, n, won, mean, t, dict(ex)))
        print("RULE: higher dev t; exact tie -> POC. CHOSEN STOP: %s" % pick)
    return pick, res


# ---------------------------------------------------------------- smoke (counts only)

def smoke():
    setup()
    rng = np.random.default_rng(SEED)
    sample = sorted(rng.choice(len(cc.DATES), 12, replace=False))
    bad = 0
    for i in sample:
        d = cc.DATES[i]
        x = cc.X[d]
        m, o, h, l, c, v = day_lists(x)
        pth = path(d)
        for (j, mm, cl, val, vah, poc) in (pth[0], pth[len(pth) // 2], pth[-1]):
            ref = b81.value_area(b81.rows_from_bars([(0, o[k], h[k], l[k], c[k], v[k]) for k in range(j + 1)]), PCT)
            bad += (ref["val"], ref["vah"], ref["poc"]) != (val, vah, poc)
    print("SMOKE (counts only, no $): trade days %d (%s..%s)" % (len(cc.DATES), cc.DATES[0], cc.DATES[-1]))
    print("incremental value area vs batch 81 rows_from_bars on all bars so far, 12 days x 3 bars: %s" % (
        "same" if not bad else "%d DIFFERENT" % bad))
    for trial in TRIALS:
        for rule in STOPS:
            tr = trades(cc.DATES, trial, rule)
            print("   %-16s stop %-3s trades %5d per period %s first fill %s last fill %s first-bar signals %d" % (
                trial, rule, len(tr), [sum(1 for t in tr if cc.pidx(t["d"]) == i) for i in range(3)],
                min(t["m"] for t in tr) if tr else None, max(t["m"] for t in tr) if tr else None,
                sum(t["info"]["first_bar"] for t in tr)))
    tr = trades(cc.DATES, "DVA-SHORT", "POC", side=1)
    print("   LONG mirror (info) stop POC trades %5d per period %s" % (
        len(tr), [sum(1 for t in tr if cc.pidx(t["d"]) == i) for i in range(3)]))


# ---------------------------------------------------------------- scoring

def write(name, a, tr):
    p = os.path.join(OUTDIR, name + "_daily.csv")
    with open(p, "w") as f:
        f.write("date,pnl\n")
        for d, val in zip(cc.DATES, a):
            f.write("%s,%.6f\n" % (d.isoformat(), val))
    with open(os.path.join(OUTDIR, name + "_trades.csv"), "w") as f:
        f.write("date,signal_min,entry_min,side,entry,stop,target,shares,exit_min,exit,why,pnl_1c,pnl_2c,pnl_10c,"
                "close,val,vah,poc,first_bar\n")
        for t in tr:
            i = t["info"]
            f.write("%s,%02d:%02d,%02d:%02d,%d,%.4f,%.4f,%.4f,%d,%02d:%02d,%.4f,%s,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,"
                    "%.4f,%d\n" % (t["d"].isoformat(), i["sig_m"] // 60, i["sig_m"] % 60, t["m"] // 60, t["m"] % 60,
                                   t["s"], t["P"], t["S"], t["T"], t["q"], t["xm"] // 60, t["xm"] % 60, t["x"],
                                   t["why"], t["pnl"], t["pnl2"], t["pnl10"], i["close"], i["val"], i["vah"],
                                   i["poc"], int(i["first_bar"])))
    return p


def main():
    frozen_ok()
    setup()
    os.makedirs(OUTDIR, exist_ok=True)
    LAB = ce.day_labels()
    T1L = mv2.t1_labels()
    years = len(cc.DATES) / 252.0
    print("DVA-SHORT (prereg trader/research/dva_short/prereg.md sha256 %s). Trade days %d (%s..%s). Judged 1 cent + "
          "$0.0035 a share a side; 2 cents information; 10 cent entry slip (pass condition 6). Seed %d. N_family %d." % (
              PREREG_SHA256[:12], len(cc.DATES), cc.DATES[0], cc.DATES[-1], SEED, N_FAMILY))
    print("Developing value area: batch 81 rows_from_bars / value_area, $0.05 rows, %d%%, today's bars 09:30..signal "
          "bar inclusive; signal bars %02d:%02d..%02d:%02d; short at the next open; one a day; target 1R; flat 15:54." % (
              round(PCT * 100), SIG0 // 60, SIG0 % 60, SIG1 // 60, SIG1 % 60))
    print("Day labels (day_labels.csv, split only): %s" % dict(Counter(LAB.tolist())))
    print()
    rule, _res = step_a()
    print()
    verdicts = {"stop": rule}
    A = {}
    for name in TRIALS:
        tr = trades(cc.DATES, name, rule)
        a, a2, a10 = cc.daily_of(tr), cc.daily_of(tr, "pnl2"), cc.daily_of(tr, "pnl10")
        line, per = cc.summary(name, a, a2, tr)
        p = write(name, a, tr)
        per10 = [float(a10[cc.pmask(i)].mean()) for i in range(3)]
        t = dce.tstat(a)
        bt = dce.boot_t(a, np.random.default_rng(SEED)) if a.std() > 0 else float("nan")
        d = tl.describe([float(q) for q in a])
        dsr_f = tl.deflate(d, N=N_FAMILY)
        dsr_g = tl.deflate(d)
        if tr:
            cm, cf = cc.control(tr, HOLD, False, np.random.default_rng(SEED))
            p95 = float(np.percentile(cm, 95))
        else:
            cm, cf, p95 = np.zeros(1), np.zeros(1), 0.0
        hold_m = float(a[cc.pmask(2)].mean())
        prank = 100.0 * float(np.mean(cm < hold_m))
        fails = []
        if not all(q > 0 for q in per):
            fails.append("mean not > 0 in every period")
        if not t >= 3:
            fails.append("t < 3")
        if not bt >= 3:
            fails.append("bootstrap t < 3")
        if not hold_m > p95:
            fails.append("hold <= random-entry p95")
        if not (dsr_f["dsr"] is not None and dsr_f["dsr"] >= 0.95):
            fails.append("DSR < 0.95 at N %d" % N_FAMILY)
        if not a10.sum() > 0:
            fails.append("total <= 0 with 10c entry slip")
        v = "FAIL" if fails else "PASS"
        print("=" * 20, name, "(stop %s)" % rule, v, ("(" + "; ".join(fails) + ")") if fails else "")
        print("   " + line)
        print("   trades per year %.1f | bootstrap t %.2f | DSR at N_family %d: %s (psr0 %s) | at ledger N %s: %s" % (
            len(tr) / years, bt, N_FAMILY, dsr_f["dsr"], dsr_f["psr0"], dsr_g["N"], dsr_g["dsr"]))
        print("   10c entry slip: $%+.0f, $/day dev %+.3f check %+.3f hold %+.3f" % (a10.sum(), *per10))
        print("   random-entry short control (200 runs, same day, shares, stop and target distances, entry minute in "
              "[real fill minute, 15:00], never before the signal): hold mean avg %+.3f, p95 %+.3f; trial hold %+.3f "
              "at percentile %.1f; control full-sample avg %+.3f vs trial %+.3f" % (
                  cm.mean(), p95, hold_m, prank, cf.mean(), a.mean()))
        print("   exits %s | vector re-score %s" % (dict(Counter(q["why"] for q in tr)),
                                                    "same" if cc.recheck(tr, HOLD, False) else "DIFFERENT"))
        per_t = [dce.tstat(a[cc.pmask(i)]) for i in range(3)]
        print("   t by period: dev %+.2f check %+.2f hold %+.2f" % tuple(per_t))
        yrs = Counter(q["d"].year for q in tr)
        print("   trades per year: %s" % " ".join("%d:%d" % (y, yrs[y]) for y in sorted({d_.year for d_ in cc.DATES})))
        for fb, lab in ((True, "already below VAL at the first eligible bar"), (False, "a later cross")):
            sub = [q for q in tr if q["info"]["first_bar"] == fb]
            print("   (info) %-44s trades %5d won %5.1f%% $ %+8.0f $/trade %+6.2f" % (
                lab, len(sub), 100.0 * sum(q["pnl"] > 0 for q in sub) / max(1, len(sub)),
                sum(q["pnl"] for q in sub), sum(q["pnl"] for q in sub) / max(1, len(sub))))
        bytype = {}
        for ty in ("TREND", "CHOP", "OTHER"):
            mk = LAB == ty
            bytype[ty] = {"days": int(mk.sum()), "trades": sum(1 for q in tr if LAB[cc.DIX[q["d"]]] == ty),
                          "mean": float(a[mk].mean()) if mk.any() else 0.0,
                          "t": dce.tstat(a[mk]) if mk.sum() > 2 else float("nan"),
                          "per": [float(a[mk & cc.pmask(i)].mean()) if (mk & cc.pmask(i)).any() else 0.0
                                  for i in range(3)]}
            b = bytype[ty]
            print("   %-5s days %4d trades %4d $/day %+7.2f t %+5.2f | dev %+7.2f check %+7.2f hold %+7.2f" % (
                ty, b["days"], b["trades"], b["mean"], b["t"], *b["per"]))
        for ty in ("TREND-UP", "TREND-DOWN"):
            mk = T1L == ty
            ntr = [q for q in tr if T1L[cc.DIX[q["d"]]] == ty]
            print("   %-10s (info) days %4d trades %4d $ %+8.0f $/day %+7.2f" % (
                ty, mk.sum(), len(ntr), sum(q["pnl"] for q in ntr), a[mk].mean() if mk.any() else 0.0))
        for i in range(3):
            pt = [q for q in tr if cc.pidx(q["d"]) == i]
            print("      %-5s trades %4d won %5.1f%% $%+8.0f" % (dce.PNAMES[i], len(pt), 100.0 * sum(
                q["pnl"] > 0 for q in pt) / max(1, len(pt)), sum(q["pnl"] for q in pt)))
        verdicts[name] = {"verdict": v, "fails": fails, "csv": os.path.relpath(p, REPO), "trades": len(tr),
                          "trades_per_year": len(tr) / years, "per_day": per, "per_day_10c": per10,
                          "total": float(a.sum()), "total_2c": float(a2.sum()), "total_10c": float(a10.sum()),
                          "t": t, "t_by_period": per_t, "boot_t": bt, "dsr_family": dsr_f, "dsr_global": dsr_g,
                          "ctrl_p95": p95, "ctrl_mean": float(cm.mean()), "ctrl_pct": prank, "by_type": bytype,
                          "maxdd": cc.maxdd_daily(a), "per_year": {str(y): yrs[y] for y in sorted(yrs)}}
        A[name] = a
        print()
        sys.stdout.flush()
    print("VERDICTS")
    for k in TRIALS:
        print("   %-16s %s%s" % (k, verdicts[k]["verdict"], "" if not verdicts[k]["fails"] else
                                 " (" + "; ".join(verdicts[k]["fails"]) + ")"))
    print()
    # long mirror: information only, not a trial
    tr = trades(cc.DATES, "DVA-SHORT", rule, side=1)
    a, a2 = cc.daily_of(tr), cc.daily_of(tr, "pnl2")
    line, per = cc.summary("LONG mirror", a, a2, tr)
    print("LONG MIRROR (information only, NOT a trial): first close above the developing VAH, long at the next open, "
          "stop the mirror of %s, 1R, flat 15:54, one a day" % rule)
    print("   " + line)
    print("   trades per year %.1f | t by period dev %+.2f check %+.2f hold %+.2f | 10c entry slip $%+.0f" % (
        len(tr) / years, *[dce.tstat(a[cc.pmask(i)]) for i in range(3)], a.sum() - SLIP10 * sum(q["q"] for q in tr)))
    verdicts["LONG-MIRROR (info)"] = {"trades": len(tr), "per_day": per, "total": float(a.sum()), "t": dce.tstat(a)}
    print()
    DS = mv2.desk_series()
    print("DESK-OFFSET CHECK (information only, not a trial). Desk series as research/run_candle_exhaust.desk_series "
          "plus NEWBASE longs (newbase_trades.csv side 1); check as research/run_downday_shorts.desk_check.")
    for name in TRIALS:
        verdicts[name]["desk"] = dds.desk_check(name, A[name], DS)
    with open(os.path.join(OUTDIR, "verdicts.json"), "w") as f:
        json.dump(verdicts, f, indent=1, default=float)
    print("Research only, shadow. Windows 1-3 stay frozen; a PASS is only a draft card for window 4, Major first.")


# ---------------------------------------------------------------- live days (information only)

def live(path_json, days_wanted):
    """path_json: Alpaca 1-minute bars (list of {t ISO, o, h, l, c, v}) for QQQ, regular and extended hours."""
    from zoneinfo import ZoneInfo
    NY = ZoneInfo("America/New_York")
    js = json.load(open(path_json))
    raw = {}
    for b in js["bars"]:
        t = dt.datetime.fromisoformat(b["t"].replace("Z", "+00:00"))
        lt = t.astimezone(NY)
        m = lt.hour * 60 + lt.minute
        if 570 <= m < 960:
            raw.setdefault(lt.date(), []).append({"t": int(t.timestamp()), "m": m, "o": float(b["o"]),
                                                  "h": float(b["h"]), "l": float(b["l"]), "c": float(b["c"]),
                                                  "v": float(b["v"])})
    for d in raw:
        raw[d].sort(key=lambda z: z["m"])
    trend = b95.Trend(raw)
    rt = b137.RT(trend, {})
    rule = json.load(open(os.path.join(OUTDIR, "verdicts.json")))["stop"]
    print("DVA live replay (information only; feed %s; %d sessions %s..%s; stop %s, frozen in Step A)" % (
        os.environ.get("DVA_FEED", "?"), len(raw), min(raw), max(raw), rule))
    for ds in days_wanted:
        d = dt.date.fromisoformat(ds)
        bars = raw.get(d)
        if not bars:
            print("%s: no bars" % ds)
            continue
        x = {k: np.array([z[k] for z in bars], float) for k in "ohlcv"}
        x["m"] = np.array([z["m"] for z in bars], int)
        x["n"] = len(bars)
        x["F"] = min(954, int(x["m"][-1]) - 5)
        m, o, h, l, c, v = day_lists(x)
        pth = va_path(m, o, h, l, c, v, x["F"])
        t930 = trend.D[d]["t930"]
        j0 = pth[0]
        print("%s: bars %d; value area at %02d:%02d: VAL %.2f VAH %.2f POC %.2f (close %.2f); day open %.2f; "
              "day low %.2f at %02d:%02d" % (ds, len(bars), j0[1] // 60, j0[1] % 60, j0[3], j0[4], j0[5], j0[2],
                                             o[0], min(l), m[int(np.argmin(l))] // 60, m[int(np.argmin(l))] % 60))
        for name, side in (("DVA-SHORT", -1), ("DVA-SHORT-TREND", -1), ("LONG mirror (info)", 1)):
            ok = (lambda mf: g4(rt, t930, d, mf, side)) if name.endswith("TREND") else None
            p = plan(pth, m, o, side, rule, ok)
            if p is None:
                print("   %-20s no signal" % name)
                continue
            jf, s, P, S, T, _lim, js_, info = p
            q = cc.shares(P, S)
            if s * (P - S) <= 0 or q < 1:
                print("   %-20s signal %02d:%02d but stop not beyond the fill: no trade" % (
                    name, info["sig_m"] // 60, info["sig_m"] % 60))
                continue
            k, xp, why = cc.sim_trade(x, jf, s, P, S, T, HOLD)
            usd = cc.pnl(q, s, P, xp, cc.SLIP1)
            print("   %-20s signal %02d:%02d close %.2f vs VAL %.2f / VAH %.2f (POC %.2f)%s; G4 short at fill %s; "
                  "%s %d at %02d:%02d %.2f stop %.2f target %.2f -> %02d:%02d %.2f (%s) $%+.2f (1c+comm), "
                  "$%+.2f with 10c entry slip" % (
                      name, info["sig_m"] // 60, info["sig_m"] % 60, info["close"], info["val"], info["vah"],
                      info["poc"], " [first eligible bar]" if info["first_bar"] else "",
                      g4(rt, t930, d, m[jf], -1), "short" if s < 0 else "long", q, m[jf] // 60, m[jf] % 60, P, S, T,
                      m[k] // 60, m[k] % 60, xp, why, usd, usd - SLIP10 * q))


if __name__ == "__main__":
    mode = os.environ.get("DVA_MODE", "")
    if mode == "smoke":
        smoke()
    elif mode == "step_a":
        setup()
        step_a()
    elif mode == "live":
        live(os.environ["DVA_BARS"], os.environ.get("DVA_DAYS", "2026-12-16,2026-12-17,2026-12-18").split(","))
    else:
        main()
