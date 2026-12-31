"""AI4's own chart, live and on an old day (our partner, 30 Dec 2026): the volume has its scale, averages wait for their candles, a go price is never left out,
and an old day can't be taken for a live one, not even cut into pieces. Measured on the drawn picture; each fault, put back, is caught. Prints ALL OK."""
import re, sys, tempfile
sys.path[:0] = ["ai4", "trader-desk"]
import chart, facts, live_chart as L, shape as H, terminal as Z
bad, F, D = [], tempfile.mkdtemp(), H.made_up(901)
def ok(n, x): print("%-104s %s" % (n, "ok" if x else "WRONG")); x or bad.append(n)
def drawn(sym, m, marks=(), lesson=99, draw=None):
    keep, L.plt.close = L.plt.close, lambda f: None
    try: (draw or chart.picture)(F + "/x.png", sym, D[:m], "2001-01-03" if sym != "QQQ" else D[m - 5][0], lesson, marks=marks)
    finally: L.plt.close = keep
    f = L.plt.gcf(); f.canvas.draw(); return f
def faults(sym, m, marks=(), draw=None):
    f, out = drawn(sym, m, marks, draw=draw), set(); W, H_ = f.canvas.get_width_height()
    big = [a for a in f.axes if a.get_title(loc="left")]; lines = [l for a in f.axes for l in a.lines]
    U = [l for l in lines if l.get_gid() == "usual"]
    if len(U) != 4: out.add("scale")
    for l, (s, last) in zip(U, ((5, 78), (1, 390), (3, 60), (1, 90))):
        B = L.merge(D[:m], s); hand = [sum(b[5] for b in B[max(0, i - 19):i + 1]) / len(B[max(0, i - 19):i + 1]) / 1000 for i in range(len(B))][-last:]
        if len(l.get_ydata()) != len(hand) or any(abs(x - y) > 1e-6 for x, y in zip(l.get_ydata(), hand)): out.add("scale")
    for a, s in zip(big, (5, 1, 3, 1)):
        k = len(L.merge(D[:m], s))
        for g, need in (("e9", 9), ("e21", 21)):
            x = [l for l in a.lines if l.get_gid() == g][0].get_xdata()
            if (min(x) < need - 1 if len(x) else False) or (len(x) == 0) != (k < need): out.add("warm-up")
        said = " ".join(t.get_text() for t in a.texts)
        if any(t.startswith("go") and "%s" % t not in said for t, p in marks): out.add("gone")
        if any(t.get_gid() == "far" and (t.get_window_extent().y0 < a.bbox.y0 - 1 or t.get_window_extent().y1 > a.bbox.y1 + 1) for t in a.texts): out.add("cut")
    old = [t for a in f.axes for t in a.texts if t.get_gid() == "old"]
    if any(not any(t.get_text() == "OLD DAY" for t in a.texts) for a in f.axes): out.add("no mark")      # every single panel, whatever is cut away around it
    top = big[0].bbox                                      # and of the big one every third
    if not all(any(top.x0 + i * top.width / 3 <= t.get_window_extent().x0 and t.get_window_extent().x1 <= top.x0 + (i + 1) * top.width / 3 for t in old) for i in range(3)): out.add("a third without")
    if old or "OLD" in f._suptitle.get_text(): out.add("says old")
    if "live" in f._suptitle.get_text(): out.add("says live")
    L.plt.close(f); return out
M_ = [30, 72, 104, 105, 174, 250, 384]
O, N = [faults("OLD CHART", m) for m in M_], [faults("QQQ", m) for m in M_]
ok("volume has the average of its 20 candles in all four charts, live and old alike", not any("scale" in x for x in O + N))
ok("one program gives that average to the live chart and to the replay screen", "chart.usual(B)" in open("ai4/terminal.py").read())
ok("EMA 9 waits for its 9th candle and EMA 21 for its 21st, in every size", not any("warm-up" in x for x in O + N))
ok("an old day says OLD DAY in every panel and in every third of the big one, and never live", not any({"no mark", "a third without", "says live"} & x for x in O))
ok("a live day never says old", not any("says old" in x for x in N) and all("says live" in x for x in N))
p = D[249][4]; G = [("go plan 1", p * 1.05), ("go plan 2", p * .94)]
ok("a go price far above or below is written in every chart, whole", not faults("QQQ", 250, G) & {"gone", "cut"})
def broken(a, b):
    src = open("ai4/chart.py").read(); assert src.count(a) == 1, a; n = {"__name__": "wrong", "__file__": chart.__file__}; exec(src.replace(a, b), n); return n["picture"]
ok("FAULT 2, no average under the volume: caught", "scale" in faults("QQQ", 250, draw=broken('color="#f08c00", lw=1.2, gid="usual"', 'color="#f08c00", lw=1.2')))
ok("FAULT 3, a far go price left out: caught", "gone" in faults("QQQ", 250, G, draw=broken('elif more and text.startswith("go"):', "elif False:")))
ok("FAULT 5, the old day marked in its title only: caught", "no mark" in faults("OLD CHART", 250, draw=broken("if old:  ", "if False:  ")))
ok("FAULT, averages from the first candle: caught", "warm-up" in faults("QQQ", 72, draw=broken("e9=8, e21=20", "e9=0, e21=0")))
says = lambda m: [x for x in facts.panel("QQQ", D[:m])[0] if x.startswith("5 min EMA")][0]
ok("the numbers beside the chart wait as the lines do", says(40) == "5 min EMA not ready" and says(41).endswith("EMA 21 not ready") and says(100).endswith("not ready") and re.search(r"EMA 21 \d", says(101)))
ok("the charts of the older lessons stay as they were", not any(t.get_gid() for a in drawn("OLD CHART", 250, lesson=12).axes for t in a.texts))
print("ALL OK" if not bad else "WRONG: %s" % bad)
