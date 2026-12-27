"""W4 card w4-quiet-sum: follow the patient minutes when the loud ones point the other way."""
import os as _os
import sys as _sys

_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import ideas6 as _I  # noqa: E402

ID = "w4-quiet-sum"
CHART = "clock rule: no chart size"
LOOKED = "all years"
WHY = ("Invented in W4's creation round (27 Dec 2026). Hurried people move price in jerks and overpay; patient people move it a little at a time and are not finished (Da, Gurun and Warachka, small steps last longer in single stocks; REPORTED). Rule: at 11:31, drop the 11 loudest of the 115 one-minute returns since 09:36, each judged against that minute's usual size; if the rest has the opposite sign to the whole: go the way of the rest, "
       "stop 0.75% ($100 risk), bank at 1R (lab cap), out at 15:54. LOOKED all years: the thought was bred from lessons of cards tested on those years; no look at this rule itself. Code in ideas6.py.")
MINUTES = list(range(120, 360))


def signal(day):
    return _I.quiet(day)
