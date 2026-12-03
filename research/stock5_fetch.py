"""5-minute and daily bars for the desk's frozen Nasdaq-100 list (97 names) plus QQQ, 2016-2026.

Split-adjusted, regular hours only (09:30-16:00 New York). Stored compactly as
ROOT/s5/SYM-YEAR.json = [[ts, o, h, l, c, v], ...] and ROOT/s5/daily/SYM.json = [[date, o, h, l, c, v], ...].
Survivorship note: this is TODAY's list applied to the past, so it leans toward winners.
Resumable: files already written are skipped."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import apx  # noqa: E402
import common as cm  # noqa: E402

ROOT = os.environ.get("RESEARCH_DATA", os.path.join("trader", "research"))
OUT = os.path.join(ROOT, "s5")


def rows_rth(raw):
    out = []
    for b in raw:
        t = apx.ts(b["t"])
        hm = cm.ny_hm(t)
        if 930 <= hm < 1600:
            out.append([t, b["o"], b["h"], b["l"], b["c"], b["v"]])
    return out


def main():
    """python3 stock5_fetch.py [n97|top100] [shard] [shards]
    n97:    the desk's 97 names + QQQ, daily and 5-minute, 2016-2026.
    top100: every name that was in the daily no-hindsight top-100 list (ROOT/top100_by_day.json, written by
            run_stock_daily.py), 5-minute only, Nov 2021 - Dec 2026. Shards let several copies run at once."""
    mode = sys.argv[1] if len(sys.argv) > 1 else "n97"
    shard, shards = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (0, 1)
    if mode == "top100":
        top = json.load(open(os.path.join(ROOT, "top100_by_day.json")))
        syms = sorted({s for v in top.values() for s in v})[shard::shards]
        os.makedirs(OUT, exist_ok=True)
        for y in range(2021, 2027):
            for s in syms:
                p = os.path.join(OUT, "%s-%d.json" % (s, y))
                if os.path.exists(p):
                    continue
                start = "2021-11-01T00:00:00Z" if y == 2021 else "%d-01-01T00:00:00Z" % y
                end = "%d-01-01T00:00:00Z" % (y + 1) if y < 2026 else "2026-12-03T00:00:00Z"
                got = apx.bars([s], "5Min", start, end, "split")
                json.dump(rows_rth(got.get(s, [])), open(p, "w"), separators=(",", ":"))
            print("5-minute done", y, flush=True)
        return
    cfg = json.load(open(os.path.join(os.path.dirname(HERE), "trader-desk", "desk.example.json")))
    syms = cfg["universe"] + ["QQQ"]
    os.makedirs(os.path.join(OUT, "daily"), exist_ok=True)
    for i in range(0, len(syms), 20):
        grp = [s for s in syms[i:i + 20] if not os.path.exists(os.path.join(OUT, "daily", s + ".json"))]
        if grp:
            got = apx.bars(grp, "1Day", "2015-06-01T00:00:00Z", "2026-12-03T00:00:00Z", "split")
            for s in grp:
                rows = [[b["t"][:10], b["o"], b["h"], b["l"], b["c"], b["v"]] for b in got.get(s, [])]
                json.dump(rows, open(os.path.join(OUT, "daily", s + ".json"), "w"))
    print("daily done", flush=True)
    for y in range(2016, 2027):
        for s in syms:
            p = os.path.join(OUT, "%s-%d.json" % (s, y))
            if os.path.exists(p):
                continue
            end = "%d-01-01T00:00:00Z" % (y + 1) if y < 2026 else "2026-12-03T00:00:00Z"
            got = apx.bars([s], "5Min", "%d-01-01T00:00:00Z" % y, end, "split")
            json.dump(rows_rth(got.get(s, [])), open(p, "w"), separators=(",", ":"))
        print("5-minute done", y, flush=True)


if __name__ == "__main__":
    main()
