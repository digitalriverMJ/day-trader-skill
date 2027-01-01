"""After the platform has shortened AI4's memory: what happened when, from the record and not from memory (31 Dec 2026).
The platform calls `again.py shortened` by itself (.claude/settings.json); nobody types it, and the lock doesn't allow it.
It writes one line, tells AI4 to read its pages, and shows its own last answers. Then two things wait until MY_LESSONS.md was
opened whole: the next practice chart and the next practice answer (steps.py). A whole old day waits for the page every time. The first text about itself waits once, until
the times were shown (lesson.py). Trades, exits, limits and the guard know nothing of this file."""
import datetime as D
import json
import os
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
import record  # noqa: E402

PAGE = "MY_LESSONS.md"
NOTES = "My notes for the test"
SOON = 300                                                 # seconds: a memory can't fill up twice within them
DID = (("looks", "a look at a chart"), ("calls", "a call"), ("trades", "a trade"), ("steps", "a practice answer"), ("lessons", "a text"))


def when(r):
    return D.datetime.fromisoformat(r["t"])


def clock(t):
    return t.astimezone(record.ZoneInfo("America/New_York")).strftime("%H:%M:%S on %d %B")


def last():
    """(the last shortening or None, the first whole reading of the page after it or None)."""
    R = [r for r in record.read("shortened") if r["what"] == "shortened"]
    if not R:
        return None, None
    return R[-1], next((r for r in record.read("pages") if r["page"] == PAGE and r["whole"] and when(r) >= when(R[-1])), None)


def done():
    """What AI4 did itself, in order: [(time, in words)]."""
    out = [(when(r), word) for name, word in DID for r in record.read(name) if name != "steps" or r["what"] in ("said", "ground said")]
    return sorted(out, key=lambda x: x[0])


def times():
    """The three times, and what was done in between."""
    s, p = last()
    if not s:
        return ""
    after = [x for x in done() if x[0] >= when(s)]
    early = [x for x in after if not p or x[0] < when(p)]
    out = ["1. My memory was shortened at %s." % clock(when(s)),
           "2. I opened %s whole at %s." % (PAGE, clock(when(p))) if p else "2. I have not opened %s whole since then." % PAGE,
           "3. The first thing I did after the shortening: %s at %s." % (after[0][1], clock(after[0][0])) if after else "3. I have done nothing since then that is in the record.",
           "Between the shortening and the reading: %s." % ("nothing" if not early else ", ".join("%s: %d" % (w, sum(x[1] == w for x in early)) for _, w in DID if any(x[1] == w for x in early)))]
    return "\n".join(out)


def own():
    """My last answers, word for word, so that I needn't remember them."""
    A = [r for r in record.read("steps") if r["what"] in ("said", "ground said")][-3:]
    L = [r for r in record.read("lessons") if r.get("text")][-3:]
    return "\n".join(["chart %d, step %d: %s" % (r["chart"], r["step"], r["text"][:500]) for r in A] + ["line %d, %s: %s" % (r["n"], r["what"], r["text"][:500]) for r in L])


def shortened():
    import save
    if save.role() != "ai4" or json.load(sys.stdin).get("source") != "compact":
        return
    s, p = last()
    if s and p and 0 <= (D.datetime.now(D.timezone.utc) - when(s)).total_seconds() < SOON:
        record.add("shortened", what="again", of=s["n"])      # the platform called twice for one shortening (31 Dec 2026, 19:49 and 19:50): kept, and it counts once
        print("From a program: the platform called a second time, minutes after the last shortening. The page was opened whole since then. Nothing to do anew, I go on.")
        return
    record.add("shortened", what="shortened")
    print("From a program: the platform has just shortened my memory. What I think I remember from before is a summary and not the record.\n"
          "If a trade is open, it comes first: python3 ai4/gate.py status\n"
          "Then I read ai4/AI4_JOB.md and ai4/MY_LESSONS.md from the first line to the last. On a trading day I then run python3 ai4/switch.py on in the background; in practice python3 ai4/steps.py knows where I am.\n"
          "My last answers, word for word:\n" + (own() or "none"))


def read_first():
    """Practice only: no chart and no answer from a memory that has not seen the lessons."""
    s, p = last()
    if s and not p:
        raise SystemExit("NOT YET: my memory was shortened at %s, and I have not opened ai4/%s whole since then. I read it from the first line to the last, then I go on here." % (clock(when(s)), PAGE))


def read_again(since):
    """Before a whole old day begins: the page was opened whole after the last practice answer (`since`), not only after a shortening."""
    if not any(r["page"] == PAGE and r["whole"] and (not since or when(r) >= when(since)) for r in record.read("pages")):
        raise SystemExit("NOT YET: a new day begins. First I read ai4/%s from the first line to the last, then I go on here." % PAGE)


def my_notes(new, since):
    """Practice and tests: my own notes stand in front of me by themselves, at the first look of a new set and again after every shortening (the owner, 31 Dec 2026,
    22:36: "Everything now"). The newest version, whole. Written down as shown by the program: that is no proof that I would have opened them myself."""
    N = [r for r in record.read("lessons") if r["what"] == "note" and r["text"].startswith(NOTES)]
    if not N:
        return
    s, seen = last()[0], [r for r in record.read("pages") if r["page"] == NOTES]
    was = when(seen[-1]) if seen else None
    if new and (not was or since and was <= when(since)) or s and when(s) >= (was or when(N[-1])):
        print("MY OWN NOTES, line %d, before I look at a chart:\n%s\n" % (N[-1]["n"], N[-1]["text"]))
        record.add("pages", page=NOTES, whole=True, line=N[-1]["n"], by="program")


def the_rule(text, name):
    """A set's own question and rule, whole: at its first look and again after every shortening (1 Jan 2027: a shortening had taken the words in the middle of a test)."""
    s, seen = last()[0], [r for r in record.read("pages") if r["page"] == name]
    if not seen or s and when(s) >= when(seen[-1]):
        print("THE QUESTION AND THE RULE OF THIS SET:\n%s\n" % text)
        record.add("pages", page=name, whole=True, by="program")


def before_text():
    """Once after every shortening: the times stand in front of me before I write about myself."""
    s, _ = last()
    if s and not any(r["what"] == "shown" and r["of"] == s["n"] for r in record.read("shortened")):
        record.add("shortened", what="shown", of=s["n"])
        raise SystemExit("NOT SAVED YET, this once. First the record, then my text:\n%s\nIf my text says something else, the record is right. Then I send it again." % times())


if __name__ == "__main__":
    if sys.argv[1:] == ["shortened"]:
        shortened()
    else:
        sys.exit(__doc__)
