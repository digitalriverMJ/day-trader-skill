"""Card JB-1x (v-qqq-jb1x-bb): a second copy of Card JB-1 with its own count of entries. Paper line.

Rules fixed 11 Dec 2026 13:00 NY, before its first run. Jose 11 Dec ~12:58: "The market [is]
chopping, look at the levels and see if we can do a few Bollinger Line trades when they come in.
The JB ones." JB-1 had used its 3 entries for the day, so this is a new card version, not a
change to JB-1: the rules are JB-1's exactly (research/jb1_bb.py docstring: Bollinger 20, 2 on
QQQ 1-min closes; close beyond the band with the middle band sloping the same way; stop middle
band +/- 0.10 capped at 0.25%; target 2 x risk; 74 shares; bracket; max 3 entries a day, one
open at a time; no new entries at or after 15:30; flat by 15:54; no entry while the account
holds QQQ the other way; $750 daily loss limit; guard yes / guard check on every entry).
Only the card id, the log file and the entry count differ.
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jb1_bb as base  # noqa: E402

base.CARD = "v-qqq-jb1x-bb"
base.LOG = os.path.join(base.ROOT, "trader", "desk", "jb1x.jsonl")
base.YES = ("Yes. Jose 11 Dec 2026 12:58: see if we can do a few Bollinger Line trades when they "
            "come in, the JB ones; 12:20: shadow trades and paper trades, you don't need an okay; "
            "standing YES from Jose, 7 Dec 2026: you don't need my yes; Yes, all paper lines")


def say(msg):
    print(f"JB-1x {base.now():%H:%M:%S} {msg}", flush=True)


base.say = say

if __name__ == "__main__":
    base.main()
