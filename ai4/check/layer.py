"""No line of the terminal knows a candle that hasn't happened, and REPLAY is on every screen. Prints ALL OK."""
import os, random, sys, tempfile
sys.path[:0] = ["ai4", "trader-desk"]
import layer as Y, shape as H, eyes, terminal as Z
bad = []
def ok(n, x): print("%-104s %s" % (n, "ok" if x else "WRONG")); x or bad.append(n)
def refused(L, M, n):
    try: Y.prove(L, M, n)
    except ValueError: return True
    return False
D, at = [H.made_up(500 + i) for i in range(8)], range(35, 390, 25)
def leaks(f):
    """How often the same morning with another afternoon gives other lines. f gets the whole day and the minute."""
    n = 0
    for i, M in enumerate(D):
        for m in at:
            r = random.Random(i * 1000 + m); d = r.choice((-1, 1)) * .004
            N = M[:m] + [(b[0], *(x * (1 + d * k) for x in b[1:5]), b[5]) for k, b in enumerate(M[m:], 1)]
            n += f(M, m) != f(N, m)
    return n
ok("honest lines pass, at every look of eight days", not any(refused(Y.of(M[:m]), M, m) for M in D for m in at))
ok("lines are really there: support, resistance, rising and falling", {"support", "resistance", "rising line", "falling line"} <= {x[0] for M in D for m in at for x in Y.of(M[:m])})
ok("another afternoon, the same morning: the same lines", leaks(lambda M, m: Y.of(M[:m])) == 0)
n = leaks(lambda M, m: [x[:3] for x in Y.of(M) if x[1] < 570 + m]); ok("the same test catches lines made from the whole day (%d times)" % n, n > 0)
def whole_day(M, m):
    """FAILURE 1: a trend line fitted to all candles of the day, shown at an early minute."""
    n = len(M); X = range(n); a = sum(X) / n; b = sum(x[4] for x in M) / n; r = sum((i - a) * (x[4] - b) for i, x in zip(X, M)) / sum((i - a) ** 2 for i in X)
    return [("rising line" if r > 0 else "falling line", 570, round(b - r * a, 4), 570 + m - 5, round(b + r * (m - 5 - a), 4))]
def pinned(M, m):
    """FAILURE 2: a level found at the close, pinned back to the morning."""
    return [("support", 570, x[2], 570 + m // 5 * 5 - 5, x[2]) for x in Y.of(M) if x[0] in ("support", "resistance") and x[1] >= 570 + m][:1]
ok("a trend line fitted to the whole day is refused, every time", all(refused(whole_day(M, m), M, m) for M in D for m in at if m < 340))
P = [(M, m, pinned(M, m)) for M in D for m in at if pinned(M, m)]; ok("a level found later and pinned back is refused, every time (%d)" % len(P), len(P) > 5 and all(refused(L, M, m) for M, m, L in P))
E_ = [(M, m, [x for x in Y.of(M[:m + 5]) if x[0] in ("support", "resistance", "rising line", "falling line") and x[:3] not in [q[:3] for q in Y.of(M[:m])]]) for M in D for m in range(40, 380, 5)]
E_ = [x for x in E_ if x[2]]; ok("a line that is only one candle too early is refused, every time (%d)" % len(E_), len(E_) > 5 and all(refused(L, M, m) for M, m, L in E_))
keep, L = Y.prove, whole_day(D[0], 100); T = tempfile.mkdtemp(); before = set(os.listdir("ai4"))
try: Z.screen(T + "/a.png", D[0], 100, "X", lines=L); ok("the screen refuses such a line, too", False)
except ValueError: ok("the screen refuses such a line, too", not os.path.exists(T + "/a.png"))
Y.prove = lambda L, M, n: L; Z.screen(T + "/a.png", D[0], 100, "X", lines=L); ok("without the proof the same line is drawn: it is the proof that stops it", os.path.exists(T + "/a.png")); Y.prove = keep
Z.screen(T + "/b.png", D[0], 100, "X"); Z.screen(T + "/c.png", D[0][:100], 100, "X"); ok("the whole day or only its first part: the same picture, dot for dot", open(T + "/b.png", "rb").read() == open(T + "/c.png", "rb").read())
from PIL import Image
im = Image.open(T + "/b.png").convert("RGB"); w, h = im.size; gold = lambda x, y: im.getpixel((int(w * x), int(h * y))) == (242, 182, 50)
ok("REPLAY stands on a gold band above and below, from edge to edge", all(gold(x, y) for x in (.01, .1, .2, .8, .9, .99) for y in (.01, .05, .955, .99)))
ok("no word of the caller can take it away", not {"band", "title", "replay", "mark"} & set(Z.screen.__code__.co_varnames[:Z.screen.__code__.co_argcount]))
ok("AI4 can't run it: the lock has neither program", "terminal.py" not in open("ai4/lock.py").read() and "layer.py" not in open("ai4/lock.py").read())
print("ALL OK" if not bad else "WRONG: %s" % bad)
