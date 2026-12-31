"""The four findings of our partner on the replay screen (30 Dec 2026): each is measured on the drawn picture itself, and each fault, put back, is caught. Prints ALL OK."""
import re, sys, tempfile
sys.path[:0] = ["ai4", "trader-desk"]
import chart, live_chart as L, shape as H, terminal as Z
bad, T, D = [], tempfile.mkdtemp(), H.made_up(901)
def ok(n, x): print("%-104s %s" % (n, "ok" if x else "WRONG")); x or bad.append(n)
PLANS = [[dict(step=1, side=s, go=D[m][4] * (1 + g), dead=D[m][4] * (1 - g * 2 if s == "up" else 1 + abs(g) * 2), stop=st, take=tk)] for m in (45, 120, 250) for s, g in (("up", .02), ("down", -.02)) for st, tk in ((.01, .01), (.02, .6), (.3, .01))]
def drawn(m, plans=()):
    keep, L.plt.close = L.plt.close, lambda f: None
    try: Z.screen(T + "/x.png", D, m, "X", plans)
    finally: L.plt.close = keep
    f = L.plt.gcf(); f.canvas.draw(); return f
def faults(m, plans=()):
    f, out, n = drawn(m, plans), set(), {}
    now = "%02d:%02d" % divmod(570 + m - 1, 60)
    for a in f.axes:
        name = a.get_title(loc="left"); size = int(name[0]) if name else 0
        if size:
            bodies = [p for p in a.patches if abs(p.get_width() - .7) < 1e-9]; B = L.merge(D[:m], size)
            last = max(p.get_x() + .35 for p in bodies)
            if abs(last - (len(B) - 1)) > 1e-6 or not any(now in t.get_text() for x in (f.axes if size == 5 else [a]) if x is a or x.get_shared_x_axes().joined(x, a) for t in x.get_xticklabels()): out.add("stale")
            full = m // size; hand = D[:m][(full - 1) * size:full * size] if full else None          # the last candle that is complete, counted by hand from the minutes
            if hand:
                body = [p for p in bodies if abs(p.get_x() + .35 - (full - 1)) < 1e-6]; o, c = hand[0][1], hand[-1][4]
                if not body or abs(body[0].get_y() - min(o, c)) > 1e-6 or abs(body[0].get_height() - max(abs(c - o), .004)) > 1e-6: out.add("complete")
            if plans and {t.get_text().split()[0] for t in a.texts if t.get_gid() == "label"} != {"GO", "STOP", "TAKE"}: out.add("gone")
            box = [t.get_window_extent() for t in a.texts if t.get_gid() == "label"]
            if any(x.overlaps(y) for i, x in enumerate(box) for y in box[:i]) or any(b.y0 < a.bbox.y0 or b.y1 > a.bbox.y1 for b in box): out.add("labels")
        for l in a.lines:
            if l.get_gid(): n[l.get_gid()] = min(l.get_xdata(), default=None)
    k = len(L.merge(D[:m], 5))
    if n["rsi"] != (14 if k > 14 else None) or n["macd"] != (34 if k > 34 else None) or n["e9"] != (8 if k > 8 else None) or n["e21"] != (20 if k > 20 else None): out.add("warm-up")
    V = [b[5] for b in L.merge(D[:m], 5)][-20:]; said = next(re.search(r": ([\d.]+) of", t.get_text()) for t in f.texts if t.get_text().startswith("Volume"))
    if abs(float(said[1]) - V[-1] / (sum(V) / len(V))) > .0051: out.add("volume")
    L.plt.close(f); return out
SEEN = [faults(m) for m in (35, 72, 74, 120, 171, 174, 175, 250, 384)]
ok("nine minutes of a day: every panel ends at the clock, and says so", not any("stale" in x for x in SEEN)); ok("RSI is empty until the 15th candle, MACD until the 35th", not any("warm-up" in x for x in SEEN)); ok("the volume in words is the volume in the picture", not any("volume" in x for x in SEEN))
ok("no two labels touch, none is cut, on %d plans" % len(PLANS), not any("labels" in faults(m, p) for i, p in enumerate(PLANS) for m in ((45, 120, 250)[i // 6] + 5,)))
was = chart.measures; chart.measures = lambda M, s: was(M[:-10] if s == 1 else M, s); ok("FAULT a, the 1 minute panel ends ten minutes early: caught", "stale" in faults(250)); chart.measures = was
r = L.rsi; L.rsi = lambda c, n=14: [50 if x is None else x for x in r(c, n)]; ok("FAULT b, an RSI before its time: caught", "warm-up" in faults(120)); L.rsi = r
q = chart.macd; chart.macd = lambda c: tuple([0 if x is None else x for x in v] for v in q(c)); ok("FAULT b, a MACD before its time: caught", "warm-up" in faults(120)); chart.macd = q
src = open("ai4/terminal.py").read(); n = {"__name__": "wrong"}; exec(src.replace("vol=B[-1][5] / usual[-1]", "vol=B[-2][5] / usual[-1]"), n); good = Z.screen; Z.screen = n["screen"]; ok("FAULT c, the words tell of another candle than the last: caught", "volume" in faults(250)); Z.screen = good
s = Z.spread; Z.spread = lambda want, *a: dict(enumerate(want)); ok("FAULT d, labels where their prices are: caught", any("labels" in faults((45, 120, 250)[i // 6] + 5, p) for i, p in enumerate(PLANS))); Z.spread = s
ok("the last complete candle of 5, 3 and 1 minutes is the one the minutes give", not any("complete" in x for x in SEEN))
was = chart.measures; chart.measures = lambda M, s: was(M[:len(M) // s * s - 1] if s > 1 else M[:-1], s); ok("FAULT 4, a candle closed one minute short: caught", "complete" in faults(250)); chart.measures = was
P = [dict(step=1, side="up", go=D[60][4] * 1.02, dead=D[60][4] * .95, stop=.3, take=.9)]; ok("GO, STOP and TAKE stand in all three panels, also far above the candles", not faults(65, P) & {"gone", "labels"})
e = chart.edge; chart.edge = lambda q, a, b: (b * 9, " ") if q > b else e(q, a, b); sp = Z.spread; Z.spread = lambda w, *a: dict(enumerate(w)); ok("FAULT 3, a label left outside the panel: caught", "labels" in faults(65, P)); chart.edge, Z.spread = e, sp
w = chart.WARM; chart.WARM = dict(vwap=0, e9=0, e21=0); ok("FAULT, averages from the first candle: caught", "warm-up" in faults(72)); chart.WARM = w
print("ALL OK" if not bad else "WRONG: %s" % bad)
