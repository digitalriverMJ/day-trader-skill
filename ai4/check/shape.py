"""The testing machine takes any shape, and marks with nothing but the definition the days were drawn with. Prints ALL OK."""
import base64, io, contextlib, json, os, random, shutil, sys, tempfile, zlib
REC = os.environ["AI4_RECORD"]; shutil.rmtree(REC, ignore_errors=True); os.makedirs(REC + "/pictures"); sys.path[:0] = ["ai4", "trader-desk"]
import record as R, exam as E, ground as Y, shape as H
import again; again.read_again = lambda since: None      # the page before a whole day has its own check, again.py
FILES, bad = {}, []; E.of_manager = lambda p, b=False: FILES.get(p); Y.shut_now = None
def ok(n, x): print("%-96s %s" % (n, "ok" if x else "WRONG")); x or bad.append(n)
def said(f, *a):
    o = io.StringIO()
    with contextlib.redirect_stdout(o):
        try: f(*a)
        except SystemExit as e: print(e)
    return o.getvalue()
F = tempfile.mkdtemp(); shutil.copy("ai4/shapes/mw.py", F)
BOX = '''"""A trial shape, for this check only: the box of the first hour."""
NAMES = {"TOP": "up", "FLOOR": "down"}
WORDS = "The box of the first hour. GO: its top or its floor. DEAD: the other side. It stands until a price passes one of them."
def found(M):
    if len(M) < 60: return []
    a, b = max(x[2] for x in M[:60]), min(x[3] for x in M[:60])
    return [] if any(x[2] > a or x[3] < b for x in M[60:]) else [("TOP", a, b), ("FLOOR", b, a)]
'''
open(F + "/box.py", "w").write(BOX); H.FOLDER = F
one = H.seal("mw"); H.KEPT.clear(); ok("the seal is the same each time", one == H.seal("mw") and len(one) == 64)
t = open(F + "/mw.py").read(); open(F + "/mw.py", "w").write(t + "\n"); H.KEPT.clear(); ok("one character more in the file: another seal", H.seal("mw") != one); open(F + "/mw.py", "w").write(t); H.KEPT.clear()
import eyes
was = eyes.SMALL; eyes.SMALL = .4; ok("the file untouched, a program below it changed: another seal", H.seal("mw") != one); eyes.SMALL = was; H.KEPT.clear(); ok("and back again", H.seal("mw") == one)
for i, s in enumerate(range(1, 400)):                      # a made-up day whose first-hour box still stands at the first look
    D = H.made_up(1000 + s)
    if H.load("box").found(D[:70]): break
k = b"k" * 32; steps = 3; c = dict(n=301, level="replay", first=70, steps=steps, trades=9, shape="box", seal=H.seal("box"), seen=base64.b64encode(zlib.compress(json.dumps(D[:80]).encode())).decode(),
    rest=Y.shut(dict(kind="day", day_kind="choppy", words="a whole day", candles=D), k), print="0"); FILES["ground/pack.json"] = json.dumps(dict(charts=[c]))
see = lambda: R.add("views", picture=Y.file(*Y.now())); W = "I see the box of the morning here. I wait. Helped: volume."; g = H.load("box").found(D[:70])[0]
see(); ok("another shape: its own names are asked for", "TOP and FLOOR" in said(Y.answer, "M", 99.0, 101.0, W)); ok("its way holds", "is traded" in said(Y.answer, "TOP", g[1], g[2], W.replace("I wait.", "Trade down. Stop 0.50. Take 0.50.")))
ok("its answer is saved", "saved" in said(Y.answer, *g, W))
for _ in range(2): see(); said(Y.answer, "none", None, None, W)
FILES["ground/keys.json"] = json.dumps({"301": k.hex()}); n = lambda: sum(r["what"] == "ground day" for r in R.read("steps"))
open(F + "/box.py", "w").write(BOX.replace("M[:60]", "M[:45]")); H.KEPT.clear(); o = said(Y.results, Y.pack())
ok("the definition changed after the answers: nothing is marked, and it says why", "not the one these days were drawn with" in o and n() == 0)
open(F + "/box.py", "w").write(BOX); H.KEPT.clear(); o = said(Y.results, Y.pack()); r = [r for r in R.read("steps") if r["what"] == "ground day"]
ok("the sealed definition back: the day is marked, by the machine as it is", len(r) == 1 and r[0]["marks"][0] == "right" and "RESULT" in o)
open(F + "/bad.py", "w").write('NAMES = {"X": "left"}\nWORDS = "too short"\ndef found(M): return []\n'); ok("a shape without a way or without words is refused", "REFUSED" in said(H.load, "bad")); ok("a name that is a path is refused", "REFUSED" in said(H.load, "../x"))
print("ALL OK" if not bad else "WRONG: %s" % bad)
