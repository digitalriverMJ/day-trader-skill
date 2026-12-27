"""W4 card w4-jump-follow: follow a sudden 1-minute price jump on heavy volume for 8 minutes."""
import math

ID = "w4-jump-follow"
WHY = ("Source (REPORTED via the Korean-language research agent, search summary only): a 2016 Korean study of KOSPI 200 "
       "futures finds that after a sudden 1-minute price jump the move continues for 6-8 minutes, more after drops. "
       "Rule as the agent wrote it from the source, fixed before any look at our data: a jump = a 1-minute return (close "
       "to close) at least 4x the average |1-minute return| at that same minute over the previous 20 sessions, with that "
       "bar's volume at least 3x the 20-session average volume at that minute; enter at the next open in the jump's "
       "direction; stop at the jump bar's far end (its low for an up jump, high for a down jump); skip if that stop is "
       "under $0.15 away (costs); out after 8 bars or at the stop; take capped at 1R by the lab. From 09:40 to 15:29. "
       "Different from try 5 (fading 15-minute moves) and peek 11 (30-minute volatility bursts): a 1-minute, volume-"
       "confirmed, 8-minute hold.")
MINUTES = list(range(10, 360))


def signal(day):
    k = day.k
    if k < 10 or k > 359 or len(day.prev) < 20:
        return None
    r = float(day.c[k]) / float(day.c[k - 1]) - 1.0
    P = day.prev[-20:]
    a = sum(abs(float(p.c[k]) / float(p.c[k - 1]) - 1.0) for p in P) / 20.0
    v = sum(float(p.v[k]) for p in P) / 20.0
    if a <= 0 or v <= 0 or abs(r) < 4 * a or float(day.v[k]) < 3 * v:
        return None
    side = 1 if r > 0 else -1
    stop = float(day.l[k]) if side > 0 else float(day.h[k])
    if abs(float(day.c[k]) - stop) < 0.15:
        return None
    return {"side": side, "stop": stop, "take": None, "hold": 8}
