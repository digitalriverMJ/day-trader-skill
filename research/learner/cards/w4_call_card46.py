"""W4 call-family card w4-call-card46: the 10:00 day call picks the side, Card 46 (narrow-range opening breakout) times the entry."""
import os as _os
import sys as _sys

_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import callfam as _F  # noqa: E402

ID = "w4-call-card46"
WHY = ("Jose (27 Dec, via the desk): 'the prediction maths model to predict long or short days with jb-1' and 'also with "
       "the other cards'; windows 1-3 untouched, backtest only. Template in research/learner/callfam.py (fixed before any "
       "look, the same for all four parents): smooth morning, the FIRST Card 46 (narrow-range opening breakout) signal on a bar closing at 10:00 or later "
       "that agrees with the 10:00 day call, next open, 1% stop, 1R bank, out 15:54, one trade a day, longs and shorts. "
       "Judged as one family of four (JB-1, Card 2, O1, Card 46). Known beforehand: on window 2's real trades the call "
       "added nothing for the ten cards other than JB-1; smooth mornings going with the 09:30-10:00 move looked better "
       "there. Expected to overlap heavily with w4-smooth-up and desk-smooth-down (they trade every smooth morning).")
MINUTES = list(range(_F.K, 360))


def signal(day):
    return _F.signal(day, _F.card46)
