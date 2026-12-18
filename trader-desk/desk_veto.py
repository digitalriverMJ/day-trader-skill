#!/usr/bin/env python3
"""Desk veto (RISK agent), SHADOW ONLY: one risk agent that looks at every window at once.

Asked for by Jose, 18 Dec 2026 (after the @seb.ai PumpGrok reel, whose RISK agent "holds final veto power"):
"build it & it runs in the background shadow to see it work, a test". Today each window's G check vetoes only its
own orders. Nobody looks at the whole desk, e.g. 11:12-11:16 on 18 Dec, when five lines in three windows were all
long just under the day's high.

What this is:
  * a replay, in entry order, of every trade in the trade book (trader/desk/learn/trade_book.jsonl), asking at each
    entry minute: would a desk-wide risk agent have said VETO, using only what was known at that minute (other
    trades already open or closed, QQQ bars before the entry minute);
  * a vetoed trade is taken out of the replay (it would not have existed), so it does not count against later trades;
  * exits are never vetoed.
What this is NOT: a gate. Nothing here can block, delay or change an order. W1-3 are frozen; any live use needs a
new card version and Jose's and Major's word.

Rules (desk-veto-v1, written and committed BEFORE any score was looked at; thresholds are round numbers chosen from
the desk's own limits, not fitted):
  V1 CROWD     3 or more OTHER cards (distinct card ids, so W1 and its twin W2 count once) already open on the
               same side.
  V2 EDGE      a long within 0.10% of the day high so far (near_high) while 2 or more other cards are already open
               long; mirror for shorts at the day low.
  V3 DAYLOSS   the desk's closed P&L for the day (trades allowed by this replay) is -$500 or worse.
  V4 OPENRISK  open risk across the desk (sum of risk_usd of allowed open trades) plus this trade would pass $1,000.

Scoring (pre-registered):
  * days up to and including 2026-12-18 are SEEN (the desk had already looked at them): reported, never judged;
  * FORWARD days start 2026-12-21. Question for Jose and Major only when FORWARD has 30+ vetoed trades on 10+ days
    and the vetoed trades lost money with t <= -2 (per trade $). Until then: information only.

Commands:
  python3 trader-desk/desk_veto.py run [--date YYYY-MM-DD]   # replay the book, write desk_veto.jsonl, print a day
  python3 trader-desk/desk_veto.py report                     # SEEN vs FORWARD totals, by rule
"""
import argparse
import collections
import datetime
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEARN = os.path.join(ROOT, "trader", "desk", "learn")
BOOK = os.path.join(LEARN, "trade_book.jsonl")
OUT = os.path.join(LEARN, "desk_veto.jsonl")

VERSION = "desk-veto-v1"
FORWARD_FROM = "2026-12-21"
RULES = {"crowd_other_cards": 3, "edge_other_cards": 2, "day_loss_usd": -500.0, "open_risk_usd": 1000.0}
JUDGE = {"min_vetoed": 30, "min_days": 10, "t_max": -2.0}


def ts(iso):
    return datetime.datetime.fromisoformat(iso) if iso else None


def load_book():
    if not os.path.exists(BOOK):
        return []
    rows = []
    with open(BOOK) as fh:
        for line in fh:
            line = line.strip()
            if line:
                r = json.loads(line)
                if r.get("entry_t") and r.get("side") in ("long", "short"):
                    rows.append(r)
    return rows


def replay_day(trades):
    """trades: one day's book rows. Returns one verdict row per trade, in entry order."""
    trades = sorted(trades, key=lambda r: (r["entry_t"], r["id"]))
    allowed, out = [], []
    for r in trades:
        t = ts(r["entry_t"])
        open_ = [a for a in allowed if ts(a["entry_t"]) < t and (a.get("exit_t") is None or ts(a["exit_t"]) > t)]
        closed_usd = sum(a["usd"] or 0 for a in allowed if a.get("exit_t") and ts(a["exit_t"]) <= t)
        same = {a["card_id"] for a in open_ if a["side"] == r["side"] and a["card_id"] != r["card_id"]}
        open_risk = sum(a.get("risk_usd") or 0 for a in open_)
        why = []
        if len(same) >= RULES["crowd_other_cards"]:
            why.append("V1 CROWD %d other cards open %s" % (len(same), r["side"]))
        edge = r.get("near_high") if r["side"] == "long" else r.get("near_low")
        if edge and len(same) >= RULES["edge_other_cards"]:
            why.append("V2 EDGE %s at the day %s with %d other cards open" %
                       (r["side"], "high" if r["side"] == "long" else "low", len(same)))
        if closed_usd <= RULES["day_loss_usd"]:
            why.append("V3 DAYLOSS desk closed %+.2f" % closed_usd)
        if open_risk + (r.get("risk_usd") or 0) > RULES["open_risk_usd"]:
            why.append("V4 OPENRISK %.0f open + %.0f new" % (open_risk, r.get("risk_usd") or 0))
        v = {"id": r["id"], "date": r["date"], "window": r["window"], "card_id": r["card_id"], "side": r["side"],
             "symbol": r["symbol"], "entry_t": r["entry_t"], "usd": r.get("usd"), "R": r.get("R"),
             "verdict": "VETO" if why else "ALLOW", "why": why, "open_same_side_cards": sorted(same),
             "desk_closed_usd": round(closed_usd, 2), "desk_open_risk": round(open_risk, 2),
             "phase": "FORWARD" if r["date"] >= FORWARD_FROM else "SEEN", "version": VERSION}
        out.append(v)
        if not why:
            allowed.append(r)
    return out


def run(day=None, quiet=False):
    book = load_book()
    by = collections.defaultdict(list)
    for r in book:
        by[r["date"]].append(r)
    rows = []
    for d in sorted(by):
        rows += replay_day(by[d])
    tmp = OUT + ".tmp"
    with open(tmp, "w") as fh:
        for v in rows:
            fh.write(json.dumps(v, sort_keys=True) + "\n")
    os.replace(tmp, OUT)            # rebuilt from the book each night: the book is the record, this is a view of it
    if not quiet:
        day = day or (max(by) if by else None)
        print("DESK VETO (shadow, %s): %d trades replayed on %d days -> %s" % (VERSION, len(rows), len(by),
                                                                             os.path.relpath(OUT, ROOT)))
        print("Information only: nothing was blocked. Exits are never vetoed.")
        if day:
            print_day([v for v in rows if v["date"] == day], day)
    return rows


def money(xs):
    xs = [x for x in xs if x is not None]
    n = len(xs)
    s = sum(xs)
    if n < 2:
        return n, s, None
    m = s / n
    sd = math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1))
    return n, s, (m / (sd / math.sqrt(n)) if sd > 0 else None)


def print_day(vs, day):
    veto = [v for v in vs if v["verdict"] == "VETO"]
    n_a, s_a, _ = money([v["usd"] for v in vs if v["verdict"] == "ALLOW"])
    n_v, s_v, _ = money([v["usd"] for v in veto])
    print("%s (%s): %d trades, would ALLOW %d (%+.2f $), would VETO %d (%+.2f $)" %
          (day, vs[0]["phase"] if vs else "-", len(vs), n_a, s_a, n_v, s_v))
    for v in veto:
        print("  VETO %s %s %-22s %-5s %s  %s  -> real result %s" %
              (v["entry_t"][11:16], v["window"], v["card_id"], v["side"], v["symbol"], "; ".join(v["why"]),
               "%+.2f" % v["usd"] if v["usd"] is not None else "open"))


def report():
    if not os.path.exists(OUT):
        print("no desk_veto.jsonl yet: run first")
        return
    rows = [json.loads(l) for l in open(OUT) if l.strip()]
    for phase in ("SEEN", "FORWARD"):
        ps = [v for v in rows if v["phase"] == phase]
        days = sorted({v["date"] for v in ps})
        veto = [v for v in ps if v["verdict"] == "VETO"]
        n, s, t = money([v["usd"] for v in veto])
        na, sa, _ = money([v["usd"] for v in ps if v["verdict"] == "ALLOW"])
        vdays = len({v["date"] for v in veto})
        print("%s: %d days, %d trades | ALLOW %d %+.2f $ | VETO %d on %d days %+.2f $ (t %s)" %
              (phase, len(days), len(ps), na, sa, n, vdays, s, "%.2f" % t if t is not None else "n/a"))
        for rule in ("V1", "V2", "V3", "V4"):
            rv = [v for v in veto if any(w.startswith(rule) for w in v["why"])]
            if rv:
                rn, rs, _ = money([v["usd"] for v in rv])
                print("    %s fired %d times, those trades %+.2f $" % (rule, rn, rs))
        if phase == "SEEN":
            print("    (seen days: the desk had already looked at them; never judged)")
        elif n >= JUDGE["min_vetoed"] and vdays >= JUDGE["min_days"]:
            ok = t is not None and t <= JUDGE["t_max"]
            print("    JUDGED: %s" % ("vetoed trades lost money (t %.2f): question for Jose and Major" % t if ok
                                      else "no: the vetoed trades did not lose enough to matter"))
        else:
            print("    not judged yet: needs %d vetoed trades on %d days (has %d on %d)" %
                  (JUDGE["min_vetoed"], JUDGE["min_days"], n, vdays))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--date")
    sub.add_parser("report")
    a = ap.parse_args(argv)
    if a.cmd == "run":
        run(a.date)
    else:
        report()
    return 0


if __name__ == "__main__":
    sys.exit(main())
