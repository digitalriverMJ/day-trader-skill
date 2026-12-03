"""Stage 3: rank stocks in play each morning and fetch their 1-minute bars.
Relative volume = today's 09:30-09:35 volume / average of the previous 14 days' (at least 10 present).
Keep open > $5 and rvol >= 1, rank by rvol, top 20. Direction: green first bar long, red short,
flat bar none. Writes picks.json and min1/<date>.json = {sym: [[t,o,h,l,c,v], ...]} (09:35 to close)."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import apx  # noqa: E402
import common as cm  # noqa: E402

ROOT = os.environ.get("RESEARCH_DATA", os.path.join("trader", "research"))
TOP = 20


def build_picks():
    cands = json.load(open(os.path.join(ROOT, "candidates.json")))
    fdir = os.path.join(ROOT, "first")
    days = sorted(f[:-5] for f in os.listdir(fdir))
    first = {d: json.load(open(os.path.join(fdir, d + ".json"))) for d in days}
    picks = {}
    for i, d in enumerate(days):
        if d not in cands:
            continue
        rows = []
        for sym, (pc, av, atr) in cands[d].items():
            fb = first[d].get(sym)
            if not fb or fb[0] <= 5:
                continue
            hist = [first[days[k]][sym][4] for k in range(max(0, i - 14), i) if sym in first[days[k]]]
            if len(hist) < 10:
                continue
            base = sum(hist) / len(hist)
            if base <= 0:
                continue
            rv = fb[4] / base
            if rv < 1:
                continue
            dirn = 1 if fb[3] > fb[0] else (-1 if fb[3] < fb[0] else 0)
            rows.append({"sym": sym, "rvol": round(rv, 3), "dir": dirn, "o": fb[0], "orh": fb[1], "orl": fb[2],
                         "orc": fb[3], "v": fb[4], "atr": round(atr, 4), "pc": pc, "avgvol": round(av)})
        rows.sort(key=lambda r: -r["rvol"])
        picks[d] = rows[:TOP]
    json.dump(picks, open(os.path.join(ROOT, "picks.json"), "w"), separators=(",", ":"))
    return picks


def main():
    picks = build_picks()
    print("stage3 days with picks", len(picks), flush=True)
    os.makedirs(os.path.join(ROOT, "min1"), exist_ok=True)
    for n, d in enumerate(sorted(picks)):
        path = os.path.join(ROOT, "min1", d + ".json")
        if os.path.exists(path) or not picks[d]:
            continue
        day = cm.pdate(d)
        fmt = "%Y-%m-%dT%H:%M:%SZ"
        s = cm.core.utc_of(cm.ts_at(day, "09:35")).strftime(fmt)
        e = cm.core.utc_of(cm.ts_at(day, cm.close_hhmm(day)) - 60).strftime(fmt)
        got = apx.bars([p["sym"] for p in picks[d]], "1Min", s, e, "raw")
        out = {sym: [[apx.ts(r["t"]), r["o"], r["h"], r["l"], r["c"], r["v"]] for r in rows]
               for sym, rows in got.items()}
        json.dump(out, open(path, "w"), separators=(",", ":"))
        if n % 100 == 0:
            print("stage3 day %d/%d %s" % (n + 1, len(picks), d), flush=True)
    print("stage3 DONE", flush=True)


if __name__ == "__main__":
    main()
