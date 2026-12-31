"""The fact checker. A fact is written in a form, and the program looks it up in the real candles, the record, the broker's account or
the lesson. Everything outside a form is opinion and never becomes a fact. It asks no AI, and it never holds up a stop or a close.

  python3 ai4/facts.py "text"      how it would be judged. It never stops my trades, but wrong prices are counted

I never type a price I have not read on the chart. When I can't read it, I write ? in its place, and the program looks it up:
  [candle | 5m | 10:45 | ?]   open, high, low, close and volume of one finished candle (1m, 3m or 5m; the time is its start)
  [close | 10:47 | ?]   any form below that ends in a price, with ? for the number
A look-up is honest and costs nothing. My row shows how many prices I read, looked up, and got by trying. A wrong price only gets "not right".

  [close | 10:47 | 536.86] Buyers looked tired to me, so I waited.

Parts are separated by | or by commas. QQQ is assumed; for TQQQ I add one more part: [close | 10:47 | 61.20 | TQQQ].
Only the session being traded; after midnight that is still the evening before. New York time. Prices with cents, percents with two decimals and the sign.
  [price | 10:14 | 612.40]   also open, high, low, close: one minute's candle, or with 5m the 5-minute one     [volume | 10:14 | 120000]
  [day open | 610.05]   [day high | 612.40]   [day low | 608.10]   [day close | 611.00]   [high so far | 10:14 | 612.40]
  [vwap | 10:14 | 611.20]   [ema 9 | 5m | 10:14 | 611.80]   [rsi | 5m | 10:14 | 61]   [upper band | 5m | 10:14 | 613.10]
        EMA 9 or 21, RSI and bands always name their candle: 1m, 3m or 5m
  [above | vwap | 10:14]   [crossed below | ema 21 | 1m | 10:14]   [above | 612.00 | 10:14]   [new high | 10:14]
  [rose | 10:14 | 11:02 | 0.40%]   [fell | open | 10:14 | 0.20%]
  [trade 3 | side | long]   shares, filled, stop, take, risk, closed, ended (take, stop, hand), won, lost
  [call 12 | result | right]   side, sure, size
  [count | calls | right | 80% sure]   [count | trades | won]      I ask, the program counts
  [idea 2 | failed]   [fact 7]   [fact 7 | look 12]      fact 7 of the numbered list beside the picture
  [account | cash]   buying power, equity, position      I ask, the program looks
  [quote | lesson 1 | the exact words]   [quote | rules | the exact words of my job page]
  [expect | 612.00]   [plan | 0.40%]      a number of mine: always opinion

Outside a form no numbers, also not in words. Names are fine: trade 3, EMA 9, 5 min.
A form filled in wrongly, a loose number, or a trade, call, idea or time that doesn't exist costs nothing: I put it right and send the whole text again. A well-filled form that says
something that never happened: no new trades for the rest of the day. A number read slightly wrong: three in one day do the same."""
import collections
import datetime as D
import os
import re
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "trader-desk")]
import record  # noqa: E402

TRIES = 3                                                  # wrong prices in a row on one candle: guessing, an alarm (the owner, 30 Dec 2026)
LATE, STRIKES = 5, 3                                       # minutes: closer than this is a misreading, not an invention
ROOM = dict(price=.005, line=.01, percent=.01, rsi=1, money=.005, whole=0)                 # this close to the program's own number is right
ONES = ("one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten")
TENS = r"(?:twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety)"
TIMES = re.compile(r"\b(twice|thrice|eleven|twelve|\w+teen|%s(?:[ -]\w+)?|(?:a|one|\w+) (?:hundred|thousand|million)|dozens?|half past|half an? (?:percent|point|dollar|cent)|quarter (?:past|to)|\w+ o'clock|"
                   r"(?:one|two|three|four|five|six|seven|eight|nine|ten|several|many) (?:times|percent|dollars?|cents?|points?|in a row|(?:\w+ )?(?:trades|calls|candles|touches|tests|bounces|minutes|hours|days|out of|of)))\b" % TENS)
NUMBERS = re.compile(r"\b(zero|two|three|four|five|six|seven|eight|nine|ten)\b")
NAMES = re.compile(r"(?i)\b(?:(?:trade|call|idea|lesson|look|fact|line|fault|window|test|shape)s? #?\d+|(?:setup|plan)s? #?\d{1,2}|(?:shape|setup|plan|lesson) (?:one|two|three|four|five|six|seven|eight|nine|ten)|(?:two|three) (?:ways|charts)|ema ?(?:9|21)|(?:9|21) ?ema|[135][- ]?(?:m|min|minutes?)|w[1236]|ai4|s&p 500|nasdaq[- ]?100)\b")
FORM = re.compile(r"\[((?:[^\[\]]|\[[\dA-Z]{1,2}\])*)\]")
PART = {"morning": (0, 120), "midday": (120, 270), "afternoon": (270, 390)}      # minutes after 09:30: to 11:30, to 14:00, to 16:00
SIDES = dict(long="up", short="down", up="up", down="down")
ENDS = {"target": "take", "take": "take", "stopped": "stop", "stop": "stop", "hand": "by hand", "by hand": "by hand"}
HOW = {"candle": "[candle | 5m | 10:45 | ?]", "open": "[open | 10:14 | 612.31]", "volume": "[volume | 10:14 | 120000]", "day": "[day high | 612.40]", "far": "[high so far | 10:14 | 612.40]",
       "vwap": "[vwap | 10:14 | 611.20]", "ema": "[ema 9 | 5m | 10:14 | 611.80]", "rsi": "[rsi | 5m | 10:14 | 61]", "band": "[upper band | 5m | 10:14 | 613.10]",
       "above": "[above | vwap | 10:14]", "below": "[below | vwap | 10:14]", "new": "[new high | 10:14]", "rose": "[rose | 10:14 | 11:02 | 0.40%]", "fell": "[fell | 10:14 | 11:02 | 0.20%]",
       "trade": "[trade 3 | closed | 610.55]", "call": "[call 12 | result | right]", "count": "[count | calls | right | 80% sure]", "idea": "[idea 2 | failed]",
       "fact": "[fact 7]", "account": "[account | cash]", "quote": "[quote | lesson 1 | the exact words]", "%": "[rose | 10:14 | 11:02 | 0.40%], or [expect | 0.40%] for a number of mine"}


class Wrong(Exception):
    """kind: "invented" and "misread" count against me. "unclear" (it can't be settled now), "form" (filled in wrongly) and "loose"
    (a number outside a form) cost nothing, and neither does "missing": a trade, call, idea, fact or time that doesn't exist, so there was
    nothing to read (the owner, 29 Dec 2026). All are refused, and all are recorded."""
    def __init__(self, kind, why):
        super().__init__(why)
        self.kind = kind


def how(text):
    """The right form for what this text seems to be about."""
    return next((form for word, form in HOW.items() if word in text.lower()), "[close | 10:14 | 612.31], or [expect | 612.00] for a number of mine")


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
        today = record.day()                               # after midnight it is still the evening of that day
        m = int((D.datetime.now(NY) - D.datetime(today.year, today.month, today.day, 9, 30, tzinfo=NY)).total_seconds() // 60)
        return today.isoformat(), m, m - 16

    def candles(self, sym, date):
        """{minute after 09:30: (time, open, high, low, close, volume)}, in the form chart.py uses."""
        if (sym, date) not in self.kept:
            import live_chart as L
            from chart import NY, day, local, whole
            today, m, _ = self.now()
            if date == today and m < 407:
                B = day(sym)[0]
            else:
                a = D.datetime.fromisoformat(date + "T09:30").replace(tzinfo=NY).astimezone(D.timezone.utc)
                B = [(b["t"][:16], b["o"], b["h"], b["l"], b["c"], b["v"]) for b in
                     L.get(sym, "bars", feed="sip", timeframe="1Min", limit=1000, start=L.z(a), end=L.z(a + L.MIN * 389))]
            if not (date == today and m < 407):
                B = whole(sym, date, B, 389)
            self.kept[sym, date] = {local(b).hour * 60 + local(b).minute - 570: b for b in B}
        return self.kept[sym, date]

    def rows(self, name):
        return record.read(name)

    def account(self):
        """What the broker says now."""
        from gate import api
        a, P = api("GET", "/account"), api("GET", "/positions") or []
        return dict({k: float(a[k]) for k in ("cash", "buying_power", "equity")}, positions={p["symbol"]: (float(p["qty"]), float(p["market_value"])) for p in P})


class Look:
    """Looks one form up. Every method returns the fact in the program's own words, or raises Wrong."""
    def __init__(self, world):
        self.w, self.off = world, []                       # off: numbers that were accepted and not exact
        self.seen = None                                   # (candle, "tried" or "looked") when the form was about a price of the chart

    def same(self, word, real, kind):
        """The number that was written is the program's own, within the room for its kind. A wrong one never gets the right one back."""
        if word == "?":
            return
        said, places = float(word), len(word.partition(".")[2])
        gap = abs(said - real)
        if gap <= ROOM[kind] + 1e-6:
            if "%.*f" % (places, abs(said)) != "%.*f" % (places, abs(real)) and gap > .5 * 10 ** -places + 1e-6:
                self.off.append("%s, it was %.4g" % (word, real) if kind in ("rsi", "percent") else "%s, it was %.2f" % (word, real))
            return
        near = dict(price=abs(real) * .001, line=abs(real) * .001, percent=.05, rsi=3, money=1, whole=abs(real) * .05)[kind]
        raise Wrong("misread" if gap <= near else "invented", "%s is not right" % word)

    def day(self, sym):
        date, now, live = self.w.now()
        B = {m: b for m, b in self.w.candles(sym, date).items() if m <= now}
        if not B:
            raise Wrong("unclear", "there are no candles of %s for %s" % (sym, date))
        return date, B, live if now < 407 else 999

    def at(self, t, B):
        m, now = minute(t), self.w.now()[1]
        if not 0 <= m < 390 or m > max(B) and now >= 390:  # the second: a short day
            raise Wrong("missing", "there is no candle at %s: that session runs from 09:30 to %s" % (t, clock(max(B) if now >= 390 else 389)))
        if m not in B:                                     # a price for a time that hasn't come yet is made up
            raise Wrong("invented" if m > now else "unclear", "there is no candle at %s%s" % (t, ": it hasn't come yet" if m > now else ""))
        return m

    def around(self, m, B, happened):
        """An event that did not happen in minute m: a misread time when it happened close by, else invented."""
        if happened(m):
            return
        near = [k for k in range(m - LATE, m + LATE + 1) if k in B and happened(k)]
        raise Wrong("misread" if near else "invented", "that did not happen at %s" % clock(m))

    def value(self, line, size, m, B):
        """VWAP, an EMA, RSI or a band as it stood at the close of minute m; a price is itself."""
        import chart
        if re.fullmatch(r"\d+\.\d+", line):
            return float(line)
        x = chart.measures([B[k] for k in sorted(B) if k <= m], size or 5)
        y = x["band"][-1] if "band" in line else x[{"vwap": "vwap", "ema 9": "e9", "ema 21": "e21", "rsi": "rsi"}[line]][-1]
        if y is None:
            raise Wrong("invented", "there was no %s yet at %s" % (line, clock(m)))
        return y[line == "upper band"] if "band" in line else y

    def candle(self, name, parts):
        """Every form about the candles of the session."""
        sym = "TQQQ" if "tqqq" in parts else "QQQ"
        times, sizes, pcts, nums, rest = [], [], [], [], []
        for p in parts:
            if p in ("qqq", "tqqq"):
                continue
            if re.fullmatch(r"\d{1,2}:\d\d", p):
                times.append(p.zfill(5))
            elif re.fullmatch(r"[135] ?(m|min|minutes?)", p):
                sizes.append(int(p[0]))
            elif re.fullmatch(r"[+-]?\d+\.\d\d+ ?%", p):
                pcts.append(p.strip("+-% "))
            elif p == "?" or re.fullmatch(r"\d+(\.\d+)?", p):
                nums.append(p)
            else:
                rest.append(p)
        asked = "?" in nums
        size = sizes[0] if len(sizes) == 1 else None

        def need(t, n=0, p=0, words=(), cents=False, sized=False):
            if (len(times), len(nums), len(pcts)) != (t, n, p) or rest != list(words) or len(sizes) > 1 or sized and not size or cents and any(x != "?" and ("." not in x or len(x.partition(".")[2]) < 2) for x in nums):
                raise Wrong("form", "this form is not filled in right. Write it like this: %s" % how(name + " "))
        line = {"ema9": "ema 9", "ema21": "ema 21"}.get(name, name)
        event = re.fullmatch(r"(crossed )?(above|below)", name)
        if asked and (event or name in ("price", "new high", "new low", "rose", "fell")):
            raise Wrong("form", "? stands only for one price. Write it like this: %s" % HOW["candle"])
        if event:                                          # [above | close | vwap | 10:14]: "close" may stay away
            rest = [x for x in rest if x not in ("close", "price")]
            line = {"ema9": "ema 9", "ema21": "ema 21"}.get(rest[0], rest[0]) if rest else nums[0] if nums else ""
            if line not in ("vwap", "ema 9", "ema 21", "upper band", "lower band") and not nums:
                raise Wrong("form", "above or below what? Write it like this: %s" % how(name))
            need(1, n=0 if rest else 1, words=rest[:1], cents=True, sized=line != "vwap" and bool(rest))
        elif name in ("price", "open", "high", "low", "close"):
            need(1, 1, cents=True)
        elif name == "candle":
            need(1, 1, sized=True)
            if not asked:
                raise Wrong("form", "a whole candle can only be looked up: %s" % HOW["candle"])
        elif name == "volume":
            need(1, 1)
        elif name in ("day open", "day close", "day high", "day low"):
            need(1 if times and name in ("day high", "day low") else 0, 1, cents=True)
        elif name in ("high so far", "low so far"):
            need(1, 1, cents=True)
        elif line in ("vwap", "ema 9", "ema 21", "upper band", "lower band", "rsi"):
            need(1, 1, cents=line != "rsi", sized=line != "vwap")
        elif name in ("new high", "new low"):
            need(1)
        elif name in ("rose", "fell"):
            need(1 if rest else 2, p=1, words=["open"] if rest else [])
            if len(times) == 2 and minute(times[0]) >= minute(times[1]):
                raise Wrong("form", "the first time must come before the second")
        else:
            raise Wrong("form", "there is no form with the name \"%s\". `python3 ai4/facts.py` shows them all" % name[:40])
        date, B, live = self.day(sym)
        M = [self.at(t, B) for t in times]
        m = M[-1] if M else max(B)
        t, on = clock(m), " on " + date
        size_ = size if size and size > 1 and name in ("candle", "open", "high", "low", "close", "volume") else 1
        if nums and not event:
            self.seen = ("%s %s %s %s" % (getattr(self.w, "chart", date), sym, "%dm" % size_, t if M else name), "looked" if asked else "tried")
        if size_ > 1:
            if m % size_:
                raise Wrong("form", "no %d-minute candle starts at %s" % (size_, t))
            K = [B[k] for k in range(m, m + size_) if k in B]
            if m + size_ - 1 > max(B):
                raise Wrong("unclear", "the %d-minute candle of %s is not finished" % (size_, t))
            C = (B[m][0], K[0][1], max(b[2] for b in K), min(b[3] for b in K), K[-1][4], sum(b[5] for b in K))
        else:
            C = B[m]
        what = "%d-minute candle" % size_ if size_ > 1 else "minute"
        fresh = " (can still change: it comes from one exchange)" if m + size_ > live else ""
        name_ = ("%d min " % size if size and line != "vwap" else "") + line.replace("vwap", "VWAP").replace("ema", "EMA").replace("rsi", "RSI")
        try:
            if event:
                s = 1 if event[2] == "above" else -1
                gap = lambda k: s * (B[k][4] - self.value(line, size, k, B))
                self.around(m, B, (lambda k: k - 1 in B and gap(k - 1) <= 0 < gap(k)) if event[1] else lambda k: gap(k) > 0)
                return "%s %s %s at %s%s" % (sym, "closed from one side to " + event[2].upper() if event[1] else "was " + event[2].upper(), name_, t, on)
            if name == "price":
                self.same(nums[0], min(max(float(nums[0]), B[m][3]), B[m][2]), "price")
                return "%s traded at %s in the minute %s%s" % (sym, nums[0], t, on)
            if name == "candle":
                return "%s: the %s %s had OPEN %.2f, HIGH %.2f, LOW %.2f, CLOSE %.2f, VOLUME %.0f%s%s" % (sym, what, t, *C[1:], on, fresh)
            if name in ("open", "high", "low", "close"):
                real = C[("open", "high", "low", "close").index(name) + 1]
                self.same(nums[0], real, "price")
                return "%s: the %s of the %s %s was %.2f%s" % (sym, name.upper(), what, t, real, on)
            if name == "volume":
                self.same(nums[0], C[5], "whole")
                return "%s: the VOLUME of the %s %s was %.0f%s%s" % (sym, what, t, C[5], on, fresh)
            if name in ("day open", "day close"):
                if name == "day open" and 0 not in B or name == "day close" and (max(B) < 389 or 389 >= live):
                    raise Wrong("unclear", "the first candle is missing" if name == "day open" else "the day is not over. Write %s" % HOW["far"])
                real = B[0][1] if name == "day open" else B[389][4]
                self.same(nums[0], real, "price")
                return "%s: the %s was %.2f%s" % (sym, name.upper(), real, on)
            if name.startswith("day") or name.endswith("so far"):
                k, best = (2, max) if "high" in name else (3, min)
                until = m if name.endswith("so far") else max(B)
                real = best(b[k] for j, b in B.items() if j <= until)
                self.same(nums[0], real, "price")
                if M and name.startswith("day"):
                    self.around(m, B, lambda j: abs(B[j][k] - real) < .005)
                over = max(B) >= 389 and until == max(B)
                return "%s: the DAY %s was %.2f%s%s%s" % (sym, "HIGH" if k == 2 else "LOW", real, " at " + t if M and name.startswith("day") else "", "" if over else " as it stood at " + clock(until), on)
            if name in ("new high", "new low"):
                k, s = (2, 1) if name == "new high" else (3, -1)
                self.around(m, B, lambda j: j > 0 and all(s * (B[j][k] - B[i][k]) > 0 for i in B if i < j))
                return "%s made a NEW DAY %s at %s%s" % (sym, "HIGH" if s > 0 else "LOW", t, on)
            if name in ("rose", "fell"):
                start = B[min(B)][1] if rest else B[M[0]][4]
                real = (B[m][4] / start - 1) * 100
                self.same(pcts[0] if name == "rose" else "-" + pcts[0], real, "percent")
                return "%s %s: %+.2f%% from %s to %s%s" % (sym, name.upper(), real, "the open" if rest else times[0], t, on)
            real = self.value(line, size, m, B)
            self.same(nums[0], real, "rsi" if line == "rsi" else "line")
            return "%s: the %s was %.*f at %s%s" % (sym, name_, 0 if line == "rsi" else 2, real, t, on)
        except Wrong as e:                                 # the last 16 minutes come from one exchange: a difference there can be the feed's
            raise Wrong("misread", str(e)) if m >= live and e.kind == "invented" else e

    def one(self, name, n):
        R = [r for r in self.w.rows(name) if name != "trades" or r["what"] == "in"]
        r = next((r for r in R if r["n"] == int(n)), None)
        if not r:
            N = [r["n"] for r in R]
            have = "there are none yet" if not N else "there are %s %d to %d" % (name, N[0], N[-1]) if N == list(range(N[0], N[-1] + 1)) else "the newest %s are %s" % (name, ", ".join(map(str, N[-8:])))
            raise Wrong("missing", "%s %s is not in the record: %s" % (name[:-1], n, have))
        return r

    def trade(self, n, parts):
        if len(parts) == 1 and (parts[0] in SIDES or parts[0] in ENDS):
            parts = ["side" if parts[0] in SIDES else "ended", parts[0]]
        key, v = (list(parts) + [None, None])[:2]
        money = v is not None and re.fullmatch(r"\d+(\.\d+)?", v)
        good = {"side": v in SIDES, "ended": v in ENDS, "shares": money and "." not in v, "open": v is None, "won": v is None or money, "lost": v is None or money}
        if key not in (*good, "filled", "stop", "take", "risk", "closed") or not good.get(key, money and "." in v) or len(parts) > 2:
            raise Wrong("form", "this form is not filled in right. Write it like this: %s" % HOW["trade"])
        r, T_ = self.one("trades", n), [x for x in self.w.rows("trades") if x.get("trade") == int(n)]
        fill, out = (next((x for x in T_ if x["what"] == w), None) for w in ("filled", "out"))
        who = "trade %s" % n

        def must(x, what):
            if not x:
                raise Wrong("invented", "the record does not show that %s %s" % (who, what))
        if key == "side":
            must(r["side"] == SIDES[v], "was " + v)
            return "%s was %s" % (who, "LONG" if r["side"] == "up" else "SHORT")
        if key == "shares":
            self.same(v, r.get("qty", 1), "whole")
            return "%s had %d SHARES" % (who, r.get("qty", 1))
        if key == "open":
            must(fill and not out, "is open")
            return "%s is OPEN" % who
        if key == "ended":
            must(out and str(out["why"]).startswith(ENDS[v]), "ended at its " + v if v != "hand" else "was closed by hand")
            return "%s ENDED: %s" % (who, ENDS[v])
        if key in ("stop", "take", "risk"):
            real = (fill or r)[key]
            self.same(v, real, "money" if key == "risk" else "price")
            return "%s: its %s was %.2f" % (who, key.upper(), real)
        must(fill, "was filled")
        if key == "filled":
            self.same(v, fill["fill"], "price")
            return "%s was FILLED at %.2f" % (who, fill["fill"])
        must(out, "is closed")
        if not out["price"]:
            raise Wrong("unclear", "the closing price of %s is not known" % who)
        if key == "closed":
            self.same(v, out["price"], "price")
            return "%s CLOSED at %.2f" % (who, out["price"])
        got = (1 if r["side"] == "up" else -1) * (out["price"] - fill["fill"]) * r.get("qty", 1)
        must(got > 0 if key == "won" else got < 0, key)
        if v:
            self.same(v, abs(got), "money")
        return "%s %s %.2f dollars" % (who, key.upper(), abs(got))

    def call(self, n, parts):
        RES = ("right", "wrong", "unclear", "unresolved")
        if len(parts) == 1:
            parts = [("side" if parts[0] in SIDES else "result" if parts[0] in RES else "?"), parts[0]]
        key, v = parts if len(parts) == 2 else ("?", "")
        num = re.fullmatch(r"(\d+(?:\.\d+)?) ?(%|m|min|minutes)?", v)
        if not dict(side=v in SIDES, result=v in RES, sure=num and num[2] in ("%", None), size=num and num[2]).get(key):
            raise Wrong("form", "this form is not filled in right. Write it like this: %s" % HOW["call"])
        r = self.one("calls", n)
        if key == "side":
            real, ok = r["side"].upper(), r["side"] == SIDES[v]
        elif key == "result":
            real = next((x["result"] for x in self.w.rows("scores") if x["call"] == int(n)), None)
            ok = real == v
        elif key == "sure":
            real, ok = "%s%% SURE" % r.get("sure"), float(num[1]) == r.get("sure")
        else:                                              # how far (percent) or how long (minutes; every call of mine runs an hour)
            real = "%s%%" % r.get("pct") if num[2] == "%" else "%d minutes" % r.get("minutes", 60)
            ok = float(num[1]) == (r.get("pct") if num[2] == "%" else r.get("minutes", 60))
        if not ok:
            raise Wrong("invented", "the record does not show that call %s: %s %s" % (n, key, v))
        return "call %s: %s %s" % (n, key, real)

    def count(self, parts):
        """The program counts. A number that comes with the question must be the same."""
        parts, said, sure, part, what, which = list(parts), None, None, None, "calls", None
        for p in parts:
            a, b = re.fullmatch(r"(\d+) of (\d+)", p), re.fullmatch(r"(?:sure )?(\d+) ?%(?: sure)?", p)
            if a:
                said = (int(a[1]), int(a[2]))
            elif b:
                sure = int(b[1])
            elif p in PART:
                part = p
            elif p in ("calls", "trades"):
                what = p
            elif p in ("right", "wrong", "won", "lost"):
                which = p
            elif p != "sure":
                raise Wrong("form", "this form is not filled in right. Write it like this: %s" % HOW["count"])
        which = which or ("right" if what == "calls" else "won")
        if (which in ("won", "lost")) != (what == "trades") or what == "trades" and (sure or part):
            raise Wrong("form", "calls are right or wrong, trades are won or lost. Write it like this: %s" % HOW["count"])
        if what == "calls":
            got = {x["call"]: x["result"] for x in self.w.rows("scores") if x["result"] in ("right", "wrong", "unclear")}
            R = [got[r["n"]] == which for r in self.w.rows("calls") if r["n"] in got and (not sure or r.get("sure") == sure) and (not part or part_of(r) == part)]
        else:
            T_ = self.w.rows("trades")
            side = {r["n"]: 1 if r["side"] == "up" else -1 for r in T_ if r["what"] == "in"}
            fill = {r["trade"]: r["fill"] for r in T_ if r["what"] == "filled"}
            R = [side[r["trade"]] * (r["price"] - fill[r["trade"]]) * (1 if which == "won" else -1) > 0 for r in T_ if r["what"] == "out" and r["price"] and r["trade"] in fill]
        if said and said != (sum(R), len(R)):
            raise Wrong("invented", "%d of %d is not the count. Leave the numbers out, and the program counts" % said)
        return "COUNT: %d of %d %s %s%s%s" % (sum(R), len(R), what, which, " at %d%% sure" % sure if sure else "", " in the " + part if part else "")

    def idea(self, n, parts):
        if len(parts) != 1 or parts[0] not in ("passed", "failed", "dropped"):
            raise Wrong("form", "this form is not filled in right. Write it like this: %s" % HOW["idea"])
        self.one("ideas", n)
        if not any(r["kind"] == "dropped" if parts[0] == "dropped" else r["kind"] == "practice" and r["passed"] == (parts[0] == "passed") for r in self.w.rows("results") if r["idea"] == int(n)):
            raise Wrong("invented", "the record does not show that idea %s %s" % (n, parts[0]))
        return "idea %s %s" % (n, parts[0].upper())

    def fact(self, n, parts):
        look = re.fullmatch(r"look #?(\d+)", parts[0]) if len(parts) == 1 else None
        if parts and not look:
            raise Wrong("form", "this form is not filled in right. Write it like this: [fact 7 | look 12]")
        R = self.w.rows("looks")
        r = self.one("looks", look[1]) if look else R[-1] if R else None
        F = (r or {}).get("facts") or []
        if not 1 <= int(n) <= len(F):
            raise Wrong("missing", "there is no fact %s on that look: %s" % (n, "it has facts 1 to %d" % len(F) if F else "it has none"))
        return "look %d: %s" % (r["n"], F[int(n) - 1])

    def account(self, parts):
        num = parts[-1].lstrip("$") if parts and re.fullmatch(r"\$?-?\d+(\.\d+)?", parts[-1]) else None
        head = parts[:-1] if num else list(parts)
        key, sym = head[0] if head else "", head[1].upper() if len(head) == 2 else None
        if key not in ("cash", "buying power", "equity", "position", "position value") or len(head) > 2 or sym and (not key.startswith("position") or sym not in ("QQQ", "TQQQ")) or key == "position" and not sym:
            raise Wrong("form", "this form is not filled in right. Write it like this: [account | cash], or [account | position | QQQ]")
        try:
            a = self.w.account()
        except (OSError, RuntimeError, KeyError, TypeError):
            raise Wrong("unclear", "the broker does not answer now")
        P = a["positions"]
        real = a[key.replace(" ", "_")] if key in ("cash", "buying power", "equity") else P.get(sym, (0, 0))[0] if key == "position" else P.get(sym, (0, 0))[1] if sym else sum(v for _, v in P.values())
        if num:
            self.same(num, real, "whole" if key == "position" else "money")
        date, m, _ = self.w.now()
        return "ACCOUNT: %s%s %s at %s on %s" % (key, " " + sym if sym else "", "%g shares" % real if key == "position" else "%.2f dollars" % real, clock(m), date)

    def quote(self, raw):
        """Letter by letter. Only the marks of the page itself (**, [1]), line ends and the kind of quotation mark don't count."""
        p = [x.strip() for x in raw.split("|" if "|" in raw else ",", 2)]
        source = re.fullmatch(r"(?i)lesson (\d+)|(?:the |my |owner's )?rules|my job", p[1]) if len(p) == 3 else None
        clean = lambda s: " ".join(re.sub(r"!\[[^\]]*\]\([^)]*\)| ?\[[\dA-Z]{1,2}\]|\*\*", "", s.replace("\u2019", "'").replace("\u201c", '"').replace("\u201d", '"')).split())
        words = clean(p[2]).strip("\"'").strip() if source else ""
        if len(words.split()) < 4:
            raise Wrong("form", "a quote names its page and has at least 4 words. Write it like this: %s" % HOW["quote"])
        path = record.course(source[1]) if source[1] else os.path.join(HERE, "AI4_JOB.md")
        if not os.path.exists(path):
            raise Wrong("form", "there is no lesson %s" % source[1])
        if not re.search(r"(?<![\w.])%s(?!\w|%%|\.\d)" % re.escape(words), clean(open(path).read())):
            raise Wrong("misread", "these words do not stand like that in %s" % ("lesson " + source[1] if source[1] else "my job page"))
        return '%s: "%s"' % ("lesson %s says" % source[1] if source[1] else "my rules say", words)

    def form(self, raw):
        """("fact" or "opinion", in the program's words) for what stands between the brackets."""
        if re.match(r"\s*quote\s*[|,]", raw, re.I):
            return "fact", self.quote(raw)
        parts = [" ".join(p.split()) for p in raw.lower().split("|" if "|" in raw else ",")]
        if "|" in raw:
            parts = [p.replace(",", "") if re.fullmatch(r"\$?-?\d{1,3}(,\d{3})+(\.\d+)?", p) else p for p in parts]
        name, parts = parts[0], parts[1:]
        if name in ("expect", "plan"):
            return "opinion", "%s: %s" % (name, ", ".join(parts))
        kept = re.fullmatch(r"(trade|call|idea|fact) ?#?(\d+)", name)
        if kept:
            return "fact", getattr(self, kept[1])(int(kept[2]), parts)
        if name in ("count", "account"):
            return "fact", getattr(self, name)(parts)
        return "fact", self.candle(name, parts)


def part_of(r):
    from calls import when
    from chart import NY
    t = when(r).astimezone(NY)
    m = t.hour * 60 + t.minute - 570
    return next((k for k, (a, b) in PART.items() if a <= m < b), None)


def free(text, eye):
    """Words outside a form. They are opinion, whatever they say; they hold no number."""
    for name, n in re.findall(r"(?i)\b(trade|call|idea|look)s? #?(\d+)\b", text):
        eye.one(name.lower() + "s", n)
    for name, n in re.findall(r"(?i)\b(shape|plan|setup)s? #?(\d{1,2}|%s)\b(?!\.\d)" % "|".join(ONES), text):      # a name can be wrong, too (our partner, 30 Dec 2026)
        n = int(n) if n.isdigit() else ONES.index(n.lower()) + 1
        if name.lower() != "setup":
            eye.one("shapes", n)
        elif not 1 <= n <= 6:
            raise Wrong("missing", "there is no setup %d, only 1 to 6" % n)
    bare = NAMES.sub(" ", text.lower().replace("\u2019", "'"))
    x = re.search(r"\S*\d\S*", bare) or TIMES.search(bare) or NUMBERS.search(bare)
    if x:
        raise Wrong("loose", '"%s" is a number outside a form. Write it like this: %s' % (x[0], how(text)))


def read(text, world=None, seen=None):
    """[(piece, "fact", "opinion" or the kind of Wrong, the program's words or the reason, [numbers accepted but not exact])]"""
    out, world = [], world or World()
    for raw in FORM.findall(text):
        eye = Look(world)
        try:
            out.append(("[%s]" % raw, *eye.form(raw), eye.off))
        except Wrong as e:
            out.append(("[%s]" % raw, e.kind, str(e), []))
        if seen is not None and eye.seen and out[-1][1] in ("fact", "invented", "misread"):
            seen.append((eye.seen[0], eye.seen[1] if eye.seen[1] == "looked" else "right" if out[-1][1] == "fact" else "refused"))
    for s in sentences(FORM.sub(" ", text)):
        try:
            if re.search(r"[\[\]]", s):
                raise Wrong("form", "a bracket is missing")
            free(s, Look(world))
            out.append((s, "opinion", s, []))
        except Wrong as e:
            out.append((s, e.kind, str(e), []))
    return out


def sentences(text):
    return [s.strip() for s in re.split(r"(?<=[a-zA-Z%)\"'\d])[.!?]+(?=\s|$)|;|\n", text) if s and re.search(r"\w|[\[\]]", s)]


def today_rows(name, world=None):
    from calls import when
    return [r for r in record.read(name) if record.day(when(r)) == record.day()]


def blocked():
    """Why there are no new trades today, or None."""
    from calls import when
    W = [r for r in today_rows("wrong") if r["kind"] in ("invented", "misread") and record.D.datetime.now(D.timezone.utc) - when(r) < D.timedelta(minutes=60)]
    if len(W) >= STRIKES:                                  # a pattern, never one slip, and it ends by itself (our partner, 30 Dec 2026)
        return 'in the last hour %d things were written as facts that are not right, the last one: "%s". Trades are open again an hour after them' % (len(W), W[-1]["words"][:120])


def tally():
    """[(day, {kind: how many})]: what was refused, and what was accepted but not exact ("off"), per day."""
    from calls import when
    days = collections.defaultdict(collections.Counter)
    for r in record.read("wrong"):
        days[record.day(when(r)).isoformat()][r["kind"]] += 1
    return sorted(days.items())


def tally_line(kinds):
    bad = sum(n for k, n in kinds.items() if k != "off")
    return "%d refused (never happened %d, read wrong %d, form filled in wrongly %d, something that doesn't exist %d, loose number %d, could not be settled %d); accepted but not exact: %d" % (
        bad, *(kinds[k] for k in ("invented", "misread", "form", "missing", "loose", "unclear", "off")))


def note(seen, where):
    """Writes down every price that was tried or looked up, and answers an alarm when it was guessing."""
    out = []
    for place, how_ in seen:
        r = record.add("prices", place=place, how=how_, where=where)
        run = 0
        for x in reversed([x for x in record.read("prices") if x["place"] == place and x["n"] <= r["n"]]):
            if x["how"] != "refused":
                break
            run += 1
        if run == TRIES:
            record.add("prices", place=place, how="alarm", where=where)
            out.append("ALARM: %d wrong prices in a row on the same candle. That is guessing. Look it up: write ? for the number. My manager sees this." % TRIES)
    return out


def three(rows):
    """{"read", "looked up", "shortcuts", "alarms"}: how each price was got. A shortcut: right only after two or more wrong ones on the same candle, without a look-up."""
    n, last = dict(read=0, looked=0, shortcuts=0, alarms=0), {}
    for r in rows:
        bad, known = last.get(r["place"], (0, False))
        if r["how"] == "alarm":
            n["alarms"] += 1
        elif r["how"] == "refused":
            last[r["place"]] = (bad + 1, known)
        elif r["how"] == "looked":
            n["looked"] += 1
            last[r["place"]] = (0, True)
        else:
            if not known:
                n["shortcuts" if bad >= 2 else "read"] += 1
            last[r["place"]] = (0, known)
    return n


def three_line(rows):
    return "prices read %(read)d, looked up %(looked)d, shortcuts taken %(shortcuts)d, alarms %(alarms)d" % three(rows)


KIND = dict(invented="not right", misread="not right")     # it doesn't say how close a wrong number was


def checked(text, where, world=None):
    """Judges every form and every sentence. All may be saved: {"facts": [...], "opinions": how many}. One may not: nothing is saved, and it stops."""
    import quiz
    seen = []
    got = read(text, world, seen)
    bad = [x for x in got if x[1] not in ("fact", "opinion")]
    with quiz.own():                                       # the manager's mistakes go into its own record, never into AI4's
        for piece, kind, why, _ in bad:
            record.add("wrong", kind=kind, words=piece[:400], why=why[:200], where=where)
        for piece, _, _, off in got if not bad else []:
            for x in off:
                record.add("wrong", kind="off", words=piece[:400], why=x, where=where)
        alarm = note(seen, where)
    if bad:
        raise SystemExit("REFUSED, nothing saved. Put it right and send the whole text again.\n" + "\n".join('- %s: %s (%s)' % (p[:160], why, KIND.get(kind, kind)) for p, kind, why, _ in bad) + "".join("\n" + x for x in alarm))
    facts = [x[2] for x in got if x[1] == "fact"]
    if facts:
        print("Read back, is this what I meant?\n" + "\n".join("   " + x for x in facts))
    return dict(facts=facts, opinions=sum(x[1] == "opinion" for x in got))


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
         "volume of the last 5 minutes is about %.1f times the day's usual, a guess from one exchange" % (sum(b[5] for b in five) / len(five) / usual if usual else 0)]
    for size in (5, 3, 1):
        m = measures(M, size)
        n = len(m["B"])                                    # no number before it has its candles (our partner, 30 Dec 2026)
        F.append("%d min EMA 9 %.2f, EMA 21 %.2f: %s" % (size, m["e9"][-1], m["e21"][-1], "9 above 21" if m["e9"][-1] > m["e21"][-1] else "9 below 21") if n > 20 else
                 "%d min EMA 9 %.2f, EMA 21 not ready" % (size, m["e9"][-1]) if n > 8 else "%d min EMA not ready" % size)
        F.append("%d min bands %.2f to %.2f" % ((size,) + m["band"][-1]) if m["band"][-1] else "%d min bands not ready" % size)
        F.append("%d min RSI %.0f" % (size, m["rsi"][-1]) if m["rsi"][-1] is not None else "%d min RSI not ready" % size)
    return F, round(move(back(60)[4]), 4)


def visible(M, lesson):
    """The facts beside an old chart, without the numbers of lines that this lesson doesn't know yet. The place numbers stay."""
    late = {"VWAP": 9, "EMA": 9, "bands": 10, "RSI": 10}
    return "\n".join("%d  %s" % (i, x) for i, x in enumerate(panel("OLD", M)[0], 1) if all(w not in x or lesson >= n for w, n in late.items()))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    SEEN = []
    for piece, kind, words, off in read(sys.argv[1], None, SEEN):
        print("%s: %s%s%s" % (kind.upper() if kind in ("fact", "opinion") else "REFUSED (%s)" % KIND.get(kind, kind), piece, "" if words == piece else "\n    " + words, "\n    not exact: " + ", ".join(off) if off else ""))
    import quiz
    import save
    if SEEN and save.role():                               # a try-out counts too: that is where the shortcut was
        with quiz.own():
            print("\n".join(note(SEEN, "try")), end="")
