"""W4 card w4-shock-fade: fade a sharp 15-minute move (paid liquidity provision after a shock)."""
ID = "w4-shock-fade"
WHY = ("Nagel (2012, Review of Financial Studies, 'Evaporating liquidity'): short-term reversal returns are the pay for "
       "providing liquidity and are largest right after sharp, volatile moves; Grossman and Miller (1988) market-making "
       "model. The desk found tiny next-bar reversals (0.1-0.4 bp, below costs); this card waits for a LARGE shock so the "
       "expected snap-back is bigger than the round-trip cost. Rule: at any minute from 10:00 to 15:00, if QQQ moved at "
       "least 0.6% over the last 15 one-minute bars (close to close), trade against it at the next open; stop 0.5% "
       "beyond the signal price ($100 risk), take capped at 1R by the lab, out after 60 minutes or at the 15:54 flat. "
       "One position at a time (the lab). 0.6%, 0.5% and 60 minutes fixed before the test.")
MOVE, STOP_PCT, HOLD = 0.006, 0.005, 60
MINUTES = list(range(30, 331))


def signal(day):
    k = day.k
    if k < 30 or k > 330:
        return None
    r = float(day.c[k]) / float(day.c[k - 15]) - 1.0
    if abs(r) < MOVE:
        return None
    side = -1 if r > 0 else 1
    p = float(day.c[k])
    return {"side": side, "stop": p * (1 - side * STOP_PCT), "take": None, "hold": HOLD}
