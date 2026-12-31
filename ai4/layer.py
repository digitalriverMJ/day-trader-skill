"""The lines of the terminal (the owner, 30 Dec 2026): support, resistance, trend lines, the box of the first half hour, high and low so far.
of() gets the candles up to a minute and nothing else: no day, no name, no file. prove() makes the lines again from those candles alone, and a line
that doesn't come out the same is refused. So a line fitted to the whole day, or a level found at the close and pinned to the morning, can't be drawn."""


def of(M):
    import eyes
    B, out = eyes.fives(M), []
    add = lambda name, m1, p1, m2, p2: out.append((name, m1, round(p1, 4), m2, round(p2, 4)))
    if not B:
        return out
    end, close = B[-1][0], B[-1][4]
    if len(B) >= 6:
        add("top of the first half hour", B[0][0], max(b[2] for b in B[:6]), end, max(b[2] for b in B[:6]))
        add("floor of the first half hour", B[0][0], min(b[3] for b in B[:6]), end, min(b[3] for b in B[:6]))
    top, low = max(B, key=lambda b: b[2]), min(B, key=lambda b: b[3])
    if len(B) < 6 or top[2] > max(b[2] for b in B[:6]):    # inside the first half hour it is the same line
        add("high so far", top[0], top[2], end, top[2])
    if len(B) < 6 or low[3] < min(b[3] for b in B[:6]):
        add("low so far", low[0], low[3], end, low[3])
    room = eyes.usual(B) / 2                               # a line is a zone: half a usual candle belongs to it (lesson 12)
    for s, i, flat, slope in ((1, 3, "support", "rising line"), (-1, 2, "resistance", "falling line")):
        tip = lambda k: B[k][i] * s
        T = [k for k in range(2, len(B) - 2) if all(tip(k) < tip(n) for n in (k - 2, k - 1)) and all(tip(k) <= tip(n) for n in (k + 1, k + 2))]
        whole = lambda a, p, r: all(B[k][4] * s >= (p + r * (B[k][0] - B[a][0])) * s - room for k in range(a, len(B)))
        flats = [(abs(close - (tip(a) + tip(b)) / 2 * s), a, (tip(a) + tip(b)) / 2 * s) for a in T for b in T if a < b and abs(tip(a) - tip(b)) <= room and whole(a, (tip(a) + tip(b)) / 2 * s, 0)]
        if flats:
            _, a, p = min(flats)
            add(flat, B[a][0], p, end, p)
        for a, b in [(a, b) for b in reversed(T) for a in reversed(T) if a < b]:
            r = (B[b][i] - B[a][i]) / (B[b][0] - B[a][0])
            if r * s > 0 and whole(a, B[a][i], r):
                add(slope, B[a][0], B[a][i], end, B[a][i] + r * (end - B[a][0]))
                break
    return out


def prove(lines, M, upto):
    """Every line must come out of the first `upto` candles, exactly."""
    mine = set(of(list(M[:upto])))
    bad = [x for x in lines if tuple(x) not in mine]
    if bad:
        raise ValueError("REFUSED: %d line(s) don't come out of the candles up to this minute: %s" % (len(bad), ", ".join(x[0] for x in bad)))
    return lines
