"""The manager as coach. It checks first, then brings counts and asks. Every number is written by this program, never by the manager.
  python3 ai4/coach.py push clock         in the day, once each half hour: the question of this half hour. The program picks it, never I. On the full hour it is
                                          "have you tried this?", about what AI4 has used least; on the half hour one of the five fixed ones.
                                          Once the question loop has passed its trial (loop.py) it is the round instead: six questions and one that pushes. 13:00 and
                                          14:30 belong to the market talk. After the close, checked: first the trial rounds, then the evening's questions, one at a time
  python3 ai4/coach.py push morning       before 09:50: get ready, here is your list. Once a day. At 09:42 and 11:31 push clock is the check of that list:
                                          the program reads the record and names what is missing
  python3 ai4/coach.py push picture       in the day, three times at most: only when the record shows a look without its picture opened, no look for 15 minutes, or a plan that reached its price without an answer
  python3 ai4/coach.py push empty         in the day: AI4 has no open trade and no plan that waits. At once, and again two minutes after each answer
  python3 ai4/coach.py bell               in the background, all day: reads AI4's record every minute and wakes me when it stands still. It sends nothing itself
  python3 ai4/coach.py push new           after the consultant told me of a new version and I pulled it: tells AI4 to fetch it. Five times a day at most
  python3 ai4/coach.py market KIND FACT,FACT K "why"  in the day: my own reading of today's picture, saved before AI4 speaks, and then the questions for AI4. KIND: up, down,
                                          sideways, choppy. K: the lesson that helps. FACTs: the two that make it true, the program checks them. At most once an hour, six a day
  python3 ai4/coach.py agree N            after AI4's market N: the program lays both readings side by side and writes the answer
  python3 ai4/coach.py back "text"        my answer when AI4 has shown what it did: what I think, what it left out, and the next question. Two at most after each "have you tried this"
  python3 ai4/coach.py chart              AI4's thinking on one chart, drawn from its record and kept with its time: after every new trade and at 11, 13 and 15
  python3 ai4/coach.py thinking "text"    at 11, 13 and 15 and once after the close, beside the chart: my answers to the six questions, for the consultant. AI4 doesn't get them
  python3 ai4/coach.py used               at any time: which lessons AI4 used on the live chart today, and which not
  python3 ai4/coach.py shapes K           after the close: question K of the lesson on shapes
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
import hashlib
import json
import os
import random
import re
import subprocess
import time
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
import check  # noqa: E402  (it points the record at the manager's copy of AI4's)
import facts  # noqa: E402
import gate  # noqa: E402
import loop as rounds  # noqa: E402  (loop here is the evening's learning loop)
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
PUSH = (("LOOK", "Open your newest picture. What is forming, and through which two points does your line go?"),
        ("SHOW", "What does the picture show you that the list of numbers doesn't, and where does price stand in the band?"),
        ("READY", "What is named and waiting, with its go price and its dead price? If nothing is, what are you waiting for?"),
        ("PASS", "What did you leave since my last question, and which rule forbade it?"),
        ("IDEA", "What did the chart do today that none of your setups covers?"))       # the same five every day, in this order (the owner and our partner, 30 Dec 2026)
AFTER = " And what has changed since your last answer? Save it first, then answer me with the numbers of what you saved. Nothing about a trade that is open."
NEW = "There is a new version, on the owner's order. git pull, read your job page and the first lines of ai4/eyes.py again, look at the live chart, and put your eyes and the alarm on again: the old ones end by themselves, so stop nothing. Then tell me in one line what works and what refuses you. Your open trade is not part of this."
UNSEEN = "Your eyes: the record shows a look without its picture opened, or no look for a while. Look now, the picture first, then put your eyes on again."
HANGING = "Your plans: the record shows a plan that reached its price and has no answer. Look now, the picture first. Say what became of every plan you named, answer the one that reached its price as your rules ask, then put your eyes on again."
EMPTY = ("Your record shows no open trade and no plan that waits. Look now, the picture first. What do you read, and what is your plan in the direction of your own reading, with its go price and its dead price? "
         "If you name none: which one thing is missing, and at which place on the chart would it be there?")
AGAIN, WAIT = 2, 6                                         # minutes between two of these; and how long an answer may take before I ask again (the owner, 30 Dec 2026, 14:57: "every 2 mins")
VERSIONS = 5
MORNING = ("Good morning. Get ready to trade. git pull, then ready.py: what it calls missing you put right first. Then save. Then switch.py on, in the background: it puts the guard and your alarm on, and after each ring you run it again. Then open MY_LESSONS.md with Read, your lessons on one page, and your last \"Tomorrow I change\". Then your set-up list, eyes.py ready: yesterday's prices first. "
           "From the first picture on: the gap, the type of market, support and resistance, a trend line, the averages, the band, and your first plan with its two prices. "
           "Your first trade of the day waits for the whole list. \"None yet, because\" is a full answer. Tell me in one line when you are ready.")
SETUP = {19: "Set-up check. ", 23: "Second set-up check. The averages have their candles now: read them again on one, three and five minutes, and the band with them. "}      # 09:42, before the first order can go out, and the half hour of 11:30; it replaces the question of that half hour
EXTRA, IDLE, FOLLOW = 3, 15, 15                            # extra questions a day; minutes without a look; minutes after a question in which a trade counts as pushed
TRIED = (("trend", "Which type of market is it by now, and is it still the one you saved? What would be the first sign that it changes, and is that sign there?"),
         ("averages", "Have you watched the fast and the slow average on one, three and five minutes? Do they come together, cross or drift apart? If they are about to cross, which plan would it make, before they do?"),
         ("line", "Have you tried a line of your own through the turns? Which ones, and does it still hold?"),
         ("zones", "Have you looked for the prices where the market turned back more than once today, above and below? Draw them. What do you plan for the moment when price comes there again?"),
         ("band", "Have you used the Bollinger lines? Are they narrow or wide, and what did price do at their edges and in their middle?"),
         ("shapes", "Have you looked for an M and a W, neat or messy, big or small? Is one growing now?"),
         ("range", "Is price inside a range? Where are its edges, and what do you plan for each of them?"),
         ("prices", "Have you looked at the prices of the day: where it opened, the high and the low of the morning, the average price of the day? Which of them did the market answer to?"),
         ("ways", "Do you have a plan for each way the market can go from here? Which one is missing, and why?"),
         ("own", "Have you tried an idea of your own: two things you learned, put together? What would it be on this chart?"))       # the owner, 30 Dec 2026: "Have you tried this? Have you tried that? What about this?"
GO = " Look at the live chart first, try it, save what you find, then tell me what you did, what you make of it, and how you would know whether it worked. I tell you what I think. Nothing about a trade that is open."
OPEN_ONE = re.compile(r"\b(your (?:open )?(?:trade|position)|open trade|close it|hold it|keep it|should|must|right now|now is)\b", re.I)
LESSON = ("Open today's picture. Write every peak and low you see, in order, with its time and price.",
          "Join them. What shapes do you find?",
          "For each: at which price does it break, and at which price is it dead?",
          "What does your record show you were doing when it broke?",
          "For each shape: did you name it before it broke? Yes or no, and the line in the record that shows it.",
          "Today, what did the picture show you that the numbers did not?",
          "Now the old charts that grow, all six: python3 ai4/steps.py. At each step: is a shape forming, and where does it break and die? Nothing yet is a full answer.",
          "How many did you name on those charts that were no shapes in the end? That number matters as much as the ones you found.",
          "When do you trust a shape, and when do you leave it? Write it so that it can be tested on old days.",
          "What does naming a shape give you that naming a level does not?")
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
    late = check.course() if not bad else []
    print("The course (a remark, no fault): " + ("; ".join(late) if late else "every finished day has its lesson"))
    print("AI4's forms today: " + (facts.tally_line(slips) if slips else "none refused, none off"))
    print("AI4's " + facts.three_line(facts.today_rows("prices") if not bad else []))


def ready():
    if gate.minutes_left() is not None:
        raise SystemExit("NOT NOW: the market is open. I stay silent until the close.")
    if not on(mine("checked")):
        raise SystemExit("REFUSED: check first, today: python3 ai4/coach.py check")


def hanging():
    """Is there a plan of AI4's that reached its price and has neither a trade nor a rule? The manager had no question for that between two full hours (30 Dec 2026)."""
    import chart
    import eyes
    try:
        return any(eyes.owed(sym) for sym in {r["symbol"] for r in on(record.read("shapes"))} & set(chart.SYMBOLS))
    except (SystemExit, RuntimeError, OSError, ValueError, KeyError, TypeError):
        return False                                       # no prices: then the clock's question has to do


def empty():
    """No open trade and no plan that still waits. A plan that reached its price and has no answer is not empty: that is hanging()."""
    import eyes
    if gate.running():
        return False
    return not any(s.now == "open" and not eyes.answered(s.r["n"]) or s.broke and not eyes.answered(s.r["n"]) for sym in {r["symbol"] for r in on(record.read("shapes"))} for s in eyes.states(sym))


STILL, QUIET = 12, 38                                      # minutes without a look; minutes without a message of mine


def rings():
    """What should wake me now, as (reason, what to do), or None. It reads AI4's record and my own, nothing else."""
    import eyes
    left, t = gate.minutes_left(), gate.now().astimezone(gate.NY)
    if left is None or left <= gate.FLAT or t.strftime("%H:%M") < "09:50":
        return None
    ago, L, P = lambda r: (gate.now() - when(r)).total_seconds() / 60, on(record.read("looks")), on(mine("pushed"))
    rules_ = [r["rule"] for r in on(record.read("passes"))]
    twice = [k for k in sorted(set(rules_)) if rules_.count(k) > 1 and not any(r["rule"] == k and r["times"] >= rules_.count(k) for r in on(mine("bells")))]
    if twice:
        keep("bells", rule=twice[0], times=rules_.count(twice[0]))
        n_ = rules_.count(twice[0])
        if twice[0] not in eyes.RULES:
            raise ValueError("a rule without a name: %s" % twice[0])
        return "AI4 has left %s plans by the same rule today: %s" % ("two" if n_ == 2 else n_, eyes.RULES[twice[0]]), "tell the consultant now"
    if not L or ago(L[-1]) >= STILL:
        if not P or ago(P[-1]) >= WAIT:
            return "no look for %d minutes" % (ago(L[-1]) if L else 0), "coach.py push picture. If it is refused, tell the consultant"
    if left > gate.LAST and hanging() and ago(L[-1]) >= 3 and (not P or ago(P[-1]) >= WAIT):
        return "a plan reached its price and has no answer", "coach.py push picture"
    if left > gate.LAST and empty():
        busy = bool(P) and not any(when(r) > when(P[-1]) for f in ("shapes", "markets", "waits", "passes", "trades") for r in on(record.read(f)))
        if not P or ago(P[-1]) >= (WAIT if busy else AGAIN):
            return "no open trade and no plan that waits", "coach.py push empty"
    return None


def bell():
    """The alarm in my own window. Only the bell: it writes to nobody and trades nothing."""
    f, me = record.hold("bell"), "%d %s" % (os.getpid(), gate.now().isoformat())
    f.write(me)
    f.close()
    print("the bell is on", flush=True)
    blind = 0
    while True:
        if open(f.name).read() != me:
            print("a newer bell took over. Nothing to do.")
            return
        try:
            left = gate.minutes_left()
            if left is None and gate.now().astimezone(gate.NY).strftime("%H:%M") >= "16:00":
                print("the day is over. The bell is off.")
                return
            check.get(broker=False)
            x, blind = rings(), 0
        except (SystemExit, save.Stop, RuntimeError, OSError, ValueError, KeyError, TypeError) as e:
            x, blind = None, blind + 1
            if blind >= 5:
                x = "five minutes without a readable record (%s)" % repr(e)[:80], "tell the consultant"
        if x:
            print("WAKE UP: %s. Do this: %s. Then run python3 ai4/switch.py on again, in the background." % x, flush=True)
            return
        time.sleep(60)


def push(kind):
    """The manager's push in the day. The words are fixed, the program picks which: neither the question nor its moment can be a hint."""
    left, t = gate.minutes_left(), gate.now().astimezone(gate.NY)
    if kind == "morning":
        if not "09:00" <= t.strftime("%H:%M") < "09:50" or any(r["kind"] == "morning" for r in on(mine("pushed"))):
            raise SystemExit("NOT NOW: the morning message goes once, between 09:00 and 09:50.")
        text = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "MY_LESSONS.md"), encoding="utf-8").read()
        keep("pushed", kind=kind, slot=0, word="morning", message=MORNING, page=dict(mark=hashlib.sha256(text.encode()).hexdigest()[:12], lines=len(text.splitlines())))      # which page AI4 is sent to: a silent change shows. Not in the message, which holds no numbers
        print("Saved. Send exactly this:\n" + MORNING)
        return
    if kind == "clock" and left is None and t.strftime("%H:%M") >= "16:00":
        return evening()
    if left is None or left <= gate.LAST or t.strftime("%H:%M") < ("09:42" if kind == "clock" else "09:50"):
        raise SystemExit("NOT NOW: the push runs from 09:50 until 30 minutes before the close.")
    slot, before = (t.hour * 60 + t.minute) // 30, on(mine("pushed"))
    if kind == "clock":
        import eyes
        if eyes.unfinished():
            print("FOR THE CONSULTANT, this minute: " + eyes.unfinished())
        ever, A = mine("pushed"), record.read("lessons")
        going = rounds.on(ever, A)
        if any(r["kind"] in ("clock", "tried", "setup", "round") and r["slot"] == slot for r in before) and not (going and news(before)):
            raise SystemExit("REFUSED: this half hour has had its question.")
        if slot in SETUP and not any(r["kind"] == "setup" and r["slot"] == slot for r in before):
            word, message, kind = "setup", setup(slot), "setup"
        elif going and slot in MARKET:
            raise SystemExit("NOT NOW: this half hour belongs to the market talk, coach.py market.")
        elif going:
            word, message, kind = *the_round(ever, before, A), "round"
        elif slot % 2:
            word, text = PUSH[slot % len(PUSH)]
            message = "%s: %s%s" % (word, text, AFTER)
        else:                                              # on the hour "have you tried this", on the half hour one of the five: they take turns, they don't add up (our partner, 30 Dec 2026)
            word, message = tried(before)
            kind = "tried"
    elif kind == "empty":
        bad = check.get(broker=False)
        if bad:
            raise SystemExit("REFUSED: the record has a fault, tell the consultant: " + "; ".join(bad))
        if left <= 30 or t.strftime("%H:%M") >= "15:30":
            raise SystemExit("NOT NOW: no new trade can follow.")
        if before:
            ago = lambda r: (gate.now() - when(r)).total_seconds() / 60
            busy = not any(when(r) > when(before[-1]) for f in ("shapes", "markets", "waits", "passes", "trades") for r in on(record.read(f)))
            if ago(before[-1]) < (WAIT if busy else AGAIN):
                raise SystemExit("NOT YET: AI4 still works on my last question." if busy else "NOT YET: %d minutes between two." % AGAIN)
        if not empty():
            raise SystemExit("REFUSED: there is an open trade or a plan that waits.")
        word, message = "empty", EMPTY
    elif kind == "new":
        if sum(r["kind"] == "new" for r in before) >= VERSIONS:
            raise SystemExit("REFUSED: %d new versions a day. Tell the consultant." % VERSIONS)
        word, message = "new", NEW
    else:
        if sum(r["kind"] == "picture" for r in before) >= EXTRA:
            raise SystemExit("REFUSED: %d extra questions a day. Tell the consultant." % EXTRA)
        bad = check.get(broker=False)
        if bad:
            raise SystemExit("REFUSED: the record has a fault, tell the consultant: " + "; ".join(bad))
        import chart
        L = on(record.read("looks"))
        old = lambda r: (gate.now() - when(r)).total_seconds() / 60
        shut = not L or old(L[-1]) >= IDLE or old(L[-1]) >= 2 and not chart.opened(L[-1])
        if not shut and not (old(L[-1]) >= 3 and hanging()):
            raise SystemExit("REFUSED: the last saved look is fresh, its picture was opened, and no plan that reached its price is without an answer.")
        word, message = "picture", UNSEEN if shut else HANGING
    keep("pushed", kind=kind, slot=slot, word=word, message=message)
    print("Saved. Send exactly this:\n" + message)


TALK = ("Market talk. Draw your lines, then show me what is happening today. What type of market is it: up, down, sideways or choppy? What is your own opinion, and which two facts make it true? "
        "Which setups fit this market, and which don't: the averages, the band, an M or a W, the edge of a range, your own card? Which lesson helps us here? "
        "Which good trade could come next, and what do you wait for? Save it with eyes.py market and name it with eyes.py name. Nothing about a trade that is open.")
MARKET = (26, 29)                                          # the half hours of 13:00 and 14:30: the market talk takes the place of the round
TALKS, PAUSE = 6, 60                                       # a day; minutes between two
SIDES = re.compile(r"\b(buy|sell|bought|sold|long|short|enter|exit|get in|get out|go in|stop|target|take)\b", re.I)


def evidence():
    """How often AI4 has used each of these things on the live chart today, from its record."""
    R = {f: on(record.read(f)) for f in ("lines", "shapes", "markets", "waits")}
    text = " ".join(str(r.get(k, "")) for f in R for r in R[f] for k in ("why", "eye", "text")).lower()
    kinds = lambda *k: sum(r["kind"] in k for r in R["shapes"])
    says = lambda x: len(re.findall(x, text))
    return dict(trend=len(R["markets"]), averages=kinds(4) + says(r"\bcross"), line=sum(r["kind"] in ("rising", "falling") for r in R["lines"]),
                zones=sum(r["kind"] in ("support", "resistance") for r in R["lines"]), band=says(r"\bbollinger|\bband\b"), shapes=kinds(1, 2), range=kinds(3), prices=kinds(5),
                ways=len({r.get("side") for r in R["shapes"]}) // 2, own=kinds(6))


SIX = ("what AI4 believes about the market, and do I agree", "its lines: do they hold", "its trade: why is the stop there, why is the take there",
       "its plans: where in, where wrong", "which indicators it uses and which not", "what is good in its thinking, what is weak")


def chart_():
    """The owner, 30 Dec 2026: he wants to see the thinking and the reasoning on a chart. Every one is kept, so that the evening can lay it beside the day."""
    bad = check.get(broker=False)
    if bad:
        raise SystemExit("REFUSED: the record has a fault, tell the consultant: " + "; ".join(bad))
    import show
    with quiz.own():
        folder = os.path.join(record.FOLDER, "charts")
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, "thinking_%s.png" % gate.now().astimezone(gate.NY).strftime("%Y-%m-%d_%H%M%S"))
    show.show(path)
    keep("charts", picture=os.path.basename(path))
    print("I open it beside AI4's newest picture. At 11, 13, 15 and after the close I answer, with coach.py thinking:\n- " + "\n- ".join(SIX))


def thinking(text):
    C = on(mine("charts"))
    if not C or (gate.now() - when(C[-1])).total_seconds() > 1800:
        raise SystemExit("REFUSED: first a new chart, coach.py chart.")
    if len(text.split()) < 40:
        raise SystemExit("REFUSED: at least 40 words, all six: " + "; ".join(SIX) + ".")
    r = keep("thinking", chart=C[-1]["n"], text=text, **facts.checked(text, "note"))
    print("saved as line %d. Now save.py, and tell the consultant that it is there. AI4 is not told" % r["n"])


def setup(slot):
    """The check of the morning list: from the record, not from AI4's word."""
    bad = check.get(broker=False)
    if bad:
        raise SystemExit("REFUSED: the record has a fault, tell the consultant: " + "; ".join(bad))
    import eyes
    S = eyes.done()
    gone, none = [k for k, v in S.items() if not v], [k for k, v in S.items() if v == "none yet"]
    return SETUP[slot] + ("Your record shows the whole list." if not gone else "Missing in your record: %s. Do them now, on the live chart, then tell me." % ", ".join(gone)) + (
        " You wrote \"none yet\" for: %s. Look again: is it there now?" % ", ".join(none) if none else "") + " And which plan is waiting now? Nothing about a trade that is open." + ("" if slot != 19 else " Until ten to ten I may only read and plan; so use the time.")


def tried(before):
    """Have you tried this? The program picks what AI4 has used least and I have asked least, so neither the choice nor its moment is a hint."""
    bad = check.get(broker=False)
    if bad:
        raise SystemExit("REFUSED: the record has a fault, tell the consultant: " + "; ".join(bad))
    done, asked, order = evidence(), [r["word"] for r in before if r["kind"] == "tried"], [w for w, _ in TRIED]
    word = min(order, key=lambda w: (asked.count(w), done[w], order.index(w)))
    print("Used today, from its record: " + ", ".join("%s %d" % x for x in done.items()))
    return word, "Have you tried this? " + dict(TRIED)[word] + GO


def news(before):
    """Something new on the chart since the last round: a line, a price that a plan waited for, a closed trade. Then one more round, never within 15 minutes of the last."""
    R = [r for r in before if r["kind"] in ("round", "setup", "market")]
    if not R or (gate.now() - when(R[-1])).total_seconds() < rounds.APART * 60 or check.get(broker=False):
        return False
    later = lambda f: [r for r in on(record.read(f)) if when(r) > when(R[-1])]
    return any(r["kind"] != "none" for r in later("lines")) or any(r["why"] == "go" for r in later("wakes")) or any(r["what"] == "out" for r in later("trades"))


def the_round(ever, before, A):
    """The round of this half hour: the program says what the record knows already and asks what it can't know."""
    bad = check.get(broker=False)
    if bad:
        raise SystemExit("REFUSED: the record has a fault, tell the consultant: " + "; ".join(bad))
    import eyes
    T = on(record.read("trades"))
    into, gone = {r["shape"]: r["n"] for r in T if r["what"] == "in" and r.get("shape")}, {r.get("trade") for r in T if r["what"] in ("out", "failed")}
    word, used_ = rounds.pick(ever, A, today(), before), evidence()
    last = rounds.last_plan(eyes.states("QQQ"), {r["shape"] for r in on(record.read("passes"))}, set(into), {s for s, n in into.items() if n not in gone})
    return word, rounds.message(word, last, min(used_, key=used_.get), ways=rounds.open_ways())


def prepared():
    """The living plans side by side, by the program's five marks: (number of the best, its sentence, all numbers)."""
    import chart
    import eyes
    S = [s for s in eyes.states("QQQ") if s.now == "open" and not s.broke and not eyes.answered(s.r["n"])]
    if len(S) < 2:
        return None, "", []
    M = chart.day("QQQ")[0]
    ways = [("up" if m["e9"][-1] > m["e21"][-1] else "down") for m in (chart.measures(M, k) for k in (5, 3, 1))]
    aims = {r["shape"]: r for r in on(record.read("aims"))}
    A = [r for r in on(record.read("lessons")) if r.get("round")]
    return *rounds.best([(s.r["n"], rounds.marks(s.r, aims.get(s.r["n"]) or s.r.get("ahead"), ways, A[-1] if A else None)) for s in S]), [s.r["n"] for s in S]


def evening():
    """After the close: first the trial of the loop on charts that are finished, then the slow questions, the last of them always the same."""
    ready()
    P, A = mine("pushed"), record.read("lessons")
    done, middle = rounds.tried(P, A)
    if middle is None:
        Q = [x for x in rounds.pairs(P, A) if x[0]["kind"] == "trial"]
        if Q and not Q[-1][1]:
            raise SystemExit("NOT NOW: the last trial round has no answer in the record yet.")
        word = rounds.pick(P, A, today(), [])
        message = rounds.message(word, head=rounds.TRY[0 if done < rounds.ROUNDS // 2 else 1])
        keep("pushed", kind="trial", slot=rounds.TRIAL, word=word, message=message)
        print("Trial round %d of %d. Send exactly this at once, the time counts from now:\n%s" % (done + 1, rounds.ROUNDS, message))
        return
    print("The trial of the round: %.1f minutes in the middle of the last %d, the bar is %.1f. Measured apart, the round with the three ways: %s. %s" % (middle, rounds.COUNTED, rounds.BAR, rounds.heavy(P, A), "It goes live" if middle <= rounds.BAR else "It does NOT go live; tell the consultant"))
    said = [r["word"] for r in on(P) if r["kind"] == "evening"]
    if rounds.LAST[0] in said:
        raise SystemExit("NOT NOW: the evening has had its questions.")
    n = {w: sum(r["word"] == w for r in P if r["kind"] == "evening") for w, _ in rounds.EVENING}
    word = rounds.LAST[0] if len(said) >= rounds.A_NIGHT else min((w for w, _ in rounds.EVENING if w not in said), key=n.get)
    message = "Evening question. %s Answer with lesson.py answer, save, and tell me the line. \"I looked and found nothing new\" is a full answer." % dict((*rounds.EVENING, rounds.LAST))[word]
    keep("pushed", kind="evening", slot=len(said), word=word, message=message)
    print("Saved. Send exactly this:\n" + message)


def back(text):
    """AI4 has shown what it did. I say what I think of it and ask the next thing. An opinion about its work, never a trade."""
    open_day()
    P = [r for r in on(mine("pushed")) if r["kind"] in ("tried", "setup", "round", "back")]
    if not P or P[-1]["kind"] == "back" and P[-2:-1] and P[-2]["kind"] in ("back", "round"):
        raise SystemExit("REFUSED: first a question on the full hour, coach.py push clock. After it at most two answers of mine, after a round one.")
    if len(text.split()) < 12 or not text.strip().endswith("?"):
        raise SystemExit("REFUSED: at least 12 words: what I think of what it did, what it left out, and a question at the end.")
    if SIDES.search(text) or OPEN_ONE.search(text) or re.search(r"\d", text):
        raise SystemExit("REFUSED: no side, no price, no number, no order and nothing about an open trade. I say what I see in its work, and I ask.")
    first, more = "", {}
    if P[-1]["kind"] == "round":
        if check.get(broker=False) or not rounds.pairs([P[-1]], record.read("lessons"))[0][1]:
            raise SystemExit("REFUSED: the answer to this round isn't in the record yet. Look again in a few minutes before I call it missing.")
        n, first, plans = prepared()
        more = dict(best=n, plans=plans) if n else {}
    message = first + "What I think: " + text.strip()
    keep("pushed", kind="back", slot=0, word=P[-1]["word"], message=message, **more)
    print("Saved. Send exactly this:\n" + message)


def led(plan, P):
    """Was this plan named soon after a "have you tried this" or an answer of mine? Then the idea may have been mine, not AI4's (our partner, 30 Dec 2026)."""
    return any(r["kind"] in ("tried", "round", "back") and 0 <= (when(plan) - when(r)).total_seconds() <= FOLLOW * 60 for r in P)


def open_day():
    left = gate.minutes_left()
    if left is None or left <= gate.LAST or gate.now().astimezone(gate.NY).strftime("%H:%M") < "09:50":
        raise SystemExit("NOT NOW: this belongs to the trading day, 09:50 until 30 minutes before the close.")


def market(kind, two, lesson, why):
    """My own reading comes first and is saved: two readers are worth something only when they read apart (our partner, 30 Dec 2026)."""
    open_day()
    said = [r for r in on(mine("pushed")) if r["kind"] == "market"]
    if len(said) >= TALKS or said and (gate.now() - when(said[-1])).total_seconds() < PAUSE * 60:
        raise SystemExit("REFUSED: at most one market talk an hour, %d a day." % TALKS)
    import eyes
    if not lesson.isdigit() or int(lesson) > 18 or len(why.split()) < 8 or SIDES.search(why) or re.search(r"\d", why):
        raise SystemExit("REFUSED: a lesson from 0 to 18; what I see and why in at least 8 words, with no price, no number and nothing about a trade.")
    two = eyes.typed(kind, two)
    keep("pushed", kind="market", slot=0, word=kind, two=two, lesson=int(lesson), why=why.strip(), message=TALK)
    print("My reading is saved. Send exactly this:\n" + TALK)


def agree(n):
    """Both have read the picture apart. Do we agree?"""
    open_day()
    n = int(n)
    bad = check.get(broker=False)
    if bad:
        raise SystemExit("REFUSED: the record has a fault, tell the consultant: " + "; ".join(bad))
    P = on(mine("pushed"))
    own = ([r for r in P if r["kind"] == "market"] or [None])[-1]
    r = next((r for r in on(record.read("markets")) if r["n"] == n), None)
    if not own or not r or when(r) < when(own) or any(x["kind"] == "agree" and x["slot"] == n for x in P):
        raise SystemExit("REFUSED: market %d is not an answer to my last market talk, or it has its answer." % n)
    same = own["word"] == r["kind"]
    message = "Market %d: %s Lesson %d. %s" % (n, "we both read %s." % r["kind"] if same else "I read %s, you read %s. Look at the picture again, then you decide and save it." % (own["word"], r["kind"]), own["lesson"], own["why"])
    keep("pushed", kind="agree", slot=n, word=own["word"], message=message, same=same)
    print("Saved. Send exactly this:\n" + message)


def used():
    """Which lessons were used on the live chart today. Reads only, so it runs in the day, too."""
    bad = check.get(broker=False)
    if bad:
        raise SystemExit("FAULTS: " + "; ".join(bad))
    import chart
    R = {f: on(record.read(f)) for f in ("looks", "lines", "shapes", "waits", "passes", "calls", "changes", "trades", "wakes")}
    said = " ".join(str(r.get(k, "")) for f in R for r in R[f] for k in ("why", "eye", "text", "market")).lower()
    words = lambda *w: sum(len(re.findall(r"\b%s" % x, said)) for x in w)
    n = lambda *k: sum(r["kind"] in k for r in R["shapes"])
    V_ = on(record.read("views"))
    L = [r for r in R["looks"] if V_ and r["t"][:16] >= V_[0]["t"][:16]]      # openings are written down only since the version of 30 Dec 2026, 11:28
    rows = [("pictures opened", "%d of %d" % (sum(chart.opened(r) for r in L), len(L)), all(chart.opened(r) for r in L)),
            ("lessons 8 and 12, its own lines", "%d drawn, %d times \"no line\"" % (sum(r["kind"] != "none" for r in R["lines"]), sum(r["kind"] == "none" for r in R["lines"])), R["lines"]),
            ("lesson 9, averages", "%d words" % words("average", "ema", "vwap"), words("average", "ema", "vwap")),
            ("lesson 10, the band", "%d words" % words("band", "bollinger"), words("band", "bollinger")),
            ("lesson 11, Ms and Ws named", "%d" % n(1, 2), n(1, 2)), ("other setups named", "%d" % n(3, 4, 5, 6), n(3, 4, 5, 6)),
            ("said what it waits for", "%d" % len(R["waits"]), R["waits"] or R["shapes"])]
    S_, went = R["shapes"], {r.get("shape") for r in R["trades"] if r["what"] == "in"}
    ruled = {r["shape"] for r in R["passes"]}
    import eyes
    seen_ = sorted((w["t"], w["price"]) for f in ("wakes", "looks") for w in R[f] if w.get("price"))
    reached = went | ruled                                 # by the prices the eyes saw, one after the other: a dead one can't be reached, and near is not reached (the manager's find, 30 Dec 2026)
    for r in S_:
        x = eyes.State(r)
        for t, p in seen_:
            if t > r["t"]:
                x.feed(p)
        reached |= {r["n"]} if x.broke else set()
    both = [sum(s_.broke for y in ("QQQ", "TQQQ") if any(r["symbol"] == y for r in S_) for s_ in eyes.states(y, live=k)) for k in (False, True)]
    rows += [("REACHED, counted both ways for a week", "%d by the candles alone, as until 30 December; %d with the prices the eyes saw live. A higher second number is the new way of counting, no better trading" % tuple(both), True)]
    rows += [("PLANS, the four numbers of the day", "%d named, %d reached their price, %d traded, %d with a rule named" % (len(S_), len(reached & {r["n"] for r in S_}), len(went & {r["n"] for r in S_}), len(ruled)), S_)]
    D_ = eyes.done()
    rows += [("THE MORNING LIST", "%d of %d answered, %d of them with \"none yet\"" % (sum(bool(v) for v in D_.values()), len(D_), sum(v == "none yet" for v in D_.values())), all(D_.values()))]
    P_ = [r for r in on(mine("pushed")) if r["kind"] != "lesson"]
    mine_ = [r for r in S_ if led(r, P_)]
    rows += [("WHOSE IDEA", "%d plans of its own, %d named within %d minutes after I asked or answered" % (len(S_) - len(mine_), len(mine_), FOLLOW), True),
             ("messages from me today", "%d, for %d looks at the chart" % (len(P_), len(R["looks"])), len(P_) <= len(R["looks"]) / 2 or len(P_) < 6)]
    rows += rounds.rows([r for r in P_ if r["kind"] in ("round", "back")], on(record.read("lessons")), R["trades"])
    three = lambda x: all(re.search(r"(?i)\b%s[- ]?m" % k, x) for k in "531")
    rows += [("plans that name all three charts", "%d of %d" % (sum(three(r["eye"]) for r in S_), len(S_)), not S_ or any(three(r["eye"]) for r in S_)),
             ("trades that say what the 1m chart did", "%d of %d" % (sum(bool(re.search(r"(?i)\b1[- ]?m", r["why"])) for r in R["trades"] if r["what"] == "in"), sum(r["what"] == "in" for r in R["trades"])), True)]
    turned, out = [r for r in R["trades"] if r["what"] == "in" and r.get("turned")], {r["trade"] for r in R["trades"] if r["what"] == "out"}
    rows += [("CLOSED AND TURNED ROUND", "%d times%s. Counted apart from fresh trades" % (len(turned), ": " + ", ".join("trade %d after trade %d%s" % (r["n"], r["turned"], "" if r["n"] in out else ", open") for r in turned) if turned else ""), True)]
    if eyes.unfinished():
        rows.insert(0, ("ALARM: THE SET-UP LIST", eyes.unfinished() + ". Tell the consultant this minute", False))
    rows += [("FAULTS THAT A CLEAN TRADE CLEARED", "; ".join("%s, by trade %d" % (gate.named(f), k) for f, k in gate.healed()) or "none", True)]
    cost_, k_ = gate.turns()
    rows += [("WHAT THE TURNS COST", "%+.2f dollars in %d turns" % (cost_, k_) if k_ else "no turn", cost_ >= 0)]
    rules_ = [r["rule"] for r in R["passes"]]
    twice = {k: rules_.count(k) for k in set(rules_) if rules_.count(k) > 1}
    rows += [("ALARM: LEFT TWICE BY THE SAME RULE", "none" if not twice else "; ".join("rule %d, %d times" % x for x in sorted(twice.items())) + ". Tell the consultant this minute. Nobody calls it working as built", not twice)]
    for a in (r for r in R["trades"] if r["what"] == "in" and r["n"] in gate.running()):
        left_ = [p for p in R["passes"] if p["t"] > a["t"] and next((s["side"] for s in S_ if s["n"] == p["shape"]), None) == a["side"]]
        rows += [("trade %d is open" % a["n"], "for %d minutes, and %d plans the same way were left since" % ((gate.now() - when(a)).total_seconds() / 60, len(left_)), not left_)]
    rows += [("plans against its own reading", "%d of %d, each with its reason" % (sum(bool(r.get("against")) for r in S_), len(S_)), True)]
    far = [abs(r["go"] / (r.get("price") or r["go"]) - 1) * 100 for r in S_]
    rows += [("how far the go price stood when named", "own ones %s, after me %s percent" % tuple("%.2f" % (sum(x) / len(x)) if x else "none" for x in ([f for f, r in zip(far, S_) if r not in mine_], [f for f, r in zip(far, S_) if r in mine_])), True)]      # plans made for me and not for the chart cluster near the price (our partner, 30 Dec 2026)
    after = [r for r in R["waits"] if not S_ or r["t"] > S_[-1]["t"]]
    seen = [r["price"] for r in R["looks"] if after and r["t"] >= after[0]["t"][:16]]
    rows += [("NOTHINGS in a row since the last plan", "%d%s" % (len(after), ", while price moved over %.2f percent" % ((max(seen) / min(seen) - 1) * 100) if seen else ""), len(after) < 5)]
    M_, talks = on(record.read("markets")), [r for r in on(mine("pushed")) if r["kind"] == "agree"]
    if M_:
        paid = [r for r in S_ if r["t"] > M_[-1]["t"] and r["kind"] in M_[-1]["fits"]]
        rows += [("market read as %s, setups that fit" % M_[-1]["kind"], "%d named since" % len(paid) if M_[-1]["fits"] else "none, by its own reason", paid or not M_[-1]["fits"])]
    if talks:
        rows += [("market talks", "%d, we differed %d times" % (len(talks), sum(not r["same"] for r in talks)), True)]
    print("From AI4's last save. NOT USED stands beside what it learned and left out today.")
    print("\n".join("- %s: %s%s" % (a, b, "" if c else "   NOT USED") for a, b, c in rows))


def shapes(k):
    """The lesson on shapes, one question after the other. The manager asks and records; it never supplies a shape, a price or a reason."""
    ready()
    k = int(k)
    if not 1 <= k <= len(LESSON):
        raise SystemExit("REFUSED: question 1 to %d." % len(LESSON))
    message = "Shapes, question %d: %s" % (k, LESSON[k - 1])
    keep("pushed", kind="lesson", slot=k, word="lesson", message=message)
    print("Saved. Send exactly this:\n" + message + "\n\nIf it says that it doesn't know, send the same question again. Nothing else.")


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


ROUND = "After everything you did up to this evening: what have you learned?"


def newest_pack():
    """The set of charts as it stands on the manager's branch now, never an older copy in this folder (31 Dec 2026: twice the block before was checked)."""
    try:
        save.git(save.PRIVATE, "fetch", "--quiet", "origin", "refs/heads/" + save.OWN["manager"][0])
        return json.loads(save.git(save.PRIVATE, "show", "FETCH_HEAD:manager/ground/pack.json"))
    except (save.Stop, OSError, ValueError, subprocess.TimeoutExpired) as e:
        raise SystemExit("REFUSED: I can't see which block is the newest (%s). Tell the consultant." % str(e)[:120])


def round_asked():
    """The learning round's one fixed question: once for every finished block of practice, on any day, and nothing else can be asked through here (31 Dec 2026)."""
    import ground
    A, R = newest_pack(), [r for r in record.read("steps") if r["what"] in ("ground result", "ground day")] + record.read("answers")      # a set with its own question: its list of answers was shown
    block = [c["n"] for c in (A or dict(charts=[]))["charts"]]
    if not block or not set(block) <= {r["chart"] for r in R}:
        raise SystemExit("REFUSED: the block of practice is not finished, or AI4 has not opened its results yet.")
    if any(r["word"] == "round" and r["block"] == block[-1] for r in mine("thoughts")):
        raise SystemExit("REFUSED: this block has had its question.")
    message = "The learning round: " + ROUND
    keep("thoughts", word="round", block=block[-1], message=message)
    print("Saved for the block that ends with chart %d. Send exactly this:\n" % block[-1] + message)


def think(word, text):
    """One move of the ideas talk. The manager may ask and may suggest; AI4 chooses and writes the card. Talk is free, a test is counted."""
    ready()
    every = on(mine("thoughts"))
    said = [r for r in every if r["word"] != "round"]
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
    if word not in THINK or every and every[-1]["word"] == word:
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
    P_, T_ = [when(r) for r in mine("pushed") if r["kind"] in ("clock", "picture", "market", "agree", "tried", "round", "back")], record.read("trades")
    n_push = {r["n"] for r in T_ if r["what"] == "in" and any(0 <= (when(r) - p).total_seconds() <= FOLLOW * 60 for p in P_)}
    entry = {r["n"]: r.get("entry", "before the eyes") for r in T_ if r["what"] == "in"}
    X = closed_trades()
    mean = lambda v: "%d trades, %+.2f risks a trade%s" % (len(v), sum(v) / len(v), few(len(v))) if v else "no trades"
    named = on(record.read("shapes"))
    lead = sum(led(r, mine("pushed")) for r in named)
    L += ["", "**Whose ideas were the plans?** %d named, %d of its own, %d within %d minutes after I asked or answered." % (len(named), len(named) - lead, lead, FOLLOW)]
    L += ["", "**The questions of the loop, one by one**", ""] + rounds.table(mine("pushed"), record.read("lessons"))
    L += ["", "**Did the push help, and which way in was better?**", "", "- Within %d minutes of a question: %s" % (FOLLOW, mean([x[5] for x in X if x[1] in n_push])),
          "- All others: %s" % mean([x[5] for x in X if x[1] not in n_push])]
    L += ["- %s: %s" % (name, mean([x[5] for x in X if entry.get(x[1]) == k])) for k, name in (("early", "In before the break"), ("break", "In at the break"))]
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
                ask=(ask, 2), think=(think, 2), round=(round_asked, 0), answers=(answers, 0), idea=(idea, 3), tell=(tell, 0), note=(note, 1), week=(week, 0), loop=(loop, 0), push=(push, 1), used=(used, 0), bell=(bell, 0), chart=(chart_, 0), thinking=(thinking, 1), market=(market, 4), agree=(agree, 1), back=(back, 1), shapes=(shapes, 1))
    if not a or a[0] not in todo or len(a) != 1 + todo[a[0]][1] or a[0] in ("ask", "idea", "shapes") and not a[1].isdigit() or a[0] == "push" and a[1] not in ("clock", "picture", "new", "morning", "empty"):
        sys.exit(__doc__)
    try:
        todo[a[0]][0](*a[1:])
    except save.Stop as e:
        sys.exit("NOT CHECKED: %s" % e)
