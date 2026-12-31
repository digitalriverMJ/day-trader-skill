"""Take it or leave it, and the live rule for go and dead (our partner, 30 Dec 2026). Prints ALL OK."""
import contextlib, io, json, os, shutil, sys
REC = os.environ["AI4_RECORD"]; shutil.rmtree(REC, ignore_errors=True); os.makedirs(REC + "/pictures"); sys.path[:0] = ["ai4", "trader-desk"]
import ground as Y, record as R, shape as H, steps as X
bad = []
def ok(n, x): print("%-104s %s" % (n, "ok" if x else "WRONG")); x or bad.append(n)
B = lambda *L: [("t", 100., 100., 100., 100., 1)] * 60 + [("t",) + x + (1,) for x in L] + [("t", 100., 100., 100., 100., 1)] * 330
row = lambda **k: dict(dict(step=1, side="down", go=99.5, dead=100.5, stop=.4, take=.8), **k); play = lambda L, f=None, **k: (f or Y.play)(B(*L), row(**k), 60)
TOUCH, TIP, SHUT = [(99.6, 99.6, 99.5, 99.6), (99.6, 100., 99.6, 100.)], [(100., 100.6, 100., 100.1), (99.6, 99.6, 99.4, 99.4), (99.4, 99.4, 98.6, 98.7)], [(100., 100.5, 100., 100.5), (99.4, 99.4, 98.6, 98.7)]
ok("a touch of the go price is enough", play(TOUCH)["end"] == "stop"); ok("the tip of a candle at the dead price does not end a plan", play(TIP)["end"] == "take"); ok("a finished minute at the dead price does", play(SHUT)["end"] == "died before it broke")
src = open("ai4/ground.py").read()
def wrong(a, b): assert src.count(a) == 1, a; n = {"__name__": "wrong"}; exec(src.replace(a, b), n); return n
ok("FAULT, only past the go price: caught", play(TOUCH, wrong("(best - go) * s >= 0:", "(best - go) * s > 0:")["play"])["end"] != "stop"); ok("FAULT, dead by the tip: caught", play(TIP, wrong('(r["dead"] - M[m][4]) * s >= 0:', '(r["dead"] - worst) * s > 0:')["play"])["end"] != "take")
M = H.made_up(701); c = dict(n=300, first=30, steps=67, trades=2, shape="mw", seal=H.seal("mw"), decide=True)
k = next(k for k in range(67) if Y.shapes(M, 30 + 5 * k)[0]); g = Y.shapes(M, 30 + 5 * k)[0][-1]; way = dict(M="down", W="up")[g[0]]
def said(*a, plain=False):
    Y.now, Y.seen_of = lambda A=None: ({x: v for x, v in c.items() if x != "decide"} if plain else c, len([r for r in Y.rows() if r["what"] == "ground said"]) + k), lambda c, j: M[:30 + 5 * k]
    R.add("views", picture=Y.file(c, Y.now()[1])); o = io.StringIO()
    with contextlib.redirect_stdout(o):
        try: Y.answer(*a)
        except SystemExit as e: print(e)
    return o.getvalue()
T, W, V, Q, E = "I see two turns on the chart now. ", "I wait. Helped: VWAP.", "Trade %s. Stop 0.40. Take 0.80. Helped: VWAP." % way, "Take it: the trend stands behind it. ", "Leave it: price is 0.40 away from the go. "
for n, t in (("a shape without a choice", T + W), ("both", T + Q + E + W), ("take it, but no trade", T + Q + W), ("leave it, but a trade", T + E + V), ("a choice without a reason", T + "Leave it: no. " + W)): ok("refused: " + n, "REFUSED" in said(*g, t))
ok("refused: a choice with none", "REFUSED" in said("none", None, None, T + E + W)); ok("none of it is saved", not [r for r in R.read("steps") if r["what"] == "ground said"])
said(*g, T + E + W); r = R.read("steps")[-1]; ok("leave it, with its reason, is saved", (r.get("choice"), r.get("reason"), r.get("way")) == ("leave", "price is 0.40 away from the go", way))
said(*g, T + Q + V); r = R.read("steps")[-1]; ok("take it, with its trade, is saved", r.get("choice") == "take" and r["side"] == way)
n = len(R.read("steps")); said(*g, T + Q + W); ok("a shape I hold already is named again with take it and I wait", len(R.read("steps")) == n + 1 and R.read("steps")[-1]["side"] is None)
said(*g, T + W, plain=True); ok("a pack that does not ask for it works as before", "choice" not in R.read("steps")[-1])
S = lambda *L: [dict(dict(step=i + 1, kind="none", go=None, dead=None, side=None, way=None), **x) for i, x in enumerate(L)]
sh = dict(kind="M", go=99.5, dead=100.5, way="down"); Z = B((99.6, 99.6, 99.4, 99.4), (99.4, 99.4, 98., 98.))
d = Y.decided(Z, S(sh, sh, dict(sh, side="down")), 45); ok("one shape at three looks counts once, and taken once is taken", len(d) == 1 and d[0]["took"] and d[0]["step"] == 3)
two = [Y.decided(Z, S(dict(sh, **x)), 60)[0] for x in ({}, dict(side="down", stop=2, take=2))]; ok("taken or left, the same shape is played the same way, whatever stop I chose", [two[0][x] for x in ("r", "end", "stop")] == [two[1][x] for x in ("r", "end", "stop")] and two[0]["end"] == "take")
d = Y.decided(Z, S(sh, dict(sh, go=99.0)), 45); ok("another go price is another shape", len(d) == 2 and not any(x["took"] for x in d))
mean = wrong("if r[\"side\"] and not x[\"took\"]:", "if False:")["decided"]; ok("FAULT, a taken shape counted as left: caught", not mean(Z, S(dict(sh, side="down")), 45)[0]["took"])
print("ALL OK" if not bad else "WRONG: %s" % bad)
