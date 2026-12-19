#!/usr/bin/env python3
"""Trial ledger: every backtest the desk runs is written down BEFORE its result is seen, failures included,
so the pass bar can rise with the number of tries (Jose, Thu 17 Dec 2026: "Build test ledger"; rank 2 of the
learning loop in reports/Self learning trading agent loop.md).

Why: the more variants we test, the better the best one looks by luck alone. The deflated Sharpe ratio (DSR)
asks "is this result still good after allowing for every test we have ever run?" and needs that count, N.
This file only REPORTS. It never changes a card, a gate, the frozen pass rule or an order. Whether a DSR or
PBO bar becomes part of the pass rule is Jose's and Major's decision (a new pre-registered rule version).

Records (one JSON line each, append-only, each line carries a hash of the line before it; --verify checks):
  register   trial_id, batch, variant, family, hypothesis, origin (human / ai / scout / backfill), settings
             (number of free settings), window, prereg_commit, t. Written before the run.
  result     trial_id, the daily $ series summary (days, mean, sd, skew, kurtosis, daily Sharpe, t-stat),
             total, verdict of the desk's own gates (PASS / FAIL as the batch's pre-registered rule said), and
             the DSR at the N of that moment. The full daily series is kept in trader/research/trial_series/.
  holdout    a look at the final hold-out period (counts as a trial: every look spends it).
  estimate   a stated count of past tests that were never registered one by one (the backfill below).

Formulas (checked against the arch / skfolio package code in the research notes):
  PSR(SR*) = Phi( (SR - SR*) * sqrt(n - 1) / sqrt(1 - g3*SR + (g4 - 1)/4 * SR^2) )   g3 skew, g4 plain kurtosis
  SR0      = sqrt(V[SR]) * ( (1 - e)*Phi^-1(1 - 1/N) + e*Phi^-1(1 - 1/(N*exp(1))) )  e = Euler-Mascheroni
  DSR      = PSR(SR0). V[SR] = the spread luck alone gives, 1/(days - 1), or, when the ledger holds 10 or more
             other results, their robust spread (1.4826 x MAD) if larger; the trial itself is always left out.
  PBO      (combinatorially symmetric cross-validation) for a family: split the days into S blocks, for every
             half/half split pick the best variant in-sample, find its rank out-of-sample, PBO = the share of
             splits where it lands in the bottom half. Near 0 = the in-sample winner keeps winning; 0.5 = luck.
All Sharpe ratios here are DAILY (mean daily $ / sd daily $); multiply by sqrt(252) for a yearly figure.

Usage:
  python3 trial_ledger.py register --batch 150 --variant TP150 --family take-size --origin human \
      --hypothesis "a +$150 take per line beats +$100" --settings 1 --window 2016-04-01..2026-12-10 --commit abc1234
  python3 trial_ledger.py result --trial 150:TP150 --daily FILE --verdict FAIL     (FILE: JSON list or CSV of
      daily $, or a {"YYYY-MM-DD": $} map)
  python3 trial_ledger.py holdout --why "batch 150 final check"
  python3 trial_ledger.py estimate --count 2000 --families 149 --source "..."
  python3 trial_ledger.py status         (N, open trials, DSR of every result at today's N, pass rate by origin)
  python3 trial_ledger.py pbo --family take-size [--blocks 16]
  python3 trial_ledger.py check --daily FILE      (what this series would score at today's N, nothing written)
  python3 trial_ledger.py verify
  python3 trial_ledger.py confirm --trial T --check random_cut|truncation|rebuild --outcome OK|FAIL|NA --by WHO
      --evidence FILE      (a PASS counts only when all three are OK; Jose 19 Dec 2026)
  python3 trial_ledger.py passes         (every PASS: CONFIRMED, UNCONFIRMED or REJECTED)
Batch scripts can also import it: trial_ledger.register(...), trial_ledger.result(...).
"""
import argparse
import csv
import datetime
import hashlib
import itertools
import json
import math
import os
import statistics
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, "trader", "research")
LEDGER = os.path.join(RES, "trial_ledger.jsonl")
SERIES = os.path.join(RES, "trial_series")
GENESIS = "0" * 64
EULER = 0.5772156649015329
ND = statistics.NormalDist()
ORIGINS = ("human", "ai", "scout", "backfill")


# ---------------------------------------------------------------- the file

def _hash(prev, rec):
    body = json.dumps({k: v for k, v in rec.items() if k != "chain"}, sort_keys=True)
    return hashlib.sha256((prev + body).encode()).hexdigest()


def read():
    if not os.path.exists(LEDGER):
        return []
    with open(LEDGER) as f:
        return [json.loads(x) for x in f if x.strip()]


def _append(rec):
    rows = read()
    rec["t"] = rec.get("t") or datetime.datetime.now().astimezone().isoformat(timespec="seconds")
    rec["chain"] = _hash(rows[-1]["chain"] if rows else GENESIS, rec)
    os.makedirs(RES, exist_ok=True)
    with open(LEDGER, "a") as f:
        f.write(json.dumps(rec, sort_keys=True) + "\n")
    return rec


def verify():
    prev, bad = GENESIS, 0
    rows = read()
    for i, r in enumerate(rows, 1):
        if r.get("chain") != _hash(prev, r):
            bad += 1
            print("  line %d (%s %s) does not match its chain: edited or out of order" % (i, r.get("kind"),
                                                                                         r.get("trial_id", "")))
        prev = r.get("chain", "")
    print("Trial ledger: %d lines, %s" % (len(rows), "chain intact" if not bad else "%d line(s) BROKEN" % bad))
    return 0 if not bad else 1


# ---------------------------------------------------------------- counting

def counts(rows=None):
    """N = every registered trial + every hold-out look + every stated estimate of past tests.
    Families = distinct (batch, family) pairs + the estimate's families: a softer count, since near-copies of
    one rule are not independent tries."""
    rows = read() if rows is None else rows
    reg = [r for r in rows if r["kind"] == "register"]
    looks = sum(1 for r in rows if r["kind"] == "holdout")
    est = [r for r in rows if r["kind"] == "estimate"]
    n = len(reg) + looks + sum(int(r["count"]) for r in est)
    fam = len({(r["batch"], r["family"]) for r in reg}) + looks + sum(int(r.get("families") or 0) for r in est)
    return {"N": max(n, 1), "families": max(fam, 1), "registered": len(reg), "looks": looks,
            "estimated": sum(int(r["count"]) for r in est)}


# ---------------------------------------------------------------- statistics

def describe(xs):
    n = len(xs)
    if n < 3:
        raise SystemExit("refused: a daily series needs at least 3 days (got %d)" % n)
    m = sum(xs) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1))
    if sd == 0:
        raise SystemExit("refused: the daily series never changes (sd 0)")
    g3 = sum((x - m) ** 3 for x in xs) / n / sd ** 3
    g4 = sum((x - m) ** 4 for x in xs) / n / sd ** 4
    sr = m / sd
    return {"days": n, "mean": round(m, 4), "sd": round(sd, 4), "skew": round(g3, 4), "kurt": round(g4, 4),
            "sr": round(sr, 6), "t": round(sr * math.sqrt(n), 3), "total": round(sum(xs), 2)}


def psr(sr, sr_star, n, g3, g4):
    den = 1 - g3 * sr + (g4 - 1) / 4.0 * sr * sr
    if den <= 0:
        return None
    return ND.cdf((sr - sr_star) * math.sqrt(n - 1) / math.sqrt(den))


def sr0(var_sr, N):
    if N < 2:
        return 0.0
    return math.sqrt(var_sr) * ((1 - EULER) * ND.inv_cdf(1 - 1.0 / N) + EULER * ND.inv_cdf(1 - 1.0 / (N * math.e)))


def var_sr(rows, d, skip=None):
    """The spread of Sharpe ratios that luck alone would give. Pure luck on this many days gives a variance of
    1/(days - 1); when the ledger holds 10 or more OTHER results, their robust spread (1.4826 x the median
    absolute deviation, so one real winner cannot inflate it) is used if it is larger. The trial being judged
    is always left out of its own benchmark."""
    floor = 1.0 / (d["days"] - 1)
    srs = [r["stats"]["sr"] for r in rows if r["kind"] == "result" and r.get("trial_id") != skip]
    if len(srs) >= 10:
        med = statistics.median(srs)
        mad = statistics.median(abs(x - med) for x in srs) * 1.4826
        if mad * mad > floor:
            return mad * mad, "robust spread of %d other ledger results" % len(srs)
        return floor, "pure-luck spread for %d days (larger than the spread of %d other results)" % (
            d["days"], len(srs))
    return floor, "pure-luck spread for %d days (fewer than 10 other results)" % d["days"]


def deflate(d, rows=None, N=None, skip=None):
    rows = read() if rows is None else rows
    c = counts(rows)
    N = N or c["N"]
    v, how = var_sr(rows, d, skip)
    s0 = sr0(v, N)
    out = {"N": N, "sr0": round(s0, 6), "dsr": psr(d["sr"], s0, d["days"], d["skew"], d["kurt"]),
           "psr0": psr(d["sr"], 0.0, d["days"], d["skew"], d["kurt"]), "var_how": how}
    out["dsr_families"] = psr(d["sr"], sr0(v, c["families"]), d["days"], d["skew"], d["kurt"])
    for k in ("dsr", "psr0", "dsr_families"):
        out[k] = round(out[k], 4) if out[k] is not None else None
    return out


def pbo(matrix, names, blocks=16):
    """matrix: list of days, each a list of K daily $ (one per variant). Returns (pbo, splits, logits)."""
    T, K = len(matrix), len(names)
    if K < 2:
        raise SystemExit("refused: PBO needs at least 2 variants in the family")
    blocks = min(blocks, T // 5) - (min(blocks, T // 5) % 2)
    if blocks < 4:
        raise SystemExit("refused: too few days for PBO (%d)" % T)
    size = T // blocks
    sums = [[0.0] * K for _ in range(blocks)]
    sqs = [[0.0] * K for _ in range(blocks)]
    cnt = [0] * blocks
    for i, row in enumerate(matrix[:size * blocks]):
        b = i // size
        cnt[b] += 1
        for k in range(K):
            sums[b][k] += row[k]
            sqs[b][k] += row[k] * row[k]

    def sharpe(bs, k):
        n = sum(cnt[b] for b in bs)
        s = sum(sums[b][k] for b in bs)
        q = sum(sqs[b][k] for b in bs)
        m = s / n
        var = max(q / n - m * m, 1e-12)
        return m / math.sqrt(var)

    logits, below = [], 0
    allb = set(range(blocks))
    for ins in itertools.combinations(range(blocks), blocks // 2):
        oos = sorted(allb - set(ins))
        is_sr = [sharpe(ins, k) for k in range(K)]
        best = max(range(K), key=lambda k: is_sr[k])
        oos_sr = [sharpe(oos, k) for k in range(K)]
        rank = 1 + sum(1 for k in range(K) if oos_sr[k] < oos_sr[best])     # 1 = worst ... K = best
        w = rank / (K + 1.0)
        lam = math.log(w / (1 - w))
        logits.append(lam)
        if lam <= 0:
            below += 1
    return below / float(len(logits)), len(logits), logits


# ---------------------------------------------------------------- reading a daily series

def load_daily(path):
    """A JSON list of numbers, a JSON {date: $} map, or a CSV whose last column is the daily $ (header allowed).
    Returns (dates or None, values)."""
    txt = open(path).read().strip()
    if txt.startswith("[") or txt.startswith("{"):
        obj = json.loads(txt)
        if isinstance(obj, dict):
            keys = sorted(obj)
            return keys, [float(obj[k]) for k in keys]
        return None, [float(x) for x in obj]
    dates, vals = [], []
    for row in csv.reader(txt.splitlines()):
        if not row:
            continue
        try:
            v = float(row[-1])
        except ValueError:
            continue                     # header
        vals.append(v)
        dates.append(row[0] if len(row) > 1 else None)
    return (dates if all(dates) else None), vals


# ---------------------------------------------------------------- the API

def trial_id(batch, variant):
    return "%s:%s" % (batch, variant)


def register(batch, variant, family, hypothesis, origin="human", settings=1, window=None, commit=None, late=False):
    if origin not in ORIGINS:
        raise SystemExit("refused: origin must be one of %s" % ", ".join(ORIGINS))
    tid = trial_id(batch, variant)
    if any(r.get("trial_id") == tid and r["kind"] == "register" for r in read()):
        raise SystemExit("refused: trial %s is already registered (a new variant needs a new name)" % tid)
    if commit:
        ok = subprocess.run(["git", "-C", ROOT, "cat-file", "-e", commit + "^{commit}"],
                            capture_output=True).returncode == 0
        if not ok:
            raise SystemExit("refused: pre-registration commit %s is not in this repository" % commit)
    return _append({"kind": "register", "trial_id": tid, "batch": str(batch), "variant": variant, "family": family,
                    "hypothesis": hypothesis, "origin": origin, "settings": int(settings), "window": window,
                    "prereg_commit": commit, "late": bool(late)})


def result(tid, daily, verdict, dates=None, note=None):
    rows = read()
    reg = [r for r in rows if r.get("trial_id") == tid and r["kind"] == "register"]
    if not reg:
        raise SystemExit("refused: trial %s was never registered; register it first (before the run)" % tid)
    if any(r.get("trial_id") == tid and r["kind"] == "result" for r in rows):
        raise SystemExit("refused: trial %s already has a result (results are never overwritten)" % tid)
    verdict = verdict.upper()
    if verdict not in ("PASS", "FAIL", "INFO"):
        raise SystemExit("refused: verdict must be PASS, FAIL or INFO (the batch's own pre-registered rule)")
    d = describe(daily)
    df = deflate(d, rows)
    os.makedirs(SERIES, exist_ok=True)
    sp = os.path.join(SERIES, tid.replace(":", "_").replace("/", "_") + ".json")
    blob = json.dumps({"trial_id": tid, "dates": dates, "daily": daily})
    with open(sp, "w") as f:
        f.write(blob)
    return _append({"kind": "result", "trial_id": tid, "stats": d, "verdict": verdict, "deflated": df,
                    "series_file": os.path.relpath(sp, ROOT), "series_sha256": hashlib.sha256(blob.encode()).hexdigest(),
                    "note": note})


def holdout(why):
    return _append({"kind": "holdout", "why": why})


def estimate(count, families, source):
    return _append({"kind": "estimate", "count": int(count), "families": int(families), "source": source})


# ---------------------------------------------------------------- confirming a PASS (Jose 19 Dec 2026)
# After the independent audit of 19 Dec (two PASSes were cost effects), Jose said yes to three checks before a
# PASS counts: "all costs must be calculated" (so the random cut is judged WITH full costs, like the test itself),
# "b ok" (no-peeking cut-off test), "c ok" (blind rebuild by a separate agent). A PASS without all three is shown
# as PASS-UNCONFIRMED and is not taken to Major; a FAIL on any check makes it PASS-REJECTED. Results are never
# rewritten: the checks are new lines next to the result.
CONFIRM_CHECKS = {
    "random_cut": "with full costs, the rule beats a matched random cut of the same number of trades or days "
                  "(NA only if the rule does not change how many trades happen)",
    "truncation": "the cut-off test: each signal recomputed from the bars up to its decision minute is unchanged",
    "rebuild": "a separate agent rebuilt the test from the written prereg only, without the original code, and "
               "got the same verdict",
}


def confirm(tid, check, outcome, by, evidence, note=None):
    rows = read()
    if not any(r.get("trial_id") == tid and r["kind"] == "result" and r["verdict"] == "PASS" for r in rows):
        raise SystemExit("refused: %s has no PASS result; only a PASS needs confirming" % tid)
    if check not in CONFIRM_CHECKS:
        raise SystemExit("refused: check must be one of %s" % ", ".join(CONFIRM_CHECKS))
    outcome = outcome.upper()
    if outcome not in ("OK", "FAIL", "NA"):
        raise SystemExit("refused: outcome must be OK, FAIL or NA")
    if outcome == "NA" and check != "random_cut":
        raise SystemExit("refused: only the random cut can be NA")
    return _append({"kind": "confirm", "trial_id": tid, "check": check, "outcome": outcome, "by": by,
                    "evidence": evidence, "note": note})


def pass_state(tid, rows=None):
    rows = read() if rows is None else rows
    got = {}
    for r in rows:
        if r["kind"] == "confirm" and r["trial_id"] == tid:
            got[r["check"]] = r["outcome"]          # the latest line for a check is the one that counts
    failed = sorted(c for c, o in got.items() if o == "FAIL")
    missing = sorted(c for c in CONFIRM_CHECKS if got.get(c) not in ("OK", "NA"))
    if failed:
        return "PASS-REJECTED (%s)" % ", ".join(failed)
    if missing:
        return "PASS-UNCONFIRMED (missing %s)" % ", ".join(missing)
    return "PASS-CONFIRMED"


# ---------------------------------------------------------------- printing

def fmt(x, f="%.3f"):
    return f % x if x is not None else "n/a"


def status():
    rows = read()
    c = counts(rows)
    print("Trial ledger (%s)" % LEDGER)
    print("  N = %d tests counted (%d registered one by one, %d hold-out looks, %d stated estimate of past tests); "
          "%d families" % (c["N"], c["registered"], c["looks"], c["estimated"], c["families"]))
    print("  luck bar at this N: the best of N pure-luck tests typically shows a t-stat near %.2f (families: %.2f)"
          % ((1 - EULER) * ND.inv_cdf(1 - 1.0 / c["N"]) + EULER * ND.inv_cdf(1 - 1.0 / (c["N"] * math.e)),
             (1 - EULER) * ND.inv_cdf(1 - 1.0 / max(c["families"], 2))
             + EULER * ND.inv_cdf(1 - 1.0 / (max(c["families"], 2) * math.e))))
    done = {r["trial_id"] for r in rows if r["kind"] == "result"}
    open_ = [r for r in rows if r["kind"] == "register" and r["trial_id"] not in done]
    if open_:
        print("  registered, no result yet (%d): %s" % (len(open_), ", ".join(r["trial_id"] for r in open_[:20])))
    res = [r for r in rows if r["kind"] == "result"]
    if res:
        print("  results, deflated at TODAY's N (the DSR shown at the time of each result is kept in the file):")
        for r in res:
            d = r["stats"]
            df = deflate(d, rows, skip=r["trial_id"])
            v = pass_state(r["trial_id"], rows) if r["verdict"] == "PASS" else r["verdict"]
            print("    %-28s %s  days %4d  t %6.2f  total %+11.2f  PSR>0 %s  DSR(N=%d) %s  DSR(families) %s" % (
                r["trial_id"][:28], v, d["days"], d["t"], d["total"], fmt(df["psr0"]), df["N"],
                fmt(df["dsr"]), fmt(df["dsr_families"])))
        reg = {r["trial_id"]: r for r in rows if r["kind"] == "register"}
        by = {}
        for r in res:
            o = reg.get(r["trial_id"], {}).get("origin", "?")
            by.setdefault(o, []).append(r["verdict"] == "PASS")
        print("  pass rate by where the idea came from: " + ", ".join(
            "%s %d/%d" % (o, sum(v), len(v)) for o, v in sorted(by.items())))
    return 0


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd")
    p = sub.add_parser("register")
    p.add_argument("--batch", required=True)
    p.add_argument("--variant", required=True)
    p.add_argument("--family", required=True)
    p.add_argument("--hypothesis", required=True)
    p.add_argument("--origin", default="human", choices=ORIGINS)
    p.add_argument("--settings", type=int, default=1)
    p.add_argument("--window")
    p.add_argument("--commit")
    p.add_argument("--late", action="store_true", help="registered after the result was already seen")
    p = sub.add_parser("result")
    p.add_argument("--trial", required=True)
    p.add_argument("--daily", required=True)
    p.add_argument("--verdict", required=True)
    p.add_argument("--note")
    p = sub.add_parser("holdout")
    p.add_argument("--why", required=True)
    p = sub.add_parser("estimate")
    p.add_argument("--count", type=int, required=True)
    p.add_argument("--families", type=int, required=True)
    p.add_argument("--source", required=True)
    sub.add_parser("status")
    sub.add_parser("verify")
    p = sub.add_parser("pbo")
    p.add_argument("--family", required=True)
    p.add_argument("--blocks", type=int, default=16)
    p = sub.add_parser("check")
    p.add_argument("--daily", required=True)
    p = sub.add_parser("confirm", help="record one of the three checks a PASS needs (random_cut, truncation, rebuild)")
    p.add_argument("--trial", required=True)
    p.add_argument("--check", required=True, choices=sorted(CONFIRM_CHECKS))
    p.add_argument("--outcome", required=True)
    p.add_argument("--by", required=True)
    p.add_argument("--evidence", required=True, help="the file that shows it")
    p.add_argument("--note")
    sub.add_parser("passes", help="every PASS and whether it is confirmed")
    a = ap.parse_args()
    if a.cmd == "register":
        r = register(a.batch, a.variant, a.family, a.hypothesis, a.origin, a.settings, a.window, a.commit, a.late)
        print("Registered %s (N is now %d)" % (r["trial_id"], counts()["N"]))
    elif a.cmd == "result":
        dates, vals = load_daily(a.daily)
        r = result(a.trial, vals, a.verdict, dates, a.note)
        d, df = r["stats"], r["deflated"]
        print("Result %s %s: days %d, t %.2f, total %+.2f, PSR>0 %s, DSR at N=%d %s (%s)" % (
            r["trial_id"], r["verdict"], d["days"], d["t"], d["total"], fmt(df["psr0"]), df["N"], fmt(df["dsr"]),
            df["var_how"]))
    elif a.cmd == "holdout":
        holdout(a.why)
        print("Hold-out look logged (N is now %d)" % counts()["N"])
    elif a.cmd == "estimate":
        estimate(a.count, a.families, a.source)
        print("Estimate logged (N is now %d)" % counts()["N"])
    elif a.cmd == "status":
        return status()
    elif a.cmd == "verify":
        return verify()
    elif a.cmd == "check":
        _, vals = load_daily(a.daily)
        d = describe(vals)
        df = deflate(d)
        print("Check (nothing written): days %d, t %.2f, total %+.2f, PSR>0 %s, DSR at N=%d %s, at %d families %s "
              "(%s)" % (d["days"], d["t"], d["total"], fmt(df["psr0"]), df["N"], fmt(df["dsr"]), counts()["families"],
                        fmt(df["dsr_families"]), df["var_how"]))
    elif a.cmd == "confirm":
        confirm(a.trial, a.check, a.outcome, a.by, a.evidence, a.note)
        print("%s: %s" % (a.trial, pass_state(a.trial)))
    elif a.cmd == "passes":
        rows = read()
        for r in rows:
            if r["kind"] == "result" and r["verdict"] == "PASS":
                print("  %-34s %s" % (r["trial_id"], pass_state(r["trial_id"], rows)))
    elif a.cmd == "pbo":
        rows = read()
        tids = [r["trial_id"] for r in rows if r["kind"] == "register" and r["family"] == a.family]
        res = {r["trial_id"]: r for r in rows if r["kind"] == "result" and r["trial_id"] in tids}
        series = {}
        for tid, r in res.items():
            s = json.load(open(os.path.join(ROOT, r["series_file"])))
            if not s.get("dates"):
                raise SystemExit("refused: %s has no dates, so its days cannot be lined up with the others" % tid)
            series[tid] = dict(zip(s["dates"], s["daily"]))
        if len(series) < 2:
            raise SystemExit("refused: family %s has %d result(s) with dated series; PBO needs 2 or more"
                             % (a.family, len(series)))
        names = sorted(series)
        days = sorted(set.intersection(*[set(v) for v in series.values()]))
        matrix = [[series[n][dd] for n in names] for dd in days]
        p, splits, _ = pbo(matrix, names, a.blocks)
        print("PBO for family %s: %.3f over %d splits, %d variants, %d shared days "
              "(near 0 = the in-sample winner keeps winning; 0.5 = no better than luck)" % (
                  a.family, p, splits, len(names), len(days)))
    else:
        ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
