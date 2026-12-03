"""Stage 2: the first 5-minute bar (09:30-09:35) for every symbol that passes the paper's
daily filters on a day, and for the 14 days before it (for relative volume).
Paper filters (Zarattini, Barbon, Aziz, SSRN 4729284): price > $5, 14-day average volume
>= 1,000,000 shares, 14-day ATR > $0.50. Symbols within 15 days of a split are skipped.
Writes first/<YYYY-MM-DD>.json = {sym: [o, h, l, c, v]} and candidates.json."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import apx  # noqa: E402
import common as cm  # noqa: E402

ROOT = os.environ.get("RESEARCH_DATA", os.path.join("trader", "research"))
FIRST_DAY = "2022-01-03"
BATCH = 350


def main():
    ddir = os.path.join(ROOT, "daily")
    cands = {}   # day -> {sym: [prev_close, avg_vol, atr]}
    days_all = set()
    need = {}    # day -> set(sym)
    for fn in sorted(os.listdir(ddir)):
        sym = fn[:-5]
        rows = json.load(open(os.path.join(ddir, fn)))
        dates = [r[0] for r in rows]
        days_all.update(dates)
        for i, r in enumerate(rows):
            if r[0] < FIRST_DAY:
                continue
            st = cm.daily_stats(rows, i)
            if not st:
                continue
            pc, av, atr, ok = st
            if ok and pc > 5 and av >= 1e6 and atr > 0.5:
                cands.setdefault(r[0], {})[sym] = [pc, av, atr]
                for k in range(max(0, i - 14), i + 1):
                    need.setdefault(dates[k], set()).add(sym)
    json.dump(cands, open(os.path.join(ROOT, "candidates.json"), "w"), separators=(",", ":"))
    days = sorted(need)
    print("stage2 days", len(days), "avg candidates/day",
          round(sum(len(v) for v in cands.values()) / max(1, len(cands))),
          "avg fetch/day", round(sum(len(need[d]) for d in days) / max(1, len(days))), flush=True)
    os.makedirs(os.path.join(ROOT, "first"), exist_ok=True)
    for n, ds in enumerate(days):
        path = os.path.join(ROOT, "first", ds + ".json")
        if os.path.exists(path):
            continue
        day = cm.pdate(ds)
        s = cm.core.utc_of(cm.ts_at(day, "09:30")).strftime("%Y-%m-%dT%H:%M:%SZ")
        out = {}
        syms = sorted(need[ds])
        for i in range(0, len(syms), BATCH):
            got = apx.bars(syms[i:i + BATCH], "5Min", s, s, "raw")
            for sym, rows in got.items():
                for r in rows:
                    out[sym] = [r["o"], r["h"], r["l"], r["c"], r["v"]]
        json.dump(out, open(path, "w"), separators=(",", ":"))
        if n % 50 == 0:
            print("stage2 day %d/%d %s symbols %d" % (n + 1, len(days), ds, len(out)), flush=True)
    print("stage2 DONE", flush=True)


if __name__ == "__main__":
    main()
