"""Old charts that grow, step by step (part two of the lesson on shapes, 30 Dec 2026). After the close only.
  python3 ai4/steps.py                         the chart that is open now: open the picture first
  python3 ai4/steps.py numbers                 its turns with their prices, once the picture was opened
  python3 ai4/steps.py say m GO DEAD "what I see"      an M is forming; or w. GO: where it breaks. DEAD: where it is dead
  python3 ai4/steps.py none "what I see"       nothing is forming yet. That is a full answer
  python3 ai4/steps.py scores                  how it went

Six charts, five steps each, five minutes of the chart between two steps. In some a shape grows, in others none; nobody tells me which. After the
last step of a chart I hear what was there. The program marks, not my manager. A shape that was none counts as much as one that I missed.
After the six comes the training ground: fifty more, four steps each, from easy to hard, with a trade (ground.py). The same commands."""
import os
import random
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
import again  # noqa: E402
import record  # noqa: E402

DECK, STEPS, EVERY, SOON = ("M", "M", "W", "W", "none", "none"), 5, 5, 10      # SOON: a shape named while its second peak still grows is right when it stands within so many minutes
CLOSE = 5                                                  # percent of the height: how far a named price may be from the real one


def walk(day, upto):
    """(candles, their prices one by one, the turns) of the first `upto` minutes."""
    import eyes
    import practice
    M = practice.candles(day, upto)
    return M, list(eyes.path(M)), eyes.turns("QQQ", M).all


def there(day, upto):
    """The shapes that are open at this minute, and those that stand soon after it with a middle that has been made already: [(kind, go, dead)]."""
    import eyes
    M, P, T = walk(day, upto)
    now = [x for x in eyes.drawn(T, P) if x[4] == "open"]
    M2, P2, T2 = walk(day, min(390, upto + SOON))
    end, old = P[-1][0], {x[:4] for x in eyes.drawn(T, P)}
    mids = {t[2] for t in T}
    soon = [x for x in eyes.drawn(T2, P2) if x[1] > end and x[2] in mids and x[:4] not in old]
    return [("M" if x[0] == 1 else "W", x[2], x[3]) for x in now], [("M" if x[0] == 1 else "W", x[2], x[3]) for x in soon]


def draw(kind):
    """A new old day and the minute of the first step. The wanted shape shows itself on one of the middle steps; or none does on any."""
    import eyes
    import practice
    import tests
    out = practice.used() | {r["day"] for r in record.read("steps") if r["what"] == "chart"}
    for _ in range(400):
        d, bars = random.choice(practice.plain_days(random.choice(tests.PRACTICE)[0]))
        if d in out or len(bars) < 390:
            continue
        P, T = walk(d, 390)[1:]
        X = [(x[0], x[1] - 570 + 1, x[2]) for x in eyes.drawn(T, P)]      # the minute it shows, as a number of candles
        if kind == "none":
            first = random.randint(40, 300)
            if not any(there(d, first + k * EVERY)[0] or there(d, first + k * EVERY)[1] for k in range(STEPS)):
                return d, first
            continue
        X = [x for x in X if x[0] == (1 if kind == "M" else 2) and 60 <= x[1] <= 330]
        if X:
            _, seen, go = random.choice(X)
            first = seen - random.randint(6, 13)
            if any(x[:2] == (kind, go) for k in range(STEPS) for x in there(d, first + k * EVERY)[0]):      # it doesn't break before a step can show it
                return d, first
    raise SystemExit("NOT NOW: no new day found. Tell my manager.")


def now():
    """(chart row, step 0 to 4, all rows) of what is open, or (None, number of finished charts, rows)."""
    R = record.read("steps")
    C = [r for r in R if r["what"] == "chart"]
    if C:
        said = sum(r["what"] == "said" and r["chart"] == C[-1]["n"] for r in R)
        if said < STEPS:
            return C[-1], said, R
    return None, len(C), R


def closed():
    import gate
    if gate.minutes_left() is not None:
        raise SystemExit("NOT NOW: the market is open. The old charts come after the close.")


def file(d, s):
    return "steps_%d_%d.png" % (d["n"], s + 1)


def show():
    closed()
    again.read_first()
    d, s, R = now()
    if not d:
        if s >= len(DECK):
            import chart
            import ground
            return ground.show(closed, chart.picture) or scores()
        left = list(DECK)
        for r in R:
            if r["what"] == "chart":
                left.remove(r["shape"])
        kind = random.choice(left)
        day, first = draw(kind)
        d, s = record.add("steps", what="chart", day=day, first=first, shape=kind), 0
    import chart
    path = os.path.join(record.FOLDER, "pictures", file(d, s))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if not os.path.exists(path):
        M, P, T = walk(d["day"], d["first"] + s * EVERY)
        chart.picture(path, "OLD CHART", M, "2001-01-03", line=[(t[3], t[2]) for t in T] + [P[-1]])
    print("chart %d of %d, step %d of %d. Open it with Read: %s" % (sum(r["what"] == "chart" for r in record.read("steps")), len(DECK), s + 1, STEPS, path))


def seen():
    d, s, _ = now()
    if not d or not any(r["picture"] == file(d, s) for r in record.read("views")):
        raise SystemExit("REFUSED: open the picture of this step first. python3 ai4/steps.py says which.")
    return d, s


def on_ground():
    d, s, _ = now()
    return not d and s >= len(DECK)


def numbers():
    closed()
    if on_ground():
        import ground
        c, k = ground.now()
        if not c or not any(r["picture"] == ground.file(c, k) for r in record.read("views")):
            raise SystemExit("REFUSED: open the picture of this step first. python3 ai4/steps.py says which.")
        import eyes
        P, T = ground.walk(ground.seen_of(c, k))
        return print("turns: " + "; ".join("%s %.2f at %s" % (t[1], t[2], eyes.clock(t[3])) for t in T[-8:]) + "\nnow %.2f at %s" % (P[-1][1], eyes.clock(P[-1][0])) + ground.rsi(ground.seen_of(c, k)))
    d, s = seen()
    import eyes
    M, P, T = walk(d["day"], d["first"] + s * EVERY)
    print("turns: " + "; ".join("%s %.2f at %s" % (t[1], t[2], eyes.clock(t[3])) for t in T[-8:]) + "\nnow %.2f at %s" % (P[-1][1], eyes.clock(P[-1][0])))


def answer(kind, go, dead, text):
    closed()
    again.read_first()
    if on_ground():
        import ground
        return ground.answer(kind, go, dead, text)
    d, s = seen()
    if len(text.split()) < 5:
        raise SystemExit("REFUSED: what do I see? At least 5 words.")
    open_, soon = there(d["day"], d["first"] + s * EVERY)
    near = lambda x: x[0] == kind and abs(x[1] - go) <= abs(x[1] - x[2]) * CLOSE / 100
    if kind == "none":
        good = "missed" if open_ else "right"
    else:                                                  # while the second peak still grows its dead price can move on: only the middle is fixed
        good = "right" if any(near(x) and abs(x[2] - dead) <= abs(x[1] - x[2]) * CLOSE / 100 for x in open_) else "right, early" if any(near(x) for x in soon) else "wrong prices" if any(x[0] == kind for x in open_) else "no shape"
    record.add("steps", what="said", chart=d["n"], step=s + 1, kind=kind, go=go, dead=dead, text=text, mark=good)
    if s + 1 < STEPS:
        return print("saved. Next step: python3 ai4/steps.py")
    print("This chart is done. What was there, step by step:")
    for r in [r for r in record.read("steps") if r["what"] == "said" and r["chart"] == d["n"]]:
        o = there(d["day"], d["first"] + (r["step"] - 1) * EVERY)[0]
        print("  step %d: %s | I said %s: %s" % (r["step"], "; ".join("%s, break %.2f, dead %.2f" % x for x in o) or "none", r["kind"] if r["kind"] == "none" else "%s %.2f %.2f" % (r["kind"], r["go"], r["dead"]), r["mark"]))


def scores():
    """Practice, never a claim of skill: six charts teach, they prove nothing."""
    R = record.read("steps")
    done = [c for c in R if c["what"] == "chart" and sum(r["what"] == "said" and r["chart"] == c["n"] for r in R) == STEPS]
    S = [r for r in R if r["what"] == "said" and r["chart"] in {c["n"] for c in done}]
    n = lambda *m: sum(r["mark"] in m for r in S)
    shapes = [c for c in done if c["shape"] != "none"]
    found = sum(any(r["chart"] == c["n"] and r["kind"] == c["shape"] and r["mark"].startswith("right") for r in S) for c in shapes)
    print("%d of %d charts done. Charts with a shape that I named rightly at some step: %d of %d" % (len(done), len(DECK), found, len(shapes)))
    print("steps: %d. Right %d, right while it still grew %d, missed a shape %d, wrong prices %d, named a shape that was none %d" % (len(S), n("right"), n("right, early"), n("missed"), n("wrong prices"), n("no shape")))
    if len(done) >= len(DECK):
        import ground
        ground.scores()


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        show()
    elif a == ["numbers"]:
        numbers()
    elif a == ["scores"]:
        scores()
    elif a[0] == "say" and len(a) == 5 and a[1] in ("m", "w"):
        answer(a[1].upper(), float(a[2]), float(a[3]), a[4])
    elif a[0] == "none" and len(a) == 2:
        answer("none", None, None, a[1])
    else:
        sys.exit(__doc__)
