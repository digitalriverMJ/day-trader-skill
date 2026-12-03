"""Stage 1: daily bars (raw and split-adjusted) for the whole Nasdaq universe.
Writes daily/<SYM>.json = [[date, o, h, l, c, v, split_adjusted_close], ...]."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import apx  # noqa: E402

ROOT = os.environ.get("RESEARCH_DATA", os.path.join("trader", "research"))
START, END = "2021-10-01T00:00:00Z", "2026-12-03T00:00:00Z"
BATCH = 100


def main():
    uni = [u["symbol"] for u in json.load(open(os.path.join(ROOT, "universe.json")))]
    os.makedirs(os.path.join(ROOT, "daily"), exist_ok=True)
    todo = [s for s in uni if not os.path.exists(os.path.join(ROOT, "daily", s + ".json"))]
    print("stage1 symbols to fetch", len(todo), flush=True)
    for i in range(0, len(todo), BATCH):
        grp = todo[i:i + BATCH]
        raw = apx.bars(grp, "1Day", START, END, "raw")
        adj = apx.bars(grp, "1Day", START, END, "split")
        for s in grp:
            amap = {r["t"][:10]: r["c"] for r in adj.get(s, [])}
            rows = [[r["t"][:10], r["o"], r["h"], r["l"], r["c"], r["v"], amap.get(r["t"][:10], r["c"])]
                    for r in raw.get(s, [])]
            with open(os.path.join(ROOT, "daily", s + ".json"), "w") as f:
                json.dump(rows, f, separators=(",", ":"))
        print("stage1 batch %d/%d" % (i // BATCH + 1, (len(todo) + BATCH - 1) // BATCH), flush=True)
    print("stage1 DONE", flush=True)


if __name__ == "__main__":
    main()
