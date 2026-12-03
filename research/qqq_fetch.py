"""QQQ 1-minute SIP bars 2016-01-04 .. 2026-12-02, regular session only, plus daily raw
and dividend-adjusted closes. Writes qqq/1min-YYYY.json and qqq/daily.json."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import apx  # noqa: E402

ROOT = os.environ.get("RESEARCH_DATA", os.path.join("trader", "research"))
OUT = os.path.join(ROOT, "qqq")
SYM = os.environ.get("SYM", "QQQ")


def main():
    os.makedirs(OUT, exist_ok=True)
    raw = apx.bars([SYM], "1Day", "2015-12-01T00:00:00Z", "2026-12-03T00:00:00Z", "raw").get(SYM, [])
    div = apx.bars([SYM], "1Day", "2015-12-01T00:00:00Z", "2026-12-03T00:00:00Z", "dividend").get(SYM, [])
    dmap = {r["t"][:10]: r["c"] for r in div}
    json.dump([[r["t"][:10], r["o"], r["h"], r["l"], r["c"], r["v"], dmap.get(r["t"][:10])] for r in raw],
              open(os.path.join(OUT, SYM + "-daily.json"), "w"))
    for y in range(2016, 2027):
        path = os.path.join(OUT, "%s-1min-%d.json" % (SYM, y))
        if os.path.exists(path):
            continue
        rows = apx.bars([SYM], "1Min", "%d-01-01T00:00:00Z" % y, min("%d-01-01T00:00:00Z" % (y + 1), "2026-12-03T00:00:00Z"), "raw").get(SYM, [])
        keep = []
        for r in rows:
            t = apx.ts(r["t"])
            keep.append([t, r["o"], r["h"], r["l"], r["c"], r["v"], r.get("vw")])
        json.dump(keep, open(path, "w"), separators=(",", ":"))
        print("qqq", SYM, y, len(keep), flush=True)
    print("qqq DONE", SYM, flush=True)


if __name__ == "__main__":
    main()
