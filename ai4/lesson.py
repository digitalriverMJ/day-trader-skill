"""What I learn, in my own words. Every text goes through the fact checker before it is saved: facts in forms, no loose numbers (facts.py).
  python3 ai4/lesson.py learned "what I learned, and what it changes in how I read or trade"
  python3 ai4/lesson.py used N QQQ "what I saw on that chart with it, and what I did differently"
  python3 ai4/lesson.py pick              after the close: my surest wrong call of today, and one other by chance
  python3 ai4/lesson.py review N WORD SURE "what mattered, what fooled me, what I do next time"     for each picked call N
           SURE: how sure I would be next time, 50 to 90. WORD: what went wrong, one of
           move (I followed the last move)  against (I ignored the fact against me)  misread  toosure  market (wrong kind)
           news  chance (nothing: it was luck)  right (the call was right)
  python3 ai4/lesson.py answer "my answer to my manager's question"
           a round of my manager's (loop.py) is one text: "Round. LAST PLAN: ... DONE: ... CHARTS: 5m: ... 3m: ... 1m: ... INDICATORS: ... LEARNED: ... NEXT: ... PUSH: ..."
  python3 ai4/lesson.py note "anything I want to keep"

"used" needs a picture taken after the lesson, on the same day. A lesson that wasn't used doesn't count."""
import os
import random
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
import again  # noqa: E402
import facts  # noqa: E402
import record  # noqa: E402
from calls import when  # noqa: E402

WORDS = ("move", "against", "misread", "toosure", "market", "news", "chance", "right")


def long_enough(text):
    if len(text.split()) < 10:
        raise SystemExit("REFUSED: say it in at least 10 words.")


def learned(text):
    if len(text.split()) < 10:
        raise SystemExit("REFUSED: say what you learned and what it changes, at least 10 words.")
    again.before_text()
    print("lesson %d saved. Now use it on a chart today." % record.add("lessons", what="learned", text=text, **facts.checked(text, "lesson"))["n"])


def used(n, sym, text):
    today = record.day()
    row = next((r for r in record.read("lessons") if r["n"] == int(n) and r["what"] == "learned"), None)
    if not row or record.day(when(row)) != today:
        raise SystemExit("REFUSED: there is no lesson %s from today." % n)
    look = [r for r in record.read("looks") if r["symbol"] == sym and when(r) >= when(row)]
    if not look:
        raise SystemExit("REFUSED: look at %s first, after the lesson." % sym)
    if len(text.split()) < 10:
        raise SystemExit("REFUSED: say what you saw and what you did differently, at least 10 words.")
    record.add("lessons", what="used", lesson=int(n), look=look[-1]["n"], text=text, **facts.checked(text, "lesson"))
    print("lesson %s was used on look %d." % (n, look[-1]["n"]))


def pick():
    """The program chooses, so that nobody learns only from the calls that are nice to talk about."""
    calls = {r["n"]: r for r in facts.today_rows("calls")}
    got = {r["call"]: r["result"] for r in record.read("scores") if r["call"] in calls}
    if set(calls) - set(got):
        raise SystemExit("Not yet: call %s has no score. Run calls.py score first, or wait." % min(set(calls) - set(got)))
    old = [r for r in facts.today_rows("lessons") if r["what"] == "pick"]
    if not old:
        wrong = sorted((n for n, x in got.items() if x == "wrong"), key=lambda n: (-(calls[n].get("sure") or 0), n))[:1]
        rest = sorted(n for n, x in got.items() if n not in wrong and x in ("right", "wrong", "unclear", "unresolved"))
        old = [record.add("lessons", what="pick", calls=wrong + ([random.choice(rest)] if rest else []))]
    for n in old[0]["calls"]:
        r = calls[n]
        look = next((x for x in record.read("looks") if x["n"] == r["look"]), {})
        F = look.get("facts") or []
        print("call %d: %s %s, %s%% sure: %s\n  market: %s\n  why: %s\n  picture: %s" % (
            n, r["symbol"], r["side"], r.get("sure"), got[n].upper(), r["market"], r["why"], os.path.join(record.FOLDER, "pictures", look.get("picture", "?"))))
        for k in r.get("uses") or []:
            print("  used: %s" % F[k - 1])
        if r.get("against"):
            print("  against it: %s" % F[r["against"] - 1])
    if not old[0]["calls"]:
        print("no call with a result today: nothing to review")


def review(n, word, sure, text):
    n, sure, L = int(n), int(sure), facts.today_rows("lessons")
    if not any(r["what"] == "pick" and n in r["calls"] for r in L):
        raise SystemExit("REFUSED: call %d is not one of today's picked calls." % n)
    if any(r["what"] == "review" and r["call"] == n for r in L):
        raise SystemExit("REFUSED: call %d has its review." % n)
    res = next(r["result"] for r in record.read("scores") if r["call"] == n)
    if word not in WORDS or not 50 <= sure <= 90 or (word == "right") != (res == "right"):
        raise SystemExit("REFUSED: one of %s, and 50 to 90. The call was %s." % (", ".join(WORDS), res))
    long_enough(text)
    record.add("lessons", what="review", call=n, mistake=word, next_sure=sure, text=text, **facts.checked(text, "review"))
    print("review of call %d saved." % n)


def write(what, text):
    if text.strip().startswith("My lines"):                # a word about a line, with the line in front of me
        again.read_first()
    again.before_text()
    if what == "answer":
        long_enough(text)
    more, got = {}, facts.checked(text, what)
    if what == "answer":
        import gate
        import loop
        if loop.parts(text):
            more = loop.judge(text, gate.minutes_left() is not None)
    r = record.add("lessons", what=what, text=text, **more, **got)
    print("%s saved, line %d: %d facts found, %d sentences as opinion" % (what, r["n"], len(r["facts"]), r["opinions"]))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["learned"] and len(a) == 2:
        learned(a[1])
    elif a[:1] == ["used"] and len(a) == 4 and a[1].isdigit():
        used(*a[1:])
    elif a == ["pick"]:
        pick()
    elif a[:1] == ["review"] and len(a) == 5 and a[1].isdigit() and a[3].isdigit():
        review(*a[1:])
    elif a[:1] in (["answer"], ["note"]) and len(a) == 2:
        write(*a)
    else:
        sys.exit(__doc__)
