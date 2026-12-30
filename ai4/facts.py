"""The fact checker. It looks up words in the real candles and in the record. It asks no AI, and it never holds up a stop or a close.

  python3 ai4/facts.py "a sentence"      how it would be judged. Nothing is saved and nothing counts against me

Only what is found is saved as a fact, in the program's own words. My own words are always saved as opinion.
  FACT      a sentence that says only things that can be looked up, all found
  OPINION   a sentence without numbers; or one that says it is a view (because, I think, my guess, it looks) and whose
            looked-up parts are all true
            Also what I see on the chart, with its time and price: "I see a W with its middle at 612.40 at 10:14"
  REFUSED   a number, time or event that is not found, or a number the program can't look up. The text goes back whole

How a fact is written, times in New York, prices with cents. Commas, "and" and small words (the, was, at) don't matter:
  QQQ high 612.40 at 10:14          day high, day low; "so far" for how it stood at that minute
  open 610.05      price 612.40 at 10:14      close 612.31 at 10:14      volume 120000 at 10:14
  VWAP 611.20 at 10:14      5 min EMA 9 611.80 at 10:14 (1, 3 or 5; EMA 9 or 21)      5 min RSI 61 at 10:14
  5 min upper band 613.10 at 10:14  (or lower)      price above VWAP at 10:14      crossed below 612.00 at 10:14
  new high at 10:14      rose 0.40% from 10:14 to 11:02      fell 0.20% since the open at 10:14
  trade 3 was up, filled at 612.40, hit its stop, closed at 610.55, lost 1.85 dollars
  call 12 was up, 80% sure, and right      15 of 30 calls at 80% sure were right      idea 2 failed
  fact 7      fact 7 of look 12       "on 2026-12-28" in the sentence for another day

A thing that never happened, written as a fact: no new trades for the rest of the day. A number read slightly wrong: three
in one day do the same. A sentence the program can't read costs nothing. "I don't know" costs nothing."""
import datetime as D
import os
import re
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "trader-desk")]
import record  # noqa: E402

NEAR, LATE, STRIKES = .10, 5, 3                            # percent, minutes: closer than this is a misreading, not an invention
STRONG = re.compile(r"\b(i think|i guess|my guess|i expect|i plan|i will|i would|next time|my rule|maybe|perhaps|i don't know)\b")
WEAK = re.compile(r"\b(because|since buyers|since sellers|so that|therefore|means?|meant|looks?|looked|seems?|seemed|suggests?|suggested|shows?|showed|"
                  r"likely|probably|fooled|should|felt|feels?|caused|led to|thanks to|due to|as a result|which is why)\b")
SEEN = re.compile(r"\b(i see|i saw|seen on the chart)\b")
NOT = re.compile(r"\b(not|never|no|none|without|neither|nor|cannot)\b|n't\b")
TENS = r"(?:twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety)"
TIMES = re.compile(r"\b(twice|thrice|eleven|twelve|\w+teen|%s(?:[ -]\w+)?|(?:a|one|\w+) (?:hundred|thousand|million)|dozens?|half past|quarter (?:past|to)|\w+ o'clock|"
                   r"(?:one|two|three|four|five|six|seven|eight|nine|ten|several|many) (?:times|percent|dollars?|cents?|points?|in a row|(?:\w+ )?(?:trades|calls|candles|touches|tests|bounces|minutes|hours|days|out of|of)))\b" % TENS)
GLUE = set("the a an of at was is were be been its it in on with to from had has day day's days today today's stood made reached printed marked "
           "set session session's new-york time minute's then there that this and between came traded-at ended ending finished".split())
SAME = {"highest": "high", "lowest": "low", "opened": "open", "opening": "open", "closed": "close", "closing": "close", "traded": "price",
        "trading": "price", "touched": "price", "long": "up", "short": "down", "bought": "up", "sold-short": "down", "climbed": "rose", "gained": "rose",
        "risen": "rose", "dropped": "fell", "declined": "fell", "fallen": "fell", "over": "above", "under": "below", "broke": "crossed",
        "entered": "filled", "made-money": "won", "correct": "right", "certain": "sure", "certainty": "sure"}
N, T, P, D_ = r"(\d+(?:\.\d+)?)", r"T(\d\d:\d\d)", r"P(\d+(?:\.\d+)?)", r"(?: D(\d{4}-\d\d-\d\d))?"
S, LINE = r"(?:(qqq|tqqq) )?", r"(vwap|(?:S[135] )?E(?:9|21)|\d+\.\d+)"
CUT = re.compile(r";|,(?!\d)|\b(?:and|but|because|so|which|while)\b(?! far)")
CHECKABLE = re.compile(r"\b(vwap|ema|rsi|bands?|average|highs?|lows?|stops?|stopped|trades?|calls?|ideas?|crossed|crossing|touch\w*|bounc\w*|test(?:ed|s)|reach\w*|"
                       r"above|below|through|rose|rall\w+|fell|dropped|climbed|crash\w*|broke\w*|doubled|tripled|halved|filled|won|lost (?:money|dollars)|peaked|topped|bottomed|slid|slipped|sank|jumped|popped|exited|opened|prints?|printed)\b")
PART = {"morning": (0, 120), "midday": (120, 270), "afternoon": (270, 390)}      # minutes after 09:30: to 11:30, to 14:00, to 16:00


HOW = (("trade", "trade 3 was up, filled at 612.40, hit its stop, closed at 610.55"), ("call", "call 12 was up, 80% sure, and right"), ("idea", "idea 2 failed"),
       ("vwap", "VWAP 611.20 at 10:14, or: price above VWAP at 10:14"), ("ema", "5 min EMA 9 611.80 at 10:14"), ("rsi", "5 min RSI 61 at 10:14"), ("band", "5 min upper band 613.10 at 10:14"),
       ("vol", "volume 120000 at 10:14"), ("%", "rose 0.40% from 10:14 to 11:02"), ("percent", "fell 0.20% since the open at 10:14"), ("high", "QQQ high 612.40 at 10:14"), ("low", "QQQ low 608.10 at 14:05"),
       ("clos", "close 612.31 at 10:14"), ("open", "open 610.05"), ("", "price 612.40 at 10:14"))


def how(text):
    """The right way to write the kind of fact that this sentence seems to hold."""
    return next(form for word, form in HOW if word in text.lower())


class Wrong(Exception):
    """kind: "invented", "misread" or "unclear"."""
    def __init__(self, kind, why):
        super().__init__(why)
        self.kind = kind


def minute(t):
    return int(t[:2]) * 60 + int(t[3:]) - 570


def clock(m):
    return "%02d:%02d" % divmod(m + 570, 60)


class World:
    """What can be looked up: today's candles, other days' candles and the record. The checks put a made-up one in its place."""
    def __init__(self):
        self.kept = {}

    def now(self):
        """(today, minutes after 09:30, first minute whose price is still the free live feed)"""
        from chart import NY
        t = D.datetime.now(NY)
        m = t.hour * 60 + t.minute - 570
        return t.date().isoformat(), m, m - 16

    def candles(self, sym, date):
        """{minute after 09:30: (time, open, high, low, close, volume)}, in the form chart.py uses."""
        if (sym, date) not in self.kept:
            import live_chart as L
            from chart import NY, day, local
            today, m, _ = self.now()
            if date == today and m < 407:
                B = day(sym)[0]
            else:
                a = D.datetime.fromisoformat(date + "T09:30").replace(tzinfo=NY).astimezone(D.timezone.utc)
                B = [(b["t"][:16], b["o"], b["h"], b["l"], b["c"], b["v"]) for b in
                     L.get(sym, "bars", feed="sip", timeframe="1Min", limit=1000, start=L.z(a), end=L.z(a + L.MIN * 389))]
            self.kept[sym, date] = {local(b).hour * 60 + local(b).minute - 570: b for b in B}
        return self.kept[sym, date]

    def rows(self, name):
        return record.read(name)


def close_to(said, real, word, kind="price"):
    """True when said is real, at the decimals it was written with. Otherwise says how wrong it is."""
    places = len(word.split(".")[1]) if "." in word else 0
    room = max(.5 * 10 ** -places if places else .05 if kind == "price" else .5, .005) + 1e-6
    if kind == "volume":
        room = max(1, real * .005)
    if abs(said - real) <= room:
        return
    near = dict(price=abs(real) * NEAR / 100, percent=.05, rsi=3, volume=real * .05, money=1)[kind]
    raise Wrong("misread" if abs(said - real) <= near else "invented", "%s is not right: it was %.*f" % (word, 0 if kind == "volume" else 2, real))


class Look:
    def __init__(self, world):
        self.w = world

    def day(self, sym, date):
        today, now, live = self.w.now()
        sym, date = (sym or "qqq").upper(), date or today
        B = self.w.candles(sym, date) if date <= today else {}
        if date == today:
            B = {m: b for m, b in B.items() if m <= now}
        if not B:
            raise Wrong("unclear", "there are no candles of %s for %s" % (sym, date))
        return sym, date, B, (live if date == today and now < 407 else 999)

    def at(self, t, B):
        m = minute(t)
        if m not in B:
            raise Wrong("invented" if m > max(B) or m < 0 else "unclear", "there is no candle at %s" % t)
        return m

    def soft(self, live, m, f):
        """The last 16 minutes come from one exchange: a difference there can be the feed's, so it is never called invented."""
        try:
            return f()
        except Wrong as e:
            raise Wrong("misread", str(e)) if m >= live and e.kind == "invented" else e

    def around(self, m, B, happened):
        """An event that did not happen in minute m: a misread time when it happened close by, else invented."""
        if happened(m):
            return
        near = [k for k in range(m - LATE, m + LATE + 1) if k in B and happened(k)]
        raise Wrong("misread" if near else "invented", "that did not happen at %s%s" % (clock(m), ", but at " + clock(near[0]) if near else ""))

    def value(self, line, m, B):
        import chart
        if re.fullmatch(r"\d+\.\d+", line):
            return float(line)
        size = int(re.search(r"S(\d)", line)[1]) if "S" in line else 5
        x = chart.measures([B[k] for k in sorted(B) if k <= m], size)
        return x["vwap"][-1] if line == "vwap" else x["e9" if line.endswith("E9") else "e21"][-1]

    # one method for each pattern in FORMS; each returns the fact in the program's own words
    def price(self, sym, v, t, date):
        sym, date, B, live = self.day(sym, date)
        m = self.at(t, B)
        _, o, h, lo, c, vol = B[m]

        def f():
            if not lo - .005 <= float(v) <= h + .005:
                close_to(float(v), min(max(float(v), lo), h), v)
        self.soft(live, m, f)
        return "%s traded at %s in the minute %s on %s" % (sym, v, t, date)

    def ends(self, sym, v, t, date):
        sym, date, B, live = self.day(sym, date)
        if not t and (max(B) < 389 or 389 >= live):
            raise Wrong("unclear", "the day is not over: say at what time")
        m = self.at(t, B) if t else max(B)
        self.soft(live, m, lambda: close_to(float(v), B[m][4], v))
        return "%s closed the minute %s at %.2f on %s" % (sym, clock(m), B[m][4], date)

    def bar(self, sym, which, v, t, date):
        sym, date, B, live = self.day(sym, date)
        m = self.at(t, B)
        real = B[m][dict(open=1, high=2, low=3, close=4)[which]]
        self.soft(live, m, lambda: close_to(float(v), real, v))
        return "%s candle of the minute %s: %s %.2f on %s" % (sym, t, which, real, date)

    def starts(self, sym, v, date):
        sym, date, B, _ = self.day(sym, date)
        if 0 not in B:
            raise Wrong("unclear", "the first candle is missing")
        close_to(float(v), B[0][1], v)
        return "%s opened at %.2f on %s" % (sym, B[0][1], date)

    def extreme(self, sym, which, v, far, t, date):
        sym, date, B, live = self.day(sym, date)
        k, best = (2, max) if which == "high" else (3, min)
        until = self.at(t, B) if t and far else max(B)
        real = best(b[k] for m, b in B.items() if m <= until)
        self.soft(live, until, lambda: close_to(float(v), real, v))
        if t and not far:
            self.around(self.at(t, B), B, lambda m: abs(B[m][k] - real) < .005)
        return "%s day %s %.2f%s on %s" % (sym, which, real, " as it stood at " + t if far else " at " + t if t else "", date)

    def level(self, sym, line, v, t, date):
        sym, date, B, live = self.day(sym, date)
        m = self.at(t, B)
        real = self.value(line, m, B)
        self.soft(live, m, lambda: close_to(float(v), real, v))
        return "%s %s %.2f at %s on %s" % (sym, named(line), real, t, date)

    def rsi(self, sym, size, v, t, date):
        import chart
        sym, date, B, live = self.day(sym, date)
        m, size = self.at(t, B), int(size or 5)
        real = chart.measures([B[k] for k in sorted(B) if k <= m], size)["rsi"][-1]
        if real is None:
            raise Wrong("invented", "there was no RSI yet at " + t)
        self.soft(live, m, lambda: close_to(float(v), real, v, "rsi"))
        return "%s %d min RSI %.0f at %s on %s" % (sym, size, real, t, date)

    def band(self, sym, size, which, v, t, date):
        import chart
        sym, date, B, live = self.day(sym, date)
        m, size = self.at(t, B), int(size or 5)
        real = chart.measures([B[k] for k in sorted(B) if k <= m], size)["band"][-1]
        if real is None:
            raise Wrong("invented", "there were no bands yet at " + t)
        real = real[which == "upper"]
        self.soft(live, m, lambda: close_to(float(v), real, v))
        return "%s %d min %s band %.2f at %s on %s" % (sym, size, which, real, t, date)

    def volume(self, sym, v, t, date):
        sym, date, B, live = self.day(sym, date)
        m = self.at(t, B)
        self.soft(live, m, lambda: close_to(float(v), B[m][5], v, "volume"))
        return "%s volume %.0f in the minute %s on %s" % (sym, B[m][5], t, date)

    def side(self, sym, way, line, t, date):
        sym, date, B, live = self.day(sym, date)
        s = 1 if way == "above" else -1
        self.soft(live, self.at(t, B), lambda: self.around(self.at(t, B), B, lambda m: s * (B[m][4] - self.value(line, m, B)) > 0))
        return "%s was %s %s at %s on %s" % (sym, way, named(line), t, date)

    def cross(self, sym, way, line, t, date):
        sym, date, B, live = self.day(sym, date)
        s = 1 if way == "above" else -1
        gap = lambda m: s * (B[m][4] - self.value(line, m, B))
        self.soft(live, self.at(t, B), lambda: self.around(self.at(t, B), B, lambda m: m - 1 in B and gap(m - 1) <= 0 < gap(m)))
        return "%s closed from one side to %s %s at %s on %s" % (sym, way, named(line), t, date)

    def fresh(self, sym, which, t, date):
        sym, date, B, live = self.day(sym, date)
        k, s = (2, 1) if which == "high" else (3, -1)
        first = lambda m: m > 0 and all(s * (B[m][k] - B[j][k]) > 0 for j in B if j < m)
        self.soft(live, self.at(t, B), lambda: self.around(self.at(t, B), B, first))
        return "%s made a new day %s at %s on %s" % (sym, which, t, date)

    def move(self, sym, way, p, a, b, date):
        sym, date, B, live = self.day(sym, date)
        y = self.at(b, B)
        start = B[self.at(a, B)][4] if a else B[min(B)][1]
        real = (B[y][4] / start - 1) * 100
        self.soft(live, y, lambda: close_to(float(p) * (1 if way == "rose" else -1), real, p, "percent"))
        return "%s moved %+.2f%% from %s to %s on %s" % (sym, real, a or "the open", b, date)

    def one(self, name, n):
        r = next((r for r in self.w.rows(name) if r["n"] == int(n)), None)
        if not r or name == "trades" and r["what"] != "in":
            raise Wrong("invented", "%s %s is not in the record" % (name[:-1], n))
        return r

    def trade(self, n, said):
        r, T_ = self.one("trades", n), [x for x in self.w.rows("trades") if x.get("trade") == int(n)]
        fill = next((x for x in T_ if x["what"] == "filled"), None)
        out = next((x for x in T_ if x["what"] == "out"), None)
        s, own = 1 if r["side"] == "up" else -1, []

        def must(x, what):
            if not x:
                raise Wrong("invented", "the record does not show that trade %s %s" % (n, what))
        for w in attributes(said, r"up|down|qqq|tqqq|open|(?:filled|close|stop|take|risk|won|lost) " + N + r"(?: dollars)?|(?:hit )?(?:stop|take)|out(?:stop|take|hand)(?: " + N + r")?|\d+ shares"):
            k, _, v = w.replace(" dollars", "").replace("hit ", "").partition(" ")
            if v == "shares":
                must(r.get("qty") == int(k), "had %s shares" % k)
                own.append(w)
                continue
            if k[:3] == "out":                             # "stopped at 610.55": it ended that way, and at that price
                must(out and (out["why"] == k[3:] or k == "outhand" and out["why"].startswith("by hand")), "ended " + ("by hand" if k == "outhand" else "at its " + k[3:]))
                if v:
                    must(out["price"], "has a known closing price")
                    close_to(float(v), out["price"], v)
                own.append(("closed by hand" if k == "outhand" else "ended at its " + k[3:]) + (" at " + v if v else ""))
                continue
            if k in ("up", "down"):
                must(r["side"] == k, "was " + k)
            elif k in ("qqq", "tqqq"):
                must(r["symbol"].lower() == k, "was on " + k.upper())
            elif k == "open":
                must(not out, "is open")
            elif k in ("stop", "take") and not v:
                must(out and out["why"] == k, "ended at its " + k)
            else:
                must(fill or k in ("stop", "take", "risk"), "was filled")
                must(out and out["price"] or k not in ("close", "won", "lost"), "has a known closing price")
                now = fill or r
                real = (fill["fill"] if k == "filled" else out["price"] if k == "close" else s * (out["price"] - fill["fill"]) * r.get("qty", 1) if k in ("won", "lost") else now[k])
                close_to(float(v) * (-1 if k == "lost" else 1), real, v, "money" if k in ("won", "lost", "risk") else "price")
            own.append(w)
        return "trade %s: %s" % (n, ", ".join(own))

    def call(self, n, said):
        r, own = self.one("calls", n), []
        got = next((x["result"] for x in self.w.rows("scores") if x["call"] == int(n)), None)
        for w in attributes(said, r"up|down|qqq|tqqq|right|wrong|unclear|unresolved|" + P + r"(?: sure)?"):
            if w in ("up", "down"):
                ok = r["side"] == w
            elif w in ("qqq", "tqqq"):
                ok = r["symbol"].lower() == w
            elif w[0] == "P":
                ok = float(w[1:].split()[0]) == (r.get("sure") if "sure" in w else r["pct"])
            else:
                ok = got == w
            if not ok:
                raise Wrong("invented", "the record does not show that call %s was %s" % (n, w.replace("P", "")))
            own.append(re.sub(r"P([\d.]+)", r"\1%", w))
        return "call %s: %s" % (n, ", ".join(own))

    def count(self, a, b, sure, part):
        got = {x["call"]: x["result"] for x in self.w.rows("scores") if x["result"] in ("right", "wrong", "unclear")}
        R = [r for r in self.w.rows("calls") if r["n"] in got and (not sure or r.get("sure") == int(float(sure))) and (not part or part_of(r) == part)]
        right = sum(got[r["n"]] == "right" for r in R)
        if (right, len(R)) != (int(float(a)), int(float(b))):
            raise Wrong("invented", "the count is %d of %d" % (right, len(R)))
        return "%d of %d calls were right%s%s" % (right, len(R), " at %s%% sure" % sure if sure else "", " in the " + part if part else "")

    def idea(self, n, what):
        self.one("ideas", n)
        kinds = [r for r in self.w.rows("results") if r["idea"] == int(n)]
        ok = any(r["kind"] == "dropped" if what == "dropped" else r["kind"] == "practice" and r["passed"] == (what == "passed") for r in kinds)
        if not ok:
            raise Wrong("invented", "the record does not show that idea %s %s" % (n, what))
        return "idea %s %s" % (n, what)

    def fact(self, n, look):
        R = self.w.rows("looks")
        r = self.one("looks", look) if look else R[-1] if R else None
        F = (r or {}).get("facts") or []
        if not 1 <= int(n) <= len(F):
            raise Wrong("invented", "there is no fact %s on that look" % n)
        return "look %d: %s" % (r["n"], F[int(n) - 1])


def part_of(r):
    from calls import when
    from chart import NY
    t = when(r).astimezone(NY)
    m = t.hour * 60 + t.minute - 570
    return next((k for k, (a, b) in PART.items() if a <= m < b), None)


def attributes(said, one):
    out, rest = [], said.strip()
    while rest:
        m = re.match(r"(?:%s)(?= |$)" % one, rest)
        if not m:
            raise LookupError
        out.append(m[0])
        rest = rest[m.end():].strip()
    return out


def named(line):
    return line.replace("vwap", "VWAP").replace("E", "EMA ").replace("S", "").replace(" EMA", " min EMA") if not line[0].isdigit() else line


FORMS = [(getattr(Look, f), re.compile(p)) for f, p in (
    ("bar", S + r"bar (open|high|low|close) " + N + " " + T + D_),
    ("extreme", S + r"(high|low) " + N + r"(?: (sofar))?(?: " + T + ")?" + D_), ("level", S + r"(vwap|(?:S[135] )?E(?:9|21)) " + N + " " + T + D_),
    ("rsi", S + r"(?:S([135]) )?rsi " + N + " " + T + D_), ("band", S + r"(?:S([135]) )?(upper|lower) band " + N + " " + T + D_),
    ("cross", S + r"(?:price )?crossed (above|below) " + LINE + " " + T + D_), ("side", S + r"(?:price |close )?(above|below) " + LINE + " " + T + D_),
    ("fresh", S + r"new (high|low) " + T + D_), ("volume", S + r"volume " + N + " " + T + D_),
    ("move", S + r"(?:price )?(rose|fell) " + P + "(?: " + T + "| since open| open) " + T + D_),
    ("price", S + r"(?:last )?(?:price |hit |price hit )?(\d+\.\d\d)" + " " + T + D_), ("ends", S + r"close " + N + "(?: " + T + ")?" + D_), ("starts", S + r"open " + N + D_),
    ("count", N + " " + N + r" calls (?:" + P + r" sure )?right(?: (morning|midday|afternoon))?"),
    ("fact", r"F(\d+)(?: L(\d+))?"), ("idea", r"I(\d+) (passed|failed|dropped)"))]
OWN = [(getattr(Look, f), re.compile(p)) for f, p in (("trade", r"TR(\d+) (.+)"), ("call", r"CA(\d+) (.+)"))]
OPEN_END = re.compile(r"(TR|CA)(\d+)((?: (?:qqq|tqqq|open|dollars|sure|right|wrong|unclear|unresolved|up|down|hit|stop|take|filled|close|risk|won|lost|shares|outstop|outtake|outhand|P?\d+(?:\.\d+)?))*)")
# Other words for the same thing (the owner, 29 Dec 2026). Only names; what they claim is looked up like everything else.
ALIKE = [(re.compile(a), b) for a, b in (
    (r"\b(?:opening|first|open) (?:print|price|trade)\b|\b(?:started|began|kicked off) (?:the )?(?:day|session)\b", " open "),
    (r"\b(?:last|closing|final) print\b|\b(?:closing|final) price\b|\b(?:finished|ended|settled|wrapped up) (?:the )?(?:day|session)\b|\bsettled(?= at\b)", " close "),
    (r"\bhod\b|\b(?:topped out|peaked)(?= at\b)", " high "), (r"\blod\b|\bbottomed(?: out)?(?= at\b)", " low "), (r"\bvol\b", " volume "),
    (r"\b(?:slipped|slid|sank|shed|lost)(?=\s+P\d)", " fell "), (r"\b(?:rallied|jumped|popped|advanced|added)(?=\s+P\d)", " rose "),
    (r"\b(?:candle|bar)(?:'s)?(?!\w)", " bar "), (r"\bbar\s+(?:(?:at|of|from)\s+)?(T\d\d:\d\d)", r" \1 bar "),
    (r"(T\d\d:\d\d)\s+(?:S1\s+)?bar\s+(?:finished|ended|settled|closed|close)\b", r" \1 bar close "))]
ENDED = [(re.compile(a), b) for a, b in (                  # only in a sentence about a trade of the record
    (r"\b(?:(?:was |got )?stopped(?: out)?|(?:got|was|went|came) out (?:at|on|by) (?:the|its|my) stop|exited (?:at|on) (?:the|its|my) stop|hit (?:the|its|my) stop(?= at \d))(?: at)?\b", " outstop "),
    (r"\b(?:took (?:the|its|my) (?:take|profit)|(?:got|was|went|came) out (?:at|on|by) (?:the|its|my) take|exited (?:at|on) (?:the|its|my) take|hit (?:the|its|my) take(?= at \d))(?: at| for)?\b", " outtake "),
    (r"\b(?:(?:was |got )?closed|(?:got|was) out|exited) by hand(?: at)?\b", " outhand "),
    (r"\b(?:(?:got|was|came) out|exited)(?= at \d)", " closed "), (r"\b(\d+) shares? (?:from|at)(?= \d)", r" \1 shares filled "),
    (r"\b(long|short|up|down) from(?= \d)", r" \1 filled "), (r"\bshare\b", " shares "))]


def words(text):
    """The sentence in short: small words gone, times T10:14, percents P0.4, names of lines and record lines as one word."""
    s = " " + text.lower().replace("\u2019", "'").replace("\u2212", "-") + " "
    s = re.sub(r"(?<=\d),(?=\d{3}\b)", "", s)
    s = re.sub(r"\b(20\d\d-\d\d-\d\d)\b", r" D\1 ", s)
    s = re.sub(r"\b(\d{1,2}):(\d\d)\s*(am|pm|a\.m\.|p\.m\.)?(?![\d:])", lambda m: " T%02d:%s " % (int(m[1]) + (12 if (m[3] or "")[:1] == "p" and int(m[1]) < 12 else 0), m[2]), s)
    s = re.sub(r"(\d+(?:\.\d+)?)\s*(?:%|percent\b)", r" P\1 ", s)
    s = re.sub(r"\$\s*(?=\d)", " ", s)
    s = re.sub(r"\b([135])[ -]?(?:minutes?|min|m)\b", r" S\1 ", s)
    s = re.sub(r"\bema[ -]?(9|21)\b|\b(9|21)[ -]?ema\b", lambda m: " E%s " % (m[1] or m[2]), s)
    s = re.sub(r"\baverage price\b", " vwap ", s)
    for k, v in (("trade", "TR"), ("call", "CA"), ("look", "L"), ("idea", "I"), ("fact", "F"), ("lesson", "LE")):
        s = re.sub(r"\b%s\s*#?(\d+)\b" % k, r" %s\1 " % v, s)
    for a, b in ALIKE + (ENDED if " TR" in s else []):
        s = a.sub(b, s)
    if " CA" in s:
        s = re.sub(r"\bwent (?=up\b|down\b|long\b|short\b)", " ", s)
    s = re.sub(r"\bso far\b|\buntil then\b", " sofar ", s)
    s = re.sub(r"\bmade a new (high|low)\b", r" new \1 ", s)
    s = re.sub(r"\bdollars?\b", " dollars ", s)
    s = re.sub(r"[,;()\"]|\.(?!\d)|:(?!\d)", " ", s)
    s = " ".join(w for w in (SAME.get(w, w) for w in s.split()) if w not in GLUE)
    s = re.sub(r"\b(price|close|open)( price)+\b", r"\1", s)
    s = re.sub(r"^((?:t?qqq )?)(T\d\d:\d\d) (.*\d.*|price .*|above .*|below .*|crossed .*)$", r"\1\3 \2", s)      # "At 10:14 the price was ..."
    s = re.sub(r"^((?:t?qqq )?)(T\d\d:\d\d) (bar (?:open|high|low|close) \d\S*)", r"\1\3 \2", s)
    s = re.sub(r"\b(high|low) sofar (T\d\d:\d\d) (\d\S*)", r"\1 \3 sofar \2", s)                                   # "The high so far at 10:14 was ..."
    s = re.sub(r"^((?:t?qqq )?(?:(?:S[135] )?(?:E9|E21|rsi|(?:upper|lower) band)|vwap|volume|price|close|bar (?:open|high|low|close))) (T\d\d:\d\d) (\d\S*)(?= D|$)", r"\1 \3 \2", s)
    return re.sub(r"\b(high|low) sofar (\d\S*)", r"\1 \2 sofar", s)


def fact(form, short, eye):
    f, p = form
    m = p.fullmatch(short)
    return f(eye, *m.groups()) if m else None


def whole(text, eye):
    """The facts in a sentence that is nothing but facts, or None."""
    short = words(text)
    for form in FORMS + OWN:
        try:
            got = fact(form, short, eye)
        except LookupError:
            got = None
        if got:
            return [got]
    out = []
    for piece in re.split(r";|,(?!\d)|\band\b", text):
        if not piece.strip():
            continue
        got = None
        for form in FORMS + OWN:
            try:
                got = fact(form, words(piece), eye)
            except LookupError:
                pass
            if got:
                break
        if not got:
            return None
        out.append(got)
    return out if len(out) > 1 else None


def beside(text, eye):
    """The facts in a sentence that joins whole facts with a remark: "QQQ closed at 612.31 at 10:14, and buyers stepped in". Every part with
    a number must be a whole fact and true. The remark must hold nothing that could be looked up. Otherwise None."""
    facts, remark = [], False
    for piece in CUT.split(text):
        low = piece.lower().replace("\u2019", "'")
        if not re.search(r"\w", low):
            continue
        if re.search(r"\d", low):
            got = whole(piece, eye)
            if not got:
                return None
            facts += got
        elif TIMES.search(low) or CHECKABLE.search(low):
            return None
        else:
            remark = True
    return facts if facts and remark else None


def judge(text, world=None):
    """One sentence: ("fact" or "opinion", the facts found in it). Raises Wrong when it may not be saved."""
    eye, low, short = Look(world or World()), text.lower().replace("\u2019", "'"), words(text)
    counted = bool(re.search(r"\d", short) or TIMES.search(low))
    if not counted:
        return "opinion", []
    strong, view, no = STRONG.search(low), STRONG.search(low) or WEAK.search(low), NOT.search(low)
    if not view and not no and not TIMES.search(low):
        got = whole(text, eye)
        if got:
            return "fact", got
    if not strong and not SEEN.search(low):
        got = beside(text, eye)
        if got:
            return "opinion", got                          # the facts in it are kept as facts, the sentence is my opinion
    if not strong and re.search(r"(?<!\S)bar(?!\S)", short) and (re.search(r"(?<!\S)S[35](?!\S)", short) or not re.search(r"(?<!\S)T\d\d:\d\d", short)) and not SEEN.search(low):
        raise Wrong("unclear", "I look up candles of one minute, by their time. Write it like this: close 612.31 at 10:14")
    found, rest = [], short
    for f, p in FORMS:                                     # every looked-up part inside a longer sentence must be true too
        for m in list(re.finditer(r"(?<!\S)(?:%s)(?!\S)" % p.pattern, rest)):
            try:
                found.append(f(eye, *m.groups()))
            except Wrong as e:                             # a time stands elsewhere in the sentence: it may belong to this number
                if " T" not in " " + m[0] and re.search(r"(?<!\S)T\d\d:\d\d", short) and f is not Look.count:
                    raise Wrong("unclear", "I can't tell which time belongs to which number. Write the fact by itself, like this: %s" % how(text))
                raise e
            rest = rest.replace(m[0], " | ", 1)
    for m in list(OPEN_END.finditer(rest)):
        name = "trades" if m[1] == "TR" else "calls"
        eye.one(name, m[2])
        if m[3].strip():
            try:
                found.append((eye.trade if m[1] == "TR" else eye.call)(m[2], m[3]))
            except LookupError:
                continue
        rest = rest.replace(m[0], " | ", 1)
    for k, name in (("L", "looks"), ("I", "ideas"), ("LE", "lessons")):
        for m in re.finditer(r"(?<!\S)%s(\d+)(?!\S)" % k, rest):
            eye.one(name, m[1])
        rest = re.sub(r"(?<!\S)%s\d+(?!\S)" % k, " | ", rest)
    rest = re.sub(r"(?<!\S)(?:S[135] )?E(?:9|21)(?!\S)|(?<!\S)S[135](?!\S)", " | ", rest)       # only the names of lines
    left = re.search(r"\d", rest) or TIMES.search(low)
    if found and no:
        raise Wrong("unclear", "it says something did not happen, beside a number. Write what did happen, by itself")
    if SEEN.search(low):                                   # a sighting: the price must have traded at that time; the shape is not checked
        when_, price = re.findall(r"T(\d\d:\d\d)", rest), re.findall(r"(?<!\S)(\d+\.\d+)(?!\S)", rest)
        if left and (len(when_) != len(price) or not when_ or re.search(r"\d", re.sub(r"T\d\d:\d\d|(?<!\S)\d+\.\d+(?!\S)", "", rest))):
            raise Wrong("unclear", "say what I see with one time and one price for each point")
        for t, v in zip(when_, price):
            eye.price("tqqq" if "tqqq" in rest else None, v, t, None)
        return "opinion", found
    if re.search(r"(?<!\S)T\d\d:\d\d", rest):              # words it can't read, but a price that never traded that day is made up
        other = re.search(r"D(\d{4}-\d\d-\d\d)", rest)
        sym, date, B, _ = eye.day("tqqq" if "tqqq" in rest else None, other and other[1])
        top, floor = max(b[2] for b in B.values()), min(b[3] for b in B.values())
        past = any(0 <= minute(x) <= max(B) for x in re.findall(r"(?<!\S)T(\d\d:\d\d)", rest))      # a price expected later is a plan
        for v in past and re.findall(r"(?<!\S)(\d{2,4}\.\d\d)(?! dollars)(?!\S)", rest) or []:
            if not floor * (1 - NEAR / 100) <= float(v) <= top * (1 + NEAR / 100):
                raise Wrong("invented", "%s never traded at %s on %s" % (sym, v, date))
    if found and not strong and any(CHECKABLE.search(x) and not re.search(r"\d", x) for x in CUT.split(low)):
        raise Wrong("unclear", "beside a number it names something else that happened. Write that by itself, with its time")
    if strong or view and not left:
        return "opinion", found
    raise Wrong("unclear", "the program can't read this. Write the fact by itself, like this: %s. Or say that it is my guess" % how(text))


def sentences(text):
    return [s.strip() for s in re.split(r"(?<=[a-zA-Z%)\"'\d])[.!?]+(?=\s|$)|;|\n", text) if s and re.search(r"\w", s)]


def today_rows(name, world=None):
    from calls import when
    from chart import NY
    day = D.datetime.now(NY).date()
    return [r for r in record.read(name) if when(r).astimezone(NY).date() == day]


def blocked():
    """Why there are no new trades today, or None."""
    W = today_rows("wrong")
    made = [r for r in W if r["kind"] == "invented"]
    if made:
        return 'something was written as a fact today that never happened: "%s"' % made[0]["words"][:120]
    if sum(r["kind"] == "misread" for r in W) >= STRIKES:
        return "%d numbers were read wrong today" % STRIKES


def checked(text, where, world=None):
    """Judges every sentence. All may be saved: {"facts": [...], "opinions": how many}. One may not: nothing is saved, and it stops."""
    facts, opinions, world, bad = [], 0, world or World(), []
    for s in sentences(text):
        try:
            kind, got = judge(s, world)
            facts += got
            opinions += kind == "opinion"
        except Wrong as e:
            bad.append((s, e))
    for s, e in bad:
        if e.kind != "unclear":
            record.add("wrong", kind=e.kind, words=s[:400], why=str(e)[:200], where=where)
    if bad:
        raise SystemExit("REFUSED, nothing saved.\n" + "\n".join('- "%s": %s (%s)' % (s[:160], e, e.kind) for s, e in bad))
    return dict(facts=facts, opinions=opinions)


def panel(sym, M):
    """The numbered facts beside the picture, each with its time. The number is its place, always the same."""
    from chart import local, measures
    t = lambda b: local(b).strftime("%H:%M")
    last, top, low = M[-1], max(M, key=lambda b: b[2]), min(M, key=lambda b: b[3])
    back = lambda k: M[-1 - k] if len(M) > k else M[0]
    move = lambda a: (last[4] / a - 1) * 100
    m5, five = measures(M, 5), M[-5:]
    vw, usual = m5["vwap"][-1], sum(b[5] for b in M) / len(M)
    F = ["last price %.2f at %s" % (last[4], t(last)),
         "day open %.2f; since then %+.2f%%" % (M[0][1], move(M[0][1])),
         "day high %.2f at %s" % (top[2], t(top)), "day low %.2f at %s" % (low[3], t(low)),
         "last 60 minutes %+.2f%%" % move(back(60)[4]), "last 15 minutes %+.2f%%" % move(back(15)[4]),
         "VWAP %.2f; price is %+.2f%% from it" % (vw, (last[4] / vw - 1) * 100),
         "volume of the last 5 minutes is %.1f times the day's usual" % (sum(b[5] for b in five) / len(five) / usual if usual else 0)]
    for size in (5, 3, 1):
        m = measures(M, size)
        F.append("%d min EMA 9 %.2f, EMA 21 %.2f: %s" % (size, m["e9"][-1], m["e21"][-1], "9 above 21" if m["e9"][-1] > m["e21"][-1] else "9 below 21"))
        F.append("%d min bands %.2f to %.2f" % ((size,) + m["band"][-1]) if m["band"][-1] else "%d min bands not ready" % size)
        F.append("%d min RSI %.0f" % (size, m["rsi"][-1]) if m["rsi"][-1] is not None else "%d min RSI not ready" % size)
    return F, round(move(back(60)[4]), 4)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    for s in sentences(sys.argv[1]):
        try:
            k, g = judge(s)
            print("%s: %s%s" % (k.upper(), s, "\n    " + "\n    ".join(g) if g else ""))
        except Wrong as e:
            print("REFUSED (%s): %s\n    %s" % (e.kind, s, e))
