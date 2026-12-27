"""W4 card w4-pm-reversal: cross-day afternoon reversal (today's last 3 hours undo yesterday's last 3 hours)."""
ID = "w4-pm-reversal"
WHY = ("Source (REPORTED via the Chinese-language research agent, search summary only; full text not opened): Xiang, "
       "Luo and Yu (2025), CSI 300 ETF and index futures: today's last-3-hour return reverses yesterday's same-window "
       "return, also in T+0 futures (so not a T+1 artifact). Rule fixed from the source, mapped to the lab's session: the "
       "'last 3 hours' = 12:54-15:54 (the lab is flat at 15:54). At the close of the 12:53 bar, go AGAINST yesterday's "
       "move from its 12:54 open to its 15:54 open; fill at the 12:54 open; out at the 15:54 flat. Stop = 1x the average "
       "|12:54->15:54 move| of the previous 20 sessions, from the signal price (the agent's stated stop); take capped at "
       "1R by the lab. Every day with a nonzero move yesterday. New family for W4 and the desk.")
DECIDE = 203                       # 12:53 bar closed -> fill at the 12:54 open (k = 204)
MINUTES = list(range(30, 330))


def signal(day):
    if day.k != DECIDE or len(day.prev) < 20:
        return None
    P = day.prev
    y = float(P[-1].o[384]) / float(P[-1].o[204]) - 1.0
    if y == 0:
        return None
    a = sum(abs(float(p.o[384]) / float(p.o[204]) - 1.0) for p in P[-20:]) / 20.0
    side = -1 if y > 0 else 1
    p = float(day.c[DECIDE])
    return {"side": side, "stop": p * (1 - side * a), "take": None, "hold": None}
