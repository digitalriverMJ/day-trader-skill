"""AI4's chart: one picture for looking, calling and trading. It draws and measures; it gives no opinion.

  python3 ai4/chart.py [QQQ|TQQQ]      draws the picture. I open it with Read before I see a single number
  python3 ai4/chart.py numbers         then the facts and the turns of that same look

One picture: the whole day in 5 minute candles across the top, below it the whole day in 1 minute, then 3 and 1 minute candles, with VWAP, EMA 9 and 21, Bollinger bands and volume.
The black line joins the turns in the price; its last, dotted piece is still growing. The red lines are mine (eyes.py line). Then a numbered list of facts from the same candles, each with its time. Right of the dotted line the prices are the free live feed (one exchange); left of it, the
whole market. The picture is saved in the record with its time and fingerprint: a call needs one under 5 minutes old."""
import datetime as D
import hashlib
import os
import sys
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "trader-desk")]
import record  # noqa: E402

NY = ZoneInfo("America/New_York")
SYMBOLS = ("QQQ", "TQQQ")
HOLES = 3
EARLY = 6                                                  # minutes after the open until the first picture (the set-up must stand before 09:50: the owner and our partner, 30 Dec 2026)


def local(b):
    return D.datetime.fromisoformat(b[0]).replace(tzinfo=D.timezone.utc).astimezone(NY)


def day(sym, now=None):
    """This day's one-minute candles from 09:30, and the first minute that is live feed."""
    import live_chart as L
    now = now or D.datetime.now(D.timezone.utc)
    d = record.day(now)                                    # after midnight still the day before
    start = D.datetime(d.year, d.month, d.day, 9, 30, tzinfo=NY)
    if now < start + D.timedelta(minutes=EARLY):           # until 09:46 every candle is one exchange's: good enough to read and to plan, and no order goes out before 09:50
        raise SystemExit("No picture before 09:%d: there is nothing to see yet." % (30 + EARLY))
    B, first = L.candles(sym, int((now - start) / L.MIN) + 1, now)
    B = [b for b in B if start <= local(b) < start + D.timedelta(minutes=390)]
    if not B:
        raise SystemExit("No candles for today: is the market open?")
    late = [b for b in B if b[0] >= first]                 # the live end: one exchange, it may skip a minute
    return whole(sym, d.isoformat(), [b for b in B if b[0] < first], min(389, int((now - start) / L.MIN) - 17)) + late, first


def close_of(date):
    """Minutes from 09:30 to that day's close, by the broker's calendar: 390, or 210 on a short day."""
    from gate import api
    C = api("GET", "/calendar?start=%s&end=%s" % (date, date)) or []
    h, m = C[0]["close"].split(":") if C and C[0]["date"] == date else ("9", "30")
    return int(h) * 60 + int(m) - 570


def whole(sym, date, B, last):
    """The candles, or a stop when minutes are missing up to minute `last`. Too few prices look like a quiet day, so nobody would notice.
    The market does pause now and then: up to HOLES single minutes may be missing."""
    at = lambda b: local(b).hour * 60 + local(b).minute - 570
    gone = lambda end: sorted(set(range(end + 1)) - {at(b) for b in B})
    if B and len(gone(last)) > HOLES:
        end = close_of(date)                               # a short day has nearly no prices after its close
        B, G = [b for b in B if at(b) < end], gone(min(last, end - 1))
        if len(G) > HOLES:
            raise SystemExit("NOT NOW: the prices of %s for %s have holes: %d minutes are missing, the first at %02d:%02d. Tell my manager." % (
                sym, date, len(G), *divmod(G[0] + 570, 60)))
    return B


def measures(M, size):
    """Candles of `size` minutes with VWAP, EMA 9 and 21 and bands. Averages start at 09:30."""
    import live_chart as L
    pv = vv = 0
    vwap = {}
    for b in M:
        pv, vv = pv + (b[2] + b[3] + b[4]) / 3 * b[5], vv + b[5]
        vwap[(local(b).hour * 60 + local(b).minute - 570) // size] = pv / vv if vv else b[4]
    B = L.merge(M, size)
    c = [b[4] for b in B]
    band = []
    for i in range(len(c)):
        w = c[max(0, i - 19):i + 1]
        m = sum(w) / len(w)
        s = (sum((x - m) ** 2 for x in w) / len(w)) ** .5
        band.append((m - 2 * s, m + 2 * s) if len(w) == 20 else None)
    return dict(B=B, vwap=[vwap[k] for k in sorted(vwap)], e9=L.ema(c, 9), e21=L.ema(c, 21), band=band, rsi=L.rsi(c))


def macd(c):
    """MACD 12, 26 and its signal line of 9, one value a candle. None until the 35th candle: 26 for the slow average, 9 for the signal."""
    import live_chart as L
    x = [a - b for a, b in zip(L.ema(c, 12), L.ema(c, 26))]
    real = lambda v: [None] * min(34, len(v)) + v[34:]
    return real(x), real(L.ema(x, 9))


def usual(B):
    """The scale of a volume bar: the average of its last 20 candles, of fewer while the day is young. One program for the live chart and for the replay."""
    return [sum(b[5] for b in B[max(0, i - 19):i + 1]) / min(i + 1, 20) for i in range(len(B))]


WARM = dict(vwap=0, e9=8, e21=20)                          # an average is drawn when it has its candles: EMA 9 from the 9th, EMA 21 from the 21st (our partner, 30 Dec 2026)


def edge(price, low, high):
    """(where a price is written, its arrow): a price outside the panel stands at the edge with an arrow. Never left out, never cut."""
    return (low, " \u2193") if price < low else (high, " \u2191") if price > high else (price, "")


def under(ax, m, X, what, dark=False):
    """One panel below the candles: "RSI" or "MACD". Nothing is drawn before the numbers are real: RSI from the 15th candle, MACD from the 35th."""
    line, slow, up, down, grey = ("#7fd6ff", "#f2b632", "#5fd3a6", "#ff8a80", "#b9cbe3") if dark else ("#3b63f0", "#f08c00", "#2e8b72", "#e0383e", "#777777")
    if what == "RSI":
        [ax.axhline(q, color=grey, lw=.8, ls=":" if q == 50 else "--") for q in (70, 50, 30)]
        Y = [i for i in X if m["rsi"][i] is not None]
        ax.plot(Y, [m["rsi"][i] for i in Y], color=line, lw=1.4, gid="rsi")
        ax.set_ylim(5, 95), ax.set_yticks([30, 50, 70])
    else:
        a, b = macd([x[4] for x in m["B"]])
        Y = [i for i in X if a[i] is not None]
        ax.axhline(0, color=grey, lw=.8)
        ax.bar(Y, [a[i] - b[i] for i in Y], color=[up if a[i] >= b[i] else down for i in Y], width=.7, alpha=.6)
        ax.plot(Y, [a[i] for i in Y], color=line, lw=1.4, gid="macd"), ax.plot(Y, [b[i] for i in Y], color=slow, lw=1.2)
        if not Y:
            ax.set_ylim(-1, 1), ax.set_yticks([0])
    ax.text(.004, .92, "RSI 14, from the 15th candle; 70, 50, 30" if what == "RSI" else "MACD 12, 26 and its signal 9 (orange), from the 35th candle", transform=ax.transAxes, fontsize=8, va="top", color="white" if dark else "black", zorder=8)


TAUGHT = dict(vwap=9, e9=9, e21=9, band=10)                 # the lesson that teaches each line. A practice chart before it has candles and volume only (the owner, 30 Dec 2026)


def opened(look):
    """The lock writes a line each time I open a picture with Read."""
    return any(r["picture"] == look["picture"] for r in record.read("views"))


def shut(sym, why):
    """The gate of the picture refuses, and never silently: one line with the time, what was refused and why (our partner, 30 Dec 2026)."""
    what = " ".join([os.path.basename(sys.argv[0])] + sys.argv[1:4])[:80]
    try:
        record.add("refused", gate="picture", symbol=sym, what=what, why=why)
    except (Exception, SystemExit) as e:                   # a line that can't be written never opens the gate
        print("the refusal could not be noted (%s)" % type(e).__name__)
    raise SystemExit("REFUSED: " + why)


def fresh(sym):
    """My last look at sym, or a stop: missing, over 5 minutes old, not opened, or not the picture that was drawn."""
    seen = [r for r in record.read("looks") if r["symbol"] == sym]
    if not seen or D.datetime.now(D.timezone.utc) - D.datetime.fromisoformat(seen[-1]["t"]) > D.timedelta(minutes=5):
        shut(sym, "look first. The last picture of %s is missing or over 5 minutes old." % sym)
    if not opened(seen[-1]):
        shut(sym, "I have not opened the picture of look %d. The chart first, then the numbers: Read %s" % (seen[-1]["n"], os.path.join(record.FOLDER, "pictures", seen[-1]["picture"])))
    try:
        same = hashlib.sha256(open(os.path.join(record.FOLDER, "pictures", seen[-1]["picture"]), "rb").read()).hexdigest()
    except OSError:
        same = None
    if same != seen[-1]["fingerprint"]:
        shut(sym, "the picture is not the one that was drawn.")
    return seen[-1]


def picture(path, sym, M, first, lesson=99, line=(), marks=(), own=()):
    import live_chart as L
    plt = L.plt
    fig = plt.figure(figsize=(16, 14.5 if lesson >= 99 else 13), dpi=100)
    old = sym.startswith("OLD") and lesson >= 99           # a day that is over is never drawn like a live one
    more = lesson >= 99                                    # RSI and MACD as lines under the 5 minute candles (the owner, 30 Dec 2026); older lessons keep their picture
    grid = fig.add_gridspec(7 if more else 4, 3, height_ratios=(6, 1, .9, 1, .2, 5, 1) if more else (6, 1, 5, 1), hspace=.2, wspace=.16)
    for k, (size, last, name) in enumerate(((5, 78, "5 minutes, whole day"), (1, 390, "whole day, 1 minute"),
                                            (3, 60, "3 minutes, last 3 hours"), (1, 90, "1 minute, last 90 minutes"))):
        row, col_ = (0, slice(None)) if not k else (5 if more else 2, k - 1)          # the 5 minute candles are the ones the lessons read: they get the width
        m = measures(M, size)
        cut = max(0, len(m["B"]) - last)
        ax = fig.add_subplot(grid[row, col_])
        av = fig.add_subplot(grid[row + 1, col_], sharex=ax)
        B = m["B"]
        for i in range(cut, len(B)):
            _, o, h, lo, c, v = B[i]
            col = "#2e8b72" if c >= o else "#e0383e"
            ax.plot([i, i], [lo, h], color=col, lw=.8)
            ax.bar(i, max(abs(c - o), .008), bottom=min(o, c), color=col, width=.7)
            av.bar(i, v / 1000, color=col, width=.7, alpha=.35 if B[i][0] >= first else .9)
        X = range(cut, len(B))
        for key, col, lab in (("vwap", "#8b2fc9", "VWAP"), ("e9", "#f08c00", "EMA 9"), ("e21", "#3b63f0", "EMA 21")):
            if lesson < TAUGHT[key]:
                continue
            Z = [i for i in X if i >= (WARM[key] if more else 0)]
            ax.plot(Z, [m[key][i] for i in Z], color=col, lw=1, label=lab, gid=key)
        if more:                                           # the live chart had no scale for its volume, the replay had one
            av.plot(X, [v / 1000 for v in usual(B)[cut:]], color="#f08c00", lw=1.2, gid="usual")
        Y = [i for i in X if m["band"][i] and lesson >= TAUGHT["band"]]
        ax.fill_between(Y, [m["band"][i][0] for i in Y], [m["band"][i][1] for i in Y], color="#dcebfb", alpha=.6, zorder=0)
        spot = {(local(b).hour * 60 + local(b).minute) // size: i for i, b in enumerate(B)}
        L_ = [(spot.get(m // size), p) for m, p in line]
        L_ = [(i, p) for i, p in L_ if i is not None and i >= cut]
        ax.plot([i for i, _ in L_[:-1]], [p for _, p in L_[:-1]], color="black", lw=1.6, marker="o", ms=4, alpha=.75, zorder=5)
        ax.plot([i for i, _ in L_[-2:]], [p for _, p in L_[-2:]], color="black", lw=1.4, ls=":", alpha=.75, zorder=5)
        lo_, hi_ = min(b[3] for b in B[cut:]), max(b[2] for b in B[cut:])
        far = []
        for text, p in marks:
            if lo_ - (hi_ - lo_) * .1 <= p <= hi_ + (hi_ - lo_) * .1:
                ax.axhline(p, color="#0b7fab" if text.startswith("go") else "#555555", ls="--", lw=1)
                ax.text(cut, p, text, fontsize=8, va="bottom")
            elif more and text.startswith("go"):
                far.append((text, p))
        for up in (True, False):                           # a go price outside the candles is written at the edge
            F = [(t, p) for t, p in far if (p > hi_) == up]
            if F:
                q, arrow = edge(F[0][1], lo_ - (hi_ - lo_) * .05, hi_ + (hi_ - lo_) * .05)
                ax.text(cut, q, "   ".join("%s %.2f%s" % (t, p, arrow) for t, p in F), fontsize=8, va="top" if up else "bottom", color="#0b7fab", weight="bold", gid="far")
        for r in own:                                      # AI4's own lines, from their first point to the right edge
            x = [(i, r["p1"] + r["rise"] * (m * size - r["m1"])) for m, i in spot.items() if i >= cut and m * size >= r["m1"] - size + 1]
            ax.plot([i for i, _ in x], [p for _, p in x], color="#c2185b", lw=1.8, zorder=6)
            if x:
                ax.text(x[0][0], x[0][1], "my line %d" % r["n"], fontsize=8, color="#c2185b", va="top")
        live = next((i for i in X if B[i][0] >= first), None)
        if live is not None:
            ax.axvline(live - .5, color="grey", ls=":", lw=1)
        T = [i for i in X if local(B[i]).minute % (15 if last in (78, 90) else 60 if last == 390 else 30) == 0]
        av.set_xticks(T)
        av.set_xticklabels([local(B[i]).strftime("%H:%M") for i in T], fontsize=9 if not k else 7, rotation=45 if k else 0)
        ax.tick_params(labelbottom=False)
        low = []
        if more and not k:
            low = [fig.add_subplot(grid[2 + i, col_], sharex=ax) for i in (0, 1)]
            under(low[0], m, X, "RSI"), under(low[1], m, X, "MACD")
            av.tick_params(labelbottom=False), low[0].tick_params(labelbottom=False)
            low[1].set_xticks(T, [local(B[i]).strftime("%H:%M") for i in T], fontsize=9)
        if old:                                            # in every panel, and in the big ones side by side: any piece cut out of the picture still says it
            for a in (ax, av, *low):
                for x in (.17, .5, .83) if not k else (.5,):
                    a.text(x, .5, "OLD DAY", transform=a.transAxes, fontsize=(44 if a is ax else 20) if not k else 34 if a is ax else 15, weight="bold", color="#b8860b", alpha=.28, ha="center", va="center", zorder=1, gid="old")
        for a in (ax, av, *low):
            a.yaxis.tick_right(), a.grid(alpha=.25)
        ax.yaxis.set_major_locator(plt.MaxNLocator(18 if not k else 12))
        ax.tick_params(axis="y", labelsize=10 if not k else 8)
        ax.set_title(name, fontsize=10, loc="left")
        if not k and ax.get_legend_handles_labels()[0]:
            ax.legend(fontsize=8, loc="best")
    fig.suptitle("OLD DAY, NOT LIVE. %.2f at %s of that day" % (M[-1][4], local(M[-1]).strftime("%H:%M")) if old else "%s %.2f at %s New York. Right of the dotted line: live, one exchange, last candle still forming"
                 % (sym, M[-1][4], local(M[-1]).strftime("%a %d %b %H:%M")), fontsize=12, y=.92)
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)


def helpers():
    """The two programs that run beside me. The guard starts itself; the alarm must wake me, so only I can start it."""
    import time
    import gate
    try:
        if gate.save.role() != "ai4" or gate.minutes_left() is None:
            return
        if not gate.watched():
            print("THE GUARD IS OFF AND DOES NOT START. Tell my manager now")
        p = record.hold_path("alarm")
        if not os.path.exists(p) or time.time() - os.path.getmtime(p) > 120:
            print("MY ALARM IS OFF. Start it now, in the background: python3 ai4/switch.py on")
    except (Exception, SystemExit) as e:                   # a helper never stops a look
        print("the helpers could not be asked (%s)" % type(e).__name__)


def look(sym="QQQ"):
    if sym not in SYMBOLS:
        raise SystemExit("QQQ and TQQQ only.")
    record.connected()
    M, first = day(sym)
    folder = os.path.join(record.FOLDER, "pictures")
    os.makedirs(folder, exist_ok=True)
    name = "%s_%s.png" % (sym, D.datetime.now(NY).strftime("%Y-%m-%d_%H%M%S"))
    path = os.path.join(folder, name)
    import eyes
    T = eyes.turns(sym, M)
    line = [(m, p) for _, _, p, m in T.all]
    line += [(T.low if T.way < 0 else T.top), (local(M[-1]).hour * 60 + local(M[-1]).minute, M[-1][4])] if line else []
    marks = [("%s %d" % (k, s.r["n"]), s.r[k]) for s in eyes.states(sym, M) if s.now != "dead" and not eyes.answered(s.r["n"]) for k in ("go", "dead")]
    try:
        y = eyes.before(sym)
        marks += [("yesterday's %s" % k, y[k]) for k in ("high", "low", "close")]
    except (RuntimeError, OSError, ValueError, KeyError, IndexError):
        print("yesterday's prices don't come: they are missing in the picture")
    same = {}                                              # two words at one price stand beside each other, not on top
    for text, p in marks:
        same.setdefault(round(p, 2), []).append(text)
    picture(path, sym, M, first, 99, line, [(", ".join(v), p) for p, v in same.items()], eyes.lines(sym, M))
    print_ = hashlib.sha256(open(path, "rb").read()).hexdigest()
    from facts import panel
    F, hour = panel(sym, M)
    r = record.add("looks", symbol=sym, picture=name, fingerprint=print_, price=M[-1][4], facts=F, hour=hour, turns=len(T.all), line=[[k, round(p, 2), eyes.clock(m)] for _, k, p, m in T.all])
    print("look %d: %s" % (r["n"], path))
    helpers()
    print("Open it with Read now. What do I see? Then: python3 ai4/chart.py numbers")


def numbers():
    """The list beside the picture, only after the picture was opened."""
    R = record.read("looks")
    if not R:
        raise SystemExit("REFUSED: no look yet.")
    r = fresh(R[-1]["symbol"])
    print("look %d, %s" % (r["n"], r["symbol"]))
    print("\n".join("%d  %s" % x for x in enumerate(r["facts"], 1)))
    print("turns: " + ("; ".join("%s %.2f at %s" % tuple(x) for x in r["line"][-8:]) or "none yet"))
    import eyes
    try:
        print("\n".join(eyes.prices(r["symbol"], day(r["symbol"])[0])))
    except (RuntimeError, OSError, ValueError, KeyError, IndexError):
        pass
    import loop
    print("trend or not, from the turns: " + loop.steps(r["line"] and [(None, x[0], x[1]) for x in r["line"]])["words"])
    print("The candles right of the dotted line can still change, their volume most of all: it is a guess from one exchange. I decide on finished candles and on the live price")


if __name__ == "__main__":
    numbers() if sys.argv[1:] == ["numbers"] else look(*sys.argv[1:2])
