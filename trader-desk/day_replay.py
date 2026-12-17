#!/usr/bin/env python3
"""Day replay: where did the day's money go? (learning loop, daily step)

Compares the real paper trades of the main desk (window 1) with the free shadow desk for the same day
(research/free_shadow.py, card research/cards/free-shadow-v2.json: the same card signals, every block off,
fills at the next bar's open, the live take per line). The gap between the two is split into:

  BLOCKED by a rule     shadow trades the live desk refused, grouped by the reason the shadow recorded:
                          G4        the JB-1 trend gate G4
                          DAY_READ  the trend gate day read / Rule One (DAY, OPEN, F1, F2, F4)
                          NETTING   only "the account holds QQQ the other way" (one net Alpaca position)
                          CHOP_DAY  a declared choppy day
                          OTHER     anything else
  LIVE BUSY             shadow trades the live line could not take because it was still in an earlier trade
  NOT SEEN              shadow trades with no live trade and no recorded block (a missed signal or a fault)
  EXECUTION             matched trades: real result minus shadow result (late or worse fills, a different stop,
                          a different exit)
  EXTRA LIVE            live trades with no shadow twin (for example a re-entry after an earlier live stop)

  real - shadow = EXECUTION + EXTRA LIVE - BLOCKED - LIVE BUSY - NOT SEEN   (checked on every run)

A blocked shadow trade with a positive result means the block cost money that day; negative means it saved
money. One day proves nothing: the totals over many days go to Jose and Major, never into a rule by themselves.

Reads trader/desk/free_shadow.jsonl (run `python3 research/free_shadow.py eod --date D` first, after the close).
Writes trader/desk/learn/day_replay.jsonl (one row per date, replaced on a re-run). Places no orders.

  python3 trader-desk/day_replay.py [--date YYYY-MM-DD]     the day (default: latest day in free_shadow.jsonl)
  python3 trader-desk/day_replay.py --all                   running totals over every saved day
"""
import argparse
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SHADOW = os.path.join(ROOT, "trader", "desk", "free_shadow.jsonl")
OUT = os.path.join(ROOT, "trader", "desk", "learn", "day_replay.jsonl")
CATS = ("G4", "DAY_READ", "NETTING", "CHOP_DAY", "OTHER")


def block_reason(why):
    w = (why or "").lower()
    if "g4" in w:
        return "G4"
    if "day read" in w or "rule one" in w or "trend gate" in w:
        return "DAY_READ"
    if "chop" in w:
        return "CHOP_DAY"
    if "account holds" in w or "other way" in w:
        return "NETTING"
    return "OTHER"


def twin(t, real, used):
    """Index in this line's real trades of the live trade the shadow names ("live HH:MM:SS ..."), else None.
    (free_shadow's real_index counts over the whole desk, not this line, so it is not used.)"""
    m = re.search(r"live (\d\d:\d\d:\d\d)", t.get("tag_why") or "")
    if not m:
        return None
    for i, rt in enumerate(real):
        if i not in used and str(rt.get("time", "")).startswith(m.group(1)):
            return i
    return None


def load(date=None):
    rows = []
    if not os.path.exists(SHADOW):
        raise SystemExit("no %s: run python3 research/free_shadow.py eod --date D first" % SHADOW)
    with open(SHADOW) as f:
        for line in f:
            if line.strip():
                rows.append(json.loads(line))
    if date is None:
        date = max(r["date"] for r in rows)
    return date, [r for r in rows if r["date"] == date]


def replay(date, rows):
    out = {"date": date, "lines": [], "take": None, "shadow_card": None}
    for r in rows:
        out["take"] = r.get("take", out["take"])
        out["shadow_card"] = r.get("shadow_card", out["shadow_card"])
        real = r.get("real_trades") or []
        sh = r.get("trades") or []
        L = {"line": r["line"], "name": r["name"], "shadow_usd": round(sum(t["usd"] for t in sh), 2),
             "real_usd": round(sum(t["usd"] for t in real), 2), "blocked": {c: 0.0 for c in CATS},
             "blocked_n": {c: 0 for c in CATS}, "busy": 0.0, "not_seen": 0.0, "execution": 0.0, "extra_live": 0.0,
             "pairs": [], "extra": []}
        used = set()
        for t in sh:
            tag = t.get("tag")
            if tag == "BLOCKED":
                c = block_reason(t.get("tag_why"))
                L["blocked"][c] += t["usd"]
                L["blocked_n"][c] += 1
            elif tag == "LIVE BUSY":
                L["busy"] += t["usd"]
            elif tag == "NOT SEEN":
                L["not_seen"] += t["usd"]
            elif tag == "TOOK":
                i = twin(t, real, used)
                if i is not None:
                    used.add(i)
                    d = real[i]["usd"] - t["usd"]
                    L["execution"] += d
                    L["pairs"].append({"shadow_time": t["time"], "real_time": real[i]["time"],
                                       "shadow_entry": t["entry"], "real_entry": real[i]["entry"],
                                       "shadow_usd": t["usd"], "real_usd": real[i]["usd"], "diff": round(d, 2)})
                else:                       # TOOK without a usable twin: count as not seen, never drop it
                    L["not_seen"] += t["usd"]
        for i, rt in enumerate(real):
            if i not in used:
                L["extra_live"] += rt["usd"]
                L["extra"].append({"time": rt["time"], "side": rt.get("side"), "entry": rt.get("entry"),
                                   "usd": rt["usd"]})
        blocked = sum(L["blocked"].values())
        explained = L["execution"] + L["extra_live"] - blocked - L["busy"] - L["not_seen"]
        L["gap"] = round(L["real_usd"] - L["shadow_usd"], 2)
        L["check"] = abs(explained - L["gap"]) < 0.02
        for k in ("busy", "not_seen", "execution", "extra_live"):
            L[k] = round(L[k], 2)
        L["blocked"] = {c: round(v, 2) for c, v in L["blocked"].items()}
        out["lines"].append(L)
    act = [L for L in out["lines"] if L["shadow_usd"] or L["real_usd"] or L["pairs"] or L["extra"]]
    tot = {"shadow_usd": 0.0, "real_usd": 0.0, "busy": 0.0, "not_seen": 0.0, "execution": 0.0, "extra_live": 0.0,
           "blocked": {c: 0.0 for c in CATS}}
    for L in out["lines"]:
        for k in ("shadow_usd", "real_usd", "busy", "not_seen", "execution", "extra_live"):
            tot[k] += L[k]
        for c in CATS:
            tot["blocked"][c] += L["blocked"][c]
    tot = {k: (round(v, 2) if not isinstance(v, dict) else {c: round(x, 2) for c, x in v.items()})
           for k, v in tot.items()}
    tot["gap"] = round(tot["real_usd"] - tot["shadow_usd"], 2)
    out["total"] = tot
    out["active_lines"] = [L["line"] for L in act]
    out["check"] = all(L["check"] for L in out["lines"])
    return out


def show(o):
    t = o["total"]
    print("DAY REPLAY %s (main desk, window 1). Shadow card %s, take +$%s per line. Information only."
          % (o["date"], o["shadow_card"], ("%g" % o["take"]) if o["take"] is not None else "?"))
    print("  Real (live paper) %+.2f | shadow, every block off %+.2f | gap %+.2f" % (t["real_usd"], t["shadow_usd"],
                                                                                     t["gap"]))
    print("  Where the gap came from (+ helped the real desk, - cost it):")
    for c in CATS:
        if t["blocked"][c]:
            n = sum(L["blocked_n"][c] for L in o["lines"])
            print("    blocked by %-9s %d trade(s)  %+9.2f" % (c, n, -t["blocked"][c]))
    if t["busy"]:
        print("    live line busy                   %+9.2f" % -t["busy"])
    if t["not_seen"]:
        print("    not seen / no live twin          %+9.2f" % -t["not_seen"])
    print("    execution on matched trades      %+9.2f" % t["execution"])
    if t["extra_live"]:
        print("    extra live trades (no twin)      %+9.2f" % t["extra_live"])
    print("  Sum check: %s" % ("OK" if o["check"] else "FAILED (do not use these numbers)"))
    for L in o["lines"]:
        if L["line"] not in o["active_lines"]:
            continue
        print("  %s: real %+.2f, shadow %+.2f" % (L["name"], L["real_usd"], L["shadow_usd"]))
        for p in L["pairs"]:
            print("    matched %s/%s entry %.2f vs %.2f: real %+.2f, shadow %+.2f, diff %+.2f"
                  % (p["real_time"][:5], p["shadow_time"], p["real_entry"], p["shadow_entry"], p["real_usd"],
                     p["shadow_usd"], p["diff"]))
        for e in L["extra"]:
            print("    extra live %s entry %s: %+.2f" % (e["time"][:5], e["entry"], e["usd"]))
    print("One day proves nothing. Totals over many days: --all.")


def save(o):
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    keep = []
    if os.path.exists(OUT):
        with open(OUT) as f:
            keep = [json.loads(x) for x in f if x.strip()]
    keep = [k for k in keep if k["date"] != o["date"]] + [o]
    keep.sort(key=lambda k: k["date"])
    tmp = OUT + ".tmp"
    with open(tmp, "w") as f:
        for k in keep:
            f.write(json.dumps(k) + "\n")
    os.replace(tmp, OUT)


def show_all():
    if not os.path.exists(OUT):
        raise SystemExit("no day replays saved yet")
    days = [json.loads(x) for x in open(OUT) if x.strip()]
    print("DAY REPLAY totals over %d day(s): %s" % (len(days), ", ".join(d["date"] for d in days)))
    agg = {"real_usd": 0.0, "shadow_usd": 0.0, "execution": 0.0, "busy": 0.0, "not_seen": 0.0, "extra_live": 0.0}
    blk = {c: 0.0 for c in CATS}
    for d in days:
        for k in agg:
            agg[k] += d["total"][k]
        for c in CATS:
            blk[c] += d["total"]["blocked"][c]
    print("  real %+.2f | shadow %+.2f | gap %+.2f" % (agg["real_usd"], agg["shadow_usd"],
                                                       agg["real_usd"] - agg["shadow_usd"]))
    for c in CATS:
        if blk[c]:
            print("    blocked by %-9s %+9.2f" % (c, -blk[c]))
    for k, lab in (("busy", "live line busy"), ("not_seen", "not seen")):
        if agg[k]:
            print("    %-20s %+9.2f" % (lab, -agg[k]))
    print("    execution            %+9.2f" % agg["execution"])
    if agg["extra_live"]:
        print("    extra live trades    %+9.2f" % agg["extra_live"])
    print("Information only. A rule changes only as a new pre-registered card version, decided by Jose and Major.")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--date")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--no-save", action="store_true")
    a = ap.parse_args()
    if a.all:
        show_all()
        return
    date, rows = load(a.date)
    if not rows:
        raise SystemExit("no free shadow rows for %s: run python3 research/free_shadow.py eod --date %s first"
                         % (date, date))
    o = replay(date, rows)
    show(o)
    if not a.no_save:
        save(o)
        print("Saved to %s" % OUT)


if __name__ == "__main__":
    main()
