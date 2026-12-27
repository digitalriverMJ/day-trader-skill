#!/usr/bin/env python3
"""WATCHED CARDS: what they would have done, without any order (Jose, 27 Dec 2026: "watch new-losers"). Run after the close, any number of
times: every full session since START that is missing gets one line a card, also when there was no signal, so a gap in the log shows.
Prices, fills and costs are the lab's ($100 risk). Lines go to trader/research/learner/watched.jsonl, marked "watched": true, never to the trade
ledger, and the size learner does not read them. This file imports nothing that can send an order. A card in live.json is refused here.
The result is JUDGED ONCE, after 30 signals. Until then `status` gives counts only.
Usage: watch.py [status]"""
import datetime as dt
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lab  # noqa: E402

CARDS, START, ENOUGH = ("w4_new_losers.py",), dt.date(2026, 12, 28), 30
LOG = os.path.join(lab.OUT, "watched.jsonl")


def rows():
    return [json.loads(x) for x in open(LOG) if x.strip()] if os.path.exists(LOG) else []


def main(a):
    live = {os.path.basename(f) for f in json.load(open(os.path.join(lab.HERE, "live.json")))["cards"]}
    if live & set(CARDS):
        raise SystemExit("REFUSED: %s is live, so it can't be watched as well" % ", ".join(live & set(CARDS)))
    if a[:1] != ["status"]:
        y = dt.datetime.now(lab.NY).year
        lab.download(y if y > START.year else START.year, y)
        days = [d for y0 in (y - 1, y) for d in lab.load_year(y0)]
        for f in CARDS:
            p = os.path.join(lab.HERE, "cards", f)
            ID, done = lab.load_card(p).ID, {r["date"] for r in rows() if r["card"] == f}
            new = [d for d in days if d.date >= START and d.date.isoformat() not in done]
            T = {t["date"]: t for t in lab.run(p, days[-80:])} if new else {}
            with open(LOG, "a") as g:
                for d in new:
                    t, r = T.get(d.date.isoformat()), {"watched": True, "card": f, "id": ID, "date": d.date.isoformat(), "signal": False}
                    if t:
                        r.update(signal=True, **{k: t[k] for k in ("k", "j", "side", "q", "px", "stop", "take", "x", "why", "net")})
                    g.write(json.dumps(r) + "\n")
                    print("WATCHED (no order) %s %s: %s" % (ID, r["date"], "no signal" if not t else "%s %d at %.2f, out %.2f by %s, would have made %+.2f" % (
                        "short" if t["side"] < 0 else "buy", t["q"], t["px"], t["x"], t["why"], t["net"])))
    for f in CARDS:
        R = [r for r in rows() if r["card"] == f]
        n = sum(r["signal"] for r in R)
        print("%s: %d sessions watched since %s, %d of %d signals%s" % (f, len(R), START, n, ENOUGH, " -> time for its one check" if n >= ENOUGH else ""))


if __name__ == "__main__":
    main(sys.argv[1:])
