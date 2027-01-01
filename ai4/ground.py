"""The training ground: fifty old charts that grow like live, on 5, 3 and 1 minutes (the owner, 30 Dec 2026). It runs inside steps.py, after the six
first charts and only while the market is closed. What a chart held in the end is locked in the pack. The key isn't on this machine and not with my
manager: the consultant gives it for one chart at a time, after my last step of that chart is saved. The open part of a chart, up to my last step, is only packed, not locked. This is a teaching pack, not a sealed one: a fingerprint in it is no lock."""
import base64
import hashlib
import hmac
import json
import os
import re
import zlib

import record

STEPS, EVERY, SOON, CLOSE, COST = 4, 5, 10, 5, .02         # steps; minutes between two; a growing shape counts when it stands so many minutes later; percent of the height; percent for in and out
LAST_IN, FLAT = 360, 384                                   # 15:30 and 15:54, as live
HELP = ("VWAP", "averages", "band", "RSI", "MACD", "volume", "support", "resistance", "nothing")
TRADE = re.compile(r"\bTrade (up|down)\. Stop (\d\.\d{1,2})\. Take (\d{1,2}\.\d{1,2})\.")
PLAN = re.compile(r"\bGo (\d{1,4}\.\d{1,2})\. Dead (\d{1,4}\.\d{1,2})\.")         # a trade without a shape says both prices too, as live
HELPED = re.compile(r"\bHelped: (%s)\." % "|".join(HELP))
CHOICE = re.compile(r"\b(Take|Leave) it: ([^.]{8,}(?:\.\d[^.]*)*)\.")
CHOOSE = ' For every shape I name I choose, with one reason: "Take it: REASON." and then my trade, or "Leave it: REASON." and then "I wait." A shape I have traded already I name again with "Take it: REASON." and "I wait."'
FORM = ('The sentence: what I see, in at least 5 words. Then "I wait." or "Trade down. Stop 0.40. Take 0.80." (percent, as live). Then "Helped: X." with one of %s. "none" means no shape stands on the chart; a shape that still stands I name again at every step. A trade with "none" needs its plan first: "Go 100.20. Dead 99.80." before "Trade up.", the price where I go in and the price where I am wrong, with price between them now.' % ", ".join(HELP))
BARE = "Fifty charts alone prove nothing. They show me what to look at next."


def stream(key, n):
    out = b""
    while len(out) < n:
        out += hmac.new(key, len(out).to_bytes(8, "big"), hashlib.sha256).digest()
    return out[:n]


def shut(obj, key):
    x = zlib.compress(json.dumps(obj).encode())
    x = bytes(a ^ b for a, b in zip(x, stream(key, len(x))))
    return base64.b64encode(hmac.new(key, x, hashlib.sha256).digest() + x).decode()


def opened(text, key):
    x = base64.b64decode(text)
    if not hmac.compare_digest(x[:32], hmac.new(key, x[32:], hashlib.sha256).digest()):
        raise ValueError("this key doesn't fit this chart")
    return json.loads(zlib.decompress(bytes(a ^ b for a, b in zip(x[32:], stream(key, len(x) - 32)))))


def pack(name="pack"):
    import exam
    x = exam.of_manager("ground/%s.json" % name)
    return json.loads(x) if x else None


# ---- what a chart shows at a minute, from the candles alone
def walk(M):
    import eyes
    return list(eyes.path(M)), eyes.turns("QQQ", M).all


def shapes(M, upto, d=None):
    """(open now, standing within SOON minutes with a middle that is made already): [(name, go, dead)], by the definition d. Without one: M and W."""
    import shape
    d = d or shape.load("mw")
    return d.found(M[:upto]), d.growing(M[:upto], M[:upto + SOON]) if hasattr(d, "growing") else []


def steps(c):
    """How often I look at this chart. A whole day that is replayed says it itself; a chart of the fifty has four."""
    return c.get("steps", STEPS)


def mark(M, r, first, d=None):
    upto = first + (r["step"] - 1) * EVERY
    now, soon = shapes(M, upto, d)
    if r["kind"] == "none":
        return "missed" if now else "right"
    fits = lambda x, both: x[0] == r["kind"] and abs(x[1] - r["go"]) <= abs(x[1] - x[2]) * CLOSE / 100 and (not both or abs(x[2] - r["dead"]) <= abs(x[1] - x[2]) * CLOSE / 100)
    return ("right" if any(fits(x, True) for x in now) else "right, early" if any(fits(x, False) for x in soon) else
            "wrong prices" if any(x[0] == r["kind"] for x in now) else "no shape")


def play(M, r, first, take=None):
    """What the trade of this step brought, in risks, after costs. In at the go price when it breaks, or at once when no shape was named.
    When one minute touches the stop and the take, the stop counts."""
    s, at, go, stop = (1 if r["side"] == "up" else -1), first + (r["step"] - 1) * EVERY, r["go"], r["stop"]
    take, paid = take or r["take"], None
    for m in range(at, min(FLAT + 1, len(M))):
        o, h, lo = M[m][1:4]
        best, worst = (h, lo) if s > 0 else (lo, h)
        if paid is None:
            if m >= LAST_IN:
                return dict(end="never broke", r=None)
            if go is None:
                paid = o
            elif (best - go) * s >= 0:                     # the live rule: a touch is enough
                paid = max(o * s, go * s) * s
            elif (r["dead"] - M[m][4]) * s >= 0:           # the live rule: a finished minute at the dead price ends the plan, its tip does not
                return dict(end="died before it broke", r=None)
            else:
                continue
        if m >= FLAT:
            return dict(end="flat at 15:54", r=round(((o - paid) * s / paid * 100 - COST) / stop, 2))
        if (worst - paid) * s <= -paid * stop / 100:
            return dict(end="stop", r=round((-stop - COST) / stop, 2))
        if (best - paid) * s >= paid * take / 100:
            return dict(end="take", r=round((take - COST) / stop, 2))
    return dict(end="flat at the end", r=round(((M[-1][4] - paid) * s / paid * 100 - COST) / stop, 2)) if paid else dict(end="never broke", r=None)


def decided(M, S, first):
    """Every shape I named, once: taken or left. Both are played the same way, in at the go price, the stop at the dead price (0.30 percent at least),
    the take as far as the stop: only the choice is compared, not my stops (fixed before the first run, 30 Dec 2026)."""
    X = []
    for r in S:
        if r["kind"] == "none":
            continue
        x = next((x for x in X if same(x, r)), None)
        if not x:
            X.append(x := dict(kind=r["kind"], go=r["go"], dead=r["dead"], step=r["step"], took=False))
        if r["side"] and not x["took"]:                    # it counts from the look at which I took it
            x.update(go=r["go"], dead=r["dead"], step=r["step"], took=True)
        x["side"] = r["way"]
    for x in X:
        x["stop"] = x["take"] = max(.3, abs(x["dead"] / x["go"] - 1) * 100)
        x.update(play(M, x, first))
    return X


def same(a, b):
    """The same shape at two looks: its go price has not moved by more than the marks allow."""
    return a["kind"] == b["kind"] and abs(a["go"] - b["go"]) <= abs(a["go"] - a["dead"]) * CLOSE / 100


# ---- my side
def rows():
    return [r for r in record.read("steps") if r["what"].startswith("ground")]


def now(A=None):
    """(chart of the pack, step 0 to 3) or (None, how many are done)."""
    A = A or pack()
    if not A:
        return None, 0
    said = [r for r in rows() if r["what"] == "ground said"]
    for c in A["charts"]:
        k = sum(r["chart"] == c["n"] for r in said)
        if k < steps(c):
            return c, k
    return None, len(A["charts"])


def seen_of(c, k):
    return [tuple(x) for x in json.loads(zlib.decompress(base64.b64decode(c["seen"])))][:c["first"] + k * EVERY]


def rsi(M):
    import chart
    return "\nRSI: " + ", ".join("%d minutes %.0f" % (z, chart.measures(M, z)["rsi"][-1]) for z in (5, 3, 1) if chart.measures(M, z)["rsi"][-1] is not None)


def file(c, k):
    return "ground_%d_%d.png" % (c["n"], k + 1)


def results(A):
    """Opens every finished chart whose key has come, marks it once, and tells me."""
    import shape
    K, R = pack("keys") or {}, rows()
    for c in A["charts"]:
        S = [r for r in R if r["what"] == "ground said" and r["chart"] == c["n"]]
        if len(S) < steps(c) or str(c["n"]) not in K or any(r["what"] in ("ground result", "ground day") and r["chart"] == c["n"] for r in R):
            continue
        x = opened(c["rest"], bytes.fromhex(K[str(c["n"])]))
        M = [tuple(b) for b in x["candles"]]
        marks, t = [mark(M, r, c["first"], shape.of(c)) for r in S], next((r for r in S if r["side"]), None)
        if "steps" in c:                                   # a replayed day: several trades, each played by itself
            T = [dict(step=r["step"], side=r["side"], helped=r["helped"], **play(M, r, c["first"])) for r in S if r["side"]]
            record.add("steps", what="ground day", chart=c["n"], day_kind=x["day_kind"], marks=marks, trades=T, **(dict(decided=decided(M, S, c["first"])) if c.get("decide") else {}))
            print("RESULT of the replayed day %d, a %s day: %d of %d looks right. Trades: %s" % (c["n"], x["day_kind"], sum(m.startswith("right") for m in marks), len(marks), "; ".join("%s %s%s" % (y["side"], y["end"], "" if y["r"] is None else ", %+.2f risks" % y["r"]) for y in T) or "none"))
            continue
        out = play(M, t, c["first"]) if t else dict(end="no trade", r=None)
        if t:
            out["inside"] = bool(t["go"]) and t["stop"] < abs(t["go"] - t["dead"]) / t["go"] * 100 - .02
            out["three"] = play(M, t, c["first"], 3 * t["stop"])["r"]              # counted only: the owner, 30 Dec 2026, "it's best not to do that" now
        record.add("steps", what="ground result", chart=c["n"], level=c["level"], kind=x["kind"], day_kind=x["day_kind"], marks=marks, helped=t["helped"] if t else None, side=t["side"] if t else None, **out)
        print("RESULT of chart %d: it held %s, on a %s day. My four steps: %s." % (c["n"], x["words"], x["day_kind"], "; ".join(marks)))
        print("  " + ("my trade %s: %s%s%s" % (t["side"], out["end"], "" if out["r"] is None else ", %+.2f risks after costs" % out["r"], ". My stop stood inside the shape" if out["inside"] else "") if t else "I took no trade"))


def page_first(c, k):
    """A whole old day begins with my lessons, every time."""
    if "steps" in c and k == 0:
        import again
        again.read_again(next((r for r in reversed(rows()) if r["what"] == "ground said"), None))


def deals(A):
    """Every trade of this pack whose result is known, one line each: where, which way, what came of it, and my reason word for word."""
    R, out = rows(), []
    for c in A["charts"]:
        S = [r for r in R if r["what"] == "ground said" and r["chart"] == c["n"] and r["side"]]
        x = next((r for r in R if r["what"] in ("ground result", "ground day") and r["chart"] == c["n"]), None)
        for r in S if x else []:
            y = next(t for t in x["trades"] if t["step"] == r["step"]) if x["what"] == "ground day" else x
            out.append("chart %d, look %d, %s: %s%s. My reason: %s" % (c["n"], r["step"], r["side"], y["end"], "" if y["r"] is None else ", %+.2f risks" % y["r"], " ".join(r["text"].split())))
    if out:
        print("My trades, with the reasons I gave before:\n" + "\n".join(out))


def fate(M, upto, go, dead, first):
    """What the chart did after this look, in plain words: the go price or the dead price, whichever came first."""
    down = go < dead
    for i, b in enumerate(M[upto:], upto):
        if b[2] >= dead if down else b[3] <= dead:
            return "the dead price came first, by look %d" % ((i - first) // EVERY + 2)
        if b[3] < go if down else b[2] > go:
            return "the go price came first, by look %d" % ((i - first) // EVERY + 2)
    return "neither price came until the close"


def unseen(A):
    """Whole days only: every shape I named that never stood as I named it, one line each, and what the chart did next. No mark, no advice."""
    K, R, out = pack("keys") or {}, rows(), []
    for c in A["charts"]:
        x = next((r for r in R if r["what"] == "ground day" and r["chart"] == c["n"]), None)
        if "steps" not in c or not x or str(c["n"]) not in K:
            continue
        M, U = [tuple(b) for b in opened(c["rest"], bytes.fromhex(K[str(c["n"])]))["candles"]], []
        for r, m in zip([r for r in R if r["what"] == "ground said" and r["chart"] == c["n"]], x["marks"]):
            if r["kind"] == "none":
                continue
            u = next((u for u in U if same(u, r) and abs(u["dead"] - r["dead"]) <= abs(u["go"] - u["dead"]) * CLOSE / 100), None)
            if not u:
                U.append(u := dict(kind=r["kind"], go=r["go"], dead=r["dead"], looks=[], stood=False))
            u["looks"].append(r["step"])
            u["stood"] |= m.startswith("right")
        for u in U:
            if not u["stood"]:
                out.append("day %d, look%s: I named %s, go %.2f, dead %.2f. After that %s." % (c["n"], " %d" % u["looks"][0] if len(u["looks"]) == 1 else "s %d to %d, %d times" % (u["looks"][0], u["looks"][-1], len(u["looks"])), u["kind"].upper(), u["go"], u["dead"], fate(M, c["first"] + (u["looks"][0] - 1) * EVERY, u["go"], u["dead"], c["first"])))
    if out:
        print("Shapes I named that did not come to stand with these prices, and what the chart did next:\n" + "\n".join(out))


TOP = "These are the answers by the rule of this set, beside mine. They say nothing about whether a trade would have earned."


def answers():
    """Sets with a question of their own (the owner, 1 Jan 2027, 00:18: "That's the gold. That it starts creating its own lessons"): the right answer of every look
    beside mine, once. Only when no set is open and every look of every listed chart is saved. No total, no mark, and nothing goes into my record of shapes."""
    L = pack("answers") or {}
    had = {r["chart"] for r in record.read("answers")}
    new = [(int(n), x) for n, x in sorted(L.items(), key=lambda y: int(y[0])) if int(n) not in had]
    R, out = [r for r in rows() if r["what"] == "ground said"], []
    for n, right in new:
        S = sorted((r for r in R if r["chart"] == n), key=lambda r: r["step"])
        mine = [re.match(r"\w+: (.+?)\.(?:\s|$)", r["text"]) for r in S]
        if len(S) != len(right):
            raise SystemExit("REFUSED: chart %d is on the list and not finished. Tell the consultant." % n)
        out.append((n, right, [m[1] if m else r["text"][:40] for m, r in zip(mine, S)]))
    if not out:
        return False
    print(TOP)
    for n, right, mine in out:
        print("Chart %d. Right by the rule: %s. I said: %s." % (n, ", ".join(right), ", ".join(mine)))
        record.add("answers", chart=n, right=right, said=mine)
    return True


def show(closed, draw):
    A = pack()
    if not A:
        return False
    if "rule" not in A:                                    # a set with its own question has no M and W to mark
        results(A)
    c, k = now(A)
    if not c and "rule" in A:
        if not answers():
            print("Every look of this set is saved. Its answers %s." % ("were shown already: python3 ai4/record.py show answers NUMBER" if {x["n"] for x in A["charts"]} <= {r["chart"] for r in record.read("answers")} else "come later"))
        return True
    if not c:
        scores()
        deals(A)
        unseen(A)
        return True
    page_first(c, k)
    import again
    R = [r for r in rows() if r["what"] == "ground said"]
    again.my_notes(not {r["chart"] for r in R} & {x["n"] for x in A["charts"]}, R[-1] if R else None)
    if A.get("rule"):
        again.the_rule(A["rule"], "the rule of the set that ends with chart %d" % A["charts"][-1]["n"])
    path = os.path.join(record.FOLDER, "pictures", file(c, k))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if not os.path.exists(path):
        M = seen_of(c, k)
        P, T = walk(M)
        draw(path, "OLD CHART", M, "2001-01-03", line=[(t[3], t[2]) for t in T] + [P[-1]])
    print("training ground, chart %d of %d (%s), step %d of %d. Open it with Read: %s" % (c["n"], len(A["charts"]), c["level"], k + 1, steps(c), path))
    if k == 0:
        print(FORM + (CHOOSE if c.get("decide") else ""))
    return True


def answer(kind, go, dead, text):
    c, k = now()
    if c:
        page_first(c, k)
    if not c or not any(r["picture"] == file(c, k) for r in record.read("views")):
        raise SystemExit("REFUSED: open the picture of this step first. python3 ai4/steps.py says which.")
    t, h, wait = TRADE.search(text), HELPED.search(text), "I wait." in text
    plan = PLAN.search(text)
    choice = CHOICE.findall(text) if c.get("decide") else []
    words = HELPED.sub("", TRADE.sub("", PLAN.sub("", CHOICE.sub("", text) if c.get("decide") else text))).replace("I wait.", "").split()
    if len(words) < 5 or bool(t) == wait or not h:
        raise SystemExit("REFUSED: " + FORM)
    side, stop, take = (t[1], float(t[2]), float(t[3])) if t else (None, None, None)
    if t and sum(r["what"] == "ground said" and r["chart"] == c["n"] and bool(r["side"]) for r in rows()) >= c.get("trades", 1):
        raise SystemExit("REFUSED: %s. Name what I see and write I wait." % ("one trade a chart, and I have it" if "steps" not in c else "I have all the trades this day allows"))
    if t and not (.3 <= stop <= 2 and take >= stop):
        raise SystemExit("REFUSED: as live: the stop 0.30 to 2 percent away, the take at least as far.")
    import shape
    ways = shape.of(c).NAMES
    if kind != "none" and kind not in ways:
        raise SystemExit("REFUSED: on this chart I look for %s, or none." % " and ".join(ways))
    if t and kind != "none" and side != ways[kind]:
        raise SystemExit("REFUSED: %s. For the other way: none, with the reason." % ", ".join("%s is traded %s" % x for x in ways.items()))
    if c.get("decide"):
        if len(choice) != (kind != "none"):
            raise SystemExit("REFUSED:" + CHOOSE + ' With "none" there is no such sentence.')
        had = choice and [r for r in rows() if r["what"] == "ground said" and r["chart"] == c["n"] and r["side"] and same(r, dict(kind=kind, go=go, dead=dead))]
        if choice and (choice[0][0] == "Take") != bool(t) and not (choice[0][0] == "Take" and had):
            raise SystemExit("REFUSED: \"Take it\" means that I trade it, \"Leave it\" means that I wait.")
    if kind != "none" and (dead - go) * (1 if ways[kind] == "down" else -1) <= 0:
        raise SystemExit("REFUSED: a shape for the way down is dead above its go price, one for the way up below.")
    if t:                                                  # the live rule of eyes.name and eyes.fit: no trade without a plan that was named before the move (our partner, 30 Dec 2026)
        if kind == "none" and not plan:
            record.add("steps", what="ground refused", chart=c["n"], step=k + 1, why="no plan", side=side)      # counted: what I tried to do is a habit of mine, too
            raise SystemExit("REFUSED: a trade without a named plan, as live. Before \"Trade %s.\" I write \"Go PRICE. Dead PRICE.\", or I wait." % side)
        if kind == "none":
            go, dead = float(plan[1]), float(plan[2])
        p, s = seen_of(c, k)[-1][4], 1 if side == "up" else -1
        if not (go - p) * s > 0 or not (p - dead) * s > 0:
            record.add("steps", what="ground refused", chart=c["n"], step=k + 1, why="price is not between", side=side)
            raise SystemExit("REFUSED: price is at %.2f. It must stand between the dead price and the go price: named before the move, not after it, as live." % p)
    elif plan:
        raise SystemExit("REFUSED: Go and Dead belong to a trade with \"none\". Without a trade I name the shape or I wait.")
    record.add("steps", what="ground said", chart=c["n"], step=k + 1, kind=kind, go=go, dead=dead, side=side, stop=stop, take=take, helped=h[1], text=text, **(dict(choice=choice[0][0].lower() if choice else None, reason=choice[0][1] if choice else None, way=ways.get(kind)) if c.get("decide") else {}))
    print("saved. Next step: python3 ai4/steps.py" if k + 1 < steps(c) else
          "This chart is done. Save it: python3 ai4/save.py. Then the next: python3 ai4/steps.py. The result comes with one of the next charts.")


def scores():
    X = [r for r in rows() if r["what"] == "ground result"]
    print("training ground: %d charts opened" % len(X))
    for name in ("warm-up", "medium", "hard"):
        L = [r for r in X if r["level"] == name]
        if not L:
            continue
        m, T = [y for r in L for y in r["marks"]], [r for r in L if r["r"] is not None]
        print("%s, %d charts. Steps right %d, right early %d, missed %d, wrong prices %d, a shape that was none %d. Trades %d, won %d, together %+.2f risks" % (
            name, len(L), m.count("right"), m.count("right, early"), m.count("missed"), m.count("wrong prices"), m.count("no shape"), len(T), sum(r["r"] > 0 for r in T), sum(r["r"] for r in T)))
    for h in HELP:
        T = [r for r in X if r["helped"] == h and r["r"] is not None]
        if T:
            print("  %s helped: %d trades, together %+.2f risks" % (h, len(T), sum(r["r"] for r in T)))
    print(BARE)
