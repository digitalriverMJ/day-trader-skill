"""AI4's chart: one picture for looking, calling and trading. It draws and measures; it gives no opinion.

  python3 ai4/chart.py [QQQ|TQQQ]

One picture: the whole day, then 5, 3 and 1 minute candles, with VWAP, EMA 9 and 21, Bollinger bands and volume.
Then the same in numbers. Right of the dotted line the prices are the free live feed (one exchange); left of it, the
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


def local(b):
    return D.datetime.fromisoformat(b[0]).replace(tzinfo=D.timezone.utc).astimezone(NY)


def day(sym, now=None):
    """This day's one-minute candles from 09:30, and the first minute that is live feed."""
    import live_chart as L
    now = now or D.datetime.now(D.timezone.utc)
    start = now.astimezone(NY).replace(hour=9, minute=30, second=0, microsecond=0)
    if now < start + D.timedelta(minutes=20):
        raise SystemExit("No picture before 09:50: the whole market's prices come 16 minutes late.")
    B, first = L.candles(sym, int((now - start) / L.MIN) + 1, now)
    B = [b for b in B if start <= local(b) < start + D.timedelta(minutes=390)]
    if not B:
        raise SystemExit("No candles for today: is the market open?")
    return B, first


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


def picture(path, sym, M, first):
    import live_chart as L
    plt = L.plt
    fig = plt.figure(figsize=(16, 13), dpi=100)
    grid = fig.add_gridspec(4, 2, height_ratios=(5, 1, 5, 1), hspace=.22, wspace=.1)
    for k, (size, last, name) in enumerate(((1, 390, "whole day, 1 minute"), (5, 78, "5 minutes, whole day"),
                                            (3, 60, "3 minutes, last 3 hours"), (1, 90, "1 minute, last 90 minutes"))):
        m = measures(M, size)
        cut = max(0, len(m["B"]) - last)
        ax = fig.add_subplot(grid[k // 2 * 2, k % 2])
        av = fig.add_subplot(grid[k // 2 * 2 + 1, k % 2], sharex=ax)
        B = m["B"]
        for i in range(cut, len(B)):
            _, o, h, lo, c, v = B[i]
            col = "#2e8b72" if c >= o else "#e0383e"
            ax.plot([i, i], [lo, h], color=col, lw=.8)
            ax.bar(i, max(abs(c - o), .008), bottom=min(o, c), color=col, width=.7)
            av.bar(i, v / 1000, color=col, width=.7, alpha=.35 if B[i][0] >= first else .9)
        X = range(cut, len(B))
        for key, col, lab in (("vwap", "#8b2fc9", "VWAP"), ("e9", "#f08c00", "EMA 9"), ("e21", "#3b63f0", "EMA 21")):
            ax.plot(X, m[key][cut:], color=col, lw=1, label=lab)
        Y = [i for i in X if m["band"][i]]
        ax.fill_between(Y, [m["band"][i][0] for i in Y], [m["band"][i][1] for i in Y], color="#dcebfb", alpha=.6, zorder=0)
        live = next((i for i in X if B[i][0] >= first), None)
        if live is not None:
            ax.axvline(live - .5, color="grey", ls=":", lw=1)
        T = [i for i in X if local(B[i]).minute % (15 if last == 90 else 30) == 0]
        av.set_xticks(T)
        av.set_xticklabels([local(B[i]).strftime("%H:%M") for i in T], fontsize=7, rotation=45)
        ax.tick_params(labelbottom=False)
        for a in (ax, av):
            a.yaxis.tick_right(), a.grid(alpha=.25)
        ax.set_title(name, fontsize=10, loc="left")
        if not k:
            ax.legend(fontsize=8, loc="best")
    fig.suptitle("%s %.2f at %s New York. Right of the dotted line: live, one exchange, last candle still forming"
                 % (sym, M[-1][4], local(M[-1]).strftime("%a %d %b %H:%M")), fontsize=12, y=.92)
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)


def numbers(sym, M):
    out = ["%s %.2f | day open %.2f, high %.2f, low %.2f" % (sym, M[-1][4], M[0][1], max(b[2] for b in M), min(b[3] for b in M))]
    for size in (5, 3, 1):
        m = measures(M, size)
        s = "%d min: EMA 9 %.2f, EMA 21 %.2f, VWAP %.2f" % (size, m["e9"][-1], m["e21"][-1], m["vwap"][-1])
        s += ", bands %.2f to %.2f" % m["band"][-1] if m["band"][-1] else ", bands not ready"
        s += ", RSI %.0f" % m["rsi"][-1] if m["rsi"][-1] is not None else ", RSI not ready"
        out.append(s)
    return out


def look(sym="QQQ"):
    if sym not in SYMBOLS:
        raise SystemExit("QQQ and TQQQ only.")
    M, first = day(sym)
    folder = os.path.join(record.FOLDER, "pictures")
    os.makedirs(folder, exist_ok=True)
    name = "%s_%s.png" % (sym, D.datetime.now(NY).strftime("%Y-%m-%d_%H%M%S"))
    path = os.path.join(folder, name)
    picture(path, sym, M, first)
    print_ = hashlib.sha256(open(path, "rb").read()).hexdigest()
    n = numbers(sym, M)
    r = record.add("looks", symbol=sym, picture=name, fingerprint=print_, price=M[-1][4], numbers=n)
    print("look %d: %s" % (r["n"], path))
    print("\n".join(n))


if __name__ == "__main__":
    look(*sys.argv[1:2])
