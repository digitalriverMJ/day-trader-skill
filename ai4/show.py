"""AI4's thinking of today on one page, from its record: for its manager, the consultant and the owner. Reads only. Every word in it is AI4's own.
  python3 ai4/show.py [picture.png]"""
import os
import sys
import textwrap

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "trader-desk")]
import chart  # noqa: E402
import eyes  # noqa: E402
import record  # noqa: E402

UP, DOWN, INK, SOFT, LINE = "#2e8b72", "#d0393e", "#1f2328", "#6b7280", "#a3195b"
SAYS = dict(up=dict(vwap="price is above VWAP", averages="EMA 9 is above EMA 21", turns="highs and lows step up", open="price is above the open"),
            down=dict(vwap="price is below VWAP", averages="EMA 9 is below EMA 21", turns="highs and lows step down", open="price is below the open"), sideways={}, choppy={})
RED, GREEN, BLUE = "#b42318", "#18794e", "#0b5cad"


def spread(tags, gap):
    """Moves the words at the right edge apart so that none lies on another."""
    out, last = [], None
    for y, text, col in sorted(tags, key=lambda x: x[0]):
        at = y if last is None else max(y, last + gap)
        out.append((y, at, text, col))
        last = at
    return out


def candles(ax, m, size, cut, own, tags, box=None, keys=("vwap", "e21", "e9")):
    B = m["B"]
    for i in range(cut, len(B)):
        _, o, h, lo, c, _ = B[i]
        col = UP if c >= o else DOWN
        ax.plot([i, i], [lo, h], color=col, lw=1)
        ax.bar(i, max(abs(c - o), .01), bottom=min(o, c), color=col, width=.7)
    X = list(range(cut, len(B)))
    for key, col, lab in (("vwap", "#8b2fc9", "VWAP"), ("e9", "#e07b00", "EMA 9"), ("e21", "#3b63f0", "EMA 21")):
        if key in keys:
            ax.plot(X, m[key][cut:], color=col, lw=1.6, label=lab)
    Y = [i for i in X if m["band"][i]]
    ax.fill_between(Y, [m["band"][i][0] for i in Y], [m["band"][i][1] for i in Y], color="#dcebfb", alpha=.55, zorder=0, label="Bollinger band")
    spot = {(chart.local(b).hour * 60 + chart.local(b).minute) // size: i for i, b in enumerate(B)}
    for r in own:
        x = [(i, eyes.at(r, k * size)) for k, i in sorted(spot.items()) if i >= cut and k * size >= r["m1"] - size + 1]
        if x:
            ax.plot([i for i, _ in x], [p for _, p in x], color=LINE, lw=2.6, zorder=6, solid_capstyle="round")
            tags.append((x[-1][1], {"falling": "trend line, falling", "rising": "trend line, rising"}.get(r["kind"], r["kind"].upper()) + " %.2f" % x[-1][1], LINE))
    if box:
        ax.set_ylim(*box)
    lo, hi = ax.get_ylim()
    n = len(B) - cut
    ax.set_xlim(cut - 1, len(B) + n * .30)
    for y, at, text, col in spread([t for t in tags if lo <= t[0] <= hi], (hi - lo) * .047):
        ax.annotate(text, (len(B) - .3, y), (len(B) + n * .02, at), color=col, fontsize=11, va="center", weight="bold", arrowprops=dict(arrowstyle="-", color=col, lw=.7, alpha=.6))
    T = [i for i in X if chart.local(B[i]).minute % (30 if size == 5 else 15) == 0]
    ax.set_xticks(T, [chart.local(B[i]).strftime("%H:%M") for i in T], fontsize=10)
    ax.grid(alpha=.18)
    ax.tick_params(axis="y", labelsize=10)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    return spot


def show(path, sym="QQQ"):
    import live_chart as L
    plt = L.plt
    M, _ = chart.day(sym)
    T_, own = eyes.today("trades"), eyes.lines(sym, M)
    gone = {r.get("trade") for r in T_ if r["what"] in ("out", "failed")}
    fill = {r["trade"]: r for r in T_ if r["what"] == "filled"}
    held = [r for r in T_ if r["what"] == "in" and r["symbol"] == sym and r["n"] not in gone]
    plans = [s for s in eyes.states(sym, M) if s.now != "dead" and not eyes.answered(s.r["n"])]
    plans = [s for k, s in enumerate(plans) if not any((x.r["side"], x.r["go"]) == (s.r["side"], s.r["go"]) for x in plans[k + 1:])]      # the same plan named again: only the newest
    fig = plt.figure(figsize=(20, 13), dpi=110, facecolor="white")
    g = fig.add_gridspec(2, 2, width_ratios=(2.25, 1), height_ratios=(1.25, 1), wspace=.03, hspace=.17, left=.035, right=.985, top=.925, bottom=.04)
    a, z, w = fig.add_subplot(g[0, 0]), fig.add_subplot(g[1, 0]), fig.add_subplot(g[:, 1])
    now = M[-1][4]
    fig.suptitle("What AI4 is thinking: %s at %.2f, %s New York" % (sym, now, chart.local(M[-1]).strftime("%a %d %b, %H:%M")), x=.035, ha="left", fontsize=20, weight="bold", color=INK)
    tags, m5 = [(now, "price now %.2f" % now, INK)], chart.measures(M, 5)
    lo, hi = min(b[3] for b in M), max(b[2] for b in M)
    for r in held:
        f = fill.get(r["n"], r)
        lo, hi = min(lo, f["take"], f["stop"]), max(hi, f["take"], f["stop"])
        tags += [(f["stop"], "STOP LOSS %.2f" % f["stop"], RED), (f["take"], "TAKE PROFIT %.2f" % f["take"], GREEN), (f.get("fill", r["price"]), "%s in at %.2f" % ("BOUGHT" if r["side"] == "up" else "SHORT", f.get("fill", r["price"])), BLUE)]
    pad = (hi - lo) * .06
    spot = candles(a, m5, 5, 0, own, tags, (lo - pad, hi + pad))
    for r in held:
        f, i = fill.get(r["n"], r), spot.get(eyes.minute(r) // 5, 0)
        end = len(m5["B"])
        for y, col in ((f["stop"], RED), (f["take"], GREEN), (f.get("fill", r["price"]), BLUE)):
            a.plot([i, end], [y, y], color=col, lw=1.8, ls="--", zorder=5)
        a.fill_between([i, end], f.get("fill", r["price"]), f["stop"], color=RED, alpha=.06, zorder=0)
        a.fill_between([i, end], f.get("fill", r["price"]), f["take"], color=GREEN, alpha=.06, zorder=0)
        a.plot(i, f.get("fill", r["price"]), marker="v" if r["side"] == "down" else "^", ms=15, color=BLUE, mec="white", mew=1.5, zorder=8)
    a.set_title("The whole day, 5 minute candles: its open trade" if held else "The whole day, 5 minute candles: no trade is open", loc="left", fontsize=13, color=INK)
    a.legend(loc="upper right", fontsize=10, frameon=False, ncol=4)
    m1, cut = chart.measures(M, 1), max(0, len(M) - 100)
    P = [p for s in plans for p in (s.r["go"], s.r["dead"])]
    low, high = min([b[3] for b in M[cut:]] + P), max([b[2] for b in M[cut:]] + P)
    near = {}
    for s in plans:
        up = s.r["side"] == "up"
        near.setdefault(s.r["go"], []).append(("PLAN %d: %s %.2f go %s" % (s.r["n"], "above" if up else "below", s.r["go"], "UP" if up else "DOWN"), GREEN if up else RED))
        z.plot([cut, len(M)], [s.r["go"]] * 2, color=GREEN if up else RED, lw=1.8, ls="--")
    candles(z, m1, 1, cut, own, [(now, "price now %.2f" % now, INK)] + [(p, *v[0]) for p, v in near.items()], (low - (high - low) * .1, high + (high - low) * .1), ("e9", "e21"))
    z.set_title("Closer: the last 100 minutes, 1 minute candles, with its lines and its next plans", loc="left", fontsize=13, color=INK)
    # ---- its own words
    w.axis("off")
    w.set(xlim=(0, 1), ylim=(0, 1))
    y = [1.0]

    def words(head, text, col=INK, most=9):
        w.text(.03, y[0], head, fontsize=12.5, weight="bold", color=col, va="top")
        y[0] -= .023
        R = textwrap.wrap(text, 68)
        for x in R[:most - 1] + ([R[most - 1] + (" ..." if len(R) > most else "")] if len(R) >= most else []):
            w.text(.03, y[0], x, fontsize=11, color="#30363d", va="top")
            y[0] -= .0188
        y[0] -= .014
    mk = eyes.today("markets", sym)
    if mk:
        words("1. The market is going: %s  (said at %s)" % (mk[-1]["kind"].upper(), eyes.clock(eyes.minute(mk[-1]))), "Because: " + "; ".join(SAYS[mk[-1]["kind"]].get(x, eyes.FACTS[x]) for x in mk[-1]["two"]) + ". " + mk[-1]["why"], INK, 7)
    else:
        words("1. The type of market", "NOT IN THE RECORD: it has not said today what type of market it is.", RED)
    R = [r for r in eyes.today("lessons") if r.get("round")]
    if R:
        words("The three charts, in its last round (%s)" % eyes.clock(eyes.minute(R[-1])), R[-1]["round"]["CHARTS"], INK, 6)
    if own:
        words("2. Its lines (pink)", "; ".join("%s at %.2f, %d touches" % ({"falling": "falling trend line", "rising": "rising trend line"}.get(r["kind"], r["kind"]), eyes.at(r, eyes.fives(M)[-1][0]), eyes.touches(r, eyes.fives(M))) for r in own) + "." + "".join(" The %s line of %s is gone: a candle closed beyond it." % (x["kind"], eyes.clock(eyes.minute(x))) for x in eyes.today("lines", sym) if x["kind"] in ("falling", "rising") and x["n"] not in {o["n"] for o in own}))
    else:
        words("2. Its lines", "NONE holds right now. " + ((eyes.today("lines", sym) or [{}])[-1].get("why") or ""), RED)
    for r in held:
        words("3. Its open trade: %s since %s" % ("BOUGHT" if r["side"] == "up" else "SHORT", eyes.clock(eyes.minute(r))), r["why"], BLUE, 8)
        for x in eyes.today("lessons"):                    # a reason that it took back itself must not stand here as if it were true
            if x["text"].startswith("Correction") and 0 <= eyes.minute(x) - eyes.minute(r) <= 30:
                words("Its own correction at %s" % eyes.clock(eyes.minute(x)), x["text"], BLUE, 6)
    if not held:
        words("3. No trade is open", "%d closed today." % len([r for r in T_ if r["what"] == "out"]))
    for s in plans:
        words("4. Plan %d: go %s at %.2f, wrong at %.2f" % (s.r["n"], s.r["side"], s.r["go"], s.r["dead"]), "Stop %.2f%% away, take profit %.2f%% away. %s" % (s.r["stop"], s.r["take"], s.r["eye"]), GREEN if s.r["side"] == "up" else RED, 4)
    if not plans:
        words("4. No plan is waiting", "NOT IN THE RECORD: nothing is named for the next move.", RED)
    said = " ".join(str(r.get(k, "")) for f in ("calls", "changes", "markets", "shapes", "waits", "trades") for r in eyes.today(f) for k in ("why", "eye", "text")).lower()
    tools = dict(VWAP="vwap", averages="average", **{"Bollinger band": "band", "trend lines": "falling line", "support and resistance": "floor", "volume": "volume", "RSI": "rsi"})
    words("5. What it uses (words in its reasons today)", "; ".join("%s: %s" % (k, "%d times" % said.count(v) if v in said else "NOT USED") for k, v in tools.items()) + ".")
    q = eyes.today("waits", sym)
    if q:
        words("6. What it waits for (%s)" % eyes.clock(eyes.minute(q[-1])), q[-1]["text"], INK, 6)
    fig.savefig(path)
    plt.close(fig)
    print(path)


if __name__ == "__main__":
    show(sys.argv[1] if len(sys.argv) > 1 else os.path.join(record.FOLDER, "thinking.png"))
