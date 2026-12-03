"""Run the desk's index book (trader-desk/desk_index.py) on the research QQQ files and compare
with this folder's engine, day by day. Also measures Card 2 / Card 46 agreement.
Needs qqq_fetch.py to have run first."""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "trader-desk"))
sys.path.insert(0, HERE)
import desk_core as core  # noqa: E402
import desk_data as data  # noqa: E402
import desk_index as di  # noqa: E402
import index_engine as ie  # noqa: E402

ROOT = os.environ.get("RESEARCH_DATA", os.path.join("trader", "research"))


def load_series(sym="QQQ"):
    rows = json.load(open(os.path.join(ROOT, "qqq", sym + "-daily.json")))
    daily = data.with_dividends({r[0]: {"o": r[1], "h": r[2], "l": r[3], "c": r[4], "adj_c": r[6]} for r in rows})
    by = {}
    for y in range(2016, 2027):
        p = os.path.join(ROOT, "qqq", "%s-1min-%d.json" % (sym, y))
        if os.path.exists(p):
            for b in json.load(open(p)):
                d = core.ny_of_ts(b[0]).date()
                by.setdefault(d, []).append({"t": b[0], "o": b[1], "h": b[2], "l": b[3], "c": b[4], "v": b[5]})
    return di.Series(sorted(by), lambda d: by[d], daily)


def summ(name, xs):
    if not xs:
        print("  %-55s none" % name)
        return
    m = sum(xs) / len(xs)
    sd = math.sqrt(sum((x - m) ** 2 for x in xs) / max(1, len(xs) - 1)) or 1e-12
    print("  %-55s n %4d  win %3.0f%%  avg %+.3f%%  t %+.2f" % (
        name, len(xs), 100.0 * sum(1 for x in xs if x > 0) / len(xs), m * 100, m / (sd / math.sqrt(len(xs)))))


def main():
    cards = di.load_cards()
    jp = os.path.join(ROOT, "desk_index_journal.jsonl")
    if os.path.exists(jp):
        os.remove(jp)
    res, state = di.run_days(cards, load_series(), di.book_cfg({}), journal_path=jp)
    for c in cards:
        s = di.stats(*res[c["id"]])
        print(c["id"], {k: s[k] for k in ("days", "total_pct", "sharpe", "t", "max_dd_pct")},
              "trades", state[c["id"]]["trades"])
    days, prev = ie.load()
    s, rr, dd = ie.card2_all(days, prev, 0.0035, 0.01)
    mine = dict(zip(res["i2-noise-band-qqq"][1], res["i2-noise-band-qqq"][0]))
    common = [mine[d.isoformat()] for d in dd if d.isoformat() in mine]
    print("Card 2 on the research engine's days: desk %+.1f%%, research %+.1f%%" % (
        (math.prod(1 + x for x in common) - 1) * 100, s["total_pct"]))
    rows = [json.loads(line) for line in open(jp)]
    c2 = {r["date"]: r for r in rows if r["card"] == "i2-noise-band-qqq"}
    c46 = {r["date"]: r for r in rows if r["card"] == "i46-narrow-range-orb-qqq"}
    groups = {"same": [], "opposite": [], "none": []}
    same_after, opp_after, no46 = [], [], []
    for d, r in c46.items():
        if not r["trades"]:
            continue
        t46 = r["trades"][0]
        t2 = c2.get(d, {}).get("trades", [])
        sides = {t["side"] for t in t2}
        groups["same" if t46["side"] in sides else ("opposite" if -t46["side"] in sides else "none")].append(t46["ret"])
        for t in t2:
            if t["entry_t"] >= t46["entry_t"]:
                (same_after if t["side"] == t46["side"] else opp_after).append(t["ret"])
    for d, r in c2.items():
        if not (d in c46 and c46[d]["trades"]):
            no46 += [t["ret"] for t in r["trades"]]
    print("Card 46 by what Card 2 did that day (HINDSIGHT: Card 2 mostly acts after 46 entered):")
    for k, v in groups.items():
        summ("Card 46, Card 2 " + k, v)
    print("Tradable: Card 2 trades that started after Card 46 had entered:")
    summ("same side as Card 46", same_after)
    summ("opposite side to Card 46", opp_after)
    summ("days Card 46 did not trade", no46)


if __name__ == "__main__":
    main()
