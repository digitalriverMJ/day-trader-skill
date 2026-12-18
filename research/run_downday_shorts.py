"""Down-day breakdown shorts: the short sides of JB-1 and Card 2 as stand-alone short-only lines for window 4
("Shorts JM"), permitted only on causal down days. Family `downday-shorts`, idea I-20261218-DS1.

Who asked: the desk asked Jose (Fri 18 Dec 2026 ~12:30 ET) "Should I test down-day breakdown shorts (the mirror of
JB-1 and Card 2) for Shorts JM?"; Jose: "ok". Today's two top-picking shorts (candle exhaustion, parabolic top short)
failed: shorting the top of a climb fights the current. This study shorts WITH the current on down days.

Research only, shadow: no orders, no broker or Alpaca calls, no change to any card, window, runner or scheduled task.
Windows 1, 2 and 3 stay FROZEN. A PASS is only a candidate for a draft card for window 4 (Major first, shadow).

Prior results (cited in the prereg, not repeated): window 1 already runs both cards' short sides under its trend gate;
batch 137 NEWBASE Card 2 shorts +, JB-1 shorts -; batch 114 J-SHORT (JB-1 shorts only) FAIL; batch 137 G4 JB-1 shorts
worse; batch 97 Card 2 shorts by OPEN read; batch 95 control shorts on F4 DOWN mornings.

Reused, not edited: research/run_desk_chop_exit.py (batch 149's desk engine, which reproduces batch 149 TP100 trade
for trade; its cards, its 2,664 trade days 2016-04-01..2026-12-10, t-stat, 20-day block bootstrap t, periods),
research/run_batch95.py (Trend.get: the F4 read), research/run_candle_exhaust.py (its desk series files and the day
labels file).

Definitions:
  One card alone in the engine, gate = side is short (and, for the F4 trials, F4 says DOWN at the entry bar). The
  card's own entry, stop, signal exit (Card 2's checks), take +$100 per line (mode P100), flat 15:54, $100 risk,
  per-card $750 daily loss limit.
  F4 (batch 95): at entry bar start E, DOWN when the 09:59 close is below yesterday's last regular-session close;
  0 before 10:00, so no F4 trial enters before 10:00.
  Costs judged: 1 cent + $0.0035 a share a side (engine COST 0.0135); information: 2 cents + $0.0035 and 1 cent only.
  Random-entry short control: 200 runs; each real trade replaced by a short on the same day, same shares, same stop
  distance, same take (+$100 at those shares), entered at the open of a random minute in [real fill minute,
  max(real fill minute, min(15:00, flat - 1))]; exits stop (at the open, then in the minute), take, flat 15:54. The
  card's signal exit is not reproduced. Bar = p95 of the hold-period mean daily $.

Modes:
  DS_SMOKE=1  counts only (trades per period per trial; reproduction check of the engine), no $.
  (none)      the pre-registered scoring run (prereg trader/research/downday_shorts/prereg.md, outside git; its sha256
              is PREREG_SHA256 below).

Usage: RESEARCH_DATA=<data dir> nice -n 10 python3 -I research/run_downday_shorts.py > trader/research/downday_shorts/out.txt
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
import run_desk_chop_exit as dce  # noqa: E402
import run_batch95 as b95  # noqa: E402
import run_batch88 as b88  # noqa: E402

b144 = dce.b144
REPO = os.path.dirname(HERE)
RES = os.path.join(REPO, "trader", "research")
OUTDIR = os.path.join(RES, "downday_shorts")
PREREG = os.path.join(OUTDIR, "prereg.md")
PREREG_SHA256 = "c25293d057c675f5c8f2d0578a54cb65f16b7a8fea691bb75a90546dbe90d470"
LABELS_CSV = os.path.join(RES, "day_labels.csv")
NEWBASE = os.path.join(RES, "newbase_trades.csv")
DESK_FILES = {
    "W1 TAKE": os.path.join(RES, "chop_cards", "W1_TAKE_desk_daily.csv"),
    "W2 TAKE": (os.path.join(RES, "event_days", "E2-W2TAKE-ONLY_vs_W2TAKE.csv"),
                os.path.join(RES, "event_days", "E2-W2TAKE-SKIP_vs_W2TAKE.csv")),
    "W3 v3": os.path.join(os.path.dirname(REPO), "day-trader-desk-files", "trader", "research", "w3", "oc-take",
                          "take_series.csv"),
}
SEED = 20261218
NRAND = 200
COST_J, COST_2, COST_1 = 0.0135, 0.0235, 0.01
DAY_LIMIT = 750.0
MODE = "P100"
CID = {"JB1": "v-qqq-jb1-bb", "C2": "i2-noise-band-qqq"}
TRIALS = ("JB1-SHORT-F4DOWN", "C2-SHORT-F4DOWN", "JB1-SHORT-ALL", "C2-SHORT-ALL")
S = {}


def trial_spec(name):
    k, _s, f = name.split("-")
    return CID[k], f == "F4DOWN"


# ---------------------------------------------------------------- setup and the engine run

def setup():
    DAYS, cards = b144.prepare()
    dates = [D["d"] for D in DAYS]
    dce.STATE.update(DAYS=DAYS, cards=cards, dates=dates)
    S.update(DAYS=DAYS, cards={c["cid"]: c for c in cards}, dates=dates, ix={d: i for i, d in enumerate(dates)},
             byd={D["d"]: D for D in DAYS}, trend=b95.Trend(b88.load()))


def f4(d, E):
    return S["trend"].get(d, E)[3]


def n_f4down():
    return sum(1 for D in S["DAYS"] if f4(D["d"], D["t930"] + 1860) == -1)


class DayLog(list):
    """The engine's trade log, stamped with the day of the last gate call (every trade's opening attempt calls the
    gate on its own day before any of that day's closes)."""
    cur = None

    def append(self, x):
        x["d"] = self.cur
        super().append(x)


def run_trial(name, cost=COST_J, limit=DAY_LIMIT):
    cid, f4only = trial_spec(name)
    card = S["cards"][cid]
    log = DayLog()

    def gate(c, D, E, side):
        log.cur = D["d"]
        if side >= 0:
            return False
        return (not f4only) or f4(D["d"], E) == -1

    dce.NS.update(COST=cost, SW=None, TK2=None, STOPDAY=False, DAY_LIMIT=limit, DMAX={})
    rows = dce.NS["sim_dce"]([card], gate, S["DAYS"], MODE, log)
    dce.NS.update(COST=dce.b107.COST, DAY_LIMIT=dce.DAY_LIMIT0)
    assert len(rows) == len(log) and all(r[2] < 0 for r in rows)
    tr = []
    by = {(L["d"], L["e"]): L for L in log}
    for r in rows:
        L = by[(r[0], r[4][2])]
        D = S["byd"][r[0]]
        tr.append({"d": r[0], "e": L["e"], "m": D["B"][L["e"]]["m"], "P": L["P"], "S0": L["S0"], "q": L["q"],
                   "j": L["j"], "x": L["x"], "why": r[5], "pnl": r[3]})
    return tr


def daily(tr):
    a = np.zeros(len(S["dates"]))
    for t in tr:
        a[S["ix"][t["d"]]] += t["pnl"]
    return a


def pmask(i):
    return dce.pmask(i)


# ---------------------------------------------------------------- random-entry short control

def sim_short(D, j0, P, Sx, T, q, cost):
    B, F, n = D["B"], D["F"], D["n"]
    for j in range(j0, n):
        b = B[j]
        if b is None:
            continue
        if j > j0:
            if j >= F:
                return -(b["o"] - P) * q - 2 * cost * q
            if b["o"] >= Sx:
                return -(b["o"] - P) * q - 2 * cost * q
            if b["o"] <= T:
                return -(b["o"] - P) * q - 2 * cost * q
        if b["h"] >= Sx:
            return -(Sx - P) * q - 2 * cost * q
        if b["l"] <= T:
            return -(T - P) * q - 2 * cost * q
    last = [b for b in B if b is not None][-1]
    return -(last["c"] - P) * q - 2 * cost * q


def control(tr, rng, cost=COST_J):
    hm = pmask(2)
    means, fulls = [], []
    prep = []
    for t in tr:
        D = S["byd"][t["d"]]
        mins = [(j, b["m"]) for j, b in enumerate(D["B"]) if b is not None and j < D["F"]]
        fm = D["B"][D["F"]]["m"] if D["F"] < D["n"] and D["B"][D["F"]] is not None else 954
        lo = t["m"]
        hi = max(lo, min(900, fm - 1))
        prep.append((D, mins, lo, hi, t["S0"] - t["P"], 100.0 / t["q"], t["q"]))
    for _ in range(NRAND):
        a = np.zeros(len(S["dates"]))
        for D, mins, lo, hi, ds, dtk, q in prep:
            r = int(rng.integers(lo, hi + 1))
            j0 = next((j for j, m in mins if m >= r), None)
            if j0 is None:
                continue
            P = D["B"][j0]["o"]
            a[S["ix"][D["d"]]] += sim_short(D, j0, P, P + ds, P - dtk, q, cost)
        means.append(a[hm].mean())
        fulls.append(a.mean())
    return np.array(means), np.array(fulls)


# ---------------------------------------------------------------- labels and desk series

def day_labels():
    lab, t1 = {}, {}
    for r in csv.DictReader(open(LABELS_CSV)):
        d = dt.date.fromisoformat(r["date"])
        lab[d] = "CHOP" if r["CHOP"] == "1" else ("TREND" if r["T1"] in ("1", "-1") else "OTHER")
        t1[d] = {"1": "TREND-UP", "-1": "TREND-DOWN"}.get(r["T1"], "no T1 trend")
    return (np.array([lab.get(d, "NA") for d in S["dates"]]), np.array([t1.get(d, "NA") for d in S["dates"]]))


def _rd(path, col="pnl"):
    return {dt.date.fromisoformat(r["date"]): float(r[col]) for r in csv.DictReader(open(path))}


def desk_series():
    dates = S["dates"]
    w1 = _rd(DESK_FILES["W1 TAKE"])
    o, k = _rd(DESK_FILES["W2 TAKE"][0]), _rd(DESK_FILES["W2 TAKE"][1])
    w3 = _rd(DESK_FILES["W3 v3"], "v3") if os.path.exists(DESK_FILES["W3 v3"]) else {}
    out = {"W1 TAKE": np.array([w1.get(d, 0.0) for d in dates]),
           "W2 TAKE": np.array([-(o.get(d, 0.0) + k.get(d, 0.0)) for d in dates]),
           "W3 v3": np.array([w3.get(d, 0.0) for d in dates])}
    out["DESK"] = out["W1 TAKE"] + out["W2 TAKE"] + out["W3 v3"]
    lg = defaultdict(float)
    for r in csv.DictReader(open(NEWBASE)):
        if r["side"] == "1":
            lg[dt.date.fromisoformat(r["date"])] += float(r["usd"])
    out["NEWBASE longs"] = np.array([lg.get(d, 0.0) for d in dates])
    return out


def maxdd(a):
    c = np.cumsum(a)
    return float((np.maximum.accumulate(np.concatenate([[0.0], c]))[1:] - c).max()) if len(a) else 0.0


def _stats(a):
    roll = np.convolve(a, np.ones(20), "valid") if len(a) >= 20 else np.array([a.sum()])
    return "total $%+9.0f | worst day $%+7.0f | worst 20-day $%+8.0f | maxDD $%7.0f | t %+5.2f" % (
        a.sum(), a.min(), roll.min(), maxdd(a), dce.tstat(a))


def desk_check(name, a, DS):
    hm = pmask(2)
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
                              "desk_maxdd": maxdd(DS["DESK"][m]), "with_maxdd": maxdd(DS["DESK"][m] + a[m]),
                              "desk_t": dce.tstat(DS["DESK"][m]), "with_t": dce.tstat(DS["DESK"][m] + a[m])}
    for k in ("DESK", "NEWBASE longs"):
        for per, m in (("all", np.ones(len(a), bool)), ("hold", hm)):
            b = DS[k][m]
            s = a[m]
            cut = np.percentile(b, 10)
            w = b <= cut
            print("   (c) worst 10%% of %-13s days (%s, n %d, cut $%+.0f): desk $%+.0f | short $%+.0f, traded on %d "
                  "of them, $/worst day %+.2f | short on the other days $/day %+.2f" % (
                      k, per, w.sum(), cut, b[w].sum(), s[w].sum(), (s[w] != 0).sum(), s[w].mean(), s[~w].mean()))
            out["worst10 %s %s" % (k, per)] = {"n": int(w.sum()), "desk": float(b[w].sum()),
                                                "short": float(s[w].sum()), "traded": int((s[w] != 0).sum())}
    return out


# ---------------------------------------------------------------- run modes

def frozen_ok():
    h = hashlib.sha256(open(PREREG, "rb").read()).hexdigest()
    assert h == PREREG_SHA256, "prereg changed since the code froze it (%s)" % h


def smoke():
    frozen_ok()
    setup()
    print("SMOKE (counts only, no $): trade days %d (%s..%s); mode %s; per-card day limit %.0f" % (
        len(S["dates"]), S["dates"][0], S["dates"][-1], MODE, DAY_LIMIT))
    print("F4 DOWN days: %d of %d" % (n_f4down(), len(S["DAYS"])))
    for name in TRIALS:
        tr = run_trial(name)
        print("   %-18s trades %5d days %4d per period %s first entry minute %s" % (
            name, len(tr), len({t["d"] for t in tr}), [sum(1 for t in tr if dce.pidx(t["d"]) == i) for i in range(3)],
            min(t["m"] for t in tr) if tr else None))
    repro()


def repro():
    """Information: the engine's W2 TAKE desk (every block off) at 1 cent, its Card 2 / JB-1 short trades vs this
    study's ALL trials at 1 cent with no day limit (the same signals; differences come from the other side's
    position in the both-way run: a long open or closed in the same minute skips a short there)."""
    w2 = dce.run("W2", MODE, 1)
    for name in ("C2-SHORT-ALL", "JB1-SHORT-ALL"):
        cid, _f = trial_spec(name)
        ref = {(r[0], r[4][2]) for r in w2 if r[6] == cid and r[2] < 0}
        mine = {(t["d"], t["e"]) for t in run_trial(name, COST_1, float("inf"))}
        print("   repro %-14s W2 both-way short trades %5d | short-only %5d | same entries %5d | only both-way %4d | "
              "only short-only %4d" % (name, len(ref), len(mine), len(ref & mine), len(ref - mine), len(mine - ref)))


def main():
    frozen_ok()
    setup()
    os.makedirs(OUTDIR, exist_ok=True)
    LAB, T1L = day_labels()
    DS = desk_series()
    print("Down-day breakdown shorts (prereg trader/research/downday_shorts/prereg.md sha256 %s). Trade days %d "
          "(%s..%s). Judged 1 cent + $0.0035 a share a side; 2 cents + $0.0035 and 1 cent only as information. "
          "Seed %d." % (PREREG_SHA256[:12], len(S["dates"]), S["dates"][0], S["dates"][-1], SEED))
    print("Engine: run_desk_chop_exit (batch 149), one card alone, gate = short only (+ F4 DOWN on the F4 trials), "
          "mode %s (+$100 take per line), $100 risk at the card's stop, flat 15:54, per-card day limit $%.0f." % (
              MODE, DAY_LIMIT))
    print("Day labels (day_labels.csv, split only): %s" % dict(Counter(LAB.tolist())))
    print("F4 DOWN days: %d of %d" % (n_f4down(), len(S["DAYS"])))
    print("Reproduction (information):")
    repro()
    print()
    verdicts = {}
    years = sorted({d.year for d in S["dates"]})
    for name in TRIALS:
        tr = run_trial(name)
        a = daily(tr)
        a2 = daily(run_trial(name, COST_2))
        a1 = daily(run_trial(name, COST_1))
        p = os.path.join(OUTDIR, name + "_daily.csv")
        with open(p, "w") as f:
            f.write("date,pnl\n")
            for d, v in zip(S["dates"], a):
                f.write("%s,%.6f\n" % (d.isoformat(), v))
        with open(os.path.join(OUTDIR, name + "_trades.csv"), "w") as f:
            f.write("date,entry_min,side,entry,stop,shares,exit_bar,exit,why,pnl\n")
            for t in tr:
                f.write("%s,%02d:%02d,-1,%.4f,%.4f,%d,%d,%.4f,%s,%.4f\n" % (
                    t["d"].isoformat(), t["m"] // 60, t["m"] % 60, t["P"], t["S0"], t["q"], t["j"], t["x"], t["why"],
                    t["pnl"]))
        per = [float(a[pmask(i)].mean()) for i in range(3)]
        t = dce.tstat(a)
        bt = dce.boot_t(a, np.random.default_rng(SEED)) if a.std() > 0 else float("nan")
        if tr:
            cm, cf = control(tr, np.random.default_rng(SEED))
            p95 = float(np.percentile(cm, 95))
        else:
            cm, cf, p95 = np.zeros(1), np.zeros(1), 0.0
        hold_m = per[2]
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
        won = 100.0 * sum(1 for x in tr if x["pnl"] > 0) / max(1, len(tr))
        print("=" * 20, name, v, ("(" + "; ".join(fails) + ")") if fails else "")
        print("   n %5d won %5.1f%% $%+9.0f $/day %+6.2f | dev %+6.2f check %+6.2f hold %+6.2f | t %+5.2f | maxDD %6.0f"
              " | 2c+comm $%+.0f | 1c only $%+.0f" % (len(tr), won, a.sum(), a.mean(), *per, t, maxdd(a), a2.sum(),
                                                       a1.sum()))
        print("   bootstrap t %.2f | random-entry short control (200 runs, same day, shares, stop distance and +$100 "
              "take, entry minute drawn in [fill, 15:00], no signal exit): hold mean avg %+.2f, p95 %+.2f; card hold "
              "%+.2f at percentile %.1f; control full-sample avg %+.2f" % (bt, cm.mean(), p95, hold_m, prank, cf.mean()))
        print("   exits %s" % dict(Counter(x["why"] for x in tr)))
        per_t = [dce.tstat(a[pmask(i)]) for i in range(3)]
        print("   t by period: dev %+.2f check %+.2f hold %+.2f" % tuple(per_t))
        yrs = Counter(x["d"].year for x in tr)
        print("   trades per year: %s (mean %.1f)" % (" ".join("%d:%d" % (y, yrs[y]) for y in years),
                                                       len(tr) / (len(S["dates"]) / 252.0)))
        bytype = {}
        for ty in ("TREND", "CHOP", "OTHER"):
            m = LAB == ty
            bytype[ty] = {"days": int(m.sum()), "trades": sum(1 for x in tr if LAB[S["ix"][x["d"]]] == ty),
                          "mean": float(a[m].mean()) if m.any() else 0.0,
                          "t": dce.tstat(a[m]) if m.sum() > 2 else float("nan"),
                          "per": [float(a[m & pmask(i)].mean()) if (m & pmask(i)).any() else 0.0 for i in range(3)]}
            b = bytype[ty]
            print("   %-5s days %4d trades %5d $/day %+7.2f t %+5.2f | dev %+7.2f check %+7.2f hold %+7.2f" % (
                ty, b["days"], b["trades"], b["mean"], b["t"], *b["per"]))
        for ty in ("TREND-UP", "TREND-DOWN"):
            m = T1L == ty
            ntr = [x for x in tr if T1L[S["ix"][x["d"]]] == ty]
            print("   %-10s (info) days %4d trades %5d $ %+8.0f $/day %+7.2f" % (
                ty, m.sum(), len(ntr), sum(x["pnl"] for x in ntr), a[m].mean() if m.any() else 0.0))
        for i in range(3):
            pt = [x for x in tr if dce.pidx(x["d"]) == i]
            print("      %-5s trades %5d won %5.1f%% $%+8.0f" % (dce.PNAMES[i], len(pt), 100.0 * sum(
                x["pnl"] > 0 for x in pt) / max(1, len(pt)), sum(x["pnl"] for x in pt)))
        verdicts[name] = {"verdict": v, "fails": fails, "csv": os.path.relpath(p, REPO), "trades": len(tr),
                          "won": won, "total": float(a.sum()), "total_2c": float(a2.sum()), "total_1c": float(a1.sum()),
                          "per_day": per, "t": t, "t_by_period": per_t, "boot_t": bt, "ctrl_p95": p95,
                          "ctrl_mean": float(cm.mean()), "ctrl_pct": prank, "by_type": bytype, "maxdd": maxdd(a),
                          "per_year": {str(y): yrs[y] for y in years},
                          "trades_per_year": len(tr) / (len(S["dates"]) / 252.0)}
        S.setdefault("A", {})[name] = a
        print()
        sys.stdout.flush()
    print("VERDICTS")
    for k in TRIALS:
        print("   %-18s %s%s" % (k, verdicts[k]["verdict"], "" if not verdicts[k]["fails"] else
                                 " (" + "; ".join(verdicts[k]["fails"]) + ")"))
    print()
    print("DESK-OFFSET CHECK (information only, not a trial). Files: %s; desk long lines = %s side 1." % (
        "; ".join("%s = %s" % (k, v if isinstance(v, str) else " + ".join(v)) for k, v in DESK_FILES.items()),
        os.path.relpath(NEWBASE, REPO)))
    for name in TRIALS:
        verdicts[name]["desk"] = desk_check(name, S["A"][name], DS)
    with open(os.path.join(OUTDIR, "verdicts.json"), "w") as f:
        json.dump(verdicts, f, indent=1, default=float)
    print("Research only, shadow. Windows 1-3 stay frozen; a PASS is only a draft card for window 4, Major first.")


if __name__ == "__main__":
    if os.environ.get("DS_SMOKE"):
        smoke()
    else:
        main()
