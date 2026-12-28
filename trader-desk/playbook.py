"""What traders taught, by indicator and by kind of market, so a window can look it up while it looks at the chart
(Jose, 28 Dec 2026: "How to use it, when to use it. It's all there."). Read only. The lessons are claims from videos, not tests.

  python3 playbook.py vwap trend            lessons that name every word you give (an indicator, a market, or any word)
  python3 playbook.py rsi range -n 5        at most 5 of them (12 without -n)
  python3 playbook.py --book OUT.md         the whole book, sorted by indicator and market

Indicators: rsi macd bollinger vwap average volume level line channel gap opening candle fib
Markets: trend range squeeze break pullback reversal
The lessons stay in the private repo; HEARD_RULES can name another copy of heard_rules.jsonl.
"""
import json
import os
import re
import sys

F = os.environ.get("HEARD_RULES", "/home/user/day-trader-desk-files/trader/brain/heard_rules.jsonl")
IND = dict(rsi=r"\brsi\b|stochastic", macd=r"\bmacd\b", bollinger=r"bollinger|keltner", vwap=r"\bvwap", average=r"\b[es]ma\b|moving average|\d+ average",
           volume=r"volume", level=r"support|resistance|level|previous (day|high|low)|prior (day|high|low)", line=r"trend ?line|sloping line|slanted|diagonal",
           channel=r"channel|flag|wedge|triangle", gap=r"\bgaps?\b", opening=r"opening range|first \w+ minutes|\borb\b",
           candle=r"engulf|hammer|doji|pin bar|wick|inside bar", fib=r"fib")
MKT = dict(trend=r"trend", range=r"\brang|chop|sideways|flat", squeeze=r"squeeze|narrow|tight|compress|contract", **{"break": r"break"},
           pullback=r"pull ?back|retrace|dip|retest", reversal=r"revers|exhaust|fail|double (top|bottom)|diverg|fade")
ALL = {**IND, **MKT}


def text(r):
    return " ".join(str(r.get(k) or "") for k in ("rule", "entry", "exit")).lower()


def usable(r):
    return str(r.get("entry") or "none").lower().rstrip(".") not in ("none", "not said", "")


def line(r):
    say = "- %s ENTRY: %s EXIT: %s" % (r["rule"].strip(), r["entry"], r.get("exit") or "not said")
    return say + (" MISSING: %s" % r["missing"] if r.get("missing") not in (None, "", "none") else "")


def find(words, R):
    W = [re.compile(ALL.get(w.lower(), re.escape(w.lower()))) for w in words]
    hit = [r for r in R if all(w.search(text(r)) for w in W)]
    return sorted(hit, key=lambda r: ("yes" not in str(r.get("same_day")).lower(), "not said" in str(r.get("exit")).lower(), len(r["rule"])))


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        raise SystemExit(__doc__)
    R = [r for r in map(json.loads, open(F)) if usable(r)]
    if a[0] == "--book":
        out = ["# Playbook: what traders taught, by indicator and market\n\nClaims from videos, not tests. %d lessons that name an entry. One lesson can stand in several places.\n" % len(R)]
        for i in IND:
            for m in MKT:
                got = find([i, m], R)
                if got:
                    out.append("\n## %s, %s (%d)\n\n%s\n" % (i, m, len(got), "\n".join(line(r) for r in got[:8])))
        open(a[1], "w").write("".join(out))
        print("%d lessons, %d parts" % (len(R), len(out) - 1))
    else:
        n = 12
        if "-n" in a:
            i = a.index("-n")
            n = int(a[i + 1])
            del a[i:i + 2]
        got = find(a, R)
        print("%d lessons for %s; claims, not tests" % (len(got), " + ".join(a)))
        print("\n".join(line(r) for r in got[:n]))
