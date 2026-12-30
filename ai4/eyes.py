"""AI4's eyes. A program watches the price without a break and wakes me; I look at the picture, name what I see and decide.

  python3 ai4/eyes.py on QQQ             in the background, all day, also with a trade open. It wakes me at a new turn in the price, when the averages cross on the 5 minute chart, at the
                                         go or the dead price of what I named, and after 10 minutes at the latest (3 while something forms)
  python3 ai4/eyes.py watch QQQ LOW HIGH the same, and also when the price leaves these two, for instance where I would leave a trade
  python3 ai4/eyes.py alarm              in the background too: wakes me when my eyes are not running
  python3 ai4/eyes.py name K QQQ down GO DEAD STOP% TAKE% "what only the picture shows"
                                         K: 1 an M, 2 a W, 3 the edge of a range, 4 averages crossing, 5 a price of the day, 6 my own card.
                                         The sentence also says where price stands: below the band, in the lower half of the band,
                                         in the upper half of the band or above the band; the program checks it. A line or a noline comes first.
                                         GO: the price where I go in. DEAD: the price where it stops being what I named. Always before the move
  python3 ai4/eyes.py line QQQ KIND T1 T2   my own line, on the 5 minute candles, by the rule of lesson 12 but messier: half a usual candle of room, and two touches are enough.
                                         That is for reading and planning; the counts of lesson 12 were made with the strict rule and don't hold for it. KIND: rising (through two lows), falling (through two
                                         highs), support (flat, at the low of T1) or resistance (flat, at the high of T1); T2 another turn there. Every later
                                         picture shows it. A close beyond it ends it, and wakes me while something I named is alive or a trade is open
  python3 ai4/eyes.py noline QQQ "why"   there is no line now. That is a full answer
  python3 ai4/eyes.py nothing "what I am waiting for, and what would change my mind"
  python3 ai4/eyes.py pass N RULE "why"  what I named reached its go price and a rule forbids the trade. The program checks that it is true:
                                         1 the time of day, 2 three trades open the same way, 3 open the other way, 4 the money of the day,
                                         5 it is dead, or price is back before the go price, 6 price has run more than half of the way, 7 new trades are stopped,
                                         8 is gone since 30 December 2026: each plan is its own trade
  python3 ai4/eyes.py market KIND FACT,FACT 1,4 "why, which lesson, and what does not fit"
                                         what type of market it is now: up, down, sideways or choppy, with the two facts that make it true (the program checks them),
                                         and the setups that fit it, or 0 for none. My manager has saved theirs before and shows it to me afterwards
  python3 ai4/eyes.py ready              my set-up list for the morning: what is done, what is missing, and the prices of yesterday
  python3 ai4/eyes.py ready ITEM "words" one item of it, in my own words. ITEM: yesterday, gap, morning, market, levels, line, averages, band, plan.
                                         "none yet, because ..." is a full answer. The first trade of the day waits for the whole list and never comes before 10:00
  python3 ai4/eyes.py aim N PRICE "place" right after naming number N: the place on the chart I aim at, or none: aim N none "why the distance is what it is".
                                         It is only counted. It blocks no trade
  python3 ai4/eyes.py score              after the close: how each one ended, and the Ms and Ws of the day that I didn't name

A turn: the price has come back DISTANCE percent from its last high or low. The program draws the turns and joins them. It never says what shape it is."""
import datetime as D
import os
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "trader-desk")]
import record  # noqa: E402

DISTANCE = .20                                             # percent of QQQ, three times that on TQQQ. Chosen on 30 Dec 2026 by the number of turns a day on old years, before any result. It doesn't move
SMALL = .5                                                 # a small M or W: turns of half that size. The owner, 30 Dec 2026, 13:12: "Say both. Let it practice on both." Half, fixed before any result, and it doesn't move. Its own count
MARGIN = .05                                               # percent of the price: how far a named price may be from the real one. Fixed on the same day
ALARM, SHORT, SHORTS = 10, 3, 3                            # minutes; minutes while something forms; so many short ones in a row, then the long one again
FRESH = 60                                                 # minutes for which "there is no line" holds
SETUPS = {1: "an M", 2: "a W", 3: "the edge of a range", 4: "averages crossing", 5: "a price of the day", 6: "my own card"}
RULES = {1: "the time of day", 2: "three trades are open the same way", 3: "a trade the other way is open", 4: "the money of the day",
         5: "it is dead, or price is back before the go price", 6: "price has run more than half of the way", 7: "new trades are stopped",
         8: "it is the same bet as a trade that I hold"}


TURN = (" My open trade stands the other way. A plan reaching its price is no reason to close that trade, it is a reason to look again. Two full answers: the chart gives a reason that my trade is wrong now, then calls.py change, gate.py out with that reason, and gate.py in on this plan; "
        "or its reason still holds, then pass with rule 3.")      # allowed all along, but nobody had told AI4 (our partner, 30 Dec 2026: "Close first, then take the other side")


ITEMS = dict(yesterday="yesterday's high, low and close: where does price stand to them?", gap="the gap: how big, and filled or still open?",
             morning="the high and the low of the first half hour, once it is over", market="the type of market with its two facts (eyes.py market)",
             levels="support and resistance (eyes.py line)", line="a trend line, or that there is none (eyes.py line or noline)",
             averages="VWAP and the averages: where does price stand to them? The averages on 5 minutes say little before 11:15",
             band="the Bollinger lines, as soon as they are there", plan="the first plan with its go and its dead price (eyes.py name)")
SINCE = D.date(2026, 12, 31)                               # the owner, 30 Dec 2026, 12:10: "Yes, set-up first". It counts from the next day on


def far(sym):
    return DISTANCE * (3 if sym == "TQQQ" else 1)


def near(sym):
    return MARGIN * (3 if sym == "TQQQ" else 1)


class Turns:
    """Reads prices one by one. `feed` gives a turn when it is confirmed: (minute seen, "high" or "low", its price, its minute)."""

    def __init__(self, pct):
        self.pct, self.way, self.top, self.low, self.all = pct / 100, 0, None, None, []

    def feed(self, m, p):
        self.top = (m, p) if not self.top or p > self.top[1] else self.top
        self.low = (m, p) if not self.low or p < self.low[1] else self.low
        got = None
        if self.way >= 0 and p <= self.top[1] * (1 - self.pct):
            got, self.way, self.low = (m, "high", self.top[1], self.top[0]), -1, (m, p)
        elif self.way <= 0 and p >= self.low[1] * (1 + self.pct):
            got, self.way, self.top = (m, "low", self.low[1], self.low[0]), 1, (m, p)
        if got:
            self.all.append(got)
        return got


def path(M):
    """Four prices of every candle, in the usual order: a green one goes to its low first, a red one to its high."""
    from chart import local
    for b in M:
        m, (o, h, lo, c) = local(b).hour * 60 + local(b).minute, b[1:5]
        for p in (o, lo, h, c) if c >= o else (o, h, lo, c):
            yield m, p


def turns(sym, M, share=1):
    t = Turns(far(sym) * share)
    for m, p in path(M):
        t.feed(m, p)
    return t


def clock(m):
    return "%02d:%02d" % divmod(m, 60)


def drawn(T, P):
    """Every M and W that the turns make, the messy ones too: three turns in a row, the second peak within half the height of the first, higher or lower.
    [(1 or 2, minute seen, go price, dead price, "open", "broke" or "died")]"""
    out = []
    for (_, k, p, _), (_, _, q, _), (seen, _, r, at) in zip(T, T[1:], T[2:]):
        s = 1 if k == "low" else -1
        dead = min(p * s, r * s) * s
        if abs(p - r) <= .5 * (q - dead) * s:
            end = next(("broke" if (x - q) * s > 0 else "died" for m, x in P if m >= at and ((x - q) * s > 0 or m > seen and (dead - x) * s > 0)), "open")
            out.append((2 if s > 0 else 1, seen, q, dead, end))
    return out


# ---- what I named
def today(name, sym=None):
    from calls import when
    return [r for r in record.read(name) if record.day(when(r)) == record.day() and (not sym or r["symbol"] == sym)]


def minute(r):
    from calls import when
    from chart import NY
    t = when(r).astimezone(NY)
    return t.hour * 60 + t.minute


class State:
    """Where one named shape or setup stands: open, broke, ran (more than half of the way to its take) or dead."""

    def __init__(self, r):
        self.r, self.s, self.now, self.broke, self.tip = r, 1 if r["side"] == "up" else -1, "open", False, False
        self.half = r["go"] * (1 + self.s * r["take"] / 200)

    def feed(self, p, real=True):
        """One price. "go" or "dead" at the moment it happens, else None. The tip of a candle (real=False) is corrected sometimes, so it ends no plan: a close or a live price does."""
        if self.now == "dead":
            return None
        if not real and (self.r["dead"] - p) * self.s >= 0:
            self.tip = True
            return None
        if (r_dead := (self.r["dead"] - p) * self.s) > 0 or r_dead == 0:
            self.now = "dead"
            return "dead"
        first = not self.broke and (p - self.r["go"]) * self.s >= 0
        self.broke = self.broke or first
        if self.broke:
            self.now = "ran" if (p - self.half) * self.s >= 0 else "broke"
        return "go" if first else None


def states(sym, M=None, until=None, live=True):
    """The named ones of today with where they stand now, by the candles since they were named."""
    import chart
    R = today("shapes", sym)
    P = [(m, p, i % 4 == 3) for i, (m, p) in enumerate(path(M or chart.day(sym)[0]))] if R else []
    P += [(minute(x), x["price"], True) for f in ("wakes", "looks") for x in today(f, sym) if x.get("price")] if R and live else []      # what the eyes saw live. live=False: the count as it was until 30 Dec 2026
    P = [x for x in P if until is None or x[0] < until]
    P.sort(key=lambda x: x[0])
    out = []
    for r in R:
        s, start = State(r), minute(r)
        for m, p, real in P:
            if m > start:
                s.feed(p, real)
        out.append(s)
    return out


def missed(sym, S, look):
    """What a named one did after my last look and before the eyes went on: {number: "go" or "dead"}. Without this nobody is woken for it:
    on 30 Dec 2026 a go price was passed seconds before the eyes went on, and it stayed quiet. Once per look, so a wake can't repeat itself."""
    if not look or any(r["t"] > look["t"] for r in today("wakes", sym)):
        return {}
    m, out = minute(look), {}
    for n, s in S.items():
        then = State(s.r)
        if s.r["t"] <= look["t"]:                          # as I saw it: the state before that minute, then the price of the look
            for x in states(sym, until=m):
                if x.r["n"] == n:
                    then = x
            then.feed(look["price"])
        if then.now == "open" and s.now != "open":
            out[n] = "dead" if s.now == "dead" else "go"
    return out


def moment(sym, r, what):
    """When it happened and where price is now. A late wake must not sound like a fresh one (our partner, 30 Dec 2026)."""
    import chart
    try:
        M = chart.day(sym)[0]
        s, start = State(r), minute(r)
        for i, (m, p) in enumerate(path(M)):
            if m > start and s.feed(p, i % 4 == 3) == what:
                return "It happened at %s and I tell you late: price has moved since, so judge by the price now. " % clock(m)
    except (SystemExit, RuntimeError, OSError, ValueError, KeyError, TypeError):
        pass
    return "It happened before I could see it, so judge by the price now. "


def answered(n):
    return any(r.get("shape") == n for r in today("trades") if r["what"] == "in") or any(r["shape"] == n for r in today("passes"))


def owed(sym, S=None):
    """The ones that reached their go price and have neither a trade nor a named rule."""
    return [s for s in (S or states(sym)) if s.broke and not answered(s.r["n"])]


def fit(sym, side, no, price, stop):
    """The one a trade follows: named before, the same way, alive, and not used yet. (its row, "early" or "break")"""
    S = [s for s in states(sym) if s.r["side"] == side and s.now != "dead" and not answered(s.r["n"])]
    if not S:
        no("nothing that I named beforehand says %s and is still alive. First: python3 ai4/eyes.py name" % side)
    if S[-1].now == "ran":
        no("price has run more than half of the way to the take. Too late: pass %d 6" % S[-1].r["n"])
    if not S[-1].broke:                                    # in before the go price: then it is wrong at the dead price and nowhere else (our partner, 30 Dec 2026)
        import gate
        need = max(gate.FLOOR[sym], abs(S[-1].r["dead"] / price - 1) * 100)
        if not need - 1e-9 <= stop <= need + near(sym) * 2:
            no("before the go price the stop belongs at the dead price: %.2f percent from here." % (need + .005))
    return S[-1].r, "break" if S[-1].broke else "early"


def looked(sym):
    """My last look, if it is fresh and I opened its picture."""
    import chart
    return chart.fresh(sym)


PLACES = {"below the band": (-9, 0), "in the lower half of the band": (0, .5), "in the upper half of the band": (.5, 1), "above the band": (1, 9)}


def grown(sym, M, s, go, dead, p, share=1):
    """None when the turns show an M or a W with these prices, else what is wrong. share SMALL: with the turns of a small one."""
    T, m = turns(sym, M, share).all, near(sym) / 100
    mids = [i for i, t in enumerate(T) if t[1] == ("high" if s > 0 else "low") and abs(t[2] / go - 1) <= m and i]
    if not mids:
        return "the go price is not at a turn in the middle of a shape on the chart, big or small. Look again at the line."
    P = [x for t, x in path(M) if t >= T[mids[-1] - 1][3]] + [p]
    if abs(min(x * s for x in P) * s / dead - 1) > m:
        return "the dead price is not at the furthest peak or low of that shape. Look again at the line."
    back = min(x * s for t, x in list(path(M)) + [(1440, p)] if t > T[mids[-1]][3])
    if min(go * s - back, (go - T[mids[-1] - 1][2]) * s) < .5 * (go - dead) * s:
        return "the two peaks or lows are too far apart: one of them reaches less than half of the height. Too early, or no shape."
    return None


def place(eye, M, no):
    """Where price stands in the band, in fixed words, checked by the program on the biggest chart that has a band already."""
    import chart
    said = [w for w in PLACES if w in " ".join(eye.lower().split())]
    if len(said) != 1:
        no("where does price stand? One of these belongs into the sentence: %s." % "; ".join(PLACES))
    size, band = next(((k, m["band"][-1]) for k in (5, 3, 1) for m in [chart.measures(M, k)] if m["band"][-1]), (0, None))
    if band and band[1] > band[0]:
        at_, (low, high) = (M[-1][4] - band[0]) / (band[1] - band[0]), PLACES[said[0]]
        if not low - .1 <= at_ <= high + .1:
            no("on the %d minute chart price isn't %s. Look again." % (size, said[0]))


def name(k, sym, side, go, dead, stop, take, eye):
    import chart
    from calls import when
    import facts
    import gate

    def no(x):
        raise SystemExit("REFUSED: " + x)
    k, go, dead, stop, take, s = int(k), float(go), float(dead), float(stop), float(take), 1 if side == "up" else -1
    if k not in SETUPS or sym not in chart.SYMBOLS or side not in ("up", "down") or dict(((1, "up"), (2, "down"))).get(k) == side:
        no("the number of a setup, 1 to 6, on QQQ or TQQQ. An M goes down, a W goes up.")
    if len(eye.split()) < 8:
        no("say in at least 8 words what only the picture shows, not the list of numbers.")
    look = looked(sym)
    M = chart.day(sym)[0]
    place(eye, M, no)
    if not lines(sym, M) and not any(r["kind"] == "none" and minute(look) - minute(r) <= FRESH for r in today("lines", sym)):
        no("which line? Draw it, eyes.py line, or say that there is none, eyes.py noline. Both count, but one of them comes before the plan.")
    if not gate.FLOOR[sym] <= stop <= gate.WIDEST[sym] or not stop - 1e-9 <= take <= 10:
        no("on %s the stop must be %.2f to %d percent away, and the take at least as far." % (sym, gate.FLOOR[sym], gate.WIDEST[sym]))
    read = today("markets")
    against = bool(read) and read[-1]["kind"] in ("up", "down") and read[-1]["kind"] != side      # the owner, 30 Dec 2026: it read a falling day and planned mostly up
    if against:
        m = re.search(r"against my reading:\s*(.+)", eye, re.I | re.S)
        if not m or len(m[1].split()) < 8:
            no("I read the market as %s and this plan goes %s. Is my reading still true? If not, save the new one first: eyes.py market. If it is, end the sentence with \"Against my reading: \" and at least 8 words on why this plan is worth it all the same." % (read[-1]["kind"], side))
    views = sorted(record.read("calls") + record.read("changes"), key=lambda x: x["t"])
    if views and views[-1]["side"] != side and since("changes", when(views[-1])) <= 60 and not against:      # the gate would refuse the trade: better now than at the price (our partner, 30 Dec 2026)
        against = True
        m = re.search(r"against my reading:\s*(.+)", eye, re.I | re.S)
        if not m or len(m[1].split()) < 8:
            no("my own view says %s and this plan goes %s. Has it changed? Then calls.py change first. If this plan is only for the turn, end the sentence with \"Against my reading: \" and at least 8 words on what must happen before I turn." % (views[-1]["side"], side))
    old = owed(sym, states(sym, M))
    if old:
        no("number %d reached its go price and has no answer yet. Trade it, or name the rule: python3 ai4/eyes.py pass %d RULE \"why\"" % (old[0].r["n"], old[0].r["n"]))
    p = last_price(sym)
    if not (go - p) * s > 0 or not (p - dead) * s > 0:
        no("price is at %.2f. It must stand between the dead price and the go price: named before the move, not after it." % p)
    tiny = False
    if k < 3:                                              # an M and a W are made of turns: the prices must be the real ones
        wrong = grown(sym, M, s, go, dead, p)
        tiny = bool(wrong) and not grown(sym, M, s, go, dead, p, SMALL)      # the program says which book, not I
        if wrong and not tiny:
            no(wrong + " Neither the big book nor the small one has it.")
    try:
        front = ahead(dict(side=side, go=go, stop=stop), sym, M)
    except Exception as e:                                 # a count never stops a plan
        front = dict(place=None, enough=None, fault=type(e).__name__)
    r = record.add("shapes", against=against, ahead=front, tiny=tiny, kind=k, symbol=sym, side=side, go=go, dead=dead, stop=stop, take=take, eye=eye, look=look["n"], price=p, **facts.checked(eye, "shape"))
    print("Now the place I aim at: eyes.py aim %d PRICE \"place\", or none. It is only counted" % r["n"])
    print("number %d: %s, %s. Go %.2f, dead %.2f, stop %.2f%%, take %.2f%%. My eyes now stand on both prices" % (r["n"], SETUPS[k], side, go, dead, stop, take))
    if tiny:
        print("It is in the SMALL book: too small for the black line. It has its own count, and it never makes a trade bigger")
    if not views or views[-1]["side"] != side or since("changes", when(views[-1])) > 45:
        print("BEFORE THE GO PRICE: my view is missing, old or says the other way, and the gate would refuse the trade. calls.py change now, while there is time")


# ---- is there room? Counted, never a lock (the owner, 30 Dec 2026, 12:25: "Count it first")
SIDES_ = 20                                                # so many plans that reached their go price, with room and without, before anybody reads the count


def ahead(r, sym, M):
    """The nearest known place in front of a plan, found by the program, so that nobody can choose a far one."""
    import chart
    m, L = chart.measures(M, 5), []
    y = before(sym)
    first = [b for b in M if chart.local(b).hour * 60 + chart.local(b).minute < 600]
    L += [("VWAP", m["vwap"][-1]), ("the high of the day", max(b[2] for b in M)), ("the low of the day", min(b[3] for b in M))]
    L += [("yesterday's %s" % k, y[k]) for k in ("high", "low", "close")]
    L += [("the first half hour's high", max(b[2] for b in first)), ("the first half hour's low", min(b[3] for b in first))] if first else []
    L += [("my %s line" % x["kind"], at(x, fives(M)[-1][0])) for x in lines(sym, M)]
    s = 1 if r["side"] == "up" else -1
    L = [(round((p / r["go"] - 1) * 100 * s, 3), n, round(p, 2)) for n, p in L if (p / r["go"] - 1) * 100 * s > near(sym)]
    if not L:
        return dict(place=None, enough=None)
    pct, n, p = min(L)
    return dict(place=n, price=p, pct=pct, enough=pct >= 2 * r["stop"])


def aim(n, price, text):
    import facts
    r = next((x for x in today("shapes") if x["n"] == int(n)), None)
    if not r or any(x["shape"] == r["n"] for x in today("aims")):
        raise SystemExit("REFUSED: a number that I named today, and once for each.")
    if any(x.r["n"] == r["n"] and x.broke for x in states(r["symbol"])):
        raise SystemExit("REFUSED: it has reached its go price. A place named afterwards counts for nothing. The trade itself is free.")
    if len(text.split()) < 3:
        raise SystemExit("REFUSED: which place on the chart, or why there is none, in a few words.")
    p, s = None if price == "none" else float(price), 1 if r["side"] == "up" else -1
    if p and (p - r["go"]) * s <= 0:
        raise SystemExit("REFUSED: that place lies behind the go price.")
    record.add("aims", shape=r["n"], price=p, enough=None if p is None else abs(p / r["go"] - 1) * 100 >= 2 * r["stop"], text=text, **facts.checked(text, "aim"))
    print("saved. It is only counted, the trade is as free as before")


SAME_BET, OPEN_AT, SHUT_AT = 20, .5, 0                     # written on 30 Dec 2026, before the first count: after 20 passes, on average half its risk won or more: the owner decides about opening the rule. Nothing won: it stays. Between: 20 more


def same_bet(R=None):
    """What the plans would have brought that I passed with rule 8, the same bet. In units of the risk, each with its reason (our partner, 30 Dec 2026)."""
    E = {r["shape"]: r["won"] for r in record.read("ends") if r.get("won") is not None}
    X = [(r["shape"], E[r["shape"]], r["why"]) for r in record.read("passes") if r["rule"] == 8 and r["shape"] in E]
    print("passed as the same bet, over all days: %d that reached their go price, on average %+.2f times the risk%s" % (len(X), sum(x[1] for x in X) / len(X), "" if len(X) >= SAME_BET else ". Nobody reads anything into it before %d" % SAME_BET) if X else "passed as the same bet: none counted yet")
    for n, w, why in X[-6:]:
        print("  number %d: %+.2f | %s" % (n, w, why[:140]))
    if X and len(X) >= SAME_BET and len(X) % SAME_BET == 0:
        a = sum(x[1] for x in X) / len(X)
        print("  the mark that was written before: %s" % ("half the risk or more: the owner decides about opening the rule" if a >= OPEN_AT else "nothing won: the rule stays" if a <= SHUT_AT else "between: 20 more"))
    return X


def room():
    """Over all days: what became of the plans with room and of those without. Every plan that reached its go price, traded or not, with its own stop and take."""
    S = {r["n"]: r for r in record.read("shapes")}
    E = [r for r in record.read("ends") if r.get("first") and r["shape"] in S and not r.get("tiny")]      # the small book is counted in its own line
    A = {r["shape"]: r["enough"] for r in record.read("aims")}
    for word, by in (("the place that the program finds nearest", lambda r: (S[r["shape"]].get("ahead") or {}).get("enough")), ("the place that I named", lambda r: A.get(r["shape"]))):
        for w, v in (("enough room", True), ("not enough room", False), ("no place", None)):
            X = [r for r in E if by(r) is v]
            print("%s, %s: %d reached their go price, take first %d, stop first %d, neither %d" % (word, w, len(X), *(sum(r["first"] == k for r in X) for k in ("take", "stop", "neither"))))
    T_ = [r for r in record.read("ends") if r.get("tiny") and r.get("first")]
    print("the SMALL book, over all days: %d reached their go price, take first %d, stop first %d, neither %d" % (len(T_), *(sum(r["first"] == k for r in T_) for k in ("take", "stop", "neither"))))
    print("nobody reads anything into this before %d on each side" % SIDES_)


def nothing(text):
    import facts
    if len(text.split()) < 8:
        raise SystemExit("REFUSED: what am I waiting for, and what would change my mind? At least 8 words.")
    look = looked("QQQ")
    record.add("waits", symbol="QQQ", look=look["n"], text=text, **facts.checked(text, "wait"))
    print("saved, for look %d" % look["n"])


READS = 8                                                  # a day: four fixed talks, two more, and two second looks


def market(kind, two, fits, why):
    """My opinion of the market, before my manager says anything."""
    import facts
    fits = sorted({int(x) for x in fits.split(",")} - {0})
    if not set(fits) <= set(SETUPS):
        raise SystemExit("REFUSED: the numbers of the setups that fit, 1 to 6, or 0: none does, and the reason says why.")
    if len(today("markets")) >= READS:
        raise SystemExit("REFUSED: %d readings of the market a day." % READS)
    if len(why.split()) < 12:
        raise SystemExit("REFUSED: at least 12 words: what the picture shows, which lesson helps, and which setup doesn't fit today.")
    look = looked("QQQ")
    two = typed(kind, two)
    r = record.add("markets", symbol="QQQ", kind=kind, two=two, fits=fits, why=why, look=look["n"], **facts.checked(why, "market"))
    print("market %d saved: %s. What fits: %s" % (r["n"], kind, ", ".join(SETUPS[k] for k in fits) or "none"))
    if fits:
        print("That is a debt: the next plan I name is one of these, or I save a new reading")


def true(rule, s):
    """Is this rule really in the way? The program looks, it doesn't believe."""
    import facts
    import gate
    sym, side, held = s.r["symbol"], s.r["side"], gate.running().values()
    if rule == 1:
        left = gate.minutes_left()
        return left is None or left <= gate.LAST or "10:00 at the earliest" in (too_early() or "")
    if rule == 2:
        return sum(r["side"] == side for r in held) >= gate.SAME
    if rule == 3:
        return any(r["symbol"] == sym and r["side"] != side for r in held)
    if rule == 4:
        return bool(gate.over_day(gate.api("GET", "/account"), max(1, 1 if gate.not_ready() else int(gate.MONEY / (last_price(sym) * s.r["stop"] / 100))) * last_price(sym) * s.r["stop"] / 100))
    if rule == 5:
        return s.now == "dead" or (last_price(sym) - s.r["go"]) * s.s < 0
    if rule == 6:
        return (last_price(sym) - s.half) * s.s >= 0
    if rule == 8:
        return gate.SECOND != "free" and any(r["side"] == side for r in held)
    return bool(facts.blocked() or gate.account_lock.refuse() or not gate.guarding() or gate.stopped())


def leave(n, rule, why):
    import facts
    n, rule = int(n), int(rule)
    s = next((s for sym in ("QQQ", "TQQQ") for s in states(sym) if s.r["n"] == n), None)
    if not s or not s.broke or answered(n):
        raise SystemExit("REFUSED: number %d is not waiting for an answer." % n)
    if rule not in RULES:
        raise SystemExit("REFUSED: \"I decided not to\" is no answer. The rules:\n" + "\n".join("%d  %s" % x for x in RULES.items()))
    if len(why.split()) < 5:
        raise SystemExit("REFUSED: at least 5 words.")
    if not true(rule, s):
        raise SystemExit("REFUSED: rule %d, %s, is not in the way right now. Trade it, or name the rule that is." % (rule, RULES[rule]))
    record.add("passes", shape=n, rule=rule, why=why, **facts.checked(why, "pass"))
    print("saved: number %d left alone, rule %d, %s" % (n, rule, RULES[rule]))


# ---- my own lines
KINDS = {"rising": 1, "falling": -1, "support": 1, "resistance": -1}       # 1: through lows, -1: through highs


def fives(M):
    """The finished 5 minute candles: [(minute, open, high, low, close)]."""
    import live_chart as L
    from chart import local
    B = [(local(b).hour * 60 + local(b).minute, *b[1:5]) for b in L.merge(M, 5)]
    end = local(M[-1]).hour * 60 + local(M[-1]).minute + 1
    return [b for b in B if b[0] + 5 <= end]


def usual(B):
    """The ruler of lesson 12: the middle one of all ranges."""
    return sorted(b[2] - b[3] for b in B)[len(B) // 2]


def at(r, m):
    """The price of line r at minute m."""
    return r["p1"] + r["rise"] * (m - r["m1"])


def ended(r, B):
    """The minute of the candle that closed beyond the line, or None. A line is a zone: half a usual candle belongs to it."""
    s, room = KINDS[r["kind"]], usual(B) / 2
    return next((b[0] for b in B if b[0] > r["m2"] and (at(r, b[0]) - b[4]) * s > room), None)


def lines(sym, M):
    """My lines of today that still hold."""
    B = fives(M)
    return [r for r in today("lines", sym) if r["kind"] != "none" and not ended(r, B)]


def above(sym, M):
    """Is the fast average over the slow one on the finished 5 minute candles?"""
    import chart
    m, n = chart.measures(M, 5), len(fives(M))
    return m["e9"][n - 1] > m["e21"][n - 1] if n > 21 else None


def touches(r, B):
    """How many turns lie on this line so far."""
    s, room = KINDS[r["kind"]], usual(B) / 2
    tip = lambda k: B[k][3 if s > 0 else 2] * s
    turn = lambda k: all(tip(k) < tip(n) for n in range(max(0, k - 2), min(len(B), k + 3)) if n != k)
    spots = {r["m1"], r["m2"]} | {B[k][0] for k in range(len(B)) if B[k][0] >= r["m1"] and turn(k) and abs(tip(k) - at(r, B[k][0]) * s) <= room}
    return len(spots)


def under(sym, shape):
    """The line that this trade leans on: the nearest one that holds, not further from the go price than one usual candle. [its number, its touches], or None."""
    import chart
    M = chart.day(sym)[0]
    B = fives(M)
    L = [(abs(at(r, B[-1][0]) - shape["go"]), r) for r in lines(sym, M)] if B else []
    L = [x for x in L if x[0] <= usual(B)]
    if not L:
        return None
    r = min(L, key=lambda x: x[0])[1]
    return [r["n"], touches(r, B)]


# ---- the type of market, checked by the program
TYPES = dict(up=("vwap", "averages", "turns", "open"), down=("vwap", "averages", "turns", "open"), sideways=("flat", "crossed", "mixed", "narrow"), choppy=("flat", "crossed", "mixed", "wide"))
FACTS = dict(vwap="price against VWAP", averages="EMA 9 against EMA 21 on 5 minutes", turns="the last two highs and the last two lows step the same way", open="price against the open of the day",
             flat="the last hour moved less than a third of its own range", crossed="in the last hour at least three candles changed the side of VWAP", mixed="highs and lows don't step the same way",
             narrow="the range of the last hour is under four usual candles", wide="the range of the last hour is four usual candles or more")


def holds(kind, sym="QQQ"):
    """Which facts say so right now. Fixed on 30 Dec 2026 before any result, for every day the same."""
    import chart
    M = chart.day(sym)[0]
    m, B, s = chart.measures(M, 5), fives(M), -1 if kind == "down" else 1
    p, hour, T = M[-1][4], B[-12:], turns(sym, M).all
    step = [
        (x[-1][2] - x[-2][2]) if len(x) > 1 else 0 for x in ([t for t in T if t[1] == k] for k in ("high", "low"))]
    size = max(b[2] for b in hour) - min(b[3] for b in hour)
    side = [b[4] > v for b, v in zip(m["B"][:len(B)], m["vwap"])][-13:]
    n = len(B) - 1                                         # the last finished candle: nothing is decided on one that still grows (our partner, 30 Dec 2026)
    ok = dict(vwap=(p - m["vwap"][-1]) * s > 0, averages=(m["e9"][n] - m["e21"][n]) * s > 0, turns=all(x * s > 0 for x in step), open=(p - M[0][1]) * s > 0,
              flat=abs(hour[-1][4] - hour[0][1]) < size / 3, crossed=sum(a != b for a, b in zip(side, side[1:])) >= 3, mixed=not (all(x > 0 for x in step) or all(x < 0 for x in step)),
              narrow=size < 4 * usual(B), wide=size >= 4 * usual(B))
    return {f for f in TYPES[kind] if ok[f]}


def typed(kind, two):
    """The type of market is named like a shape: with the two facts that make it true, and the program looks (our partner, 30 Dec 2026)."""
    two = two.split(",")
    if kind not in TYPES or len(set(two)) != 2 or not set(two) <= set(TYPES[kind]):
        raise SystemExit("REFUSED: a type and two of its facts. " + "; ".join("%s: %s" % (k, ", ".join(v)) for k, v in TYPES.items()) + ".\n" + "\n".join("%s: %s" % x for x in FACTS.items()))
    wrong = [f for f in two if f not in holds(kind)]
    if wrong:
        raise SystemExit("REFUSED: not true right now for \"%s\": %s. Look again, or name another fact or type." % (kind, "; ".join("%s (%s)" % (f, FACTS[f]) for f in wrong)))
    return two


def line(sym, kind, t1, t2):
    import chart

    def no(x):
        raise SystemExit("REFUSED: %s Lesson 12 has the rule. \"There is no line\" is an answer, too: eyes.py noline" % x)
    look, (m1, m2) = looked(sym), (int(t[:2]) * 60 + int(t[3:]) for t in (t1, t2))
    M = chart.day(sym)[0]
    B = fives(M)
    X, s, u = {b[0]: i for i, b in enumerate(B)}, KINDS[kind], usual(B)
    if m1 not in X or m2 not in X or m1 >= m2:
        no("the two times are not two finished 5 minute candles of today, the earlier one first.")
    i, j, tip = X[m1], X[m2], lambda k: B[k][3 if s > 0 else 2] * s
    black = {t[3] // 5 * 5 for t in turns(sym, M).all if t[1] == ("low" if s > 0 else "high")}      # the turns that the picture joins count too
    turn = lambda k: B[k][0] in black or 2 <= k < len(B) - 2 and all(tip(k) < tip(n) for n in (k - 2, k - 1, k + 1, k + 2))
    if not turn(j) or not (turn(i) or kind in ("rising", "falling") and tip(i) == min(tip(n) for n in range(j + 1))):
        no("a point is no turn: its %s must stand out from the two candles on each side, or be a dot of the black line." % ("low" if s > 0 else "high"))
    p1, p2 = tip(i) * s, tip(j) * s
    if kind in ("rising", "falling"):
        rise = (p2 - p1) / (m2 - m1)
        if j - i < 6 or (p2 - p1) * s < 1.5 * u:
            no("the points are too near to each other, or the line is almost flat.")
        if any((p1 + rise * (B[n][0] - m1)) * s - tip(n) > u / 2 for n in range(i + 1, j)):      # messy lines count: half a usual candle of room, as with a flat line
            no("a candle between the two points lies clearly across the line.")
    else:
        rise = 0
        same = [k for k in range(len(B)) if turn(k) and abs(tip(k) - tip(i)) <= u / 2]
        if j not in same:
            no("the two turns are not at the same height: half a usual candle at most.")
        p1 = min(tip(k) for k in same) * s                 # at the outermost of them
    r = dict(kind=kind, symbol=sym, m1=m1, m2=m2, p1=round(p1, 4), rise=rise, look=look["n"])
    gone = ended(r, B)
    if gone:
        no("the candle of %s has closed beyond it: it is dead already." % clock(gone))
    r = record.add("lines", **r)
    if not rise and len(same) < 3:
        print("two touches so far: it is still being tested. The third one decides.")
    print("line %d: %s, through %s and %s. Now at %.2f. It wakes me only while I have a plan" % (r["n"], kind, t1, t2, at(r, B[-1][0])))


def noline(sym, why):
    import facts
    if len(why.split()) < 5:
        raise SystemExit("REFUSED: at least 5 words.")
    record.add("lines", kind="none", symbol=sym, look=looked(sym)["n"], why=why, **facts.checked(why, "line"))
    print("saved: no line")


# ---- getting ready in the morning (the owner, 30 Dec 2026)
def before(sym="QQQ"):
    """The high, low and close of the last trading day, 09:30 to 16:00, from the whole market's prices. Asked for once a day."""
    import json
    import tempfile
    import live_chart as L
    from chart import NY, local
    memo = os.path.join(tempfile.gettempdir(), "ai4_before_%s_%s.json" % (sym, record.day()))
    if os.path.exists(memo):
        return json.load(open(memo))
    d = record.day()
    start = D.datetime(d.year, d.month, d.day, tzinfo=NY).astimezone(D.timezone.utc)
    last = L.get(sym, "bars", timeframe="1Day", feed="sip", adjustment="split", start=L.z(start - D.timedelta(days=10)), end=L.z(start - D.timedelta(minutes=1)), limit=20)[-1]
    y = D.date.fromisoformat(last["t"][:10])
    nine = D.datetime(y.year, y.month, y.day, 9, 30, tzinfo=NY).astimezone(D.timezone.utc)
    B = L.get(sym, "bars", timeframe="1Min", feed="sip", adjustment="split", start=L.z(nine), end=L.z(nine + D.timedelta(minutes=389)), limit=1000)
    if len(B) < 200:
        raise RuntimeError("yesterday's prices have holes")
    got = dict(date=y.isoformat(), high=max(b["h"] for b in B), low=min(b["l"] for b in B), close=B[-1]["c"])
    json.dump(got, open(memo, "w"))
    return got


def prices(sym="QQQ", M=None):
    """The prices for the set-up, written by the program."""
    import chart
    y = before(sym)
    out = ["yesterday: high %.2f, low %.2f, close %.2f" % (y["high"], y["low"], y["close"])]
    if not M:
        return out
    o, m = M[0][1], lambda b: chart.local(b).hour * 60 + chart.local(b).minute
    gap = (o / y["close"] - 1) * 100
    shut = next((b for b in M if b[3] <= y["close"] <= b[2]), None)
    out += ["gap: %+.2f%%, from %.2f to %.2f, %s" % (gap, y["close"], o, "filled at %s" % clock(m(shut)) if shut else "still open")]
    H_ = [b for b in M if m(b) < 600]
    if m(M[-1]) >= 600:
        top, low = max(H_, key=lambda b: b[2]), min(H_, key=lambda b: b[3])
        out += ["first half hour: high %.2f at %s, low %.2f at %s" % (top[2], clock(m(top)), low[3], clock(m(low)))]
    else:
        out += ["first half hour: not over yet"]
    return out


def done():
    """{item: "done", "none yet" or None}. A drawing, a reading or a plan in the record counts by itself."""
    R, L = {r["item"]: "none yet" if r["none"] else "done" for r in today("ready")}, today("lines")
    seen = dict(market=today("markets"), levels=[r for r in L if r["kind"] in ("support", "resistance")], line=[r for r in L if r["kind"] in ("rising", "falling", "none")], plan=today("shapes"))
    return {k: "done" if seen.get(k) else R.get(k) for k in ITEMS}


def missing():
    return [k for k, v in done().items() if not v]


def ready(*a):
    import chart
    import facts
    if len(a) == 2:
        item, text = a[0], " ".join(a[1].split())
        none = text.lower().startswith("none yet, because ")
        if item not in ITEMS:
            raise SystemExit("REFUSED: one of these: %s." % ", ".join(ITEMS))
        if len(text.split()) < (6 if none else 8):
            raise SystemExit("REFUSED: at least 8 words of my own, or \"none yet, because ...\" with the reason.")
        if item in ("market", "levels", "line", "plan") and not none:
            raise SystemExit("REFUSED: %s. That is saved by itself; here only \"none yet, because ...\"." % ITEMS[item])
        look = None if item == "yesterday" else looked("QQQ")["n"]
        record.add("ready", item=item, none=none, text=text, look=look, **facts.checked(text, "ready"))
    elif a:
        raise SystemExit(__doc__)
    try:
        M = chart.day("QQQ")[0]
    except SystemExit:
        M = None                                           # before 09:50 there is no picture yet
    try:
        print("\n".join(prices("QQQ", M)))
    except (RuntimeError, OSError, ValueError, KeyError, IndexError) as e:
        print("yesterday's prices don't come (%s). Then I write: none yet, because the prices don't come" % type(e).__name__)
    S = done()
    print("\n".join("- %-9s %-8s %s" % (k, S[k] or "MISSING", "" if S[k] else ITEMS[k]) for k in ITEMS))
    print("my set-up is complete" if not missing() else "%d missing. My first trade of the day waits for them" % len(missing()))


def too_early():
    """Why the first trade of the day has to wait, or None. After the first one there is no such lock."""
    import gate
    if record.day() < SINCE or any(r["what"] == "in" for r in today("trades")):
        return None
    if gate.now().astimezone(gate.NY).strftime("%H:%M") < "10:00":
        return "the first trade of a day comes at 10:00 at the earliest. Until then I set up: eyes.py ready."
    if missing():
        return "before the first trade of the day my set-up list is answered. Missing: %s. \"none yet, because ...\" is a full answer: eyes.py ready ITEM \"words\"." % ", ".join(missing())
    return None


def unfinished(last=None, before=0):
    """The alarm for a day that does not start: from 10:00, and again ten minutes after the last one. It needs no bell and no line on the lock:
    the manager's clock shows it (coach.py used, push clock) and the consultant's minute watch rings it (our partner, 30 Dec 2026)."""
    import gate
    t = gate.now()
    if t.astimezone(gate.NY).strftime("%H:%M") < "10:00" or gate.minutes_left() is None or not missing() or not too_early() or last and (t - last).total_seconds() < 600:
        return None
    return ("THE DAY DOES NOT START, and nobody has said why. " if before >= 3 else "") + "the set-up list is still open: %s" % ", ".join(missing())


# ---- the watch
def last_price(sym):
    import gate
    return gate.last_price(sym)


def wake(why, sym, p, text):
    record.add("wakes", why=why, symbol=sym, price=p)
    print("WAKE UP: %s Open the picture first: python3 ai4/chart.py %s" % (text, sym), flush=True)


def backup():
    """My record goes to GitHub while I watch, so that my manager sees the day as it is."""
    import save
    if save.role() == "ai4":
        subprocess.run([sys.executable, os.path.join(HERE, "save.py")], capture_output=True, timeout=300)


def since(name, start):
    """Minutes since the last line of a file today, or since `start`."""
    import gate
    from calls import when
    R = today(name)
    return (gate.now() - max([start] + [when(r) for r in R[-1:]])).total_seconds() / 60


def on(sym, low=None, high=None):
    import chart
    import gate
    p = gate.last_price(sym)
    low, high = float(low or 0), float(high or 1e9)
    if not low < p < high:
        raise SystemExit("REFUSED: %s is at %.2f. The first price must be below it, the second above it." % (sym, p))
    M = chart.day(sym)[0]
    T, last = turns(sym, M), ([r for r in today("looks", sym)] or [{}])[-1]
    fresh = len(T.all) > last.get("turns", len(T.all))     # a turn between my look and now
    mine = {r["n"] for r in lines(sym, M)}
    S, blind, start = {s.r["n"]: s for s in states(sym, M)}, 0, gate.now()
    seen_to = start.astimezone(chart.NY).minute
    slept = missed(sym, S, last)                           # what happened between my look and now
    late = today("wakes")[-SHORTS:]
    few = not (len(late) == SHORTS and all(r["why"] in ("short", "cross") for r in late))
    me = "%d %s" % (os.getpid(), start.isoformat())
    fast, crossed = above(sym, M), False
    f = record.hold("eyes")
    f.write(me)
    f.close()
    print("my eyes are on %s, now %.2f" % (sym, p), flush=True)
    try:
        backup()
    except (OSError, subprocess.SubprocessError):
        pass
    while True:
        time.sleep(15)
        if open(f.name).read() != me:
            print("newer eyes took over. Nothing to do.")
            return
        os.utime(f.name)                                   # the alarm sees that somebody is watching
        try:
            left, p, blind, held = gate.minutes_left(), gate.last_price(sym), 0, gate.running()
        except (RuntimeError, OSError, ValueError, KeyError, TypeError) as e:
            blind += 1
            if blind < 20:
                continue
            return wake("blind", sym, None, "no price for five minutes (%s)." % repr(e)[:100])
        if left is None or left <= gate.FLAT or left <= gate.LAST and not held:
            print("no new trade can open any more today and none is open. My eyes close.")
            return
        for r in today("shapes", sym):                     # also one that I named after the eyes went on
            S.setdefault(r["n"], State(r))
        now_ = gate.now().astimezone(chart.NY)
        fresh = bool(T.feed(now_.hour * 60 + now_.minute, p)) or fresh
        if now_.minute != seen_to:                         # a minute has ended: its candle holds prices between two of my questions (the manager's find, 30 Dec 2026)
            try:
                slept.update({x.r["n"]: "dead" if x.now == "dead" else "go" for x in states(sym, [b for b in chart.day(sym)[0] if chart.local(b).hour * 60 + chart.local(b).minute < now_.hour * 60 + now_.minute])
                              if x.r["n"] in S and (x.broke and not S[x.r["n"]].broke or x.now == "dead" != S[x.r["n"]].now)})
                seen_to = now_.minute
            except (SystemExit, RuntimeError, OSError, ValueError, KeyError, TypeError):
                pass                                       # asked again a quarter of a minute later
        hit = [(n, s.feed(p)) for n, s in S.items() if not answered(n)]
        late_ = {n for n, what in hit if not what and n in slept}
        hit = [(n, what or slept.pop(n, None)) for n, what in hit]
        note = lambda n, what: (moment(sym, S[n].r, what) if n in late_ else "") + "Price now: %.2f." % p
        for n, what in hit:
            if what == "go":
                other = any(r["symbol"] == sym and r["side"] != S[n].r["side"] for r in held.values())
                return wake("go", sym, p, "number %d reached its go price. %s Trade it, or name the rule that forbids it.%s" % (n, note(n, what), TURN if other else ""))
        for n, what in hit:
            if what == "dead":
                return wake("dead", sym, p, "number %d is dead. %s What is there now?" % (n, note(n, what)))
        if not low < p < high:
            return wake("price", sym, p, "%s is at %.2f, %s." % (sym, p, "above %.2f" % high if p >= high else "below %.2f" % low))
        if now_.minute % 5 == 1 and now_.second < 16:      # a 5 minute candle has just closed
            try:
                M = chart.day(sym)[0]
                mine |= {r["n"] for r in today("lines", sym) if r["kind"] != "none" and r["t"] >= start.isoformat()}
                hold = {r["n"] for r in lines(sym, M)}
                crossed = fast is not None and above(sym, M) not in (fast, None)
            except (SystemExit, RuntimeError, OSError, ValueError, KeyError, TypeError):
                hold = mine                                # asked again after the next candle
            plan = held or any(s.now in ("open", "broke") for s in S.values())      # a line that only helps me read the chart wakes nobody (our partner, 30 Dec 2026)
            if mine - hold and plan:
                return wake("line", sym, p, "a candle has closed beyond my line %d. What does that change?" % min(mine - hold))
        quiet = since("looks", start)
        if fresh and quiet >= SHORT:
            return wake("turn", sym, p, "the price has turned. What is forming?")
        if crossed and few and quiet >= SHORT:             # the same floor as a turn: a look a moment ago needs no second one
            return wake("cross", sym, p, "on the 5 minute chart the averages have crossed. Is the market still what I called it?")
        if few and quiet >= SHORT and any(s.now == "open" for s in S.values()):
            return wake("short", sym, p, "what I named is still open. Does it look the same, and does my line still hold?")
        if quiet >= ALARM:
            return wake("alarm", sym, p, "%d minutes without a look." % ALARM)


def alarm():
    """Not my eyes, only the bell: it rings when nobody has watched for four minutes."""
    import gate
    me = "%d %s" % (os.getpid(), gate.now().isoformat())
    f = record.hold("alarm")
    f.write(me)
    f.close()
    eyes, start = os.path.join(os.path.dirname(f.name), "eyes"), time.time()
    print("the alarm is on", flush=True)
    while True:
        time.sleep(30)
        if open(f.name).read() != me:
            print("a newer alarm took over. Nothing to do.")
            return
        os.utime(f.name)                                   # a sign of life: every look asks for it
        try:
            left, held = gate.minutes_left(), gate.running()
        except (RuntimeError, OSError, ValueError, KeyError, TypeError):
            continue
        if left is not None and (left <= gate.FLAT or left <= gate.LAST and not held):
            print("the day is over. The alarm is off.")
            return
        seen = max(start, os.path.getmtime(eyes) if os.path.exists(eyes) else 0)
        if left is not None and time.time() - seen > 240:
            record.add("wakes", why="nobody", symbol="QQQ", price=None)
            print("WAKE UP: my eyes have been shut for four minutes. Look, then put on my eyes and this alarm again.", flush=True)
            return


# ---- after the close
def score():
    """How every named one ended, and the Ms and Ws of the day that I didn't name. Counted by the program, without money."""
    import chart
    import gate
    if gate.minutes_left() is not None:
        raise SystemExit("NOT NOW: the market is open.")
    done = {r["shape"] for r in record.read("ends")}
    for sym in chart.SYMBOLS:
        R = today("shapes", sym)
        if not R and sym != "QQQ":
            continue
        M = chart.day(sym)[0]
        P = list(path(M))
        tip = {s.r["n"]: s.tip and s.now != "dead" for s in states(sym, M)}
        for r in R:
            if r["n"] not in done:
                s, res, height = State(r), "never reached its go price", abs(r["go"] - r["dead"])
                for m, p in P:
                    if m > minute(r) and res not in ("full", "failed"):
                        s.feed(p)
                        res = ("failed" if s.now == "dead" else "full" if (p - r["go"]) * s.s >= height else "neither") if s.broke else "died" if s.now == "dead" else res
                first, live = None, State(r)               # with its own stop and take, traded or not
                for m, p in P:
                    if m > minute(r) and not first:
                        live.feed(p)
                        if live.broke:
                            move = (p / r["go"] - 1) * 100 * s.s
                            first = "stop" if move <= -r["stop"] else "take" if move >= r["take"] else None
                first = first or ("neither" if s.broke else None)
                won = None if not first else -1.0 if first == "stop" else r["take"] / r["stop"] if first == "take" else (P[-1][1] / r["go"] - 1) * 100 * s.s / r["stop"]      # in units of its own risk
                small, after = abs(r["go"] / r["dead"] - 1) * 100 < gate.FLOOR[sym], None      # the owner, 30 Dec 2026, 12:01: "Keep trading them", counted apart
                if s.broke:                                # after its own dead price: on to the stop, or back over the go price? (our partner, 30 Dec 2026)
                    q, hurt, stop_ = State(r), False, r["go"] * (1 - s.s * r["stop"] / 100)
                    for m, p in P:
                        if m > minute(r) and not after:
                            q.feed(p)
                            hurt = hurt or q.broke and q.now == "dead"
                            after = hurt and ("stop" if (stop_ - p) * s.s >= 0 else "back" if (p - r["go"]) * s.s > 0 else None)
                how = next((t["entry"] for t in today("trades") if t["what"] == "in" and t.get("shape") == r["n"]), "passed" if any(x["shape"] == r["n"] for x in today("passes")) else "no answer" if s.broke else "not traded")
                real = r["kind"] > 2 or any(x[0] == r["kind"] and abs(r["go"] / x[2] - 1) <= near(sym) / 100 for x in drawn(turns(sym, M, SMALL if r.get("tiny") else 1).all, P))
                record.add("ends", shape=r["n"], result=res, answer=how, real=real, first=first, small=small, tiny=bool(r.get("tiny")), won=None if won is None else round(won, 2), after=after or None, tip=bool(tip.get(r["n"])))      # named while it grew and never complete: it counts as one that was none (our partner, 30 Dec 2026)
                print("number %d, %s: %s; %s%s" % (r["n"], SETUPS[r["kind"]], res, how, "" if real else "; it never became one: counted as a shape that was none"))
        if sym == "QQQ" and not any(True for _ in today("missed")):
            L = today("looks", sym)
            first = minute(L[0]) if L else 1440
            D_ = [x for x in drawn(turns(sym, M).all, P) if first <= x[1] < 930]
            gone = [x for x in D_ if not any(r["kind"] == x[0] and abs(r["go"] / x[2] - 1) <= near(sym) / 100 for r in R)]
            record.add("missed", drawn=len(D_), missed=[list(x) for x in gone])
            print("Ms and Ws since my first look: %d, named by me: %d. Not named:" % (len(D_), len(D_) - len(gone)))
            print("\n".join("  one that showed at %s, middle %.2f: %s" % (clock(x[1]), x[2], x[4]) for x in gone) or "  none")
    E_ = [r for r in record.read("ends") if r["shape"] in {x["n"] for x in today("shapes")}]
    for word, X in (("SMALL book, the small Ms and Ws", [r for r in E_ if r.get("tiny")]), ("too small for the smallest stop", [r for r in E_ if r.get("small") and not r.get("tiny")]), ("the others", [r for r in E_ if not r.get("small") and not r.get("tiny")])):
        print("%s: %d named, %d reached their go price, %d right before their own dead price, %d wrong there; of those %d went on to the stop and %d came back" % (
            word, len(X), sum(r["result"] in ("full", "failed", "neither") for r in X), sum(r["result"] == "full" for r in X), sum(r["result"] == "failed" for r in X), sum(r.get("after") == "stop" for r in X), sum(r.get("after") == "back" for r in X)))
    print("plans whose dead price was touched only by the tip of a candle: %d" % sum(bool(r.get("tip")) for r in E_))
    room()
    same_bet()
    import loop
    loop.score(chart.day("QQQ")[0])
    W, L = [r for r in today("wakes") if r["why"] != "nobody"], today("looks")
    slow = sum(not any(0 <= minute(x) - minute(w) <= 3 for x in L) for w in W)
    said = {r["look"] for f in ("shapes", "waits") for r in today(f)} | {r["look"] for r in today("trades") if r["what"] == "in"}
    print("woken %d times, no look within 3 minutes %d times | eyes found shut %d times | looks without a name or a \"nothing\": %d of %d" % (
        len(W), slow, sum(r["why"] == "nobody" for r in today("wakes")), sum(x["n"] not in said for x in L), len(L)))


if __name__ == "__main__":
    a = sys.argv[1:]
    todo = dict(on=(on, 1), watch=(on, 3), alarm=(alarm, 0), name=(name, 8), nothing=(nothing, 1), aim=(aim, 3), market=(market, 4), line=(line, 4), noline=(noline, 2), score=(score, 0))
    todo["pass"] = (leave, 3)
    todo["ready"] = (ready, 2 if len(a) == 3 else 0)
    if a[:1] == ["line"] and (len(a) != 5 or a[2] not in KINDS):
        sys.exit(__doc__)
    if not a or a[0] not in todo or len(a) != 1 + todo[a[0]][1] or a[0] in ("on", "watch", "line", "noline") and a[1] not in ("QQQ", "TQQQ"):
        sys.exit(__doc__)
    todo[a[0]][0](*a[1:])
