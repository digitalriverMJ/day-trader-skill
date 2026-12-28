"""W4 line w4-peak: sell the turn from a lower second peak on the 1-minute chart (buy the mirror), one share, banks at 1R like every trade here; the full ride is only logged on paper (mw_live_plan.md, second line)."""
import numpy as np

ID = "w4-peak"
CHART = "clock rule: no chart size"
LOOKED = "one picture"
WHY = "Jose, 28 Dec 2026: sell the second peak on the way down. Plan and rule in mw_live_plan.md, written first; no edge shown yet. For one share only."
MINUTES = list(range(29, 359))
MOST = 6


def turn(h, l, c, k):
    """At the close of minute k. -> (first peak, dip, second peak) of a sell, or None."""
    if k < 20:
        return None
    z = 2 * float(np.mean(h[max(0, k - 59):k + 1] - l[max(0, k - 59):k + 1]))
    a = max(0, k - 60)
    i = a + int(np.argmax(h[a:k + 1]))
    if k < i + 11 or i < 5:
        return None
    m = i + 10 + int(np.argmax(h[i + 10:k + 1]))
    top, dip, sec = float(h[i]), float(l[i:m].min()), float(h[m])
    if not (1 <= k - m <= 5 and dip < c[k] <= sec - z and sec < top and top - dip >= 2 * z and sec - dip >= (top - dip) * 2 / 3
            and top - float(l[max(0, i - 30):i].min()) >= top - dip):
        return None
    return top, dip, sec, i, m


def calls(day):
    """Every first turn of the day so far: [(minute, side, first, dip, second)]."""
    n, out, seen = day.k + 1, [], set()
    H, L, C = (np.asarray(x[:n], float) for x in (day.h, day.l, day.c))
    for k in range(MINUTES[0], n):
        for s, (h, l, c) in ((-1, (H, L, C)), (1, (-L, -H, -C))):
            t = turn(h, l, c, k)
            if t and (s, t[3], t[4]) not in seen:
                seen.add((s, t[3], t[4]))
                out.append((k, s, *(-s * x for x in t[:3])))
    return out


def signal(day):
    if day.k not in MINUTES:
        return None
    a = max(0, day.k - 95)                              # quick look first, for speed only
    h, l, c = (np.asarray(x[a:day.k + 1], float) for x in (day.h, day.l, day.c))
    hi, lo, now = h[-6:-1].max(), l[-6:-1].min(), c[-1]
    if now > hi - 2 * float(np.mean((h - l)[-60:])) and now < lo + 2 * float(np.mean((h - l)[-60:])):
        return None
    if not any(turn(*x, day.k) for x in ((np.asarray(day.h[:day.k + 1], float), np.asarray(day.l[:day.k + 1], float), np.asarray(day.c[:day.k + 1], float)),
                                         (-np.asarray(day.l[:day.k + 1], float), -np.asarray(day.h[:day.k + 1], float), -np.asarray(day.c[:day.k + 1], float)))):
        return None
    E = calls(day)
    if not E or E[-1][0] != day.k or len({e[0] for e in E}) > MOST:
        return None
    k, s, first, dip, second = E[-1]
    return {"side": s, "stop": round(first - s * .01, 2), "take": round(dip + s * abs(first - dip), 2), "hold": None, "state": "1 min second %s" % ("peak" if s < 0 else "low")}
