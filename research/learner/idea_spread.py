#!/usr/bin/env python3
"""HOW MANY SEPARATE THOUGHTS are in tonight's idea list? (desk, 27 Dec 2026.) It counts, it never judges and never picks a test.
A fresh agent, not the author, writes one line an idea:   ID who door clock side trigger hold
  who      DEALER HEDGER HOLDER COMPANY NEWS_TRADER MARGIN BROKER BOND_FUND BALANCED LEVERED VOL_FUND MANAGER LEV_ETF TRAPPED DIP_BUYER NOBODY
  door     the event or squeeze that makes them act NOW, one word; reuse a word already in the list whenever it is the same event
  clock    OPEN MORN MID AFT LATE          side  WITH AGAINST LONG SHORT LEVEL SKIP
  trigger  DATE MOVE BAR RANGE SHAPE VOLUME FEAR OTHER_MKT PAST NEAR          hold  HOUR NOON AFT CLOSE LATE NONE
SAME THOUGHT = the same door and at least 6 of 10 points (who 3, door 3, clock 1.5, side 1, trigger 1, hold 0.5). Buying and
selling the same event is one thought. These labels stay apart from idea_brain.py's frozen tags: the judge must not read them.
Usage: idea_spread.py labels.txt"""
import collections
import sys

W = dict(who=3, door=3, clock=1.5, side=1, trigger=1, hold=.5)


def read(path):
    out = {}
    for line in open(path):
        i, *v = line.split("#")[0].split() or [""]
        if i:
            if len(v) != len(W) or i in out:
                raise SystemExit("one line an idea, %d labels: %s" % (len(W), line))
            out[i] = dict(zip(W, v))
    return out


def like(a, b):
    return sum(w for k, w in W.items() if a[k] == b[k])


def thoughts(X):
    G = []                                                                   # the first idea of a group stands for it
    for i, x in X.items():
        hit = [g for g in G if x["door"] == X[g[0]]["door"] and like(x, X[g[0]]) >= 6]
        if hit:
            max(hit, key=lambda g: like(x, X[g[0]])).append(i)
        else:
            G.append([i])
    return G


def main(path):
    X = read(path)
    G = thoughts(X)
    door, n = collections.Counter(x["door"] for x in X.values()).most_common(1)[0]
    print("%d ideas, %d separate thoughts; most used event: %s (%d)" % (len(X), len(G), door, n))
    print("chance that one more idea from the same start is a repeat: about %.0f%%" % (100 * (1 - sum(len(g) == 1 for g in G) / len(X))))
    for g in G:
        if len(g) > 1:
            print("  same thought:", " ".join(g))


if __name__ == "__main__":
    main(sys.argv[1])
