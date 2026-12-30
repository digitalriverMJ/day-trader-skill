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
    fig = plt.figure(figsize=(16, 13), dpi=100)
    grid = fig.add_gridspec(4, 3, height_ratios=(6, 1, 5, 1), hspace=.2, wspace=.16)
    for k, (size, last, name) in enumerate(((5, 78, "5 minutes, whole day"), (1, 390, "whole day, 1 minute"),
                                            (3, 60, "3 minutes, last 3 hours"), (1, 90, "1 minute, last 90 minutes"))):
        row, col_ = (0, slice(None)) if not k else (2, k - 1)          # the 5 minute candles are the ones the lessons read: they get the width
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
            ax.plot(X, m[key][cut:], color=col, lw=1, label=lab)
        Y = [i for i in X if m["band"][i] and lesson >= TAUGHT["band"]]
        ax.fill_between(Y, [m["band"][i][0] for i in Y], [m["band"][i][1] for i in Y], color="#dcebfb", alpha=.6, zorder=0)
        spot = {(local(b).hour * 60 + local(b).minute) // size: i for i, b in enumerate(B)}
        L_ = [(spot.get(m // size), p) for m, p in line]
        L_ = [(i, p) for i, p in L_ if i is not None and i >= cut]
        ax.plot([i for i, _ in L_[:-1]], [p for _, p in L_[:-1]], color="black", lw=1.6, marker="o", ms=4, alpha=.75, zorder=5)
        ax.plot([i for i, _ in L_[-2:]], [p for _, p in L_[-2:]], color="black", lw=1.4, ls=":", alpha=.75, zorder=5)
        lo_, hi_ = min(b[3] for b in B[cut:]), max(b[2] for b in B[cut:])
        for text, p in marks:
            if lo_ - (hi_ - lo_) * .1 <= p <= hi_ + (hi_ - lo_) * .1:
                ax.axhline(p, color="#0b7fab" if text.startswith("go") else "#555555", ls="--", lw=1)
                ax.text(cut, p, text, fontsize=8, va="bottom")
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
        for a in (ax, av):
            a.yaxis.tick_right(), a.grid(alpha=.25)
        ax.yaxis.set_major_locator(plt.MaxNLocator(18 if not k else 12))
        ax.tick_params(axis="y", labelsize=10 if not k else 8)
        ax.set_title(name, fontsize=10, loc="left")
        if not k and ax.get_legend_handles_labels()[0]:
            ax.legend(fontsize=8, loc="best")
    fig.suptitle("%s %.2f at %s New York. Right of the dotted line: live, one exchange, last candle still forming"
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
            print("MY ALARM IS OFF. Start it now, in the background: python3 ai4/eyes.py alarm")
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
