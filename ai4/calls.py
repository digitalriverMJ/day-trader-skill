"""AI4's call book: what it says before it knows. Every scored call is one fair coin for a guesser.

  python3 ai4/calls.py call QQQ up 0.25 70 3,7 12 "kind of market" "why, and what I see"
                                        70: how sure I am, 50 to 90 percent. 3,7: the facts of my last look that I use. 12: the fact
                                        on it that speaks most against me
  python3 ai4/calls.py change QQQ up 0.25 70 3,7 12 "kind of market" "what changed since my call, and what I see"
                                        the same words, at any time and as often as I need: I see it differently now. A trade may
                                        follow it at once. It is scored apart and never counts in the marks; the call stays as it was
  python3 ai4/calls.py score            scores every call whose hour is over
  python3 ai4/calls.py show             the count so far against the two marks

A call says up or down and a distance in percent. The start is the first price of the next full minute, set by the
market and not by AI4. 50 means "I don't know": it is scored apart, it doesn't count in the marks and nothing trades on it. Right: price goes the distance that way before it goes the same distance the other way. If it does
neither in 60 minutes it is "unresolved": neither right nor wrong, and shown beside the others. If it does both in the
same minute it is "unclear" and counts as not right. One call at a time, on QQQ or TQQQ, from 09:50; the hour must end
before the broker's closing time. The marks: 59 right of the first 100; else 118 of the first 200. They never move and nothing starts again."""
import datetime as D
import hashlib
import os
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "trader-desk")]
import record  # noqa: E402
from chart import NY, SYMBOLS  # noqa: E402

HOUR, LOW, HIGH = 60, .10, .60                             # minutes; smallest and largest distance in percent of QQQ


def judge(bars, side, pct):
    """bars: the 60 one-minute candles (open, high, low, close) after the call. "right", "wrong", "unclear" or "unresolved"."""
    start = bars[0][0]
    d = start * pct / 100
    for o, h, lo, c in bars:
        up, dn = h >= start + d, lo <= start - d
        if up and dn:
            return "unclear"
        if up or dn:
            return "right" if up == (side == "up") else "wrong"
    return "unresolved"


def when(row):
    return D.datetime.fromisoformat(row["t"])


def call(sym, side, pct, sure, uses, against, market, why, book="calls"):
    now = D.datetime.now(D.timezone.utc)
    pct, times = float(pct), 3 if sym == "TQQQ" else 1
    if sym not in SYMBOLS or side not in ("up", "down"):
        raise SystemExit("REFUSED: QQQ or TQQQ, up or down.")
    if not LOW * times <= pct <= HIGH * times:
        raise SystemExit("REFUSED: the distance must be %.2f to %.2f percent for %s." % (LOW * times, HIGH * times, sym))
    if len(market.split()) < 2 or len(why.split()) < 8:
        raise SystemExit("REFUSED: say the kind of market, and why in at least 8 words.")
    sure, uses, against = int(sure), sorted({int(x) for x in uses.split(",")}), int(against)
    if not 50 <= sure <= 90:
        raise SystemExit("REFUSED: how sure is 50 to 90. 50 means I don't know, and that costs nothing.")
    ny = now.astimezone(NY)
    from gate import minutes_left                          # the broker's clock knows holidays and short days
    left = minutes_left()
    last = HOUR + 5 if book == "calls" else 31             # a change may still come as long as a trade may follow it
    if left is None or left < last or ny.strftime("%H:%M") < "09:50":
        raise SystemExit("REFUSED: %s run from 09:50 until %d minutes before today's close." % (book, last))
    seen = [r for r in record.read("looks") if r["symbol"] == sym]
    if not seen or now - when(seen[-1]) > D.timedelta(minutes=5):
        raise SystemExit("REFUSED: look first. The last picture of %s is missing or over 5 minutes old." % sym)
    look = seen[-1]
    try:
        same = hashlib.sha256(open(os.path.join(record.FOLDER, "pictures", look["picture"]), "rb").read()).hexdigest()
    except OSError:
        same = None
    if same != look["fingerprint"]:
        raise SystemExit("REFUSED: the picture is not the one that was drawn.")

    F = look.get("facts") or []
    if not all(1 <= k <= len(F) for k in uses + [against]) or against in uses:
        raise SystemExit("REFUSED: name facts of look %d by their numbers, 1 to %d, and one other fact that speaks most against the call." % (look["n"], len(F)))
    import facts
    said = facts.checked(market + ". " + why, "call")

    def one(rows):
        if book == "calls" and rows and now - when(rows[-1]) < D.timedelta(minutes=HOUR + 2):
            raise SystemExit("REFUSED: call %d is still running. If I see it differently now: calls.py change." % rows[-1]["n"])
    r = record.add(book, one, kind=book[:-1], left=int(left), symbol=sym, side=side, pct=pct, sure=sure, uses=uses, against=against, market=market, why=why, look=look["n"], hour=look.get("hour"), **said)
    print("%s %d saved: %s %s %.2f%% either way, %d%% sure, scored after %s" % (
        book[:-1], r["n"], sym, side, pct, sure, (ny + D.timedelta(minutes=HOUR + 18)).strftime("%H:%M")))


def after(sym, t):
    """The whole market's 60 one-minute candles that start with the first full minute after t."""
    import live_chart as L
    a = t.replace(second=0, microsecond=0) + L.MIN
    got = L.get(sym, "bars", feed="sip", timeframe="1Min", limit=1000, start=L.z(a), end=L.z(a + L.MIN * (HOUR - 1)))
    return [(b["o"], b["h"], b["l"], b["c"]) for b in got]


def score():
    now = D.datetime.now(D.timezone.utc)
    done = {r["call"] for r in record.read("scores")}
    for r in record.read("calls"):
        if r["n"] in done or now - when(r) < D.timedelta(minutes=HOUR + 18):
            continue
        bars = after(r["symbol"], when(r))
        if len(bars) < HOUR - 5 and now - when(r) < D.timedelta(days=3):
            print("call %d: only %d candles came. Not scored, asked again next time" % (r["n"], len(bars)))
            continue
        res = judge(bars, r["side"], r["pct"]) if len(bars) >= HOUR - 5 else "no candles"

        def once(rows, n=r["n"]):
            if any(x["call"] == n for x in rows):
                raise SystemExit("call %d is already scored" % n)
        record.add("scores", once, call=r["n"], result=res, candles=len(bars), start=bars[0][0] if bars else None)
        print("call %d: %s" % (r["n"], res))
    show()


def changes():
    """{number of the change: result}, counted fresh from the whole market's prices up to the close. Nothing here enters the marks."""
    out = {}
    for r in record.read("changes"):
        if r["sure"] != 50 and D.datetime.now(D.timezone.utc) - when(r) >= D.timedelta(minutes=HOUR + 18):
            n = min(HOUR, r["left"] - 1)
            bars = after(r["symbol"], when(r))[:n]
            out[r["n"]] = judge(bars, r["side"], r["pct"]) if len(bars) >= n - 5 else "no candles"
    return out


def counted():
    """The scores that count in the marks, in the order of the calls: all but the ones where it said "I don't know"."""
    unsure = {r["n"] for r in record.read("calls") if r.get("sure") == 50}
    return sorted((r for r in record.read("scores") if r["call"] not in unsure), key=lambda r: r["call"])


def show():
    s = [r["result"] for r in counted()]
    unsure = len(record.read("scores")) - len(s)
    if record.read("changes"):
        x = [v for v in changes().values() if v in ("right", "wrong", "unclear")]
        print("changes of mind: %d, scored %d, right %d. Not in the marks" % (len(record.read("changes")), len(x), x.count("right")))
    real = [x for x in s if x in ("right", "wrong", "unclear")]
    print("%d calls: %d counted, %d right, %d of the rest unclear | not counted: %d unresolved, %d without candles" % (
        len(record.read("calls")), len(real), real.count("right"), s.count("unclear"), s.count("unresolved"), s.count("no candles")))
    if unsure:
        print("%d times I said I don't know: not in the marks" % unsure)
    side = {r["n"]: r["side"] for r in record.read("calls")}
    ups = [(side[r["call"]] == "up") == (r["result"] == "right") for r in counted() if r["result"] in ("right", "wrong")]
    if ups:                                                # a market that only rises makes "always up" look clever
        print("somebody who always says up: %d right; always down: %d right" % (sum(ups), len(ups) - sum(ups)))
    for n, need in ((100, 59), (200, 118)):
        if len(real) >= n:
            got = real[:n].count("right")
            print("first %d: %d right, needs %d: %s" % (n, got, need, "PASSED" if got >= need else "not passed"))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] in (["call"], ["change"]) and len(a) == 9:
        call(*a[1:], book=a[0] + "s")
    elif a in (["score"], ["show"]):
        {"score": score, "show": show}[a[0]]()
    else:
        sys.exit(__doc__)
