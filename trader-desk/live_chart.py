"""Draw the live QQQ one-minute chart as a picture, so a window can LOOK at it (Jose, 28 Dec 2026:
"I need every window looking at live charts"). Read only: it places no order and changes no card.

  python3 live_chart.py OUT.png [SYMBOL] [MINUTES]

Candles: the whole market's up to 16 minutes ago (feed=sip). After that the free live feed (one exchange):
its trades, with each minute's close taken from the last bid and ask, because its trades alone are too few.
About 20 small requests a picture. Needs matplotlib (use a separate venv, never the runner's own Python).
"""
import datetime as D
import json
import os
import sys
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
    while t <= now:
        k, last = t.strftime("%Y-%m-%dT%H:%M"), out[-1][4]
        qs = get(sym, "quotes", feed="iex", start=z(t), end=z(min(now, t + MIN)), sort="desc", limit=20)
        m = [(x["ap"] + x["bp"]) / 2 for x in qs if x["bp"] > 0 and 0 < x["ap"] - x["bp"] < .15]
        b = thin.get(k)
        c = m[0] if m else b["c"] if b else last
        v = [last, c] + ([b["h"], b["l"]] if b else [])
        out.append((k, last, max(v), min(v), c, b["v"] * up if b else 0))
        t += MIN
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


if __name__ == "__main__":
    a = sys.argv[1:]
    draw(a[0], *(a[1:2] or ["QQQ"]), *[int(x) for x in a[2:3]])
