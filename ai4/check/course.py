"""A day without a lesson is a remark in the evening. It never stops the manager. A real fault still does."""
import os, sys, inspect, shutil
rec = os.environ["AI4_RECORD"]; shutil.rmtree(rec, ignore_errors=True)
sys.path.insert(0, "ai4"); import check as K, record as R, coach as O
def ok(n, x): print(("ok     " if x else "WRONG  ") + n)
R.FOLDER = rec
rows = {"daily": [dict(day="2026-12-29"), dict(day="2026-12-30"), dict(day="2026-12-31")], "lessons": [dict(n=1, what="learned", t="2026-12-29T22:00:00+00:00"), dict(n=2, what="used", lesson=1, t="2026-12-29T22:10:00+00:00")]}
R.read = lambda n: rows.get(n, [])
ok("the day without a lesson is named, today and the good day are not", K.course() == ["2026-12-30: no lesson that was also used on a chart"])
G = inspect.getsource(K.get)
ok("the list of faults doesn't know the course any more", "used on a chart" not in G and "course" not in G)
ok("the real faults are still in it", all(x in G for x in ("was rewritten", "lost or changed", "is missing or changed", "started and has no result", "mismatch")))
import io, contextlib
K.get = lambda *a, **k: []; O.recount = lambda: ([], []); O.gate.minutes_left = lambda: None; O.keep = lambda *a, **k: said.append(k); said = []; O.facts.tally = lambda: []; O.facts.today_rows = lambda n: []; O.facts.three_line = lambda r: "x"
with contextlib.redirect_stdout(io.StringIO()) as f: O.checked()
ok("the evening check names it as a remark and writes no fault", "a remark, no fault): 2026-12-30" in f.getvalue() and said[0]["faults"] == [])
