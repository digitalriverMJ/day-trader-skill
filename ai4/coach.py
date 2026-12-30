"""The manager as coach. It checks first, then brings counts and asks. Every number is written by this program, never by the manager.
  python3 ai4/coach.py check              after the close, first: the record, the broker, and today's calls and trades counted again. Saved
  python3 ai4/coach.py loop               the learning loop: what it wanted to change, what it did, what came of it, and the learning curve
  python3 ai4/coach.py counts             the counts there are enough calls for, each with its number
  python3 ai4/coach.py ask K "question?"  K: the number of a count, 0 for none. No digits in the question, no view on the chart, no trade.
                                          At most three a day. It prints the exact message to send
  python3 ai4/coach.py think WORD "text"  the ideas talk after the close: one question or one variation of mine for a strategy. WORD says which kind:
                                          who, when, why, opposite, combine, simpler, change, new, nobody, lately, price, against. Never the same kind twice running. It prints the exact message
  python3 ai4/coach.py answers            what AI4 answered and learned today
  python3 ai4/coach.py idea N ok "why"    my check of idea N before its test: ok, or no
  python3 ai4/coach.py tell               the message about what is wrong and which ideas are checked, written by the program
  python3 ai4/coach.py note "text"        a note of my own, through the fact checker
  python3 ai4/coach.py week               the board and the weekly report, for the consultant and the owner
After each of them save.py."""
import os
import random
import re
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
import check  # noqa: E402  (it points the record at the manager's copy of AI4's)
import facts  # noqa: E402
import gate  # noqa: E402
import mirror  # noqa: E402
import quiz  # noqa: E402
import record  # noqa: E402
import save  # noqa: E402
import tests  # noqa: E402
from calls import counted, when  # noqa: E402

ENOUGH, QUESTIONS, STUCK, COACHED, PIECE = 30, 3, 200, 60, 20       # calls on each side; a day; calls; days; days compared
VIEW = re.compile(r"\b(buy|sell|bought|sold|long|short|bullish|bearish|breakout|support|resistance|target|vwap|ema|rsi|band|candle|going up|going down|go up|go down|"
                  r"will rise|will fall|you should|try to|i would|stop loss|take profit|enter|entry|next trade)\b", re.I)
THINK, MOVES = ("who", "when", "why", "opposite", "combine", "simpler", "change", "new", "nobody", "lately", "price", "against"), 12       # the owner, 30 Dec 2026: the two come up with ideas together
NOW = re.compile(r"\b(today|tonight|tomorrow|this (?:morning|afternoon|week)|right now|next trade|buy now|sell now|will (?:rise|fall|go up|go down))\b", re.I)
KNOWN = re.compile(r"\b(?:ema ?\d{1,3}(?: and (?:ema ?)?\d{1,3})?|window [1236])\b", re.I)       # names, not numbers of mine
NAMED = re.compile(r"\b(call|trade|idea|lesson|look)s? (\d+)\b", re.I)


def mine(name):
    with quiz.own():
        return record.read(name)


def keep(name, **row):
    with quiz.own():
        return record.add(name, **row)


def today():
    return record.day()


def on(rows, day=None):
    return [r for r in rows if record.day(when(r)) == (day or today())]


def plain(text):
    """Words without numbers of their own: only the number of a call, trade, idea, lesson or look that is in the record."""
    for name, n in NAMED.findall(text):
        row = next((r for r in record.read(name.lower() + "s") if r["n"] == int(n)), None)
        if not row:
            raise SystemExit("REFUSED: %s %s is not in the record." % (name, n))
    if re.search(r"\d", NAMED.sub("", text)) or facts.TIMES.search(text.lower()):
        raise SystemExit("REFUSED: no numbers of my own. The program puts them in.")


def recount():
    """Today's calls scored again from the whole market's prices, and every call with a result that was never counted again (10 at most)."""
    import calls
    seen = {n for r in mine("checked") for n in r["again"]}
    got = [r for r in record.read("scores") if r["call"] not in seen and r["result"] in ("right", "wrong", "unclear", "unresolved")][:10]
    C, bad = {r["n"]: r for r in record.read("calls")}, []
    for r in got:
        c = C[r["call"]]
        now = calls.judge(calls.after(c["symbol"], when(c)), c["side"], c["pct"])
        if now != r["result"]:
            bad.append("call %d is %s in the record and %s now" % (c["n"], r["result"], now))
    return bad, [r["call"] for r in got]


def checked():
    if gate.minutes_left() is not None:
        raise SystemExit("NOT NOW: the market is open. I check after the close and stay silent until then.")
    bad = check.get()
    more, again = recount() if not bad else ([], [])
    slips = dict(facts.tally()).get(today().isoformat()) if not bad else None
    keep("checked", day=today().isoformat(), faults=bad + more, again=again)
    print("CHECKED AND SAVED. " + ("FAULTS:\n- " + "\n- ".join(bad + more) if bad + more else "Broker and record agree. %d calls counted again." % len(again)))
    print("AI4's forms today: " + (facts.tally_line(slips) if slips else "none refused, none off"))
    print("AI4's " + facts.three_line(facts.today_rows("prices") if not bad else []))


def ready():
    if gate.minutes_left() is not None:
        raise SystemExit("NOT NOW: the market is open. I stay silent until the close.")
    if not on(mine("checked")):
        raise SystemExit("REFUSED: check first, today: python3 ai4/coach.py check")


def share(rows):
    right = sum(r["result"] == "right" for r in rows)
    return right, len(rows)


def groups():
    """{name: scored calls} with how sure, part of the day and both. "I don't know" is left out."""
    C, G = {r["n"]: r for r in record.read("calls")}, {}
    for s in counted():
        if s["result"] not in ("right", "wrong", "unclear"):
            continue
        c = C[s["call"]]
        size = "sure %d to %d%%" % ((max(c["sure"] - 1, 50) // 10 * 10) + 1, (max(c["sure"] - 1, 50) // 10 * 10) + 10)
        part = facts.part_of(c) or "midday"
        for name in (size, "in the " + part, size + " in the " + part):
            G.setdefault(name, []).append(s)
    return G


def counts():
    """Sentences with numbers, each only when there are enough calls on every side it speaks about."""
    G = {k: v for k, v in groups().items() if len(v) >= ENOUGH}
    one = lambda k: "%d right of %d calls %s" % (*share(G[k]), k)
    out = [one(k) for k in sorted(G) if k.startswith("sure") and " in the " not in k]
    for head in [""] + sorted({k.split(" in the ")[0] + " " for k in G if k.startswith("sure") and " in the " in k}):
        parts = [head + "in the " + p for p in facts.PART if head + "in the " + p in G]
        if len(parts) > 1:
            out.append("; ".join(one(k) for k in parts))
    return out


def ask(k, text):
    ready()
    if stopped():
        raise SystemExit("REFUSED: the coaching has ended (%s). The checking goes on." % stopped())
    if len(on(mine("asked"))) >= QUESTIONS:
        raise SystemExit("REFUSED: three questions a day.")
    L = counts()
    if not 0 <= int(k) <= len(L):
        raise SystemExit("REFUSED: there is no count %s." % k)
    if not text.strip().endswith("?") or VIEW.search(text) or len(text.split()) > 60:
        raise SystemExit("REFUSED: a question about the record, at most 60 words, with no view on the chart and no trade.")
    plain(text)
    message = ("From the record: %s. " % L[int(k) - 1] if int(k) else "") + text.strip()
    keep("asked", count=int(k), message=message)
    print("Saved. Send exactly this:\n" + message)


def think(word, text):
    """One move of the ideas talk. The manager may ask and may suggest; AI4 chooses and writes the card. Talk is free, a test is counted."""
    ready()
    said = on(mine("thoughts"))
    if stopped():
        raise SystemExit("REFUSED: the coaching has ended (%s). The checking goes on." % stopped())
    if len(said) >= MOVES:
        raise SystemExit("REFUSED: %d moves in an evening. Now AI4 chooses." % MOVES)
    if not any(r["what"] == "note" and r["text"].startswith("My own idea") for r in on(record.read("lessons"))):
        raise SystemExit("REFUSED: AI4 writes its own idea down alone first, today, as a note that starts with: My own idea")
    if word != "against" and len(said) >= 6 and not any(r["word"] == "against" for r in said):
        raise SystemExit("REFUSED: now argue an idea down as strongly as I can: against. At least once an evening.")
    if word == "against" and len(text.split()) < 40:
        raise SystemExit("REFUSED: the best case against the idea, written out, at least 40 words.")
    if word not in THINK or said and said[-1]["word"] == word:
        raise SystemExit("REFUSED: another kind than the last one, one of: " + ", ".join(THINK))
    if not 8 <= len(text.split()) <= (180 if word == "against" else 90) or NOW.search(text):
        raise SystemExit("REFUSED: 8 to 90 words (against: up to 180) about a strategy, nothing about today's market and no trade.")
    plain(KNOWN.sub("", text))
    message = "Ideas talk, %s: %s" % (word, text.strip())
    keep("thoughts", word=word, message=message)
    print("Saved. Send exactly this:\n" + message)


def tell():
    ready()
    last = on(mine("checked"))[-1]
    say = ["Checked after the close: " + ("; ".join(last["faults"]) if last["faults"] else "broker and record agree")]
    for r in on(mine("verdicts")):
        say.append("idea %d: %s. %s" % (r["idea"], "it may take its test" if r["ok"] else "not yet", r["why"]))
    keep("told", message=". ".join(say))
    print("Saved. Send exactly this:\n" + ". ".join(say))


def idea(n, word, why):
    ready()
    n, ideas = int(n), record.read("ideas")
    if not 1 <= n <= len(ideas) or word not in ("ok", "no") or tests.ending(n):
        raise SystemExit("REFUSED: a living idea, and ok or no.")
    if len(why.split()) < 10:
        raise SystemExit("REFUSED: say what I looked for and what I found, at least 10 words.")
    keep("verdicts", idea=n, ok=word == "ok", why=why, **facts.checked(why, "verdict"))
    print("saved: idea %d, %s" % (n, word))


def note(text):
    keep("notes", text=text, **facts.checked(text, "note"))
    print("saved")


def answers():
    ready()
    for r in on(record.read("lessons")):
        if r["what"] in ("answer", "review", "learned", "used"):
            print("%d %s%s\n   %s\n   found in the record: %s" % (r["n"], r["what"], " of call %d, %s" % (r["call"], r["mistake"]) if r["what"] == "review" else "", r["text"],
                                                             "; ".join(r.get("facts") or []) or "nothing, it is opinion"))


# ---- the week
def yard(rows):
    """How the same calls would have scored on "always up" and on following the last hour. An unclear call is wrong for everybody."""
    C = {r["n"]: r for r in record.read("calls")}
    truth = [(C[r["call"]], r["result"], (C[r["call"]]["side"] == "up") == (r["result"] == "right")) for r in rows if r["result"] in ("right", "wrong", "unclear")]
    up = sum(went for _, res, went in truth if res != "unclear")
    hour = [(c, res, went) for c, res, went in truth if c.get("hour")]
    return up, len(truth), sum(res != "unclear" and (c["hour"] > 0) == went for c, res, went in hour), len(hour)


def per_trade():
    """{book: [risks won or lost per closed trade]}"""
    T, out = record.read("trades"), dict(own=[], trial=[], tested=[])
    for r in T:
        if r["what"] == "in":
            f = next((x for x in T if x.get("trade") == r["n"] and x["what"] == "filled"), None)
            o = next((x for x in T if x.get("trade") == r["n"] and x["what"] == "out"), None)
            if f and o and o.get("price") and f.get("risk"):
                money = (1 if r["side"] == "up" else -1) * (o["price"] - f["fill"]) * r["qty"]
                out[r.get("book", "own")].append((money / f["risk"], r["idea"]))
    return out


def closed_trades():
    """Every closed trade in order: (day, number, side, symbol, book, risks won or lost, how it ended, reason)."""
    T, out = record.read("trades"), []
    for r in T:
        if r["what"] == "in":
            f = next((x for x in T if x.get("trade") == r["n"] and x["what"] == "filled"), None)
            o = next((x for x in T if x.get("trade") == r["n"] and x["what"] == "out"), None)
            if f and o and o.get("price") and f.get("risk"):
                won = (1 if r["side"] == "up" else -1) * (o["price"] - f["fill"]) * r["qty"] / f["risk"]
                out.append((record.day(when(r)), r["n"], r["side"], r["symbol"], r.get("book", "own"), won, o["why"], r["why"]))
    return out


def curve(rows, piece=10):
    """The learning curve: groups of ten closed trades, never one good or bad day."""
    return ["trades %d to %d: %+.2f risks a trade, %d of %d won%s" % (k + 1, k + len(p), sum(x[5] for x in p) / len(p), sum(x[5] > 0 for x in p), len(p), "" if len(p) == piece else ", group not full yet")
            for k in range(0, len(rows), piece) for p in [rows[k:k + piece]]]


def loop():
    """One turn of the learning loop: said yesterday, done today, changed tomorrow. Reads only."""
    ready()
    said = [r for r in record.read("lessons") if r["what"] == "note" and r["text"].startswith("Tomorrow I change:")]
    before, now_ = [r for r in said if record.day(when(r)) < today()], on(said)
    rows = closed_trades()
    print("WANTED TO CHANGE: " + ("%s, note %d: %s" % (record.day(when(before[-1])), before[-1]["n"], before[-1]["text"][18:].strip()) if before else "nothing yet"))
    print("TODAY'S TRADES:")
    for r in [x for x in rows if x[0] == today()]:
        print("  trade %d, %s %s, %s: %+.2f risks, ended: %s. Its reason: %s" % (r[1], r[3], r[2], r[4], r[5], r[6], r[7]))
    if not any(x[0] == today() for x in rows):
        print("  none closed. Why not: " + ("; ".join(r["why"] for r in on(record.read("notrade"))) or "nothing written"))
    print("WANTS TO CHANGE NEXT: " + ("note %d: %s" % (now_[-1]["n"], now_[-1]["text"][18:].strip()) if now_ else "NOT WRITTEN. Ask AI4 for it"))
    print("THE CURVE:")
    print("\n".join("  " + x for x in curve(rows)) or "  no closed trades yet")
    print("  %d closed trades. Under %d nothing can be said, good or bad." % (len(rows), ENOUGH) if len(rows) < ENOUGH else "  %d closed trades." % len(rows))


def board():
    checks = {r["idea"]: (r["ok"], r["why"]) for r in mine("verdicts")}
    ideas, res = record.read("ideas"), record.read("results")
    L = ["# The board", "", "**This board shows that the work was done. It can't show that a strategy is good.**", "",
         "| Card | Where it stands | The number that decided | From how many trades | Trades on trial |", "|---|---|---|---|---|"]
    trial = {}
    for r in record.read("trades"):
        if r["what"] == "in" and r.get("book") == "trial":
            trial[r["idea"]] = trial.get(r["idea"], 0) + 1
    for i in ideas:
        if tests.yardstick(i):
            continue
        n = i["n"]
        r = next((x for x in reversed(res) if x["idea"] == n and "per_dollar" in x), None)
        number = tests.ending(n) or ("won %s for each 1 lost, chance of luck %s" % (r["per_dollar"], r.get("luck")) if r else "no test yet")
        where = "BLOCKED" if tests.stage(n, checks) == "blocked" else tests.stage(n, checks)
        L.append("| %d %s | %s | %s | %s | %d |" % (n, i["name"], where, number, r.get("trades", "?") if r else 0, trial.get(n, 0)))
    if len(L) == 6:
        L.append("| none yet | | | | |")
    stuck = tests.stopped()
    L += ["", "**Blocked**", ""] + (["- %s: missing %s; tried %s; needed: %s" % ("idea %d" % n if n else "AI4", r["missing"], r["tried"], r["needs"]) for n, r in stuck.items()] or ["- nothing"])
    waiting = [i for i in ideas if not tests.yardstick(i) and tests.stage(i["n"], checks) == "owner decides"]
    L += ["", "**For the owner**", ""] + (["- Idea %d, %s, passed its test. In AI4's window type: approve %d, retry %d or skip %d" % (i["n"], i["name"], i["n"], i["n"], i["n"]) for i in waiting[:1]] or ["- nothing this week"])
    return "\n".join(L) + "\n"


def luck_of(a, b):
    """How often the later list would beat the first by this much if days were shuffled. Bigger is better."""
    if len(a) < 5 or len(b) < 5:
        return 1.0
    gap, both, rnd = sum(b) / len(b) - sum(a) / len(a), a + b, random.Random(1)
    hit = 0
    for _ in range(5000):
        rnd.shuffle(both)
        hit += sum(both[len(a):]) / len(b) - sum(both[:len(a)]) / len(a) >= gap - 1e-12
    return (hit + 1) / 5001 if gap > 0 else 1.0


def growth():
    """First 20 trading days against the last 20: {what: (first, last, chance of luck)}. None before 60 days."""
    days = sorted({r["day"] for r in record.read("daily")})
    if len(days) < COACHED:
        return None
    day = lambda r: record.day(when(r)).isoformat()
    C, L, S = record.read("calls"), record.read("lessons"), {r["call"]: r["result"] for r in counted()}
    late, seen, again = [r for r in L if r["what"] == "review" and r["mistake"] != "right"], [], {}
    for r in late:                                         # the same mistake as in one of the five reviews before
        again.setdefault(day(r), []).append(float(r["mistake"] not in seen[-5:]))
        seen.append(r["mistake"])
    per = {"lessons that rest on a fact": {}, "how sure fits what happened": {}, "mistakes that are not repeated": again}
    for r in L:
        if r["what"] in ("learned", "review"):
            per["lessons that rest on a fact"].setdefault(day(r), []).append(float(bool(r.get("facts"))))
    for r in C:
        if S.get(r["n"]) in ("right", "wrong"):
            per["how sure fits what happened"].setdefault(day(r), []).append(1 - (r["sure"] / 100 - (S[r["n"]] == "right")) ** 2)
    out = {}
    for k, v in per.items():
        side = lambda D_: [sum(v[d]) / len(v[d]) for d in D_ if d in v]
        a, b = side(days[:PIECE]), side(days[-PIECE:])
        out[k] = (sum(a) / len(a), sum(b) / len(b), luck_of(a, b)) if min(len(a), len(b)) >= 5 else (None, None, 1.0)
    return out


def stopped():
    """Why the coaching has ended, or None. Judged once, on the first weekly report after 60 trading days."""
    r = next((r for r in mine("growth")), None)
    return "after %d trading days nothing was better by more than luck" % COACHED if r and not r["better"] else None


def report():
    s, sure = counted(), groups()
    right, n = share([r for r in s if r["result"] in ("right", "wrong", "unclear")])
    up, _, hour, nh = yard(s)
    pct = lambda a, b: "%d of %d%s" % (a, b, " (%.0f%%)" % (100 * a / b) if b else "")
    few = lambda k: "" if k >= ENOUGH else ", too few to say anything"
    L = ["# AI4's week, %s" % today().isoformat(), "", "Every number here was written by the program from the record.", "",
         "**Is it better than guessing?**", "", "- AI4's calls: %s right%s. A coin gets about half." % (pct(right, n), few(n)),
         "- Always saying up, on the same calls: %s" % pct(up, n), "- Following the last hour: %s" % pct(hour, nh),
         "- Said \"I don't know\": %d times" % (len(record.read("scores")) - len(s)), "", "**Does 60% mean 60?**", ""]
    L += ["- %s: %s right%s" % (k, pct(*share(v)), few(len(v))) for k, v in sorted(sure.items()) if k.startswith("sure") and " in the " not in k] or ["- no calls yet"]
    out = [k for k, v in sorted(sure.items()) if len(v) >= ENOUGH and share(v)[0] < len(v) / 2 - 1.645 * (len(v) / 4) ** .5 and k.startswith("in the ")]
    import exam
    import practice
    L += ["", "**The lessons: is it learning?**", ""] + exam.table() + practice.table(exam.scored())
    L += ["", "**When should it stay out?**", ""] + (["- %s it is right clearly less than half the time: %s" % (k, pct(*share(sure[k]))) for k in out] or ["- No part of the day with %d calls or more is under half by more than luck." % ENOUGH])
    L += ["", "**The learning curve**", ""] + (["- " + x for x in curve(closed_trades())] or ["- no closed trades yet"])
    L += ["", "**The three scores, kept apart**", ""]
    names = dict(own="own view", trial="ideas on trial", tested="ideas in use")
    for k, v in per_trade().items():
        L.append("- %s: %s" % (names[k], "%d trades, %+.2f risks a trade%s" % (len(v), sum(x for x, _ in v) / len(v), few(len(v))) if v else "no trades"))
    W, C, T = record.read("wrong"), [r for f in ("calls", "lessons", "ideas", "trades") for r in record.read(f)], [r for r in record.read("lessons") if r["what"] in ("learned", "review")]
    solid = sum(bool(r.get("facts")) for r in T)
    L += ["", "**Facts**", "", "- Found and saved as fact: %d" % sum(len(r.get("facts") or []) for r in C),
          "- Never happened, refused: %d. Read slightly wrong, refused: %d" % (sum(r["kind"] == "invented" for r in W), sum(r["kind"] == "misread" for r in W)),
          "- The forms, day by day:"] + ["  - %s: %s" % (d, facts.tally_line(k)) for d, k in facts.tally()[-7:]] + [
          "- Lessons that rest on a checked fact: %s. Only opinion: %d" % (pct(solid, len(T)), len(T) - solid)]
    if len(T) >= 10 and solid <= .2 * len(T):
        L.append("- **Consultant: almost all are opinion. Read lessons %s.** Either the checker is too strict or AI4 writes too vaguely." % ", ".join(str(r["n"]) for r in [r for r in T if not r.get("facts")][-5:]))
    Q = lambda rows: quiz.line([r for r in rows if r["what"] == "answer"])
    turn, pairs = mirror.turned(record.read("mirror"))
    L += ["- Quick questions, AI4: %s" % Q(record.read("quiz")), "- Quick questions, manager: %s" % Q(mine("quiz")),
          "", "**The mirror test**", "", "- The answer turned with the chart in %s pairs. A coin turns in about half." % pct(turn, pairs)]
    bad = [r for r in mine("checked") if r["faults"]]
    L += ["", "**The manager's checks**", "", "- %d checks, %d with a fault" % (len(mine("checked")), len(bad))] + ["- %s: %s" % (r["day"], "; ".join(r["faults"])) for r in bad[-5:]]
    G = growth()
    if G:
        better = any(p <= .05 for _, _, p in G.values())
        if not mine("growth"):
            keep("growth", better=better, numbers={k: list(v) for k, v in G.items()})
        L += ["", "**First 20 days against the last 20**", ""] + ["- %s: too few days with one to say" % k if a is None else "- %s: %.2f, now %.2f, chance of luck %.0f in 100" % (k, a, b, 100 * p) for k, (a, b, p) in G.items()]
        L.append("- The coaching %s." % ("ENDS: nothing was better by more than luck. The checking goes on" if stopped() else "goes on"))
    old = [r for r in s if r["result"] in ("right", "wrong", "unclear")]
    if n >= 20 and len(record.read("scores")) >= STUCK:
        half = [float(r["result"] == "right") for r in old]
        grew = luck_of(half[:n // 2], half[n // 2:]) <= .05 or right > max(n / 2, up, hour) and right >= n / 2 + 1.645 * (n / 4) ** .5
        if not grew:
            L += ["", "**It isn't learning.** After %d calls nothing is better by more than luck." % len(record.read("scores"))]
    return "\n".join(L) + "\n"


def week():
    ready()
    folder = os.path.join(save.PRIVATE, "manager")
    os.makedirs(folder, exist_ok=True)
    for name, text in (("board.md", board()), ("week_%s.md" % today().isoformat(), report())):
        open(os.path.join(folder, name), "w").write(text)
        print(text)
    print("Saved in the manager's folder. Now save.py, then tell the consultant that the week's board and report are there.")


if __name__ == "__main__":
    a = sys.argv[1:]
    todo = dict(check=(checked, 0), counts=(lambda: print("\n".join("%d  %s" % x for x in enumerate(counts(), 1)) or "not enough calls yet: %d on each side are needed" % ENOUGH), 0),
                ask=(ask, 2), think=(think, 2), answers=(answers, 0), idea=(idea, 3), tell=(tell, 0), note=(note, 1), week=(week, 0), loop=(loop, 0))
    if not a or a[0] not in todo or len(a) != 1 + todo[a[0]][1] or a[0] in ("ask", "idea") and not a[1].isdigit():
        sys.exit(__doc__)
    try:
        todo[a[0]][0](*a[1:])
    except save.Stop as e:
        sys.exit("NOT CHECKED: %s" % e)
