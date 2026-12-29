"""Chart game (Jose, 28 Dec 2026: "Build the chart game"): name the chart, get the answer at once, over and over.
Practice only: it reads old prices, places no order and touches no card, ledger or account.

  python3 chart_game.py examples DIR                12 labelled charts to study first, three of each kind, with why.txt
  python3 chart_game.py new OUT.png                 a hidden chart: is the shaded part up, down, box or choppy?
  python3 chart_game.py answer up|down|box|choppy --hi P --lo P --last P --why ".." [--out ANSWER.png]
  python3 chart_game.py new OUT.png --fake          two charts, one real day and one with its candles shuffled
  python3 chart_game.py answer 1|2 --why ".."       which one is REAL (1 is the top one)
ROUND 2 adds --hard (two more kinds, swing and unclear) and --frames (the same moment on 1, 3 and 5 minutes):
  python3 chart_game.py examples DIR --hard | --frames
  python3 chart_game.py new OUT.png --hard          then answer up|down|box|choppy|swing|unclear --hi --lo --last --why
  python3 chart_game.py new OUT.png --frames        then answer K1,K3,K5 --means together|pullback|pause|nothing --why
LEVEL 3, --change: did the trend or box hold? The shaded part is an up trend, a down trend or a box; the hour and a half after
it is shown too. The line is the last confirmed swing (up: the last low that was followed by a new high), or a box edge.
  new OUT.png --change     then answer KIND,holds|wick|broke|failed --line P --at H:MM --why
  holds never past the line    wick past it, no close past    broke closed past and still past at the end
  failed closed past, back inside at the end    --at is the first candle to CLOSE past (broke and failed only)
LEVEL 4, --day: today against yesterday (9:30 to 16:00), the hours before the open, and how much of a normal day is used.
  new OUT.png --day        then answer GAP,YESTERDAY,BEFORE --used PERCENT --hi P --lo P --why
  GAP up|down|flat: today's open against yesterday's close, flat is less than 3 usual candles. YESTERDAY and BEFORE:
  the last price is above|inside|below that range. --hi and --lo are yesterday's. --used within 15 points.
  python3 chart_game.py progress                    am I getting better? first-time charts in tens, and old misses
A missed chart comes back by itself, 8 or more charts later and about one time in four: same day, turned upside down,
other prices, so the answer can't be remembered. You are told only after answering. It is due until it is named right.
  python3 chart_game.py score                       every kind, what you mix up, and how well you read prices

The shaded part is the last 30 five-minute candles. The labels use those candles only, nothing that came later:
  usual   the middle size (high to low) of the 30 candles. A swing turns when price comes back 2.5 usual candles.
  up      swing highs and swing lows both rising by half a usual candle or more, price ended 4 usual candles
          higher or more, and near the top
  down    the mirror
  box     two swings or more in the top quarter and two in the bottom quarter, price went from edge to edge at
          least three times and ended about where it began
  choppy  a narrow mess: at most 5 usual candles from top to bottom, crossed its own middle seven times or more, ended
          in the middle, and no clean box or trend fits
  swing   7 usual candles or more from top to bottom, one long move up and one long move down (each 60% of the height
          or more), ended within a quarter of the height from its START, no box
  unclear fits none of these. --hard and --frames skip border cases: --hard's label must hold with a stricter
          and a looser turn, and no sideways chart is asked where a hair decides (a turn on the quarter line, 6 or 7
          crossings, or an end right at a limit), nor any where a usual candle read 6% off changes the answer. --hard
          prints the usual candle on the chart. --frames leaves out charts between sideways and a trend
In --frames say up, down or sideways for each chart's last 30 candles (30, 90 and 150 minutes): up or down ended 3 usual
candles or more away and 55% of the height or more, sideways 35% or less. The darker band is the same last 30 minutes
on all three. What the 1 minute means inside the 5 minute, as a picture and never as a signal:
  together the 5 minute trends and the 1 minute goes the same way    pullback the 1 minute goes against it
  pause    the 5 minute trends and the 1 minute has no direction     nothing  the 5 minute has no trend
Without --hard, charts that fit nothing are skipped, so real days are harder than this game. The label is what the chart
IS, never what comes next. --hi, --lo and --last are the shaded part's highest, lowest and last price as you read them
from the picture: your eye is checked against the real numbers. A kind you miss comes back more often.
Days are 2016 to 2020, prices times a hidden number, no day twice. One day in five is kept back for exams.
The hidden answer sits packed in sealed.bin; opening it is cheating and the score is then worth nothing.
Needs matplotlib for the pictures. Files go to trader/desk/chart_game (out of git) or CHART_GAME_DIR.
"""
import argparse
import base64
import datetime as D
import json
import os
import random
import statistics as S
import urllib.parse as P
import urllib.request as U
import zlib
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
DIR = os.environ.get("CHART_GAME_DIR") or os.path.join(HERE, "..", "trader", "desk", "chart_game")
NY = ZoneInfo("America/New_York")
KINDS = ("up", "down", "box", "choppy")
HARD = KINDS + ("swing", "unclear")
WAYS = ("up", "down", "sideways")
WHAT = ("holds", "wick", "broke", "failed")
PLACE = ("above", "inside", "below")
AFTER = 18                                              # candles shown after the shaded part in --change
MEANS = ("together", "pullback", "pause", "nothing")
N = 30                                                  # shaded candles
TURN = 2.5                                              # usual candles that make a swing
SEEN = {"2016-08-02", "2016-11-23", "2017-02-14", "2017-05-22", "2017-06-14", "2017-06-23", "2018-12-04", "2019-05-08",
        "2019-06-18", "2020-09-02", "2020-09-14"}       # practice and exam days already used


def die(msg):
    raise SystemExit(msg)


def path(name):
    return os.path.join(DIR, name)


def save(name, text):
    os.makedirs(DIR, exist_ok=True)
    with open(path(name + ".tmp"), "w") as f:
        f.write(text)
    os.replace(path(name + ".tmp"), path(name))


def rows(name="log.jsonl"):
    if not os.path.exists(path(name)):
        return []
    with open(path(name)) as f:
        return [json.loads(x) for x in f if x.strip()]


def add(name, row):
    os.makedirs(DIR, exist_ok=True)
    with open(path(name), "a") as f:
        f.write(json.dumps(row) + "\n")


def allowed(day):
    """Not a used day, not September 2018 (lesson 3's month), not one of the days kept for exams."""
    return day not in SEEN and not day.startswith("2018-09") and not for_exam(day)


def for_exam(day):
    return D.date.fromisoformat(day).toordinal() % 5 == 0


def month(y, m):
    """{day: 78 five-minute candles [o, h, l, c, v]} for one month, full sessions only. Kept on disk."""
    name = "month_%d_%02d.json" % (y, m)
    if os.path.exists(path(name)):
        with open(path(name)) as f:
            return json.load(f)
    end = D.date(y + m // 12, m % 12 + 1, 1)
    q = dict(symbols="QQQ", timeframe="5Min", limit=10000, feed="sip", adjustment="raw",
             start="%d-%02d-01T00:00:00Z" % (y, m), end=end.isoformat() + "T00:00:00Z")
    h = {"APCA-API-KEY-ID": os.environ.get("APCA_API_KEY_ID", "placeholder"),
         "APCA-API-SECRET-KEY": os.environ.get("APCA_API_SECRET_KEY", "placeholder")}
    days = {}
    while True:
        r = U.Request("https://data.alpaca.markets/v2/stocks/bars?" + P.urlencode(q), headers=h)
        got = json.load(U.urlopen(r, timeout=25))
        for b in (got.get("bars") or {}).get("QQQ", []):
            t = D.datetime.fromisoformat(b["t"].replace("Z", "+00:00")).astimezone(NY)
            if 570 <= t.hour * 60 + t.minute < 960:
                days.setdefault(t.date().isoformat(), []).append([b["o"], b["h"], b["l"], b["c"], b["v"]])
        if not got.get("next_page_token"):
            break
        q["page_token"] = got["next_page_token"]
    days = {d: v for d, v in days.items() if len(v) == 78}
    save(name, json.dumps(days))
    return days


def swings(bars, turn):
    """Swing points [(candle, price, 'H' or 'L')]; the last one is the running extreme and may still move."""
    out, side = [], 0
    hi, lo = (0, bars[0][1]), (0, bars[0][2])
    for i, b in enumerate(bars):
        if side >= 0 and b[1] > hi[1]:
            hi = (i, b[1])
        if side <= 0 and b[2] < lo[1]:
            lo = (i, b[2])
        if side >= 0 and hi[1] - b[2] >= turn and i > hi[0]:
            out.append(hi + ("H",))
            side, lo = -1, (i, b[2])
        elif side <= 0 and b[1] - lo[1] >= turn and i > lo[0]:
            out.append(lo + ("L",))
            side, hi = 1, (i, b[1])
    if side:
        out.append((hi + ("H",)) if side > 0 else (lo + ("L",)))
    return out


def label(bars, turn=TURN, stretch=1.0):
    """(kind or None, facts) for these candles alone. stretch: as if the usual candle were read that much bigger."""
    use = S.median(b[1] - b[2] for b in bars) * stretch
    top, bot = max(b[1] for b in bars), min(b[2] for b in bars)
    width, last = top - bot, bars[-1][3]
    if use <= 0 or width <= 0:
        return None, {}
    net = last - bars[0][0]
    sw = swings(bars, turn * use)
    H, L = [p for _, p, k in sw if k == "H"], [p for _, p, k in sw if k == "L"]
    closes = [b[3] for b in bars]
    mid = (top + bot) / 2
    cross = sum((a > mid) != (b > mid) for a, b in zip(closes, closes[1:]))
    edge = "".join(k for _, p, k in sw if (p >= top - width / 4 if k == "H" else p <= bot + width / 4))
    ht, lt = edge.count("H"), edge.count("L")
    trips = sum(a != b for a, b in zip(edge, edge[1:]))  # times price went from one edge to the other
    f = dict(usual=use, top=top, bottom=bot, last=last, net=net / use, width=width / use, cross=cross, top_touches=ht,
             bottom_touches=lt, swings=[list(x) for x in sw])

    def rising(x, s):
        return all((b - a) * s >= .5 * use for a, b in zip(x, x[1:]))
    for kind, s in (("up", 1), ("down", -1)):
        end = (last - bot) / width if s > 0 else (top - last) / width
        if net * s >= 4 * use and len(H) >= 2 and len(L) >= 2 and rising(H, s) and rising(L, s) and end >= .65:
            return kind, f
    if abs(net) > .35 * width:
        return None, f
    if width >= 4 * use and ht >= 2 and lt >= 2:        # edge to edge three times: one drop or a V is no box
        if trips >= 3:
            return "box", f
        if width < 7 * use:                             # tall enough can still be a swing, checked below
            return None, f
    calm = abs(net) <= 1.5 * use and width <= 5 * use and .25 <= (last - bot) / width <= .75
    if cross >= 7 and calm and trips < 2:
        return "choppy", f
    legs = [b[1] - a[1] for a, b in zip(sw, sw[1:])]
    both = legs and min(max(legs), -min(legs)) >= .6 * width
    if width >= 7 * use and both and abs(net) <= .25 * width:
        return "swing", f
    return None, f


def close_call(f):
    """True when a hair decides the kind: a turn on the quarter line, 6 or 7 crossings, or the end on a limit."""
    use, w = f["usual"], f["top"] - f["bottom"]
    lines = {"H": f["top"] - w / 4, "L": f["bottom"] + w / 4}
    end = abs(f["net"]) / f["width"]
    return (any(abs(p - lines[k]) < .15 * use for _, p, k in f["swings"]) or f["cross"] in (6, 7)
            or min(abs(end - .35), abs(end - .25)) < .03)


def sure(bars):
    """The kind if a stricter and a looser turn agree on it, and a usual candle read 6% too small or too big gives the
    same; 'unclear' if none ever fits, None for a border case."""
    k = {label(bars, t, x)[0] for t in (2, TURN, 3) for x in (.94, 1, 1.06)}   # every pair: a hair can need both
    if len(k) > 1:
        return None
    kind, f = label(bars)
    return kind if kind in ("up", "down") else None if not f or close_call(f) else kind or "unclear"


def way(bars):
    """(up, down, sideways or None for a border case, the reason): only where price ended against where it began."""
    use = S.median(b[1] - b[2] for b in bars)
    width = max(b[1] for b in bars) - min(b[2] for b in bars)
    net = bars[-1][3] - bars[0][0]
    part = abs(net) / width if width else 0
    k = "sideways" if part <= .35 else ("up" if net > 0 else "down") if part >= .55 and abs(net) >= 3 * use else None
    return k, "ended %+.1f usual candles from where it began, %.0f%% of its whole height" % (
        net / (use or 1), 100 * part)


def means(one, five):
    if five not in ("up", "down"):
        return "nothing"
    return "together" if one == five else "pullback" if one in ("up", "down") else "pause"


def why(kind, f, k=1.0):
    """The answer in plain words, prices times k."""
    H = ", ".join("%.2f" % (p * k) for _, p, s in f["swings"] if s == "H") or "none"
    L = ", ".join("%.2f" % (p * k) for _, p, s in f["swings"] if s == "L") or "none"
    say = {"up": "swing highs and swing lows both rise, and price ended near the top",
           "down": "swing highs and swing lows both fall, and price ended near the bottom",
           "box": "the top was touched %d times and the bottom %d times, and price ended about where it began"
                  % (f["top_touches"], f["bottom_touches"]),
           "swing": "price went a long way up and a long way down and ended about where it began",
           "unclear": "it fits none of the kinds; the honest answer is that you can't tell",
           "choppy": "price crossed its own middle %d times and got nowhere; no clean top and bottom" % f["cross"]}[kind]
    return ("%s: %s.\n  swing highs %s | swing lows %s\n  ended %+.1f usual candles from where it began, %.1f from top to "
            "bottom (usual candle %.2f)" % (kind.upper(), say, H, L, f["net"], f["width"], f["usual"] * k))


def find(kind, rng, used, name=lambda b: label(b)[0]):
    """A random (day, end candle, bars) whose shaded part is this kind."""
    for _ in range(25):
        days = month(rng.randrange(2016, 2021), rng.randrange(1, 13))
        spots = [(d, e) for d, v in days.items() if allowed(d) and d not in used
                 for e in range(N, 73) if name(v[e - N:e]) == kind]
        if spots:
            d, _ = rng.choice(spots)                    # the day first, so long trends don't get more weight
            e = rng.choice([e for x, e in spots if x == d])
            return d, e, days[d][:e]
    die("no %s chart found: run it again" % kind)


def minutes(day):
    """The day's 390 one-minute candles, or None if one is missing."""
    a = D.datetime.combine(D.date.fromisoformat(day), D.time(9, 30), NY).astimezone(D.timezone.utc)
    q = dict(timeframe="1Min", limit=1000, feed="sip", adjustment="raw", start=a.strftime("%Y-%m-%dT%H:%M:%SZ"),
             end=(a + D.timedelta(minutes=389)).strftime("%Y-%m-%dT%H:%M:%SZ"))
    h = {"APCA-API-KEY-ID": os.environ.get("APCA_API_KEY_ID", "placeholder"),
         "APCA-API-SECRET-KEY": os.environ.get("APCA_API_SECRET_KEY", "placeholder")}
    r = U.Request("https://data.alpaca.markets/v2/stocks/QQQ/bars?" + P.urlencode(q), headers=h)
    b = json.load(U.urlopen(r, timeout=20)).get("bars") or []
    return [[x["o"], x["h"], x["l"], x["c"], x["v"]] for x in b] if len(b) == 390 else None


def join(bars, n):
    """n one-minute candles into one."""
    return [[g[0][0], max(b[1] for b in g), min(b[2] for b in g), g[-1][3], sum(b[4] for b in g)]
            for g in (bars[i:i + n] for i in range(0, len(bars) - n + 1, n))]


def find_frames(want, rng, used):
    """(day, one-minute candles so far, [kind on 1, 3 and 5 minutes]) where the 1 minute means `want`."""
    for _ in range(40):
        days = month(rng.randrange(2016, 2021), rng.randrange(1, 13))
        ok = [d for d in days if allowed(d) and d not in used]
        rng.shuffle(ok)
        for d in ok[:6]:
            ends = [e for e in range(N, 73, 3) if (way(days[d][e - N:e])[0] in ("up", "down")) == (want != "nothing")]
            one = minutes(d) if ends else None
            if not one:
                continue
            rng.shuffle(ends)
            for e in ends:
                b = one[:e * 5]
                k = [way(join(b, n)[-N:])[0] for n in (1, 3, 5)]
                if None not in k and means(k[0], k[2]) == want:
                    return d, b, k
    die("no such chart found: run it again")


def draw_frames(out, bars, title, kinds=None):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(3, 1, figsize=(13, 13))
    for j, (a, n) in enumerate(zip(ax, (1, 3, 5))):
        b, end = join(bars, n), len(bars)
        first = max(0, len(b) - 60)
        b = b[first:]
        use = S.median(x[1] - x[2] for x in b)
        for i, x in enumerate(b):
            c = "#1a9850" if x[3] >= x[0] else "#d73027"
            a.plot([i, i], [x[2], x[1]], color=c, lw=1)
            a.bar(i, max(abs(x[3] - x[0]), use * .03), bottom=min(x[0], x[3]), color=c, width=.7)
        a.axvspan(len(b) - N - .5, len(b) - .5, color="#4575b4", alpha=.08)
        a.axvspan(len(b) - 30 / n - .5, len(b) - .5, color="#4575b4", alpha=.13)
        t = [i for i in range(len(b)) if (first + i) * n % (10 * n) == 0]
        a.set_xticks(t, ["%d:%02d" % divmod(570 + (first + i) * n, 60) for i in t])
        a.set_xlim(-1, len(b) + 1)
        a.yaxis.tick_right()
        a.locator_params(axis="y", nbins=12)
        a.grid(alpha=.3)
        a.set_title("%d minute chart%s" % (n, ": " + kinds[j].upper() if kinds else ""))
    fig.suptitle("%s  (all three end at %d:%02d)" % ((title,) + divmod(570 + end, 60)))
    fig.tight_layout()
    fig.savefig(out, dpi=100)
    plt.close(fig)


def why_frames(bars, kinds):
    out = []
    for n, kind in zip((1, 3, 5), kinds):
        out.append("%d minute  %s: %s" % (n, kind.upper(), way(join(bars, n)[-N:])[1]))
    m = means(kinds[0], kinds[2])
    return "MEANS %s\n" % m.upper() + "\n".join(out)


def lines_of(kind, bars):
    """[(price, side)]: a close past the price on that side (1 above, -1 below) ends this trend or box."""
    if kind == "box":
        return [(max(b[1] for b in bars), 1), (min(b[2] for b in bars), -1)]
    up, sw = kind == "up", label(bars)[1]["swings"]
    if not up:
        sw = [(i, -p, "L" if s == "H" else "H") for i, p, s in sw]
    line = None
    for a, b, c in zip(sw, sw[1:], sw[2:]):
        if a[2] == "H" and c[1] > a[1]:
            line = b[1]                                 # a low with a new high after it
    if line is None and len(sw) > 1 and sw[0][2] == "L":
        line = sw[0][1]
    return [] if line is None else [(line if up else -line, -1 if up else 1)]


def after_it(kind, bars, later):
    """(what, line, candle that closed past or None), or None for a border case."""
    use = S.median(b[1] - b[2] for b in bars)
    found = []
    for line, side in lines_of(kind, bars):
        far = [((b[1] if side > 0 else b[2]) - line) * side / use for b in later]
        shut = [(b[3] - line) * side / use for b in later]
        first = next((i for i, x in enumerate(shut) if x > 0), None)
        if first is None:
            if -.15 < max(far) < .15 or max(shut) > -.05:
                return None
            found.append(("wick" if max(far) > 0 else "holds", line, None, max(far)))
        elif shut[first] < .15 or abs(shut[-1]) < .25:
            return None
        else:
            found.append(("broke" if shut[-1] > 0 else "failed", line, first, max(far)))
    past = [f for f in found if f[0] != "holds"]
    if not found or len(past) > 1:
        return None
    best = past[0] if past else max(found, key=lambda f: f[3])
    return best[:3] if best[3] > -2.5 else None         # nowhere near the line is too easy


def find_change(want, rng, used):
    box = rng.random() < .4                             # boxes are easy to find near an edge, so trends go first
    months = [(y, m) for y in range(2016, 2021) for m in range(1, 13)]
    rng.shuffle(months)
    for i, ym in enumerate(months * 2):
        days, spots = month(*ym), []
        if i == len(months):
            box = not box
        for d, v in days.items():
            for e in range(N, 78 - AFTER) if allowed(d) and d not in used else ():
                kind = label(v[e - N:e])[0]
                if kind in ("up", "down", "box"):
                    x = after_it(kind, v[e - N:e], v[e:e + AFTER])
                    if x and x[0] == want:
                        spots.append((d, e, kind, x))
        if spots:
            wish = [x for x in spots if (x[2] == "box") == box]
            if not wish:
                continue
            d, e, kind, x = rng.choice(wish)
            return dict(mode="change", day=d, kind=kind, what=x[0], line=x[1], bars=days[d][:e + AFTER],
                        at=None if x[2] is None else e + x[2])
    die("no such chart found: run it again")


def clock(i):
    return "%d:%02d" % divmod(570 + 5 * i, 60)


def why_change(d):
    n = len(d["bars"]) - AFTER
    return "%s,%s. The line was %.2f%s\n  shaded part %s to %s, then an hour and a half" % (
        d["kind"].upper(), d["what"].upper(), d["line"] * d["k"],
        "" if d["at"] is None else ", first close past it on the %s candle" % clock(d["at"]), clock(n - N), clock(n))


def two_days(day):
    """(yesterday's 78 candles, today's candles before 9:30), or None if yesterday was short or data is missing."""
    d0 = D.date.fromisoformat(day)
    q = dict(timeframe="5Min", limit=10000, feed="sip", adjustment="raw",
             start=(d0 - D.timedelta(days=5)).isoformat() + "T00:00:00Z", end=day + "T14:35:00Z")
    h = {"APCA-API-KEY-ID": os.environ.get("APCA_API_KEY_ID", "placeholder"),
         "APCA-API-SECRET-KEY": os.environ.get("APCA_API_SECRET_KEY", "placeholder")}
    r = U.Request("https://data.alpaca.markets/v2/stocks/QQQ/bars?" + P.urlencode(q), headers=h)
    reg, pre = {}, []
    for b in json.load(U.urlopen(r, timeout=25)).get("bars") or []:
        t = D.datetime.fromisoformat(b["t"].replace("Z", "+00:00")).astimezone(NY)
        m, x = t.hour * 60 + t.minute, [b["o"], b["h"], b["l"], b["c"], b["v"]]
        if t.date() == d0 and 240 <= m < 570:
            pre.append(x)
        elif t.date() < d0 and 570 <= m < 960:
            reg.setdefault(t.date(), []).append(x)
    old = reg[max(reg)] if reg and allowed(max(reg).isoformat()) else []     # exam days stay unseen here too
    return (old, pre) if len(old) == 78 and len(pre) >= 20 else None


def against(old, pre, now, normal):
    """The four facts of a day so far, or None for a border case."""
    use, last = S.median(b[1] - b[2] for b in now), now[-1][3]
    gap = (now[0][0] - old[-1][3]) / use
    if 2 < abs(gap) < 4:
        return None
    f = dict(gap="flat" if abs(gap) <= 2 else "up" if gap > 0 else "down", use=use)
    for name, q in (("old", old), ("pre", pre)):
        hi, lo = max(b[1] for b in q), min(b[2] for b in q)
        if min(abs(last - hi), abs(last - lo)) < .5 * use or hi - max(max(b[0], b[3]) for b in q) > 3 * use \
                or min(min(b[0], b[3]) for b in q) - lo > 3 * use:
            return None                                 # on the line, or a lone odd print made it
        f[name], f[name + "_hi"], f[name + "_lo"] = "above" if last > hi else "below" if last < lo else "inside", hi, lo
    f["used"] = 100 * (max(b[1] for b in now) - min(b[2] for b in now)) / normal
    return f


def find_day(want, rng, used):
    for _ in range(40):
        y, m = rng.randrange(2016, 2021), rng.randrange(1, 13)
        days = month(y, m)
        full = sorted({**(month(y, m - 1) if m > 1 else month(y - 1, 12) if y > 2016 else {}), **days}.items())
        ok = [d for d in days if allowed(d) and d not in used]
        rng.shuffle(ok)
        for d in ok[:5]:
            before = [v for x, v in full if x < d][-20:]
            got = two_days(d) if len(before) >= 10 else None
            if not got:
                continue
            normal = S.mean(max(b[1] for b in v) - min(b[2] for b in v) for v in before)
            ends = list(range(8, 74))
            rng.shuffle(ends)
            for e in ends[:25]:
                f = against(got[0], got[1], days[d][:e], normal)
                if f and f["old"] == want:
                    return dict(mode="day", day=d, old=got[0], pre=got[1], bars=days[d][:e], normal=normal, facts=f)
    die("no such chart found: run it again")


def draw_day(out, d, title, lines=False):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    k, parts = d["k"], (d["old"], d["pre"], d["bars"])
    fig, (a, v) = plt.subplots(2, 1, figsize=(17, 9), gridspec_kw={"height_ratios": [4, 1]}, sharex=True)
    bars = [b for q in parts for b in scaled(q, k)]
    for i, b in enumerate(bars):
        c = "#1a9850" if b[3] >= b[0] else "#d73027"
        a.plot([i, i], [b[2], b[1]], color=c, lw=.9)
        a.bar(i, max(abs(b[3] - b[0]), d["normal"] * k * .002), bottom=min(b[0], b[3]), color=c, width=.7)
        v.bar(i, b[4], color=c, width=.7)
    n1, n2 = len(d["old"]), len(d["old"]) + len(d["pre"])
    for x in (a, v):
        x.axvspan(n1 - .5, n2 - .5, color="#888888", alpha=.15)
        x.grid(alpha=.3)
    for x, name in ((n1 / 2, "YESTERDAY"), ((n1 + n2) / 2, "BEFORE THE OPEN"), ((n2 + len(bars)) / 2, "TODAY")):
        a.text(x, .97, name, transform=a.get_xaxis_transform(), ha="center", va="top", fontweight="bold")
    t = [(i, clock(i)) for i in range(0, 78, 12)] + [(n2 + i, clock(i)) for i in range(0, len(d["bars"]), 12)]
    v.set_xticks([x[0] for x in t], [x[1] for x in t])
    v.set_yticks([])
    a.set_xlim(-1, len(bars) + 1)
    a.yaxis.tick_right()
    a.locator_params(axis="y", nbins=20)
    for name, c in (("old", "navy"), ("pre", "#777777")) if lines else ():
        for end in ("_hi", "_lo"):
            a.axhline(d["facts"][name + end] * k, color=c, lw=1, ls="--")
    a.set_title("%s   now %s, last price %.2f, a normal day is %.2f from top to bottom" % (
        title, clock(len(d["bars"])), bars[-1][3], d["normal"] * k))
    fig.tight_layout()
    fig.savefig(out, dpi=90)
    plt.close(fig)


def why_day(d):
    f, k = d["facts"], d["k"]
    return ("gap %s, %s yesterday's range, %s the range before the open, %.0f%% of a normal day used\n"
            "  yesterday %.2f to %.2f, before the open %.2f to %.2f") % (
        f["gap"].upper(), f["old"].upper(), f["pre"].upper(), f["used"], f["old_lo"] * k, f["old_hi"] * k,
        f["pre_lo"] * k, f["pre_hi"] * k)


def shuffled(bars, rng):
    """The same candles in another order: each keeps its step from the last close, so only the order is fake."""
    prev, steps = bars[0][0], []
    for b in bars:
        steps.append([x - prev for x in b[:4]])
        prev = b[3]
    rng.shuffle(steps)
    prev, out = bars[0][0], []
    for s in steps:
        out.append([prev + x for x in s] + [0])
        prev = out[-1][3]
    return out


def draw(out, panels, title, shade=True, marks=None, after=0, lines=()):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    vol = shade
    fig, ax = plt.subplots(len(panels) + vol, 1, figsize=(13, 8), squeeze=False,
                           gridspec_kw={"height_ratios": [4, 1] if vol else [1] * len(panels)})
    ax = [a[0] for a in ax]
    for n, (a, bars) in enumerate(zip(ax, panels)):
        use = S.median(b[1] - b[2] for b in bars)
        for i, b in enumerate(bars):
            c = "#1a9850" if b[3] >= b[0] else "#d73027"
            a.plot([i, i], [b[2], b[1]], color=c, lw=1)
            a.bar(i, max(abs(b[3] - b[0]), use * .03), bottom=min(b[0], b[3]), color=c, width=.7)
            if vol:
                ax[-1].bar(i, b[4], color=c, width=.7)
        a.set_xlim(-1, len(bars) + 1)
        a.grid(alpha=.3)
        a.yaxis.tick_right()
        a.locator_params(axis="y", nbins=20 if vol else 10)
        a.set_title(title if vol else "Chart %d" % (n + 1))
        if shade:
            for x in ax:
                x.axvspan(len(bars) - after - N - .5, len(bars) - after - .5, color="#4575b4", alpha=.08)
                x.axvline(len(bars) - after - N - .5, color="#4575b4", lw=1.2)       # the first of the 30 is right of it
            t = list(range(0, len(bars), 6))
            a.set_xticks(t, [])
            ax[-1].set_xlim(-1, len(bars) + 1)
            ax[-1].set_xticks(t, ["%d:%02d" % divmod(570 + 5 * i, 60) for i in t])
            ax[-1].set_yticks([])
        else:
            a.set_xticks([])
        for p in lines:
            a.axhline(p, color="navy", lw=1, ls="--")
        for i, p, s in marks or []:
            a.annotate("%s %.2f" % (s, p), (i, p), xytext=(0, 9 if s == "H" else -16), textcoords="offset points",
                       ha="center", fontsize=9, fontweight="bold", color="navy")
    fig.tight_layout()
    fig.savefig(out, dpi=100)
    plt.close(fig)


def scaled(bars, k):
    return [[x * k for x in b[:4]] + [b[4]] for b in bars]


def marks_of(f, k, off):
    return [(i + off, p * k, s) for i, p, s in f["swings"]]


def weights(log, kinds=KINDS, more=()):
    """A kind missed in its last 6 answers comes back up to four times as often; `more` counts double."""
    w = []
    for kind in kinds:
        last = [r["right"] for r in log if r.get("kind") == kind][-6:]
        w.append((2 if kind in more else 1) + 3 * (last.count(False) / len(last) if last else 0))
    return w


def used_days():
    return {r["day"] for r in rows() + rows("examples.jsonl")}


def examples_frames(folder, rng=random):
    os.makedirs(folder, exist_ok=True)
    text, used = [], used_days()
    for want in MEANS:
        for n in (1, 2):
            day, bars, kinds = find_frames(want, rng, used)
            used.add(day)
            k = rng.uniform(100, 400) / bars[0][0]
            name = "%s_%d.png" % (want, n)
            draw_frames(os.path.join(folder, name), scaled(bars, k), want.upper(), kinds)
            text.append("%s\n%s" % (name, why_frames(bars, kinds)))
            add("examples.jsonl", {"day": day, "kind": want})
    with open(os.path.join(folder, "why.txt"), "w") as f:
        f.write("\n\n".join(text) + "\n")
    print("8 examples and why.txt are in %s" % folder)


def examples_more(folder, mode, rng=random):
    os.makedirs(folder, exist_ok=True)
    text, used = [], used_days()
    for want in WHAT if mode == "change" else PLACE:
        for n in (1, 2):
            d = (find_change if mode == "change" else find_day)(want, rng, used)
            used.add(d["day"])
            d["k"] = rng.uniform(100, 400) / d["bars"][0][0]
            name = os.path.join(folder, "%s_%d.png" % (want, n))
            if mode == "change":
                draw(name, [scaled(d["bars"], d["k"])], "%s, %s" % (d["kind"].upper(), want.upper()), after=AFTER,
                     lines=[d["line"] * d["k"]])
            else:
                draw_day(name, d, want.upper(), lines=True)
            text.append("%s_%d.png\n%s" % (want, n, (why_change if mode == "change" else why_day)(d)))
            add("examples.jsonl", {"day": d["day"], "kind": want})
    with open(os.path.join(folder, "why.txt"), "w") as f:
        f.write("\n\n".join(text) + "\n")
    print("%d examples and why.txt are in %s" % (len(text), folder))


def examples(folder, rng=random, hard=False):
    os.makedirs(folder, exist_ok=True)
    text, used = [], used_days()
    for kind in HARD[4:] if hard else KINDS:
        for n in range(1, 4):
            day, e, bars = find(kind, rng, used, **({"name": sure} if hard else {}))
            used.add(day)
            k = rng.uniform(100, 400) / bars[0][0]
            _, f = label(bars[-N:])
            name = "%s_%d.png" % (kind, n)
            draw(os.path.join(folder, name), [scaled(bars, k)], "%s, example %d (the shaded part)" % (kind.upper(), n),
                 marks=marks_of(f, k, e - N))
            text.append("%s\n%s" % (name, why(kind, f, k)))
            add("examples.jsonl", {"day": day, "kind": kind})
    with open(os.path.join(folder, "why.txt"), "w") as f:
        f.write("\n\n".join(text) + "\n")
    print("%d examples and why.txt are in %s" % (len(text), folder))


def flipped(bars):
    """The same candles upside down."""
    m = max(b[1] for b in bars) + min(b[2] for b in bars)
    return [[m - b[0], m - b[2], m - b[1], m - b[3], b[4]] for b in bars]


def due(log, mode, hard=False):
    """Misses of this mode, 8 or more charts old, not named right since: [(day, kind or meaning)]."""
    key, out = "means" if mode == "frames" else "kind", {}
    for i, r in enumerate(log):
        if r["mode"] != mode:
            continue
        if r.get("again") and r["right"]:
            out.pop(r["day"], None)
        elif not r["right"] and (hard or r.get(key) in KINDS + MEANS):
            out[r["day"]] = (i, r.get("was", r[key]))
    return [(d, k) for d, (i, k) in out.items() if len(log) - i >= 8]


def bring_back(log, mode, hard, rng):
    """A missed chart again, upside down: the sealed answer, or None if none is due."""
    pool = due(log, mode, hard)
    if not pool or rng.random() > .25:
        return None
    day, was = rng.choice(pool)
    v = month(int(day[:4]), int(day[5:7])).get(day)
    if not v:
        return None
    if mode == "frames":
        one, ends = minutes(day), list(range(N, 73, 3))
        rng.shuffle(ends)
        for e in ends if one else []:
            kinds = [way(join(one[:e * 5], n)[-N:])[0] for n in (1, 3, 5)]
            if None not in kinds and means(kinds[0], kinds[2]) == was:
                b = flipped(one[:e * 5])
                kinds = [way(join(b, n)[-N:])[0] for n in (1, 3, 5)]
                return dict(mode=mode, day=day, kinds=kinds, bars=b, again=True, was=was)
        return None
    name, turned = sure if hard else lambda b: label(b)[0], {"up": "down", "down": "up"}.get(was, was)
    ends = [e for e in range(N, 73) if name(v[e - N:e]) == was and name(flipped(v[e - N:e])) == turned]
    if not ends:
        return None
    return dict(mode=mode, day=day, kind=turned, bars=flipped(v[:rng.choice(ends)]), hard=hard, again=True, was=was)


def new(out, fake=False, rng=random, hard=False, frames=False, more=None):
    if os.path.exists(path("sealed.bin")):
        die("a chart is still open: `answer` it first")
    log = rows()
    if fake:
        for _ in range(25):
            days = month(rng.randrange(2016, 2021), rng.randrange(1, 13))
            ok = [d for d in days if allowed(d) and d not in used_days()]
            if ok:
                break
        else:
            die("no day found: run `new` again")
        day = rng.choice(ok)
        k = rng.uniform(100, 400) / days[day][0][0]
        real = scaled(days[day][6:72], k)               # 10:00 to 15:30: the wild open would give it away
        pair = [real, shuffled(real, rng)]
        right = rng.choice((1, 2))
        if right == 2:
            pair.reverse()
        d = dict(mode="fake", day=day, right=right)
        draw(out, pair, "", shade=False)
        ask = "One is a real QQQ day, one is the same candles shuffled. Which is REAL? answer 1|2 --why"
    elif more:
        change = more == "change"
        keys = WHAT if change else PLACE
        w = weights([dict(r, kind=r["what"] if change else r["old"]) for r in log if r["mode"] == more], keys)
        d = (find_change if change else find_day)(rng.choices(keys, w)[0], rng, used_days())
        k = d["k"] = rng.uniform(100, 400) / d["bars"][0][0]
        if change:
            draw(out, [scaled(d["bars"], k)], "Shaded: up, down or box? Then: did it hold after that?", after=AFTER)
            ask = "LOOK at %s, then: answer KIND,holds|wick|broke|failed --line P --at H:MM --why \"..\"" % out
        else:
            draw_day(out, d, "")
            ask = "LOOK at %s, then: answer GAP,YESTERDAY,BEFORE --used PERCENT --hi P --lo P --why \"..\"" % out
    elif frames:
        d = bring_back(log, "frames", hard, rng)
        if not d:
            day, bars, kinds = find_frames(rng.choice(MEANS), rng, used_days())
            d = dict(mode="frames", day=day, kinds=kinds, bars=bars)
        bars = d["bars"]
        k = d["k"] = rng.uniform(100, 400) / bars[0][0]
        draw_frames(out, scaled(bars, k), "Name the shaded part of each chart, then what the 1 minute means")
        ask = "LOOK at %s, then: answer K1,K3,K5 --means together|pullback|pause|nothing --why \"..\"" % out
    else:
        d = bring_back(log, "name", hard, rng)
        if not d:
            w = (HARD, weights(log, HARD, ("box", "swing"))) if hard else (KINDS, weights(log))
            kind = rng.choices(*w)[0]
            day, e, bars = find(kind, rng, used_days(), **({"name": sure} if hard else {}))
            d = dict(mode="name", day=day, kind=kind, bars=bars, hard=hard)
        bars = d["bars"]
        k = d["k"] = rng.uniform(100, 400) / bars[0][0]
        use = S.median(b[1] - b[2] for b in bars[-N:]) * k
        draw(out, [scaled(bars, k)], "Name the shaded part: " + (
            ", ".join(HARD) + ".  Usual candle %.3f" % use if hard else ", ".join(KINDS)))
        ask = "LOOK at %s, then: answer %s --hi P --lo P --last P --why \"..\"" % (
            out, "|".join(HARD if hard else KINDS))
    save("sealed.bin", base64.b64encode(zlib.compress(json.dumps(d).encode())).decode())
    print("chart %d is open. %s" % (len(log) + 1, ask))


def answer(said, reason, hi=None, lo=None, last=None, out=None, meaning=None, line=None, at=None, used=None):
    if not os.path.exists(path("sealed.bin")):
        die("no chart open: run `new`")
    if not (reason or "").strip():
        die("say why in one line: --why")
    with open(path("sealed.bin")) as f:
        d = json.loads(zlib.decompress(base64.b64decode(f.read())))
    if d["mode"] == "fake":
        if said not in ("1", "2"):
            die("answer 1 or 2")
        right = int(said) == d["right"]
        print("%s. Chart %d was real (%s)." % ("RIGHT" if right else "WRONG", d["right"], d["day"]))
        row = dict(mode="fake", day=d["day"], said=said, right=right, why=reason)
    elif d["mode"] == "change":
        got = said.split(",")
        if len(got) != 2 or got[0] not in ("up", "down", "box") or got[1] not in WHAT or line is None:
            die("answer like up,broke --line P --at H:MM")
        if got[1] in ("broke", "failed") and not at:
            die("say which candle first closed past the line: --at H:MM")
        use = S.median(b[1] - b[2] for b in d["bars"][-N - AFTER:-AFTER]) * d["k"]
        ends = [p for p, _ in lines_of(d["kind"], d["bars"][-N - AFTER:-AFTER])] if d["what"] == "holds" else [d["line"]]
        hit = dict(kind=got[0] == d["kind"], what=got[1] == d["what"],
                   line=min(abs(line - p * d["k"]) for p in ends) <= .5 * use,
                   at=d["at"] is None or at == clock(d["at"]))
        right = all(hit.values())
        print("%s. It was %s\n  day %s" % ("RIGHT" if right else "WRONG on " + ", ".join(
            x for x in hit if not hit[x]), why_change(d), d["day"]))
        if out:
            draw(out, [scaled(d["bars"], d["k"])], "%s, %s" % (d["kind"].upper(), d["what"].upper()), after=AFTER,
                 lines=[d["line"] * d["k"]])
        row = dict(mode="change", day=d["day"], kind=d["kind"], what=d["what"], said=said, hit=hit, right=right, why=reason)
    elif d["mode"] == "day":
        got, f, k = said.split(","), d["facts"], d["k"]
        if len(got) != 3 or got[0] not in ("up", "down", "flat") or got[1] not in PLACE or got[2] not in PLACE \
                or None in (used, hi, lo):
            die("answer like up,inside,above --used 60 --hi P --lo P")
        hit = dict(gap=got[0] == f["gap"], yesterday=got[1] == f["old"], before=got[2] == f["pre"],
                   used=abs(used - f["used"]) <= 15,
                   prices=max(abs(hi - f["old_hi"] * k), abs(lo - f["old_lo"] * k)) <= f["use"] * k)
        right = all(hit.values())
        print("%s. It was %s\n  day %s" % ("RIGHT" if right else "WRONG on " + ", ".join(
            x for x in hit if not hit[x]), why_day(d), d["day"]))
        if out:
            draw_day(out, d, "", lines=True)
        row = dict(mode="day", day=d["day"], old=f["old"], said=said, hit=hit, right=right, why=reason)
    elif d["mode"] == "frames":
        got = said.split(",")
        if len(got) != 3 or any(x not in WAYS for x in got) or meaning not in MEANS:
            die("answer three kinds for 1, 3 and 5 minutes, like down,sideways,up, and --means " + "|".join(MEANS))
        m = means(d["kinds"][0], d["kinds"][2])
        hit = [a == b for a, b in zip(got, d["kinds"])]
        right = meaning == m
        print("names %d of 3 (you %s, truth %s); meaning %s" % (
            sum(hit), said, ",".join(d["kinds"]), "RIGHT" if right else "WRONG, you said " + meaning))
        print(why_frames(d["bars"], d["kinds"]) + "\n  day %s" % d["day"])
        if out:
            draw_frames(out, scaled(d["bars"], d["k"]), m.upper(), d["kinds"])
        row = dict(mode="frames", day=d["day"], kinds=d["kinds"], names=got, hit=hit, means=m, said=meaning, right=right,
                   why=reason)
    else:
        kinds = HARD if d.get("hard") else KINDS
        if said not in kinds:
            die("answer " + ", ".join(kinds))
        if None in (hi, lo, last):
            die("read the shaded part's prices from the picture too: --hi --lo --last")
        kind, f = d["kind"], label(d["bars"][-N:])[1]
        k, right = d["k"], said == kind
        miss = {a: round(abs(x - y * k) / (f["usual"] * k), 2)
                for a, x, y in (("hi", hi, f["top"]), ("lo", lo, f["bottom"]), ("last", last, f["last"]))}
        print("%s. It was %s\n  day %s" % ("RIGHT" if right else "WRONG, you said %s" % said, why(kind, f, k), d["day"]))
        print("  your eye: high off by %.2f, low by %.2f, last by %.2f usual candles%s"
              % (miss["hi"], miss["lo"], miss["last"], " - LOOK AGAIN, more than half a candle off"
                 if max(miss.values()) > .5 else ""))
        if out:
            draw(out, [scaled(d["bars"], k)], "%s (your answer: %s)" % (kind.upper(), said),
                 marks=marks_of(f, k, len(d["bars"]) - N))
        row = dict(mode="name", hard=bool(d.get("hard")), day=d["day"], kind=kind, said=said, right=right,
                   miss=max(miss.values()), why=reason)
    if d.get("again"):
        row.update(again=True, was=d["was"])
        print("  this was one you MISSED before, turned upside down: %s" % ("fixed" if row["right"] else "missed again"))
    add("log.jsonl", row)
    os.remove(path("sealed.bin"))


def progress():
    log = rows()
    first = [r for r in log if not r.get("again")]
    for title, q in (("four kinds", [r for r in first if r["mode"] == "name" and not r.get("hard")]),
                     ("six kinds", [r for r in first if r["mode"] == "name" and r.get("hard")]),
                     ("1, 3 and 5 minutes", [r for r in first if r["mode"] == "frames"]),
                     ("did it hold", [r for r in first if r["mode"] == "change"]),
                     ("against yesterday", [r for r in first if r["mode"] == "day"])):
        if q:
            tens = [q[i:i + 10] for i in range(0, len(q), 10)]
            print("%s, new charts, in tens: %s" % (
                title, "  ".join("%d/%d" % (sum(r["right"] for r in t), len(t)) for t in tens)))
    back = [r for r in log if r.get("again")]
    wait = len(due(log + [{"mode": ""}] * 8, "name", True)) + len(due(log + [{"mode": ""}] * 8, "frames"))
    print("old misses that came back: %d, %d fixed; still to fix: %d" % (
        len(back), sum(r["right"] for r in back), wait))
    mix = {}
    for r in log:
        if r["mode"] in ("name", "frames") and not r["right"]:
            k = "%s called %s" % (r.get("kind") or r["means"], r["said"])
            mix[k] = mix.get(k, 0) + 1
    print("mix-ups: %s" % (", ".join("%s x%d" % x for x in sorted(mix.items(), key=lambda x: -x[1])) or "none"))


def score():
    log = [r for r in rows() if not r.get("again")]     # new charts only
    name, fake = [r for r in log if r["mode"] == "name"], [r for r in log if r["mode"] == "fake"]
    print("named %d charts, %d right" % (len(name), sum(r["right"] for r in name)))
    for kind in HARD if any(r.get("hard") for r in name) else KINDS:
        q = [r for r in name if r["kind"] == kind]
        bad = [r["said"] for r in q if not r["right"]]
        print("  %-7s %d of %d%s" % (kind, len(q) - len(bad), len(q), ", called " + ", ".join(bad) if bad else ""))
    if name:
        t = name[-20:]
        print("last %d: %d right; prices read within half a candle on %d" % (
            len(t), sum(r["right"] for r in t), sum(r["miss"] <= .5 for r in t)))
    fr = [r for r in log if r["mode"] == "frames"]
    if fr:
        print("three charts, %d times: 1 minute %d right, 3 minute %d, 5 minute %d; meaning %d right" % (
            (len(fr),) + tuple(sum(r["hit"][i] for r in fr) for i in range(3)) + (sum(r["right"] for r in fr),)))
        for m in MEANS:
            q = [r for r in fr if r["means"] == m]
            print("  %-8s %d of %d" % (m, sum(r["right"] for r in q), len(q)))
    for mode, title in (("change", "did it hold"), ("day", "against yesterday")):
        q = [r for r in log if r["mode"] == mode]
        if q:
            print("%s, %d charts: %d all right; %s" % (title, len(q), sum(r["right"] for r in q), ", ".join(
                "%s %d" % (x, sum(r["hit"][x] for r in q)) for x in q[0]["hit"])))
    if fake:
        print("real or shuffled: %d of %d (guessing gives half)" % (sum(r["right"] for r in fake), len(fake)))


def main(argv=None):
    p = argparse.ArgumentParser(description="Name old charts, answer at once. No orders.")
    s = p.add_subparsers(dest="cmd", required=True)
    a = s.add_parser("examples")
    a.add_argument("folder")
    a.add_argument("--hard", action="store_true")
    a.add_argument("--frames", action="store_true")
    a.add_argument("--change", action="store_true")
    a.add_argument("--day", action="store_true")
    a = s.add_parser("new")
    a.add_argument("out")
    a.add_argument("--fake", action="store_true")
    a.add_argument("--hard", action="store_true")
    a.add_argument("--frames", action="store_true")
    a.add_argument("--change", action="store_true")
    a.add_argument("--day", action="store_true")
    a = s.add_parser("answer")
    a.add_argument("said")
    a.add_argument("--why", required=True)
    for x in ("--hi", "--lo", "--last"):
        a.add_argument(x, type=float)
    a.add_argument("--out")
    a.add_argument("--means")
    a.add_argument("--line", type=float)
    a.add_argument("--at")
    a.add_argument("--used", type=float)
    s.add_parser("score")
    s.add_parser("progress")
    a = p.parse_args(argv)
    more = "change" if getattr(a, "change", 0) else "day" if getattr(a, "day", 0) else None
    if a.cmd == "examples" and more:
        examples_more(a.folder, more)
    elif a.cmd == "examples":
        examples_frames(a.folder) if a.frames else examples(a.folder, hard=a.hard)
    elif a.cmd == "new":
        new(a.out, a.fake, hard=a.hard, frames=a.frames, more=more)
    elif a.cmd == "answer":
        answer(a.said, a.why, a.hi, a.lo, a.last, a.out, a.means, a.line, a.at, a.used)
    elif a.cmd == "progress":
        progress()
    else:
        score()


if __name__ == "__main__":
    main()
