"""Draw the live QQQ one-minute chart as a picture, so a window can LOOK at it (Jose, 28 Dec 2026:
"I need every window looking at live charts"). Read only: it places no order and changes no card.

  python3 live_chart.py OUT.png [SYMBOL] [MINUTES]     the last MINUTES (95) with the 20-minute bands
  python3 live_chart.py OUT.png [SYMBOL] day           the whole day with EMA 9 and 21, every swing high and low marked
                                                       with its price, and lines through the last two highs and lows
  python3 live_chart.py OUT.png [SYMBOL] all [3|5]      the whole day with everything at once: candles, Bollinger, VWAP, EMA 9 and
                                                       21, lines, levels, volume, RSI 14 and MACD, and the same in numbers
                                                       (all counted from 09:30, so the first 20 or so candles have none)
  python3 live_chart.py OUT.png [SYMBOL] over [HH:MM] [3|5]  lays an M or a W over the candles and projects the rest
                                                       (HH:MM New York: as it stood at that minute today; 3 or 5 minute
                                                       candles look at the whole day from 09:30)
  python3 live_chart.py watch [SYMBOL]                 until 15:55, every 45 seconds: one line each time an M or W forms,
                                                       turns or finishes (so a window can be woken by it),
                                                       on 1, 3 and 5 minute candles; 3 and 5 cover the whole day

Candles: the whole market's up to 16 minutes ago (feed=sip). After that the free live feed (one exchange):
its trades, with each minute's close taken from the last bid and ask, because its trades alone are too few.
About 20 small requests for the first picture, about 4 after that (finished minutes are kept). Needs matplotlib (use a separate venv, never the runner's own Python).
"""
import datetime as D
import json
import os
import sys
import tempfile
import urllib.parse as P
import urllib.request as U

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

H = {"APCA-API-KEY-ID": os.environ.get("APCA_API_KEY_ID", "placeholder"),
     "APCA-API-SECRET-KEY": os.environ.get("APCA_API_SECRET_KEY", "placeholder")}
MIN = D.timedelta(minutes=1)


def z(t):
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def get(sym, kind, **q):
    r = U.Request("https://data.alpaca.markets/v2/stocks/%s/%s?%s" % (sym, kind, P.urlencode(q)), headers=H)
    return json.load(U.urlopen(r, timeout=10)).get(kind) or []


def candles(sym, minutes, now=None):
    """[(minute UTC, open, high, low, close, volume)], and the first minute that comes from the live feed.
    Live volume is a guess: the one exchange's volume times its usual share of the whole market this morning."""
    now = now or D.datetime.now(D.timezone.utc)
    st, cut = now - MIN * (minutes + 20), now - MIN * 16
    q = dict(timeframe="1Min", limit=1000, start=z(st))
    full = {b["t"][:16]: b for b in get(sym, "bars", feed="sip", end=z(cut), **q)}
    thin = {b["t"][:16]: b for b in get(sym, "bars", feed="iex", end=z(now), **q)}
    out = [(k, b["o"], b["h"], b["l"], b["c"], b["v"]) for k, b in sorted(full.items())]
    if not out:
        raise SystemExit("no full candles came back: no picture")
    up = sum(b["v"] for b in full.values()) / max(1, sum(b["v"] for k, b in thin.items() if k in full))
    t = D.datetime.fromisoformat(out[-1][0]).replace(tzinfo=D.timezone.utc) + MIN
    first = t.strftime("%Y-%m-%dT%H:%M")
    memo = os.path.join(tempfile.gettempdir(), "live_chart_%s.json" % sym)  # finished minutes are asked for once
    try:
        old = json.load(open(memo))
    except (OSError, ValueError):
        old = {}
    keep = {}
    while t <= now:
        k, last = t.strftime("%Y-%m-%dT%H:%M"), out[-1][4]
        if k in old:
            m = [old[k]]
        else:
            qs = get(sym, "quotes", feed="iex", start=z(t), end=z(min(now, t + MIN)), sort="desc", limit=20)
            m = [(x["ap"] + x["bp"]) / 2 for x in qs if x["bp"] > 0 and 0 < x["ap"] - x["bp"] < .15]
        if m and now >= t + MIN + D.timedelta(seconds=5):
            keep[k] = m[0]
        b = thin.get(k)
        c = m[0] if m else b["c"] if b else last
        v = [last, c] + ([b["h"], b["l"]] if b else [])
        out.append((k, last, max(v), min(v), c, b["v"] * up if b else 0))
        t += MIN
    if keep.keys() - old.keys():
        tmp = "%s.%d" % (memo, os.getpid())
        json.dump(dict(sorted({**old, **keep}.items())[-200:]), open(tmp, "w"))
        os.replace(tmp, memo)
    return out, first


def draw(path, sym="QQQ", minutes=95):
    from zoneinfo import ZoneInfo
    B, first = candles(sym, minutes)
    et = [D.datetime.fromisoformat(b[0]).replace(tzinfo=D.timezone.utc).astimezone(ZoneInfo("America/New_York")) for b in B]
    c = [b[4] for b in B]
    fig, (ax, av) = plt.subplots(2, 1, figsize=(7, 7), dpi=130, sharex=True, height_ratios=(4, 1))
    live = [b[0] for b in B].index(first)
    X, mid, up, dn = [], [], [], []
    for i in range(20, len(B)):
        _, o, h, lo, cl, vol = B[i]
        col = "#2e8b72" if cl >= o else "#e0383e"
        ax.plot([i, i], [lo, h], color=col, lw=.9)
        ax.bar(i, max(abs(cl - o), .008), bottom=min(o, cl), color=col, width=.7)
        av.bar(i, vol / 1000, color=col, width=.7, alpha=.35 if i >= live else .9)
        w = c[i - 19:i + 1]
        m = sum(w) / 20
        s = (sum((v - m) ** 2 for v in w) / 20) ** .5
        X.append(i), mid.append(m), up.append(m + 2 * s), dn.append(m - 2 * s)
    for y, col in ((up, "#e0383e"), (mid, "#3b63f0"), (dn, "#2e8b72")):
        ax.plot(X, y, color=col, lw=.8)
    ax.fill_between(X, dn, up, color="#e8f1fc", alpha=.6, zorder=0)
    T = [i for i in X if et[i].minute % 15 == 0]
    av.set_xticks(T)
    av.set_xticklabels([et[i].strftime("%H:%M") for i in T])
    ax.yaxis.tick_right()
    av.yaxis.tick_right()
    av.set_title("volume, thousands of shares (pale = guess from one exchange)", fontsize=7, loc="left")
    ax.grid(alpha=.25)
    ax.axvline(live - .5, color="grey", ls=":", lw=.8)
    ax.set_title("%s, 1 minute, New York time: %.2f at %s\nright of the dotted line: live feed, last candle still forming"
                 % (sym, c[-1], et[-1].strftime("%H:%M")), fontsize=9)
    plt.tight_layout()
    plt.savefig(path)
    print("%s %s %.2f, middle line %.2f, bands %.2f to %.2f" % (sym, et[-1].strftime("%H:%M"), c[-1], mid[-1], dn[-1], up[-1]))


def swings(B, size):
    """Turning points, each known only once price has moved `size` away from it: [(bar, price, +1 high / -1 low)]."""
    out, d, hi, lo = [], 0, 0, 0
    for i, b in enumerate(B):
        if b[2] >= B[hi][2]:
            hi = i
        if b[3] <= B[lo][3]:
            lo = i
        if d >= 0 and B[hi][2] - b[3] >= size and hi < i:
            out.append((hi, B[hi][2], 1))
            d, lo, hi = -1, i, i
        elif d <= 0 and b[2] - B[lo][3] >= size and lo < i:
            out.append((lo, B[lo][3], -1))
            d, hi, lo = 1, i, i
    return out


def draw_day(path, sym="QQQ", size=None):
    from zoneinfo import ZoneInfo
    ny = ZoneInfo("America/New_York")
    now = D.datetime.now(D.timezone.utc)
    start = now.astimezone(ny).replace(hour=9, minute=30, second=0, microsecond=0)
    B, first = candles(sym, max(20, int((now - start) / MIN)), now)
    et = [D.datetime.fromisoformat(b[0]).replace(tzinfo=D.timezone.utc).astimezone(ny) for b in B]
    keep = [i for i, t in enumerate(et) if t >= start]
    B, et = [B[i] for i in keep], [et[i] for i in keep]
    w = B[-90:]
    size = size or 3 * sum(b[2] - b[3] for b in w) / len(w)  # three usual candles of the last 90 minutes
    fig, (ax, av) = plt.subplots(2, 1, figsize=(12, 8), dpi=130, sharex=True, height_ratios=(5, 1))
    live = next((i for i, b in enumerate(B) if b[0] >= first), len(B))
    for i, (_, o, h, lo, cl, vol) in enumerate(B):
        col = "#2e8b72" if cl >= o else "#e0383e"
        ax.plot([i, i], [lo, h], color=col, lw=.7)
        ax.bar(i, max(abs(cl - o), .008), bottom=min(o, cl), color=col, width=.7)
        av.bar(i, vol / 1000, color=col, width=.7, alpha=.35 if i >= live else .9)
    for n, col in ((9, "#f08c00"), (21, "#3b63f0")):
        e, y = B[0][4], []
        for b in B:
            e += (b[4] - e) * 2 / (n + 1)
            y.append(e)
        ax.plot(y, color=col, lw=1, label="EMA %d" % n)
    S = swings(B, size)
    for i, p, k in S:
        ax.annotate("%.2f" % p, (i, p), (0, 9 * k), textcoords="offset points", ha="center",
                    va="bottom" if k > 0 else "top", fontsize=7, arrowprops=dict(arrowstyle="-", lw=.4))
    for k, col in ((1, "#e0383e"), (-1, "#2e8b72")):
        q = [s for s in S if s[2] == k][-2:]
        if len(q) == 2:
            m = (q[1][1] - q[0][1]) / (q[1][0] - q[0][0])
            ax.plot([q[0][0], len(B) + 15], [q[0][1], q[0][1] + m * (len(B) + 15 - q[0][0])], color=col, lw=1, ls="--")
    top, bot = max(b[2] for b in B), min(b[3] for b in B)
    ax.set_ylim(bot - .08 * (top - bot), top + .08 * (top - bot))
    v = sorted(b[5] / 1000 for b in B)
    av.set_ylim(0, 1.2 * v[int(.97 * len(v))])
    ax.axvline(live - .5, color="grey", ls=":", lw=.8)
    ax.legend(fontsize=8, loc="upper right")
    T = [i for i, t in enumerate(et) if t.minute % 30 == 0]
    av.set_xticks(T)
    av.set_xticklabels([et[i].strftime("%H:%M") for i in T])
    ax.yaxis.tick_right()
    av.yaxis.tick_right()
    ax.grid(alpha=.25)
    ax.set_title("%s, 1 minute, whole day, New York time: %.2f at %s (right of the dotted line: live feed)"
                 % (sym, B[-1][4], et[-1].strftime("%H:%M")), fontsize=10)
    plt.tight_layout()
    plt.savefig(path)
    print("%s %.2f at %s, swing size %.2f" % (sym, B[-1][4], et[-1].strftime("%H:%M"), size))
    print(" ".join("%s%s %.2f" % ("H" if k > 0 else "L", et[i].strftime("%H:%M"), p) for i, p, k in S))


def ema(c, n):
    e, y = c[0], []
    for x in c:
        e += (x - e) * 2 / (n + 1)
        y.append(e)
    return y


def rsi(c, n=14):
    """Wilder's RSI; None until n changes are known."""
    out, u, d = [None] * len(c), 0, 0
    for i in range(1, len(c)):
        g, k = max(c[i] - c[i - 1], 0), max(c[i - 1] - c[i], 0)
        if i <= n:
            u, d = u + g / n, d + k / n
        else:
            u, d = (u * (n - 1) + g) / n, (d * (n - 1) + k) / n
        if i >= n:
            out[i] = 100 * u / (u + d) if u + d else 50
    return out


def draw_all(path, sym="QQQ", size=1):
    from zoneinfo import ZoneInfo
    ny, now = ZoneInfo("America/New_York"), D.datetime.now(D.timezone.utc)
    start = now.astimezone(ny).replace(hour=9, minute=30, second=0, microsecond=0)
    M, first = candles(sym, max(20, int((now - start) / MIN)), now)
    M = merge([b for b in M if b[0] >= z(start.astimezone(D.timezone.utc))[:16]], 1)
    pv, vv, V = 0, 0, {}
    for b in M:                                  # VWAP from the minutes, read at each candle's last minute
        pv, vv = pv + (b[2] + b[3] + b[4]) / 3 * b[5], vv + b[5]
        V[b[0]] = pv / vv if vv else b[4]
    B = merge(M, size)
    ends = [b[0] for b in B[1:]] + ["9"]
    keys = sorted(V)
    vw = [V[[k for k in keys if k < e][-1]] for e in ends]
    et = [D.datetime.fromisoformat(b[0]).replace(tzinfo=D.timezone.utc).astimezone(ny) for b in B]
    c, n = [b[4] for b in B], len(B)
    fig, (ax, av, ar, am) = plt.subplots(4, 1, figsize=(12, 11), dpi=130, sharex=True, height_ratios=(6, 1, 1.3, 1.3))
    live = next((i for i, b in enumerate(B) if b[0] >= first), n)
    for i, (_, o, h, lo, cl, vol) in enumerate(B):
        col = "#2e8b72" if cl >= o else "#e0383e"
        ax.plot([i, i], [lo, h], color=col, lw=.8)
        ax.bar(i, max(abs(cl - o), .008), bottom=min(o, cl), color=col, width=.7)
        av.bar(i, vol / 1000, color=col, width=.7, alpha=.35 if i >= live else .9)
    X, up, dn = list(range(19, n)), [], []
    for i in X:
        w = c[i - 19:i + 1]
        m = sum(w) / 20
        s = (sum((x - m) ** 2 for x in w) / 20) ** .5
        up.append(m + 2 * s), dn.append(m - 2 * s)
    ax.fill_between(X, dn, up, color="#dcebfb", alpha=.7, zorder=0, label="Bollinger 20, 2")
    e9, e21 = ema(c, 9), ema(c, 21)
    ax.plot(e9, color="#f08c00", lw=1, label="EMA 9")
    ax.plot(e21, color="#3b63f0", lw=1, label="EMA 21")
    ax.plot(vw, color="#8b2fc9", lw=1.4, label="VWAP")
    w = B[-90:]
    S = swings(B, 3 * sum(b[2] - b[3] for b in w) / len(w))
    for i, p, k in S:
        ax.annotate("%.2f" % p, (i, p), (0, 9 * k), textcoords="offset points", ha="center", va="bottom" if k > 0 else "top", fontsize=7)
    far = n + max(4, n // 16)
    for k, col in ((1, "#e0383e"), (-1, "#2e8b72")):
        q = [s for s in S if s[2] == k][-2:]
        if len(q) == 2:
            m = (q[1][1] - q[0][1]) / (q[1][0] - q[0][0])
            ax.plot([q[0][0], far], [q[0][1], q[0][1] + m * (far - q[0][0])], color=col, lw=1, ls="--")
    top, bot = max(b[2] for b in B), min(b[3] for b in B)
    ax.set_ylim(bot - .08 * (top - bot), top + .08 * (top - bot))
    v = sorted(b[5] / 1000 for b in B)
    av.set_ylim(0, 1.2 * v[int(.97 * len(v))] or 1)
    r = rsi(c)
    ar.plot([x if x is not None else float("nan") for x in r], color="#8b2fc9", lw=1)
    for y in (30, 50, 70):
        ar.axhline(y, color="grey", lw=.7, ls="--")
    ar.set_ylim(10, 90)
    macd = [a - b for a, b in zip(ema(c, 12), ema(c, 26))]
    sig = ema(macd, 9)
    am.plot(range(26, n), macd[26:], color="#3b63f0", lw=1)
    am.plot(range(26, n), sig[26:], color="#f08c00", lw=1)
    am.bar(range(26, n), [a - b for a, b in zip(macd[26:], sig[26:])], color="#9aa5b1", width=.7)
    am.axhline(0, color="grey", lw=.7)
    for a, name in ((av, "volume, thousands (pale = guess from one exchange)"), (ar, "RSI 14"), (am, "MACD 12, 26, 9")):
        a.set_title(name, fontsize=8, loc="left", pad=2)
    for a in (ax, av, ar, am):
        a.yaxis.tick_right(), a.grid(alpha=.25), a.axvline(live - .5, color="grey", ls=":", lw=.8)
    T = [i for i, t in enumerate(et) if t.minute % 30 == 0]
    am.set_xticks(T)
    am.set_xticklabels([et[i].strftime("%H:%M") for i in T])
    ax.legend(fontsize=8, loc="upper left")
    ax.set_title("%s, %d minute candles, whole day, New York time: %.2f at %s (right of the dotted line: live feed)"
                 % (sym, size, c[-1], now.astimezone(ny).strftime("%H:%M")), fontsize=10)
    plt.tight_layout()
    plt.savefig(path)
    say = "%s %d min %.2f | EMA 9 %.2f, 21 %.2f | VWAP %.2f" % (sym, size, c[-1], e9[-1], e21[-1], vw[-1])
    if up:
        say += " | bands %.2f to %.2f" % (dn[-1], up[-1])
    if r[-1] is not None:
        say += " | RSI %.0f" % r[-1]
    if n > 26:
        say += " | MACD %.2f, signal %.2f" % (macd[-1], sig[-1])
    if n > 22:                                   # the last finished candle against the 20 before it
        say += " | volume %.1f times usual" % (B[-2][5] / max(1, sum(b[5] for b in B[-22:-2]) / 20))
    print(say)
    print("turns: " + " ".join("%s%s %.2f" % ("H" if k > 0 else "L", et[i].strftime("%H:%M"), p) for i, p, k in S[-8:]))


def overlays(B, unit):
    """M and W laid over the candles, best first. unit = a usual candle. Each: side (-1 M, 1 W), points
    [start, first peak, dip, second peak] as (bar, price), stage, how well the lines fit the closes (0 to 1),
    and its sell or buy level, stop and target. The fit says how much it LOOKS like one, not the odds that it pays."""
    out, n, cl = {}, len(B), B[-1][4]
    for mult in (2, 3, 5):
        S = swings(B, mult * unit)
        if not S:
            continue
        i, _, k = S[-1]
        leg = range(i, n)
        e = min(leg, key=lambda j: B[j][3]) if k > 0 else max(leg, key=lambda j: B[j][2])
        T = S + ([(e, B[e][3] if k > 0 else B[e][2], -k)] if e > i else [])
        for q in range(3, len(T)):
            (i0, p0, _), (i1, p1, k1), (i2, p2, _), (i3, p3, _) = T[q - 3:q + 1]
            s, deep = -k1, abs(p1 - p2)
            back = abs(p3 - p2) / deep if deep else 0
            if deep < 2 * unit or not .5 <= back <= 1.1 or abs(p1 - p0) < deep or not .25 <= (i3 - i2) / max(1, i2 - i1) <= 4:
                continue
            top = p1 if s * (p1 - p3) <= 0 else p3
            stop, take = top - s * .01, p2 + s * deep
            after = B[i3 + 1:]
            if any(s * ((b[3] if s > 0 else b[2]) - stop) <= 0 or s * ((b[2] if s > 0 else b[3]) - take) >= 0 for b in after):
                continue
            X = [(i0, p0), (i1, p1), (i2, p2), (i3, p3)]
            res = tot = 0
            mean = sum(b[4] for b in B[i0:i3 + 1]) / (i3 + 1 - i0)
            for (a, pa), (b, pb) in zip(X, X[1:]):
                for j in range(a, b):
                    res += (B[j][4] - pa - (pb - pa) * (j - a) / (b - a)) ** 2
                    tot += (B[j][4] - mean) ** 2
            broke = any(s * (b[4] - p2) > 0 for b in after)  # a candle closed through the dip line
            stage = "finished" if s * (cl - p2) > 0 else "over, price is back through the dip line" if broke and s * (p2 - cl) >= unit else "turned" if s * (cl - p3) >= unit else "second %s forming" % ("peak" if s < 0 else "low")
            out[(s, i1, i2)] = dict(side=s, points=X, stage=stage, fit=max(0, 1 - res / tot) if tot else 0,
                                    level=p3 + s * unit, stop=stop, take=take, dip=p2, checks=peak(B, X, s))
    return sorted(out.values(), key=lambda o: -o["points"][3][0] - 20 * o["fit"])


def start_of(B, i1, side):
    """Where the build-up to the first peak really starts (Jose: "it starts from way down here"): the lowest low since
    price was last above that peak, big red candles in between or not. Mirrored for a W."""
    hi, lo = (2, 3) if side < 0 else (3, 2)
    j = i1
    while j > 0 and -side * (B[j - 1][hi] - B[i1][hi]) <= 0:
        j -= 1
    return min(range(j, i1 + 1), key=lambda k: -side * B[k][lo])


def peak(B, X, side):
    """Jose's checks on an M (a W is the mirror), 28 Dec 2026. First peak: a clear build-up of several candles from the
    very bottom, never one candle; the buyers beat the sellers on the way up; the sellers win on the way down; enough
    volume. Second peak: momentum, so again several candles with the buyers ahead, and it gets more or less to the first
    peak. The desk's numbers, not Jose's: 4 candles; no candle over half the climb; "enough" volume = the average minute
    at least the usual (middle) minute of the hour before; "more or less" = two thirds of the drop won back.
    Returns [(name, passed, what was seen)]."""
    (i1, p1), (i2, p2), (i3, p3) = X[1:4]
    i0 = start_of(B, i1, side)
    up, dn, up2 = B[i0 + 1:i1 + 1], B[i1 + 1:i2 + 1], B[i2 + 1:i3 + 1]
    good = lambda b, s: s * (b[4] - b[1]) > 0
    vol = lambda bars, s: sum(b[5] for b in bars if good(b, s)) / 1000
    num = lambda bars, s: sum(good(b, s) for b in bars)
    mean = lambda bars: sum(b[5] for b in bars) / max(1, len(bars)) / 1000
    big = max((abs(b[4] - b[1]) for b in up), default=0) / max(.01, abs(p1 - (B[i0][3] if side < 0 else B[i0][2])))
    before = sorted(b[5] for b in B[max(0, i0 - 60):i0 + 1])
    usual, back = before[len(before) // 2] / 1000, abs(p3 - p2) / max(.01, abs(p1 - p2))
    w, a = ("green", "red") if side < 0 else ("red", "green")
    one, two = ("first peak", "second peak") if side < 0 else ("first low", "second low")
    seen = lambda bars: "%d %s to %d %s, volume %dk to %dk" % (num(bars, -side), w, num(bars, side), a, vol(bars, -side), vol(bars, side))
    ahead = lambda bars: num(bars, -side) > num(bars, side) and vol(bars, -side) > vol(bars, side)
    return [(one + " build-up", len(up) >= 4 and big <= .5, "%d candles, biggest is %d%% of it" % (len(up), 100 * big)),
            (one + " %s wins" % w, ahead(up), seen(up)),
            (one + " volume", mean(up) >= usual, "%dk a minute, usual %dk" % (mean(up), usual)),
            ("%s wins after it" % a, vol(dn, side) > vol(dn, -side), "volume %dk to %dk" % (vol(dn, side), vol(dn, -side))),
            (two + " momentum", len(up2) >= 4 and ahead(up2), "%d candles, %s" % (len(up2), seen(up2))),
            (two + " near the first", back >= 2 / 3, "won back %d%% of the move" % (100 * back))]


def merge(B, size):
    """1-minute candles into `size`-minute ones, regular hours only, from 09:30. The last one may still be forming."""
    from zoneinfo import ZoneInfo
    out = {}
    for t, o, h, lo, c, v in B:
        e = D.datetime.fromisoformat(t).replace(tzinfo=D.timezone.utc).astimezone(ZoneInfo("America/New_York"))
        m = e.hour * 60 + e.minute - 570
        if not 0 <= m < 390:
            continue
        k = (e.date(), m // size)
        if k in out:
            x = out[k]
            out[k] = (x[0], x[1], max(x[2], h), min(x[3], lo), c, x[5] + v)
        else:
            out[k] = (t, o, h, lo, c, v)
    return list(out.values())


def draw_over(path, sym="QQQ", at=None, size=1):
    from zoneinfo import ZoneInfo
    ny = ZoneInfo("America/New_York")
    now = D.datetime.now(D.timezone.utc)
    if at:
        now = now.astimezone(ny).replace(hour=int(at[:2]), minute=int(at[3:]), second=0, microsecond=0).astimezone(D.timezone.utc) - D.timedelta(seconds=1)
    B, first = candles(sym, 240 if size == 1 else 390, now)
    B = B if size == 1 else merge(B, size)
    unit = sum(b[2] - b[3] for b in B[-60:]) / len(B[-60:])
    et = [D.datetime.fromisoformat(b[0]).replace(tzinfo=D.timezone.utc).astimezone(ny) for b in B]
    fig, ax = plt.subplots(figsize=(10, 6.5), dpi=130)
    for i, (_, o, h, lo, cl, _v) in enumerate(B):
        col = "#2e8b72" if cl >= o else "#e0383e"
        ax.plot([i, i], [lo, h], color=col, lw=.8)
        ax.bar(i, max(abs(cl - o), .008), bottom=min(o, cl), color=col, width=.7)
    cl, n = B[-1][4], len(B)
    print("%s %.2f at %s, usual candle %.2f" % (sym, cl, et[-1].strftime("%H:%M"), unit))
    for o, col in zip(overlays(B, unit)[:2], ("#7b2ff7", "#0b7fab")):
        X, name = o["points"], "M" if o["side"] < 0 else "W"
        ax.plot([x[0] for x in X], [x[1] for x in X], color=col, lw=2.5, alpha=.75)
        w = max(6, X[3][0] - X[1][0])
        ax.plot([X[3][0], X[3][0] + w // 2, X[3][0] + w], [X[3][1], o["dip"], o["take"]], color=col, lw=2, ls="--", alpha=.8)
        ax.text(X[1][0], X[1][1], "%s %s\nlooks like it: %d%%\nchecks: %d of %d" % (
            name, o["stage"], 100 * o["fit"], sum(k[1] for k in o["checks"]), len(o["checks"])), color=col, fontsize=9,
                ha="center", va="bottom" if o["side"] < 0 else "top", clip_on=True)
        ax.plot([X[0][0], n + 14], [o["dip"]] * 2, color=col, lw=1.4, alpha=.6)  # the dip line, right across (Jose's drawing)
        for y, t in ((o["stop"], "stop"), (o["level"], "sell" if o["side"] < 0 else "buy"), (o["dip"], "dip" if o["side"] < 0 else "middle"), (o["take"], "target")):
            ax.plot([X[3][0], n + 14], [y, y], color=col, lw=.6, ls=":")
            ax.text(n + 14, y, "%s %.2f" % (t, y), color=col, fontsize=7, va="center")
        print("%s %s, looks like it %d%%: %s | %s %.2f stop %.2f target %.2f" % (
            name, o["stage"], 100 * o["fit"], " / ".join("%s %.2f" % (et[i].strftime("%H:%M"), p) for i, p in X[1:]),
            "sell" if o["side"] < 0 else "buy", o["level"], o["stop"], o["take"]))
        for what, ok, seen in o["checks"]:
            print("    %s: %s (%s)" % (what, "YES" if ok else "NO", seen))
    T = [i for i, t in enumerate(et) if t.minute % (15 * size) == 0]
    ax.set_xticks(T)
    ax.set_xticklabels([et[i].strftime("%H:%M") for i in T])
    ax.set_xlim(max(0, n - 140), n + 32)
    show = B[-140:]
    room = .12 * (max(b[2] for b in show) - min(b[3] for b in show))
    ax.set_ylim(min(b[3] for b in show) - room, max(b[2] for b in show) + 2 * room)
    ax.grid(alpha=.25)
    ax.set_title("%s, %d minute, New York time: %.2f at %s. Dashed = the pattern's projection, not a forecast" % (sym, size, cl, et[-1].strftime("%H:%M")), fontsize=10)
    plt.tight_layout()
    plt.savefig(path)


def found(B, size, seen):
    """One line for each M or W that is new, or has moved on a stage, since the last call (`seen` remembers them)."""
    from zoneinfo import ZoneInfo
    if len(B) < 8:
        return []
    unit = sum(b[2] - b[3] for b in B[-60:]) / len(B[-60:])
    et = [D.datetime.fromisoformat(b[0]).replace(tzinfo=D.timezone.utc).astimezone(ZoneInfo("America/New_York")).strftime("%H:%M") for b in B]
    out, cl = [], B[-1][4]
    for o in overlays(B, unit):
        X, s = o["points"], o["side"]
        if o["fit"] < .6 or abs(X[1][1] - X[2][1]) < 3 * unit or len(B) - X[3][0] > 30:
            continue
        k = (size, s, et[X[1][0]], et[X[2][0]])
        risk, gain = s * (cl - o["stop"]), s * (o["take"] - cl)
        step = ("second", "turned", "finish", "over, ").index(o["stage"][:6]) + 1
        if step <= seen.get(k, 0) or risk < unit / 2:  # each stage once; not while the push is still at its stop
            continue
        seen[k] = step
        out.append("PATTERN %s on %d min %s, looks like it %d%%: %s | %s now: stop %.2f (%.2f away), dip line %.2f, target %.2f (%.1f times the risk)" % (
            "M" if s < 0 else "W", size, o["stage"], 100 * o["fit"], " / ".join("%s %.2f" % (et[i], p) for i, p in X[1:]),
            "sell" if s < 0 else "buy", o["stop"], risk, o["dip"], o["take"], gain / max(.01, risk))
            + " | checks %d of %d" % (sum(c[1] for c in o["checks"]), len(o["checks"]))
            + "".join(", no " + c[0] for c in o["checks"] if not c[1]))
    return out


def watch(sym="QQQ"):
    import time
    from zoneinfo import ZoneInfo
    ny, seen = ZoneInfo("America/New_York"), {}
    while True:
        now = D.datetime.now(ny)
        if now.strftime("%H:%M") >= "15:55":
            print("END of the pattern watch", flush=True)
            return
        try:
            one, _ = candles(sym, 390)
            for size in (1, 3, 5):
                for line in found(one[-260:] if size == 1 else merge(one, size), size, seen):
                    print("%s %s, %s %.2f" % (now.strftime("%H:%M:%S"), line, sym, one[-1][4]), flush=True)
        except Exception as e:
            print("Error: %s" % repr(e)[:150], flush=True)
            time.sleep(60)
        time.sleep(45)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "watch":
        watch(*a[1:2])
        sys.exit()
    if "over" in a:
        i = a.index("over")
        more = a[i + 1:]
        draw_over(a[0], (a[1:i] or ["QQQ"])[0], next((x for x in more if ":" in x), None), next((int(x) for x in more if x.isdigit()), 1))
        sys.exit()
    if "all" in a:
        i = a.index("all")
        draw_all(a[0], (a[1:i] or ["QQQ"])[0], next((int(x) for x in a[i + 1:] if x.isdigit()), 1))
        sys.exit()
    if a[-1] == "day":
        draw_day(a[0], *a[1:-1])
        sys.exit()
    draw(a[0], *(a[1:2] or ["QQQ"]), *[int(x) for x in a[2:3]])
