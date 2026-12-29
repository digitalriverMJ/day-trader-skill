"""Chart game (Jose, 28 Dec 2026: "Build the chart game"): name the chart, get the answer at once, over and over.
Practice only: it reads old prices, places no order and touches no card, ledger or account.

  python3 chart_game.py examples DIR                12 labelled charts to study first, three of each kind, with why.txt
  python3 chart_game.py new OUT.png                 a hidden chart: is the shaded part up, down, box or choppy?
  python3 chart_game.py answer up|down|box|choppy --hi P --lo P --last P --why ".." [--out ANSWER.png]
  python3 chart_game.py new OUT.png --fake          two charts, one real day and one with its candles shuffled
  python3 chart_game.py answer 1|2 --why ".."       which one is REAL (1 is the top one)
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
Charts that fit none of these clearly are skipped, so real days are harder than this game. The label is what the chart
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


def label(bars):
    """(kind or None, facts) for these candles alone."""
    use = S.median(b[1] - b[2] for b in bars)
    top, bot = max(b[1] for b in bars), min(b[2] for b in bars)
    width, last = top - bot, bars[-1][3]
    if use <= 0 or width <= 0:
        return None, {}
    net = last - bars[0][0]
    sw = swings(bars, TURN * use)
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
        return ("box" if trips >= 3 else None), f
    calm = abs(net) <= 1.5 * use and width <= 5 * use and .25 <= (last - bot) / width <= .75
    if cross >= 7 and calm and trips < 2:
        return "choppy", f
    return None, f


def why(kind, f, k=1.0):
    """The answer in plain words, prices times k."""
    H = ", ".join("%.2f" % (p * k) for _, p, s in f["swings"] if s == "H") or "none"
    L = ", ".join("%.2f" % (p * k) for _, p, s in f["swings"] if s == "L") or "none"
    say = {"up": "swing highs and swing lows both rise, and price ended near the top",
           "down": "swing highs and swing lows both fall, and price ended near the bottom",
           "box": "the top was touched %d times and the bottom %d times, and price ended about where it began"
                  % (f["top_touches"], f["bottom_touches"]),
           "choppy": "price crossed its own middle %d times and got nowhere; no clean top and bottom" % f["cross"]}[kind]
    return ("%s: %s.\n  swing highs %s | swing lows %s\n  ended %+.1f usual candles from where it began, %.1f from top to "
            "bottom (usual candle %.2f)" % (kind.upper(), say, H, L, f["net"], f["width"], f["usual"] * k))


def find(kind, rng, used):
    """A random (day, end candle, bars) whose shaded part is this kind."""
    for _ in range(25):
        days = month(rng.randrange(2016, 2021), rng.randrange(1, 13))
        spots = [(d, e) for d, v in days.items() if allowed(d) and d not in used
                 for e in range(N, 73) if label(v[e - N:e])[0] == kind]
        if spots:
            d, _ = rng.choice(spots)                    # the day first, so long trends don't get more weight
            e = rng.choice([e for x, e in spots if x == d])
            return d, e, days[d][:e]
    die("no %s chart found: run it again" % kind)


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


def draw(out, panels, title, shade=True, marks=None):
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
                x.axvspan(len(bars) - N - .5, len(bars) - .5, color="#4575b4", alpha=.08)
            t = list(range(0, len(bars), 6))
            a.set_xticks(t, [])
            ax[-1].set_xlim(-1, len(bars) + 1)
            ax[-1].set_xticks(t, ["%d:%02d" % divmod(570 + 5 * i, 60) for i in t])
            ax[-1].set_yticks([])
        else:
            a.set_xticks([])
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


def weights(log):
    """A kind missed in its last 6 answers comes back up to four times as often."""
    w = []
    for kind in KINDS:
        last = [r["right"] for r in log if r.get("kind") == kind][-6:]
        w.append(1 + 3 * (last.count(False) / len(last) if last else 0))
    return w


def used_days():
    return {r["day"] for r in rows() + rows("examples.jsonl")}


def examples(folder, rng=random):
    os.makedirs(folder, exist_ok=True)
    text, used = [], used_days()
    for kind in KINDS:
        for n in range(1, 4):
            day, e, bars = find(kind, rng, used)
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
    print("12 examples and why.txt are in %s" % folder)


def new(out, fake=False, rng=random):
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
    else:
        kind = rng.choices(KINDS, weights(log))[0]
        day, e, bars = find(kind, rng, used_days())
        k = rng.uniform(100, 400) / bars[0][0]
        d = dict(mode="name", day=day, kind=kind, k=k, bars=bars)
        draw(out, [scaled(bars, k)], "Name the shaded part: up, down, box or choppy?")
        ask = "LOOK at %s, then: answer up|down|box|choppy --hi P --lo P --last P --why \"..\"" % out
    save("sealed.bin", base64.b64encode(zlib.compress(json.dumps(d).encode())).decode())
    print("chart %d is open. %s" % (len(log) + 1, ask))


def answer(said, reason, hi=None, lo=None, last=None, out=None):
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
    else:
        if said not in KINDS:
            die("answer up, down, box or choppy")
        if None in (hi, lo, last):
            die("read the shaded part's prices from the picture too: --hi --lo --last")
        kind, f = label(d["bars"][-N:])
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
        row = dict(mode="name", day=d["day"], kind=kind, said=said, right=right, miss=max(miss.values()), why=reason)
    add("log.jsonl", row)
    os.remove(path("sealed.bin"))


def score():
    log = rows()
    name, fake = [r for r in log if r["mode"] == "name"], [r for r in log if r["mode"] == "fake"]
    print("named %d charts, %d right" % (len(name), sum(r["right"] for r in name)))
    for kind in KINDS:
        q = [r for r in name if r["kind"] == kind]
        bad = [r["said"] for r in q if not r["right"]]
        print("  %-7s %d of %d%s" % (kind, len(q) - len(bad), len(q), ", called " + ", ".join(bad) if bad else ""))
    if name:
        t = name[-20:]
        print("last %d: %d right; prices read within half a candle on %d" % (
            len(t), sum(r["right"] for r in t), sum(r["miss"] <= .5 for r in t)))
    if fake:
        print("real or shuffled: %d of %d (guessing gives half)" % (sum(r["right"] for r in fake), len(fake)))


def main(argv=None):
    p = argparse.ArgumentParser(description="Name old charts, answer at once. No orders.")
    s = p.add_subparsers(dest="cmd", required=True)
    s.add_parser("examples").add_argument("folder")
    a = s.add_parser("new")
    a.add_argument("out")
    a.add_argument("--fake", action="store_true")
    a = s.add_parser("answer")
    a.add_argument("said")
    a.add_argument("--why", required=True)
    for x in ("--hi", "--lo", "--last"):
        a.add_argument(x, type=float)
    a.add_argument("--out")
    s.add_parser("score")
    a = p.parse_args(argv)
    if a.cmd == "examples":
        examples(a.folder)
    elif a.cmd == "new":
        new(a.out, a.fake)
    elif a.cmd == "answer":
        answer(a.said, a.why, a.hi, a.lo, a.last, a.out)
    else:
        score()


if __name__ == "__main__":
    main()
