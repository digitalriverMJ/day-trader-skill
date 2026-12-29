"""One lesson a day, used on a real chart the same day.
  python3 ai4/lesson.py learned "what I learned, and what it changes in how I read or trade"
  python3 ai4/lesson.py used N QQQ "what I saw on that chart with it, and what I did differently"

"used" needs a picture taken after the lesson, on the same day. A lesson that wasn't used doesn't count."""
import datetime as D
import os
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
import record  # noqa: E402
from calls import when  # noqa: E402
from chart import NY  # noqa: E402


def learned(text):
    if len(text.split()) < 10:
        raise SystemExit("REFUSED: say what you learned and what it changes, at least 10 words.")
    print("lesson %d saved. Now use it on a chart today." % record.add("lessons", what="learned", text=text)["n"])


def used(n, sym, text):
    today = D.datetime.now(D.timezone.utc).astimezone(NY).date()
    row = next((r for r in record.read("lessons") if r["n"] == int(n) and r["what"] == "learned"), None)
    if not row or when(row).astimezone(NY).date() != today:
        raise SystemExit("REFUSED: there is no lesson %s from today." % n)
    look = [r for r in record.read("looks") if r["symbol"] == sym and when(r) >= when(row)]
    if not look:
        raise SystemExit("REFUSED: look at %s first, after the lesson." % sym)
    if len(text.split()) < 10:
        raise SystemExit("REFUSED: say what you saw and what you did differently, at least 10 words.")
    record.add("lessons", what="used", lesson=int(n), look=look[-1]["n"], text=text)
    print("lesson %s was used on look %d." % (n, look[-1]["n"]))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["learned"] and len(a) == 2:
        learned(a[1])
    elif a[:1] == ["used"] and len(a) == 4 and a[1].isdigit():
        used(*a[1:])
    else:
        sys.exit(__doc__)
