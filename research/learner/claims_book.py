#!/usr/bin/env python3
"""THE CLAIMS BOOK (W4, 27 Dec 2026). Jose: "mathematically we can fill in the blanks with an algorithm that, again, is also a learning
loop, so it has to get better at this." One row per published claim: what it reports, what is missing, a RANGE for each missing piece, a
forecast of what is left in our own data BEFORE our test, and the score after it.
QUESTION IT LEARNS: how much of a published result survives on QQQ after costs?
ONE SCALE: yearly Sharpe ratio after costs (ours = t / sqrt(years tested)). A claim in another unit is converted; every assumption is a FILL.
MODEL: ours = survival x claimed-after-fills + noise of our own test. Survival starts at 0.25 +/- 0.35 (my prior, written before any fit: most published
trading results shrink a lot) and is then pulled by every scored claim, credibility style. The spread between claims stays 0.35.
TIMING PROOF: a forecast counts only when it sat in a PUSHED notebook commit before its test (`proof`); without that its row is seed.
TWO STARTS: `forecast` uses the four seed claims, `forecast_prior` only the 25% prior. Both are stored and scored, to see which start was better.
HARD LINES: a filled number is always printed FILLED. It may choose what to test first and on which chart. It is never a trade, a result, evidence in a gate
or a reason for a live card. It fills gaps in what we KNOW; it invents no trades. It has to beat "always zero" and "the average" on forecasts written
before the test (seed rows don't count) before anyone leans on it: at least 10.
Usage: claims_book.py show | score | forecast ID        rows live in trader/research/learner/claims.jsonl (not in git)
       claims_book.py add '{"id":..,"source":..,"label":..,"lo":..,"hi":..,"cost":"in|out|unknown","missing":[..],"fills":{"cost_sharpe":[lo,hi],..}}'
       claims_book.py proof ID      (after backup.sh, before the test)
       claims_book.py result ID T YEARS"""
import datetime as dt
import json
import math
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
BOOK = os.path.join(HERE, "..", "..", "trader", "research", "learner", "claims.jsonl")
M0, S0, TAU, N = 0.25, 0.35, 0.35, 40000


NOTE = "/home/user/day-trader-desk-files"


def git(*a):
    return subprocess.run(("git", "-C", NOTE) + a, capture_output=True, text=True).stdout


def pushed(r):
    """The pushed notebook commit that already holds this forecast, or None."""
    git("fetch", "-q", "origin", "claude/learner-notebook")
    ref = "origin/claude/learner-notebook"
    for x in git("show", ref + ":learner/research/claims.jsonl").splitlines():
        z = json.loads(x)
        if z["id"] == r["id"] and z.get("forecast") == r["forecast"] and z.get("ours") is None:
            return git("rev-parse", ref).strip()
    return None


def rows():
    return [json.loads(x) for x in open(BOOK) if x.strip()] if os.path.exists(BOOK) else []


def save(R):
    with open(BOOK, "w") as f:
        f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in R)


def claimed(r, rng):
    """Draws of the claim after its fills: the reported range, minus the FILLED cost in Sharpe when costs are out or unknown."""
    x = rng.uniform(r["lo"], r["hi"], N)
    if "cost_sharpe" in r.get("fills", {}):
        x = x - rng.uniform(*r["fills"]["cost_sharpe"], N)
    return np.maximum(x, 0)


def survival(R, rng):
    """Posterior (mean, sd) of the average survival, from claims with a result."""
    p, m = 1 / S0 ** 2, M0 / S0 ** 2
    for r in R:
        c = claimed(r, rng)
        k = c.mean()
        if r.get("ours") is None or k < 0.05:
            continue
        v = TAU ** 2 + (r["se"] ** 2 + (r["ours"] / k) ** 2 * c.var()) / k ** 2
        p, m = p + 1 / v, m + r["ours"] / k / v
    return m / p, math.sqrt(1 / p)


def forecast(r, R):
    """-> middle, 10% and 90% of what our test should find (true effect plus the noise of a test of 8.7 years)."""
    rng = np.random.default_rng(11)
    a, b = survival([x for x in R if x["id"] != r["id"]], rng)
    y = rng.normal(a, math.hypot(b, TAU), N) * claimed(r, rng) + rng.normal(0, 1 / math.sqrt(8.73), N)
    return float(np.median(y)), float(np.quantile(y, 0.1)), float(np.quantile(y, 0.9))


def score(R, say=True):
    T = [r for r in R if r.get("ours") is not None]
    for nm, Q in (("SEED (timing not proven, does not count)", [r for r in T if r.get("seed")]), ("FORECASTS WRITTEN FIRST", [r for r in T if not r.get("seed")])):
        if not Q:
            print(nm + ": none yet")
            continue
        e = {"book": [], "zero": [], "average": []}
        inside = 0
        for r in Q:
            f = r["forecast"] if not r.get("seed") else forecast(r, T)
            O = [x["ours"] for x in T if x["id"] != r["id"]] if r.get("seed") else [r["avg_then"]]
            e["book"].append((r["ours"] - f[0]) ** 2)
            if "forecast_prior" in r:
                e.setdefault("prior only", []).append((r["ours"] - r["forecast_prior"][0]) ** 2)
            e["zero"].append(r["ours"] ** 2)
            e["average"].append((r["ours"] - np.mean(O)) ** 2)
            inside += f[1] <= r["ours"] <= f[2]
        print("%s: %d claims | squared error: book %.3f, always zero %.3f, the average %.3f | %d of %d inside its 80%% range | %s" % (
            nm, len(Q), *(np.mean(e[k]) for k in ("book", "zero", "average")), inside, len(Q),
            "too few to lean on (needs 10)" if len(Q) < 10 or Q[0].get("seed") else "BEATS BOTH" if np.mean(e["book"]) < min(np.mean(e["zero"]), np.mean(e["average"])) else "does NOT beat the plain guesses"))


def main(a):
    R, c = rows(), a[0] if a else "show"
    if c == "add":
        r = json.loads(a[1])
        if any(x["id"] == r["id"] for x in R) or not {"id", "source", "label", "lo", "hi", "cost", "missing", "fills"} <= set(r):
            raise SystemExit("refused: new id and all fields needed")
        if r["cost"] != "in" and "cost_sharpe" not in r["fills"]:
            raise SystemExit("refused: costs are out or unknown, so give a FILLED range for them")
        O = [x["ours"] for x in R if x.get("ours") is not None]
        r.update(forecast=forecast(r, R), forecast_prior=forecast(r, []), avg_then=float(np.mean(O)) if O else 0.0, at=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"))
        save(R + [r])
        R = R + [r]
        a, c = ["forecast", r["id"]], "forecast"
    if c == "proof":
        r = [x for x in R if x["id"] == a[1]][0]
        k = pushed(r)
        if not k or r.get("ours") is not None:
            raise SystemExit("no proof: run backup.sh first, before the test")
        r["proof"] = {"commit": k, "at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}
        save(R)
        print("proven:", a[1], k[:10])
        return
    if c == "result":
        r = [x for x in R if x["id"] == a[1]]
        if len(r) != 1 or r[0].get("ours") is not None:
            raise SystemExit("refused: one open forecast needed, scored once")
        r[0].update(ours=float(a[2]) / math.sqrt(float(a[3])), se=1 / math.sqrt(float(a[3])))
        if not r[0].get("proof"):
            r[0]["seed"] = True
            print("no timing proof: this row counts as seed")
        save(R)
    if c == "forecast":
        r = [x for x in R if x["id"] == a[1]][0]
        f = r.get("forecast") or forecast(r, R)
        print("%s: claimed %.2f to %.2f (%s, costs %s); FILLED %s; we expect %.2f, 80%% range %.2f to %.2f; from the 25%% prior alone %.2f" % (
            r["id"], r["lo"], r["hi"], r["label"], r["cost"], r["fills"] or "nothing", *f, r.get("forecast_prior", forecast(r, []))[0]))
        return
    if c == "show":
        for r in R:
            f = r.get("forecast") or forecast(r, R)
            print("%-16s claimed %.2f-%.2f | missing: %s | FILLED %s | expect %.2f (%.2f to %.2f) | ours %s%s" % (
                r["id"], r["lo"], r["hi"], ", ".join(r["missing"]) or "nothing", r["fills"] or "-", *f,
                "%.2f" % r["ours"] if r.get("ours") is not None else "not tested", " (seed)" if r.get("seed") else ""))
    m, s = survival(R, np.random.default_rng(11))
    print("survival so far: %.0f%% of a published Sharpe, give or take %.0f points (it started at 25 +/- 35)" % (100 * m, 100 * s))
    score(R)


if __name__ == "__main__":
    main(sys.argv[1:])
