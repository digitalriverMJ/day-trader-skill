"""The M and the W, as the testing machine marks them. One file per shape: the names with their way, the words, and what stands on the candles so far.
found() gets finished candles only, never the rest of the day. It is the turn finder of the live eyes, unchanged."""
NAMES = {"M": "down", "W": "up"}
WORDS = "Three turns in a row, the second peak or low within half the height of the first. GO: the turn in the middle. DEAD: the furthest peak or low. It stands until price passes one of the two. The wide turns and the small ones."


def found(M):
    """[(name, go, dead)] of all that stand now."""
    import eyes
    out = []
    for share in (1, eyes.SMALL):
        out += [("M" if x[0] == 1 else "W", x[2], x[3]) for x in eyes.drawn(eyes.turns("QQQ", M, share).all, list(eyes.path(M))) if x[4] == "open"]
    return out


def growing(M, more):
    """What isn't there yet and stands a few minutes later, with a middle that is made already. more: the candles of those minutes too."""
    import eyes
    out = []
    for share in (1, eyes.SMALL):
        P, T = list(eyes.path(M)), eyes.turns("QQQ", M, share).all
        D, mids = eyes.drawn(T, P), {t[2] for t in T}
        out += [("M" if x[0] == 1 else "W", x[2], x[3]) for x in eyes.drawn(eyes.turns("QQQ", more, share).all, list(eyes.path(more))) if x[1] > P[-1][0] and x[2] in mids and x[:4] not in {y[:4] for y in D}]
    return out
