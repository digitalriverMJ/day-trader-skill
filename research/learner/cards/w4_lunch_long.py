"""W4 card w4-lunch-long: the US index 'lunch effect' (prices tend to rise 13:00-14:00)."""
ID = "w4-lunch-long"
WHY = ("Source (REPORTED via search summary of Quantpedia, 'Lunch Effect in the U.S. Stock Market Indices' "
       "https://quantpedia.com/lunch-effect-in-the-u-s-stock-market-indices/ : 'the market goes up on average from 13 PM "
       "to 14 PM', after a weaker morning; partly anecdotal). Rule fixed from the source: every day, buy QQQ at the 13:00 "
       "open (after the 12:59 bar), hold 60 minutes (out at 14:00) or the stop; stop 0.5% below the signal price ($100 "
       "risk; 0.5% is my round choice, the source gives no stop); take capped at 1R by the lab. Long only, no filter.")
STOP_PCT, DECIDE = 0.005, 209
MINUTES = list(range(30, 300))


def signal(day):
    if day.k != DECIDE:
        return None
    p = float(day.c[DECIDE])
    return {"side": 1, "stop": p * (1 - STOP_PCT), "take": None, "hold": 60}
