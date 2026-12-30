"""The question loop (the owner, 30 Dec 2026, 12:48: "Same questions that will create a loop."). The manager asks the same six questions round after round, and one more that pushes.
Every round begins with what became of the last plan, so no plan is named and forgotten. The words are fixed here; the program picks the push question, never the manager.
AI4 answers in one go, as one text: python3 ai4/lesson.py answer "Round. LAST PLAN: ... DONE: ... CHARTS: 5m: ... 3m: ... 1m: ... INDICATORS: ... LEARNED: ... NEXT: ... PUSH: ..."
Nothing here allows or forbids a trade, and AI4 never waits for a round."""
import datetime as D
import difflib
import re
import statistics

import record

LABELS = ("LAST PLAN", "DONE", "CHARTS", "INDICATORS", "LEARNED", "NEXT", "PUSH")
CORE = (("LAST PLAN", "%s What did the last round get wrong, or get right by luck?"),
        ("DONE", "What did you draw or change since then, and what made you do it?"),
        ("CHARTS", "5m: which way, up, down or sideways, and is it a trend, tired or no trend, by which fact? 3m: what shape does your plan rest on, and is it there? 1m: is it starting now? If they disagree, which one do you follow, and why?"),
        ("INDICATORS", "Which one speaks most strongly against your idea, and what does that change?%s"),
        ("LEARNED", "Which lesson or trade of your own does this remind you of, and what is different this time?"),
        ("NEXT", "What is your best plan now, and what does your second best have that it doesn't? What would prove you wrong?%s"))
DAY = (("check", "What must be true for your plan to work, and which part of that have you not checked?"),
       ("opposite", "If you had to defend the opposite plan, what would be your best argument from this chart?"),
       ("wrong", "What would you have to see in the next few candles to say that you were wrong?"),
       ("failed", "Imagine that your plan has failed an hour from now. What was the reason?"),
       ("ways", "Tell three ways the next hour can go. What would be the first sign of each?"),
       ("believe", "What do you believe now that you didn't believe this morning, and which candle changed your mind?"),
       ("unwritten", "What is on this chart that you haven't written down yet?"),
       ("surprise", "Where did the market surprise you, and what did you expect there?"),
       ("blind", "Which part of this chart are you not looking at?"),
       ("once", "If you could only look once more today, when would it be, and why then?"))
EVENING = (("losers", "Who was losing money at the turning points today, and where did they have to give up?"),
           ("combine", "Take two things you learned that you have never used together. What setup do they make?"),
           ("name", "What happens on the chart again and again that has no name in your lessons? Give it a name and a rule."),
           ("without", "Without the averages and the band, how would you have found a trade today?"),
           ("smallest", "Take a setup that failed. What is the smallest change that would have made it work, and what would that change have done to the ones that did work? If it deserves a test, it goes into the idea book as a new idea and is counted as one."),
           ("habits", "Which of your habits helped today, and which cost you?"),
           ("again", "Which of your plans worked, and would you take it again at the same price?"),
           ("half", "If your stop had to be half as far away, would your trade still have been one?"),
           ("record", "What did you do today that you would not want on the record if the day ended badly?"))
LAST = ("unasked", "What have I not asked you that I should have?")     # every evening, as the last one
A_NIGHT = 3                                                # and then the last one
THIN = ("Which candle shows you that?", "What would you see here that you wouldn't see on any other day?", "What changed since you last wrote this?", "What speaks against it?",
        "What do you do with that, at which price?", "How would we find out on old days whether it is true?")
USED = dict(trend="the type of market", averages="the averages", line="a line of your own", zones="support and resistance", band="the band", shapes="Ms and Ws", range="the edges of a range",
            prices="the prices of the day", ways="a plan for each way", own="an idea of your own")
HOW = " Look at the picture first. Then one short line for each, all in one text under 1,400 characters: lesson.py answer \"Round. LAST PLAN: ... DONE: ... CHARTS: 5m: ... 3m: ... 1m: ... INDICATORS: ... LEARNED: ... NEXT: ... PUSH: ...\". \"Nothing changed\" and \"I looked and found nothing new\" are full answers. Then save, and tell me the line. Nothing about a trade that is open."
TRY = ("Trial of the round on the old chart that stands open in steps.py (open its picture first). No price, words are enough. ", "Trial of the round on today's finished chart, as if it stood at noon: chart.py QQQ, open its picture first. ")
TRIAL, ROUNDS, COUNTED, BAR = 1, 6, 4, 2.5                 # number of this trial; its rounds; the last ones count; minutes. The owner said about two; the message itself takes some seconds on the way
HEAVY = "ways"                                             # three branches and three signs: more than any other question asks
APART, WEEKS, ASKED = 15, 14, 3                            # minutes between two rounds; days and answers before a question may go
WINDOW, YARD = 30, .506                                    # minutes; how often price goes on in the way of the 5 minute averages for so long: 6,300 of 12,460 half hours, 2021 to 2025, counted before any reading


def when(r):
    return D.datetime.fromisoformat(r["t"])


def parts(text):
    """{label: words} of a round, or None when it is no round."""
    if not text.strip().startswith("Round"):
        return None
    x = re.split(r"\b(%s):" % "|".join(LABELS), text)
    return {k: v.strip(" .") for k, v in zip(x[1::2], x[2::2])}


def steps(T, near=.0005):
    """The evidence of a trend, from the turns the program keeps: the last two highs, the last two lows, and whether the last leg got shorter."""
    out = dict(up=False, down=False, tired=False, words="fewer than two highs and two lows so far")
    X = {k: [t[2] for t in T if t[1] == k][-2:] for k in ("high", "low")}
    if min(map(len, X.values())) < 2:
        return out
    way = {k: 0 if abs(b / a - 1) < near else 1 if b > a else -1 for k, (a, b) in X.items()}
    say = {0: "level", 1: "stepped up", -1: "stepped down"}
    legs = [(b[2] - a[2]) for a, b in zip(T, T[1:])]
    short = {s: len(L) > 1 and L[-1] < L[-2] for s, L in ((s, [abs(x) for x in legs if x * s > 0]) for s in (1, -1))}
    out.update(up=way["high"] == way["low"] == 1, down=way["high"] == way["low"] == -1, short_up=short[1], short_down=short[-1],
               words="the last two highs %s (%.2f, %.2f), the last two lows %s (%.2f, %.2f)%s%s" % (
                   say[way["high"]], *X["high"], say[way["low"]], *X["low"], ", the last leg down is shorter than the one before" if short[-1] else "", ", the last leg up is shorter than the one before" if short[1] else ""))
    out["level"] = 0 in way.values() or way["high"] != way["low"]
    return out


def reading(charts, T):
    """What the text says about the 5 minute chart, and whether the turns show it: (way, word, does it fit, the turns in words)."""
    five = charts.split("3m:")[0].lower()
    way = re.search(r"\b(up|down|sideways)\b", five)
    word = re.search(r"\b(no trend|tired|trend)\b", five)
    if not way or not word or not all(x in charts for x in ("5m:", "3m:", "1m:")):
        return None
    way, word, s = way[1], word[1], steps(T)
    fits = s.get(way, False) if word == "trend" else (s.get("level", False) or s.get("short_" + way, False)) if word == "tired" else not (s["up"] or s["down"])
    return way, word, bool(fits), s["words"]


def judge(text, live):
    """Before a round is saved: is every part there? Returns what is saved with it."""
    import eyes
    import facts
    P = parts(text)
    gone = [k for k in LABELS if not P.get(k)]
    if gone:
        raise SystemExit("REFUSED: these parts of the round are missing: %s. \"Nothing changed\" is a full answer." % ", ".join(gone))
    if "CHARTS" in P and not re.search(r"5m:.*3m:.*1m:", P["CHARTS"]):
        raise SystemExit("REFUSED: CHARTS needs all three: 5m: ... 3m: ... 1m: ...")
    out = dict(round=P)
    T = []
    if live:
        import chart
        T = eyes.turns("QQQ", chart.day("QQQ")[0]).all
        if not re.search(r"(?i)\bshape \d+\b|\bnone\b", P["NEXT"]):
            raise SystemExit("REFUSED: NEXT names my plan by its number, as in shape 7, or says none and what I wait for. Name a new plan first: eyes.py name.")
    got = reading(P["CHARTS"], T)
    if live:
        L_ = open_ways()
        short = [w for w in ("up", "down") if not L_[w] and not re.search(r"(?i)\bnone %s\b" % w, P["NEXT"])]
        if short:
            raise SystemExit("REFUSED: no plan of mine is open for the way %s. Name one, eyes.py name, or write into NEXT: none %s, because ... That is a full answer." % (" and the way ".join(short), short[0]))
    if not got:
        raise SystemExit("REFUSED: the 5m part says up, down or sideways, and trend, tired or no trend.")
    world = facts.World()
    out["new"] = {k: sum(x[1] == "fact" and x[2] not in known() for x in facts.read(v, world)) for k, v in P.items()}
    if live:
        out["trend"] = dict(way=got[0], word=got[1], fits=got[2], turns=got[3])
        print("The turns say: %s.%s" % (got[3], "" if got[2] else " That does not show \"%s\". Look again; I save it as it is, with that mark." % got[1]))
    return out


def open_ways():
    """{way: numbers of the plans that are open for it}: alive, not reached, without an answer. A round doesn't close while a way has neither a plan nor a reason (our partner, 30 Dec 2026)."""
    import eyes
    out = dict(up=[], down=[])
    for s in eyes.states("QQQ"):
        if s.now == "open" and not s.broke and not eyes.answered(s.r["n"]):
            out[s.r["side"]].append(s.r["n"])
    return out


def known():
    """Every fact that stands in the record already."""
    return {x for f in ("lessons", "calls", "changes", "trades", "shapes", "waits", "markets") for r in record.read(f) for x in (r.get("facts") or []) if isinstance(x, str)}


# ---- the manager's side. P: what it pushed, A: AI4's answers (rows of lessons)
def pairs(P, A):
    """[(question, its answer or None, minutes)]: the first round saved after the question and before the next one."""
    Q, out = [r for r in P if r["kind"] in ("round", "trial")], []
    for q, nxt in zip(Q, Q[1:] + [None]):
        a = next((a for a in A if a.get("round") and when(a) >= when(q) and (not nxt or when(a) < when(nxt))), None)
        out.append((q, a, (when(a) - when(q)).total_seconds() / 60 if a else None))
    return out


def tried(P, A):
    """(how many rounds of this trial have an answer, the middle of the last ones or None). The heaviest question, three ways, is measured apart (our partner, 30 Dec 2026)."""
    X = [(q["word"], m) for q, a, m in pairs(P, A) if q["kind"] == "trial" and q["slot"] == TRIAL and a]
    M = [m for w, m in X[-COUNTED:] if w != HEAVY]
    return len(X), statistics.median(M) if len(X) >= ROUNDS else None


def heavy(P, A):
    """How long the rounds with the heaviest question took, in words."""
    M = [m for q, a, m in pairs(P, A) if a and q["word"] == HEAVY]
    return "%.1f minutes in the middle of %d" % (statistics.median(M), len(M)) if M else "not asked yet"


def on(P, A):
    """The loop runs live only after its trial: about two minutes a round (the owner, 30 Dec 2026)."""
    m = tried(P, A)[1]
    return m is not None and m <= BAR


def dull(P, A, today):
    """Questions that may go: asked for two weeks, answered at least three times, and never one new fact (our partner, 30 Dec 2026)."""
    out = set()
    for w, _ in DAY:
        X = [(q, a) for q, a, _ in pairs(P, A) if a and q["kind"] == "round" and q["word"] == w]
        if len(X) >= ASKED and (today - when(X[0][0]).date()).days >= WEEKS and not any(a.get("new", {}).get("PUSH") for _, a in X):
            out.add(w)
    return out


def pick(P, A, today, same):
    """The push question asked least so far, and none twice on a day."""
    n, gone = {w: sum(r["word"] == w for r in P if r["kind"] in ("round", "trial")) for w, _ in DAY}, dull(P, A, today)
    here = {r["word"] for r in same if r["kind"] == "round"}
    order = [w for w, _ in DAY]
    left = [w for w in order if w not in here and w not in gone] or [w for w in order if w not in gone] or order
    return min(left, key=lambda w: (n[w], order.index(w)))


def message(word, last="", least="", head="Round. ", ways=None):
    ask = {k: v for k, v in CORE}
    ask["LAST PLAN"] = ask["LAST PLAN"] % (last or "What became of your last plan: traded, dead or still alive?")
    ask["INDICATORS"] = ask["INDICATORS"] % (" You used least today, by your record: %s." % USED[least] if least else "")
    gone = [w for w in ("up", "down") if ways is not None and not ways[w]]
    ask["NEXT"] = ask["NEXT"] % (" By your record no plan is open for the way %s: name one first, or write \"none %s, because ...\"." % (" and the way ".join(gone), gone[0]) if gone else "")
    return head + " ".join("%s: %s" % (k, ask[k]) for k, _ in CORE) + " PUSH: " + dict(DAY)[word] + HOW


def last_plan(states, answered, entered, open_):
    """What the record knows already, the program says itself: nobody is asked to remember it."""
    if not states:
        return "Your record shows no plan today."
    s = states[-1]
    n = s.r["n"]
    if n in open_:
        return "Your last plan, shape %d, was traded and is open: leave it out here." % n
    how = "was traded and is closed" if n in entered else "reached its go price and you passed" if n in answered else "reached its go price and has no answer yet" if s.broke else "is dead and was never reached" if s.now == "dead" else "is still alive and not reached"
    return "Your last plan, shape %d, %s." % (n, how)


MARKS = ("both prices named", "room to the place it aims at", "the three charts go its way", "says what speaks against it", "a lesson or a trade of its own behind it")


def marks(shape, aim, ways, answer):
    """How well a plan is prepared, never whether it is good. ways: the averages on 5, 3 and 1 minutes; answer: the last round of today or None."""
    P = (answer or {}).get("round") or {}
    mine = re.search(r"(?i)\bshape (\d+)\b", P.get("NEXT", ""))
    here, eye = bool(mine) and int(mine[1]) == shape["n"], shape.get("eye", "")
    empty = lambda x: not x or re.search(r"(?i)\bnothing\b|\bnone\b", x[:40])
    room = aim.get("enough") if aim else None
    return (bool(shape.get("go") and shape.get("dead")), bool(room), all(w == shape["side"] for w in ways),
            bool(here and not empty(P.get("INDICATORS")) or re.search(r"(?i)\bagainst\b", eye)), bool(here and re.search(r"(?i)\b(lesson|trade) \d+", P.get("LEARNED", "")) or re.search(r"(?i)\b(lesson|trade) \d+", eye)))


def best(plans):
    """[(number, marks)] of the living plans -> (number, sentence). With the same marks the manager says nothing: who breaks a tie chooses (our partner, 30 Dec 2026)."""
    X = sorted(((sum(m), n, m) for n, m in plans), reverse=True)
    if len(X) < 2 or X[0][0] == X[1][0]:
        return None, ""
    lacks = [w for w, a, b in zip(MARKS, X[0][2], X[1][2]) if a and not b]
    return X[0][1], "From your record, how well they are prepared, not whether they are good: shape %d has %d of 5 marks, shape %d has %d. Shape %d lacks: %s. Which one you take, or none, is yours. " % (X[0][1], X[0][0], X[1][1], X[1][0], X[1][1], "; ".join(lacks))


def same(a, b, k):
    return difflib.SequenceMatcher(None, a["round"].get(k, "").lower(), b["round"].get(k, "").lower()).ratio()


def rows(P, A, trades):
    """Lines for coach.py used: [(name, words, is it all right)]"""
    X = pairs(P, A)
    if not X:
        return []
    M, R = [m for _, a, m in X if a], [a for _, a, _ in X if a]
    again = sorted({k for a, b in zip(R, R[1:]) for k in LABELS if same(a, b, k) > .85 and len(b["round"].get(k, "").split()) > 5})
    out = [("ROUNDS", "%d asked, %d answered, %s" % (len(X), len(M), "%.1f minutes in the middle, the longest %.1f" % (statistics.median(M), max(M)) if M else "no time yet"), bool(M) and statistics.median(M) <= BAR),
           ("rounds with the heaviest question, three ways", heavy(P, A), True),
           ("the same words twice in a row", ", ".join(again) or "none. Good", not again),
           ("\"nothing\" as an answer", "%d of %d" % (sum(bool(re.match(r"(?i)\W*(nothing|i looked and found nothing)", v)) for a in R for v in a["round"].values()), sum(len(a["round"]) for a in R)), True)]
    N, took = [r for r in P if r["kind"] == "back" and r.get("best")], []
    for t in trades:
        m = next((r for r in reversed(N) if when(r) <= when(t)), None) if t["what"] == "in" and t.get("shape") else None
        if m and t["shape"] in m["plans"]:
            took.append(t["shape"] == m["best"])
    out.append(("THE MARKED PLAN", "marked %d times; of %d trades after it, %d took the marked one" % (len(N), len(took), sum(took)), not (len(took) >= 5 and sum(took) >= .9 * len(took))))
    T = [a["trend"] for a in R if a.get("trend")]
    if T:
        out.append(("trend, tired or no trend", "%d readings, %d of them the turns do not show" % (len(T), sum(not t["fits"] for t in T)), all(t["fits"] for t in T)))
    return out


def table(P, A):
    """Per push question, for the week: is it worth asking?"""
    L, X = [], pairs(P, A)
    for w, text in DAY:
        R = [a for q, a, _ in X if a and q["word"] == w and q["kind"] == "round"]
        if R:
            far = [same(a, b, "PUSH") < .6 for i, a in enumerate(R) for b in R[i + 1:] if (when(b) - when(a)).days >= 7]
            L.append("- %s Asked %d times, a new fact %d times, longer than a line %d times, another answer a week later %s" % (
                text, len(R), sum(bool(a.get("new", {}).get("PUSH")) for a in R), sum(len(a["round"]["PUSH"].split()) > 16 for a in R), "%d of %d" % (sum(far), len(far)) if far else "not known yet"))
    return L or ["- no round so far"]


def score(M):
    """After the close: what the words trend, tired and no trend were worth over the next half hour, beside what any half hour does."""
    from calls import when as at
    from chart import NY, local
    C = {local(b).hour * 60 + local(b).minute: b[4] for b in M}
    old = {r["line"] for r in record.read("trends")}
    for r in record.read("lessons"):
        t = r.get("trend")
        if t and r["n"] not in old and record.day(at(r)) == record.day() and t["way"] != "sideways":
            x = at(r).astimezone(NY)
            a, b = C.get(x.hour * 60 + x.minute), C.get(x.hour * 60 + x.minute + WINDOW)
            if a and b:
                record.add("trends", line=r["n"], word=t["word"], fits=t["fits"], on=(b - a) * (1 if t["way"] == "up" else -1) > 0)
    R = record.read("trends")
    for w in ("trend", "tired", "no trend"):
        X = [r for r in R if r["word"] == w]
        print("%s: %d readings, price went on the same way %d minutes later %d times. Any half hour: %.1f percent" % (w, len(X), WINDOW, sum(r["on"] for r in X), 100 * YARD))
    print("nobody reads anything into this before 20 of each")
