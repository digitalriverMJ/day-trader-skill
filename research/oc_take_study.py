"""ORIGINAL CARDS take study: v4 (+$100 take per line) vs v3 (no take), runner replay over 2016-04-01..2026-12-16.
Rules: research/oc_take_prereg.md (committed before any result). Research only: no orders, no card change.
Usage: APCA_API_KEY_ID=placeholder APCA_API_SECRET_KEY=placeholder python3 research/oc_take_study.py run W N
       (worker W of N: replays its share of the days, writes trader/research/oc_take/part_W.jsonl)
       python3 research/oc_take_study.py report
OC_TAKE_SMOKE=1: only 5 days per worker, prints counts, no $.
"""
import datetime as dt
import json
import math
import os
import statistics as st
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
OUT = os.path.join(ROOT, "trader", "research", "oc_take")
CACHE = os.path.join(ROOT, "trader", "desk", "original_acct", "cache", "60", "QQQ")
START, END = "2016-04-01", "2026-12-16"
COST = 0.01 + 0.0035          # per share per side
P_FULL = 200000.0 / 6


def days():
    have = json.load(open(os.path.join(CACHE, "_have.json")))
    return sorted(d for d in have if START <= d <= END and os.path.exists(os.path.join(CACHE, d + ".json")))


def trades_of(R):
    out = []
    for t in R.L.get("trades", []):
        if t["status"] == "closed" and t.get("usd") is not None:
            out.append({"line": t["line"], "usd": t["usd"], "qty": t["qty"],
                        "net": t["usd"] - 2 * COST * t["qty"]})
    return out


def run(w, n):
    import original_cards_live as oc
    smoke = os.environ.get("OC_TAKE_SMOKE") == "1"
    mine = days()[w::n]
    if smoke:
        mine = mine[:5]
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, "part_%d.jsonl" % w)
    done = set()
    if os.path.exists(path) and not smoke:
        done = {json.loads(x)["day"] for x in open(path)}
    f = open(path, "a") if not smoke else None
    for d in mine:
        if d in done:
            continue
        day = dt.date.fromisoformat(d)
        bars = json.load(open(os.path.join(CACHE, d + ".json")))
        op = bars[0]["o"]
        q = min(74, math.floor(P_FULL / op))
        take_b = 100.0 * q * op / P_FULL
        row = {"day": d, "open": op, "take_b": round(take_b, 2)}
        for tag, card, take in (("v3", "research/cards/original-cards-v3.json", None),
                                ("v4a", "research/cards/original-cards-v4.json", None),
                                ("v4b", "research/cards/original-cards-v4.json", take_b)):
            oc.setup(card)
            if take is not None:
                oc.TAKE = take
            r = oc.run_replay(day, quiet=True)
            row[tag] = trades_of(r[0]) if r else None
        if smoke:
            print(d, {k: (len(v) if isinstance(v, list) else v) for k, v in row.items() if k in ("v3", "v4a", "v4b")},
                  flush=True)
        else:
            f.write(json.dumps(row) + "\n")
            f.flush()
    print("worker", w, "done", len(mine), flush=True)


def labels():
    """CHOP / TREND / OTHER from each day's own bars (prereg definitions)."""
    ds = sorted(d for d in json.load(open(os.path.join(CACHE, "_have.json")))
                if os.path.exists(os.path.join(CACHE, d + ".json")))
    rng, lab = {}, {}
    for d in ds:
        b = json.load(open(os.path.join(CACHE, d + ".json")))
        o, c = b[0]["o"], b[-1]["c"]
        h, l = max(x["h"] for x in b), min(x["l"] for x in b)
        rng[d] = (o, h, l, c)
    keys = sorted(rng)
    for i, d in enumerate(keys):
        o, h, l, c = rng[d]
        r = h - l
        if r <= 0:
            lab[d] = "OTHER"
            continue
        chop = abs(c - o) / r <= 0.30 and l + 0.2 * r <= c <= l + 0.8 * r
        prev = [rng[k][1] - rng[k][2] for k in keys[max(0, i - 60):i]]
        med = st.median(prev) if len(prev) >= 60 else None
        trend = med is not None and r >= med and (c >= l + 0.9 * r or c <= l + 0.1 * r)
        lab[d] = "CHOP" if chop else ("TREND" if trend else "OTHER")
    return lab


def period(d):
    return "dev" if d < "2022" else ("check" if d < "2024" else "hold")


def tstat(xs):
    if len(xs) < 2:
        return float("nan")
    sd = st.stdev(xs)
    return st.mean(xs) / (sd / math.sqrt(len(xs))) if sd else float("nan")


def maxdd(xs):
    peak = cur = dd = 0.0
    for x in xs:
        cur += x
        peak = max(peak, cur)
        dd = max(dd, peak - cur)
    return dd


def report():
    rows = []
    for fn in sorted(os.listdir(OUT)):
        if fn.startswith("part_"):
            rows += [json.loads(x) for x in open(os.path.join(OUT, fn))]
    rows = sorted([r for r in rows if r["v3"] is not None and r["v4a"] is not None and r["v4b"] is not None],
                  key=lambda r: r["day"])
    lab = labels()
    day = {v: {r["day"]: sum(t["net"] for t in r[v]) for r in rows} for v in ("v3", "v4a", "v4b")}
    gross = {v: {r["day"]: sum(t["usd"] for t in r[v]) for r in rows} for v in ("v3", "v4a", "v4b")}
    print("ORIGINAL CARDS take study (rules: research/oc_take_prereg.md). Days replayed: %d, %s..%s" % (
        len(rows), rows[0]["day"], rows[-1]["day"]))
    print("$ after costs (1c + $0.0035 a share a side); gross in brackets.\n")
    sets = [("ALL", lambda d: True)] + [(k, (lambda k: lambda d: lab.get(d) == k)(k)) for k in ("CHOP", "TREND", "OTHER")]
    pers = [("dev", lambda d: period(d) == "dev"), ("check", lambda d: period(d) == "check"),
            ("hold", lambda d: period(d) == "hold"), ("all", lambda d: True)]
    for v in ("v3", "v4a", "v4b"):
        print("== %s" % v)
        for sn, sf in sets:
            for pn, pf in pers:
                ds = [r["day"] for r in rows if sf(r["day"]) and pf(r["day"])]
                xs = [day[v][d] for d in ds]
                ntr = sum(len(r[v]) for r in rows if r["day"] in set(ds))
                won = sum(1 for r in rows if r["day"] in set(ds) for t in r[v] if t["net"] > 0)
                print("  %-5s %-5s days %4d trades %4d won %5.1f%% total %+10.0f (%+10.0f) $/day %+7.2f worst %+8.0f maxDD %7.0f" % (
                    sn, pn, len(ds), ntr, 100.0 * won / ntr if ntr else 0, sum(xs), sum(gross[v][d] for d in ds),
                    st.mean(xs) if xs else 0, min(xs) if xs else 0, maxdd(xs)))
    print("\n== Daily difference v4 - v3 (after costs)")
    verdict = {}
    for v in ("v4a", "v4b"):
        for sn, sf in sets:
            for pn, pf in pers:
                ds = [r["day"] for r in rows if sf(r["day"]) and pf(r["day"])]
                diff = [day[v][d] - day["v3"][d] for d in ds]
                pos = sum(1 for x in diff if x > 0)
                neg = sum(1 for x in diff if x < 0)
                print("  %-3s %-5s %-5s mean %+7.2f t %+5.2f total %+9.0f days better %4d worse %4d" % (
                    v, sn, pn, st.mean(diff) if diff else 0, tstat(diff), sum(diff), pos, neg))
                if sn == "ALL":
                    verdict[(v, pn)] = (st.mean(diff), tstat(diff))
    m = [verdict[("v4b", p)][0] for p in ("dev", "check", "hold")]
    t = verdict[("v4b", "all")][1]
    vb = ("THE TAKE EARNS MORE" if all(x > 0 for x in m) and t >= 2 else
          "THE TAKE EARNS LESS" if all(x < 0 for x in m) and t <= -2 else "NO CLEAR DIFFERENCE")
    print("\nVERDICT measure B (take scaled to today's size): %s" % vb)
    ma, ta = verdict[("v4a", "hold")]
    print("Measure A (raw $100, hold period, information): mean %+.2f a day, t %+.2f" % (ma, ta))
    print("\n== By card, all days (after costs): v3 | v4a | v4b")
    keys = sorted({t["line"] for r in rows for v in ("v3", "v4a", "v4b") for t in r[v]})
    for k in keys:
        print("  %-12s" % k + " | ".join("%+9.0f (%4d tr)" % (
            sum(t["net"] for r in rows for t in r[v] if t["line"] == k),
            sum(1 for r in rows for t in r[v] if t["line"] == k)) for v in ("v3", "v4a", "v4b")))


if __name__ == "__main__":
    if sys.argv[1] == "run":
        run(int(sys.argv[2]), int(sys.argv[3]))
    else:
        report()
