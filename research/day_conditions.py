"""DAY CONDITIONS SEARCH (family day-cond): do conditions known before the entry change how a card does?
Pre-registered in research/day_conditions_prereg.md (commit cabb5d0), committed and pushed before this file.
Everything below follows that file: the 12 fields, the dev-only tercile cut points, the 19 cards, the 672 trials,
the statistic (difference of daily means, bin days vs the other days), the pass rule and the ledger series.
Research only: no orders, no broker calls, nothing here changes trader-desk/, a card, a gate or a scheduled task.

Usage:
  python3 -I research/day_conditions.py register    registers all 672 trials in trader-desk/trial_ledger.py
                                                     (with the prereg commit) BEFORE the run; refuses if any exist
  python3 -I research/day_conditions.py run         scores every trial (refuses unless all are registered and none
                                                     has a result), writes the ledger results, the per-trial CSVs,
                                                     all_trials.csv and trader/research/day_conditions_out.txt
  python3 -I research/day_conditions.py smoke       code check on RANDOM card $ (normal noise in place of every
                                                     card's $), nothing written; used before the run so no real
                                                     result is seen before the trials are registered
Outputs (outside git): trader/research/day_conditions/, trader/research/day_conditions_out.txt.
"""
import csv
import datetime as dt
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(REPO, "trader-desk"))
import day_cards as dc  # noqa: E402

OUT = os.path.join(REPO, "trader", "research")
ODIR = os.path.join(OUT, "day_conditions")
OUT_TXT = os.path.join(OUT, "day_conditions_out.txt")
PREREG = "cabb5d0"
BATCH = FAMILY = "day-cond"
SEED = 20261218
BLOCK = 20
DRAWS = 2000
T_MIN = 3.0
N_MIN = 150
START, END = "2016-04-01", "2026-12-10"
PERIODS = (("dev", "2016-04-01", "2021-12-31"), ("check", "2022-01-01", "2023-12-31"),
           ("hold", "2024-01-01", "2026-12-10"))
PRE_FIELDS = ["pre_gap_pct", "pre_prev_label", "pre_prev_range_rel", "pre_rv20_rank", "pre_vix", "pre_vix_ts",
              "pre_ret20", "pre_dd252"]
M10_FIELDS = ["m1030_range_rel", "m1030_move", "m1030_vwap_x", "m1030_eff"]
CUTS = {"pre_gap_pct": (-0.0974, 0.3037), "pre_prev_range_rel": (0.8097, 1.2498),
        "pre_rv20_rank": (0.2579, 0.6362), "pre_vix": (13.3700, 18.4833), "pre_vix_ts": (0.8297, 0.9019),
        "pre_ret20": (0.7349, 4.1146), "pre_dd252": (-3.9056, -0.8877), "m1030_range_rel": (0.8403, 1.2399),
        "m1030_move": (-0.2352, 0.3676), "m1030_vwap_x": (4.0, 7.0), "m1030_eff": (0.0704, 0.1631)}
LABEL_BINS = ("CHOP", "TREND", "MIXED")
NUM_BINS = ("low", "mid", "high")
NB_CARDS = ["c2", "control", "v1", "o1", "c46c", "c2mp_qqq", "o1mp_qqq", "c2mp_tqqq", "o1mp_tqqq", "lag1", "jb1"]
EMA_OWN = ["e1_own", "e1_200_own", "e2_own", "e3_own", "e4_own", "e5_own", "e7_own", "e8_own"]
EMA_T100 = [c.replace("_own", "_t100") for c in EMA_OWN]
CARDS = NB_CARDS + EMA_OWN
NO_M1030 = {"c46c"}            # no trade entered at or after 10:30 in the whole sample (prereg)


def bins_of(field):
    return LABEL_BINS if field == "pre_prev_label" else NUM_BINS


def trials():
    """[(variant, card, field, bin)] in the registered order."""
    out = []
    for card in CARDS:
        for f in PRE_FIELDS:
            for b in bins_of(f):
                out.append(("%s|%s=%s" % (card, f, b), card, f, b))
        if card in NO_M1030:
            continue
        for f in M10_FIELDS:
            for b in bins_of(f):
                out.append(("%s|%s=%s" % (card, f, b), card, f, b))
    return out


def hypothesis(card, field, b):
    col = "whole-day $" if field.startswith("pre_") else "$ of trades entered at or after 10:30"
    return ("%s %s differs on days with %s in the %s bin (dev terciles) from the other days" % (
        dc.CARD_NAMES.get(card, card), col, field, b))


# ---------------------------------------------------------------- data


def calendar():
    rows = [r for r in dc.load_cards() if START <= r["date"] <= END and r["desk_day"]]
    return rows


def check_cuts(rows):
    dev = [r for r in rows if r["date"] <= PERIODS[0][2]]
    bad = []
    for f, (q1, q2) in CUTS.items():
        v = np.array([r[f] for r in dev if r[f] is not None])
        a, b = np.quantile(v, [1 / 3.0, 2 / 3.0])
        if abs(a - q1) > 1e-4 or abs(b - q2) > 1e-4:
            bad.append("%s %.4f %.4f vs prereg %.4f %.4f" % (f, a, b, q1, q2))
    return bad, len(dev)


def bin_of(field, v):
    if v is None or v == "":
        return None
    if field == "pre_prev_label":
        return v if v in LABEL_BINS else None
    q1, q2 = CUTS[field]
    return "low" if v <= q1 else ("mid" if v <= q2 else "high")


SMOKE = {"on": False}


def series(rows, card, field):
    if SMOKE["on"]:
        rng = np.random.default_rng(abs(hash((card, field))) % (2 ** 32))
        return rng.normal(0.0, 100.0, len(rows))
    col = "pnl_" + card + ("" if field.startswith("pre_") else "_after1030")
    return np.array([r[col] if r[col] is not None else 0.0 for r in rows])


def period_idx(rows):
    out = np.zeros(len(rows), dtype=int)
    for i, r in enumerate(rows):
        for k, (_n, a, b) in enumerate(PERIODS):
            if a <= r["date"] <= b:
                out[i] = k
    return out


def boot_index(n, rng):
    nb = int(math.ceil(n / float(BLOCK)))
    starts = rng.integers(0, n, size=(DRAWS, nb))
    idx = (starts[:, :, None] + np.arange(BLOCK)[None, None, :]) % n
    return idx.reshape(DRAWS, nb * BLOCK)[:, :n]


def diff(x, m):
    if m.sum() == 0 or (~m).sum() == 0:
        return float("nan")
    return float(x[m].mean() - x[~m].mean())


def welch(x, m):
    a, b = x[m], x[~m]
    if len(a) < 2 or len(b) < 2:
        return float("nan")
    se = math.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
    return (a.mean() - b.mean()) / se if se > 0 else float("nan")


def score_one(rows, P, BI, card, field, b, valid_cache):
    if field not in valid_cache:
        vals = [bin_of(field, r[field]) for r in rows]
        valid_cache[field] = (np.array([v is not None for v in vals]), vals)
    valid, vals = valid_cache[field]
    x_all = series(rows, card, field)
    inb = np.array([v == b for v in vals])
    x, m, per = x_all[valid], inb[valid], P[valid]
    res = {"n_in": int(m.sum()), "n_out": int((~m).sum()), "D": diff(x, m), "t": welch(x, m),
           "mean_in": float(x[m].mean()) if m.any() else float("nan"),
           "mean_out": float(x[~m].mean()) if (~m).any() else float("nan")}
    for k, (pn, _a, _b) in enumerate(PERIODS):
        s = per == k
        res["D_" + pn] = diff(x[s], m[s])
        res["n_in_" + pn] = int((m & s).sum())
    # block bootstrap over the full calendar (valid days kept in place; invalid days carry no weight)
    xb = x_all[BI]
    mb = inb[BI] & valid[BI]
    ob = (~inb[BI]) & valid[BI]
    nin, nout = mb.sum(1), ob.sum(1)
    ok = (nin > 0) & (nout > 0)
    ds = (np.where(mb, xb, 0.0).sum(1)[ok] / nin[ok]) - (np.where(ob, xb, 0.0).sum(1)[ok] / nout[ok])
    sd = float(ds.std(ddof=1)) if ok.sum() > 2 else float("nan")
    res["t_boot"] = res["D"] / sd if sd and sd > 0 else float("nan")
    signs = [np.sign(res["D_" + p]) for p, _a, _b in PERIODS]
    same = all(s == signs[0] and s != 0 for s in signs) and np.sign(res["D"]) == signs[0]
    res["same_sign"] = bool(same)
    why = []
    if not same:
        why.append("sign differs across dev/check/hold")
    if not (abs(res["t"]) >= T_MIN):
        why.append("|t| < 3")
    if not (abs(res["t_boot"]) >= T_MIN):
        why.append("|boot t| < 3")
    if res["n_in"] < N_MIN:
        why.append("bin days < 150")
    res["verdict"] = "PASS" if not why else "FAIL"
    res["why"] = "; ".join(why)
    res["direction"] = ("trade more" if res["D"] > 0 else "sit out") if res["verdict"] == "PASS" else ""
    # ledger series: bin days only, card $ minus the full-sample out-of-bin mean
    sel = valid & inb
    res["ledger_dates"] = [rows[i]["date"] for i in np.nonzero(sel)[0]]
    res["ledger_vals"] = [float(v) - res["mean_out"] for v in x_all[sel]]
    res["x_all"], res["inb"], res["valid"] = x_all, inb, valid
    return res


# ---------------------------------------------------------------- information tables


def card_x(rows, c):
    if SMOKE["on"]:
        return np.random.default_rng(abs(hash(c)) % (2 ** 32)).normal(0.0, 100.0, len(rows))
    return np.array([r["pnl_" + c] or 0.0 for r in rows])


def eod_table(rows, cards):
    P = period_idx(rows)
    L = ["EOD-LABEL TABLE (HINDSIGHT, information only): mean daily $ per card by the day's own label; days with no "
         "trade count as 0.",
         "  %-14s | %-27s | %-27s | %-27s | %-27s" % ("card", "ALL  CHOP / TREND / MIXED", "dev", "check", "hold")]
    labs = np.array([r["eod_label"] for r in rows])
    for c in cards:
        x = card_x(rows, c)
        parts = []
        for k in (None, 0, 1, 2):
            s = np.ones(len(rows), bool) if k is None else (P == k)
            parts.append("%+8.1f %+8.1f %+8.1f" % tuple(
                (x[s & (labs == lb)].mean() if (s & (labs == lb)).any() else float("nan")) for lb in LABEL_BINS))
        L.append("  %-14s | %s" % (c, " | ".join(parts)))
    n = [(int((labs == lb).sum())) for lb in LABEL_BINS]
    L.append("  days: CHOP %d, TREND %d, MIXED %d (desk days %s..%s)" % (n[0], n[1], n[2], START, END))
    for k, (pn, _a, _b) in enumerate(PERIODS):
        L.append("    %s: CHOP %d, TREND %d, MIXED %d" % (pn, *[int(((labs == lb) & (P == k)).sum()) for lb in LABEL_BINS]))
    L.append("  T-stat of CHOP vs not-CHOP and TREND vs not-TREND (Welch, full sample):")
    for c in cards:
        x = card_x(rows, c)
        L.append("    %-14s CHOP %+6.2f  TREND %+6.2f" % (c, welch(x, labs == "CHOP"), welch(x, labs == "TREND")))
    return L


def flag_table(rows, cards):
    L = ["CALENDAR FLAGS (information only, not trials): D = mean daily $ on flag days minus other days, Welch t;"
         " n = flag days"]
    flags = [("pre_fomc", "FOMC day"), ("pre_fomc_next", "day after FOMC"), ("pre_month_end", "month end"),
             ("pre_opex", "opex Friday")]
    for f, nm in flags:
        m = np.array([bool(r[f]) for r in rows])
        L.append("  %s (n %d): " % (nm, int(m.sum())) + ", ".join(
            "%s %+.1f (t %+.1f)" % (c, diff(card_x(rows, c), m), welch(card_x(rows, c), m)) for c in cards))
    L.append("  DAY OF WEEK, mean daily $:")
    for c in cards:
        x = card_x(rows, c)
        L.append("    %-14s " % c + "  ".join(
            "%s %+7.1f" % (d, x[np.array([r["pre_dow"] == d for r in rows])].mean()) for d in dc.DOW[:5]))
    return L


# ---------------------------------------------------------------- commands


def register_all():
    import trial_ledger as tl
    have = {r.get("trial_id") for r in tl.read() if r["kind"] == "register"}
    mine = [tl.trial_id(BATCH, v) for v, _c, _f, _b in trials()]
    if any(t in have for t in mine):
        raise SystemExit("refused: some day-cond trials are already registered")
    for v, c, f, b in trials():
        tl.register(BATCH, v, FAMILY, hypothesis(c, f, b), origin="ai", settings=1, window="DESK", commit=PREREG)
    print("registered %d trials (batch %s, prereg %s)" % (len(mine), BATCH, PREREG))


def fnum(v, f="%+.2f"):
    return "nan" if v is None or (isinstance(v, float) and math.isnan(v)) else f % v


def run(write=True):
    import trial_ledger as tl
    rows = calendar()
    bad, ndev = check_cuts(rows)
    L = ["DAY CONDITIONS SEARCH (family day-cond), prereg research/day_conditions_prereg.md %s" % PREREG,
         "Calendar: %d desk days %s..%s (dev %d). Draws %d, blocks of %d days, seed %d." % (
             len(rows), START, END, ndev, DRAWS, BLOCK, SEED)]
    if bad:
        L.append("FAILED CHECK: cut points differ from the prereg: " + "; ".join(bad))
        print("\n".join(L))
        raise SystemExit(2)
    L.append("CHECK: dev tercile cut points recomputed = prereg table (within 0.0001): same")
    T = trials()
    if write:
        reg = {r["trial_id"] for r in tl.read() if r["kind"] == "register"}
        res_done = {r["trial_id"] for r in tl.read() if r["kind"] == "result"}
        tids = [tl.trial_id(BATCH, v) for v, _c, _f, _b in T]
        missing = [t for t in tids if t not in reg]
        if missing:
            raise SystemExit("refused: %d trials not registered (run `register` first)" % len(missing))
        if any(t in res_done for t in tids):
            raise SystemExit("refused: some day-cond trials already have a result")
    P = period_idx(rows)
    BI = boot_index(len(rows), np.random.default_rng(SEED))
    cache = {}
    results = []
    for v, c, f, b in T:
        r = score_one(rows, P, BI, c, f, b, cache)
        r.update({"variant": v, "card": c, "field": f, "bin": b})
        results.append(r)
    # information: EMA T100 with the same statistic
    info = []
    for c in EMA_T100:
        for f in PRE_FIELDS + M10_FIELDS:
            for b in bins_of(f):
                r = score_one(rows, P, BI, c, f, b, cache)
                r.update({"variant": "%s|%s=%s" % (c, f, b), "card": c, "field": f, "bin": b})
                info.append(r)
    if write:
        os.makedirs(ODIR, exist_ok=True)
        for r in results:
            fn = os.path.join(ODIR, r["variant"].replace("|", "__").replace("=", "-") + ".csv")
            with open(fn, "w", newline="") as fh:
                w = csv.writer(fh)
                w.writerow(["date", "period", "in_bin", "card_usd", "contribution"])
                for i, row in enumerate(rows):
                    if not r["valid"][i]:
                        continue
                    ib = bool(r["inb"][i])
                    w.writerow([row["date"], PERIODS[P[i]][0], int(ib), "%.4f" % r["x_all"][i],
                                "%.4f" % (r["x_all"][i] - r["mean_out"]) if ib else ""])
            r["csv"] = os.path.relpath(fn, REPO)
            note = ("D %+.2f/day (in %d days, mean %+.2f vs out %+.2f); dev/check/hold %+.2f/%+.2f/%+.2f; t %+.2f, "
                    "boot t %+.2f%s" % (r["D"], r["n_in"], r["mean_in"], r["mean_out"], r["D_dev"], r["D_check"],
                                        r["D_hold"], r["t"], r["t_boot"],
                                        (", " + r["direction"]) if r["direction"] else ""))
            tid = tl.trial_id(BATCH, r["variant"])
            if len(r["ledger_vals"]) >= 3 and np.std(r["ledger_vals"]) > 0:
                rec = tl.result(tid, r["ledger_vals"], r["verdict"], dates=r["ledger_dates"], note=note)
                r["dsr"] = rec["deflated"]["dsr"]
                r["ledger_t"] = rec["stats"]["t"]
            else:
                r["dsr"] = None
                r["ledger_t"] = None
                r["ledger_note"] = "series refused by the ledger (fewer than 3 days or no variation)"
        with open(os.path.join(ODIR, "all_trials.csv"), "w", newline="") as fh:
            w = csv.writer(fh)
            cols = ["variant", "card", "field", "bin", "n_in", "n_out", "n_in_dev", "n_in_check", "n_in_hold",
                    "mean_in", "mean_out", "D", "D_dev", "D_check", "D_hold", "t", "t_boot", "same_sign", "verdict",
                    "direction", "why", "dsr", "ledger_t", "csv"]
            w.writerow(cols)
            for r in results:
                w.writerow([("%.4f" % r[k]) if isinstance(r.get(k), float) else r.get(k, "") for k in cols])
        with open(os.path.join(ODIR, "info_ema_t100.csv"), "w", newline="") as fh:
            w = csv.writer(fh)
            cols = ["variant", "n_in", "D", "D_dev", "D_check", "D_hold", "t", "t_boot", "same_sign", "verdict"]
            w.writerow(cols)
            for r in info:
                w.writerow([("%.4f" % r[k]) if isinstance(r.get(k), float) else r.get(k, "") for k in cols])
    # ---------------- report
    npass = sum(1 for r in results if r["verdict"] == "PASS")
    L.append("TRIALS: %d (pre_ %d, m1030_ %d). PASS %d, FAIL %d." % (
        len(results), sum(1 for r in results if r["field"].startswith("pre_")),
        sum(1 for r in results if r["field"].startswith("m1030_")), npass, len(results) - npass))
    if write:
        c = tl.counts()
        L.append("Ledger now: N %d, families %d." % (c["N"], c["families"]))
    L.append("Statistic: D = mean daily $ on bin days - mean on other days (pre_: whole day; m1030_: trades entered"
             " at or after 10:30). PASS = same sign dev/check/hold, |t| >= 3, |boot t| >= 3, >= 150 bin days.")
    L.append("")
    hdr = "  %-40s %5s %9s %9s | %8s %8s %8s | %6s %6s | %-4s %-10s %6s" % (
        "trial", "nIn", "meanIn", "meanOut", "Ddev", "Dcheck", "Dhold", "t", "bootT", "", "direction", "DSR")

    def line(r):
        return "  %-40s %5d %9s %9s | %8s %8s %8s | %6s %6s | %-4s %-10s %6s" % (
            r["variant"], r["n_in"], fnum(r["mean_in"]), fnum(r["mean_out"]), fnum(r["D_dev"]), fnum(r["D_check"]),
            fnum(r["D_hold"]), fnum(r["t"]), fnum(r["t_boot"]), r["verdict"], r["direction"],
            fnum(r.get("dsr"), "%.3f") if r.get("dsr") is not None else "-")
    L.append("EVERY PASS")
    L.append(hdr)
    ps = [r for r in results if r["verdict"] == "PASS"]
    for r in sorted(ps, key=lambda r: -abs(r["t"])):
        L.append(line(r))
    if not ps:
        L.append("  none")
    L.append("")
    L.append("TOP 40 BY |t| (all trials, any verdict), with the three periods")
    L.append(hdr)
    for r in sorted(results, key=lambda r: -(abs(r["t"]) if not math.isnan(r["t"]) else 0))[:40]:
        L.append(line(r) + ("   (" + r["why"] + ")" if r["why"] else ""))
    L.append("")
    L.append("NEAR MISSES: same sign in all three periods and |t| >= 2 but not a PASS")
    nm = [r for r in results if r["verdict"] == "FAIL" and r["same_sign"] and abs(r["t"]) >= 2]
    for r in sorted(nm, key=lambda r: -abs(r["t"])):
        L.append(line(r) + "   (" + r["why"] + ")")
    if not nm:
        L.append("  none")
    L.append("")
    L.append("PER FIELD: trials with the same sign in all three periods / trials, and the count with |t| >= 3")
    for f in PRE_FIELDS + M10_FIELDS:
        rs = [r for r in results if r["field"] == f]
        L.append("  %-20s same sign %3d / %3d, |t|>=3 %3d, PASS %d" % (
            f, sum(r["same_sign"] for r in rs), len(rs), sum(abs(r["t"]) >= 3 for r in rs),
            sum(r["verdict"] == "PASS" for r in rs)))
    L.append("  Under no effect, about 1 in 4 trials has the same sign in all three periods by chance.")
    L.append("")
    L += eod_table(rows, CARDS + EMA_T100)
    L.append("")
    L.append("EMA T100 (information only, same statistic): trials passing the rule as if registered: %d of %d" % (
        sum(r["verdict"] == "PASS" for r in info), len(info)))
    for r in sorted([r for r in info if r["verdict"] == "PASS"], key=lambda r: -abs(r["t"])):
        L.append(line(r))
    L.append("")
    L += flag_table(rows, CARDS)
    L.append("")
    L.append("WARNINGS: eod_ fields are hindsight and never a filter. 672 trials raise the ledger's luck bar. Fields are"
             " correlated, so several passes can be one effect. A PASS is only a candidate for a shadow card: Major"
             " first, then Jose; never a live change; windows 1-3 are frozen.")
    txt = "\n".join(L)
    if write:
        with open(OUT_TXT, "w") as fh:
            fh.write(txt + "\n")
    print(txt)
    return results


def main(argv):
    if not argv or argv[0] not in ("register", "run", "smoke"):
        print(__doc__)
        return 1
    if argv[0] == "register":
        register_all()
    elif argv[0] == "run":
        run(write=True)
    else:
        SMOKE["on"] = True
        run(write=False)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
