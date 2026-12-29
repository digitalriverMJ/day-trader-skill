"""Are the prices the tests run on the prices AI4 would trade on? (Instinct, 29 Dec 2026)
Stored file against the broker's own whole-market bars, and one exchange (the live part of the picture) against them.
Read only. A gap is in percent of the price and is held against the smallest stop, 0.30%.   python3 ai4/check/prices.py"""
import datetime as D
import json
import os
import random
import statistics as S
import sys
import urllib.parse as P
import urllib.request as U

sys.path.insert(0, "ai4")
import tests as T  # noqa: E402

H = {"APCA-API-KEY-ID": os.environ.get("APCA_API_KEY_ID", "placeholder"), "APCA-API-SECRET-KEY": os.environ.get("APCA_API_SECRET_KEY", "placeholder")}


def bars(day, feed):
    q = dict(timeframe="1Min", limit=1000, feed=feed, adjustment="raw", start=day.isoformat() + "T13:30:00Z", end=day.isoformat() + "T21:00:00Z")
    r = U.Request("https://data.alpaca.markets/v2/stocks/%s/bars?%s" % (T.SYMBOL, P.urlencode(q)), headers=H)
    out = {}
    for b in json.load(U.urlopen(r, timeout=20)).get("bars") or []:
        t = D.datetime.fromisoformat(b["t"].replace("Z", "+00:00")).astimezone(T.ZoneInfo("America/New_York"))
        if 570 <= t.hour * 60 + t.minute < 960:
            out[t.hour * 60 + t.minute - 570] = (b["o"], b["h"], b["l"], b["c"])
    return out


def main():
    ny, stored = T.ZoneInfo("America/New_York"), {}
    for y in sorted({y for y, _, _ in T.PRACTICE}):
        for b in json.load(open(os.path.join(T.PRICES, "%s-1min-%d.json" % (T.SYMBOL, y)))):
            t = D.datetime.fromtimestamp(b[0], ny)
            if t.date() < T.BLIND and 570 <= t.hour * 60 + t.minute < 960:         # the hidden half year stays closed
                stored.setdefault(t.date(), {})[t.hour * 60 + t.minute - 570] = tuple(b[1:5])
    floor, seen = T.FLOOR[T.SYMBOL], dict(file=[], one=[])
    pick = random.Random(29)
    for y in sorted({d.year for d in stored}):
        for d in sorted(pick.sample([d for d in stored if d.year == y], 4)):
            whole, one = bars(d, "sip"), bars(d, "iex")
            for name, other in (("file", stored[d]), ("one", one)):
                both = sorted(set(whole) & set(other))
                g = [(max(abs(a - b) / b * 100 for a, b in zip(other[m], whole[m])), abs(other[m][3] - whole[m][3]) / whole[m][3] * 100, m) for m in both]
                seen[name] += [(x, c, d, m) for x, c, m in g]
                seen[name + " missing"] = seen.get(name + " missing", 0) + len(set(whole) ^ set(other))
    for name, what in (("file", "the stored file against the broker's whole market"), ("one", "one exchange alone against the whole market")):
        g = sorted(x[0] for x in seen[name])
        w = max(seen[name])
        print("%s: %d minutes, %d not in both" % (what, len(g), seen[name + " missing"]))
        print("   open, high, low, close: worst gap %.3f%% (%s, minute %d), middle %.4f%%, 99 in 100 under %.3f%%" % (w[0], w[2], w[3], S.median(g), g[int(.99 * len(g))]))
        print("   closing price only: worst %.3f%%" % max(x[1] for x in seen[name]), "| gaps over the smallest stop, %.2f%%: %d" % (floor, sum(x >= floor for x in g)))
    return 0 if max(seen["file"])[0] < floor else 1


if __name__ == "__main__":
    sys.exit(main())
