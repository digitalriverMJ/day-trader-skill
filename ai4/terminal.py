"""The REPLAY terminal: an old day, shown as a trading screen (the owner, 30 Dec 2026). For watching only: it writes no record, AI4 is not given it,
and no mark comes from it. It cuts the day at the minute itself, before anything is drawn. The word REPLAY is part of the drawing, not of the caller's words."""
import chart
import eyes
import ground
import layer

BACK, PANEL, GOLD, WHITE, DIM, UP, DOWN = "#1b3a63", "#234a7c", "#f2b632", "#ffffff", "#b9cbe3", "#5fd3a6", "#ff8a80"
LOOK = {"support": UP, "resistance": DOWN, "rising line": UP, "falling line": DOWN}


def spread(want, gap, low, high):
    """The heights of the labels, in their own order, never closer than gap and never outside."""
    out = []
    for y in sorted(want):
        out.append(max(y, low, out[-1] + gap if out else low))
    top = high
    for i in range(len(out) - 1, -1, -1):
        out[i] = min(out[i], top)
        top = out[i] - gap
    return dict(zip(sorted(range(len(want)), key=lambda i: want[i]), out))


def screen(path, M, upto, day, plans=(), first=30, lines=None):
    """M: the candles of the day. upto: how many have happened. plans: the trades so far, as ground.py keeps them."""
    import live_chart as L
    plt, M = L.plt, list(M[:upto])                         # from here on the rest of the day does not exist
    lines = layer.prove(layer.of(M) if lines is None else lines, M, len(M))
    fig = plt.figure(figsize=(16, 10.4), dpi=100, facecolor=BACK)
    now, p, start = chart.local(M[-1]), M[-1][4], M[0][1]
    for y in (.945, 0):                                    # above and below, over the whole width
        fig.add_artist(plt.Rectangle((0, y), 1, .055, color=GOLD, transform=fig.transFigure, zorder=9))
        fig.text(.5, y + .026, "REPLAY      OLD DAY, NOT LIVE      REPLAY", ha="center", va="center", fontsize=25, weight="bold", color=BACK, zorder=10)
    fig.text(.025, .908, "%02d:%02d" % (now.hour, now.minute), fontsize=30, weight="bold", color=WHITE, va="center")
    fig.text(.115, .905, "REPLAY day %s   the clock of the old day" % day, fontsize=13, color=GOLD, va="center")
    fig.text(.70, .905, "%.2f   %+.2f%% since the open" % (p, (p / start - 1) * 100), fontsize=17, color=WHITE, va="center", ha="right")
    T = [dict(r, **ground.play(M, r, first), at=first + (r["step"] - 1) * ground.EVERY) for r in plans if first + (r["step"] - 1) * ground.EVERY <= upto]
    for box, size, last, name in (((.025, .525, .70, .32), 5, 78, "5 minutes, the day so far"), ((.025, .085, .335, .165), 3, 60, "3 minutes, last 3 hours"), ((.39, .085, .335, .165), 1, 90, "1 minute, last 90 minutes")):
        ax, big = fig.add_axes(box, facecolor=BACK), size == 5
        m = chart.measures(M, size)
        B, cut = m["B"], max(0, len(m["B"]) - last)
        X = range(cut, len(B))
        for i in X:
            _, o, h, lo, c, v = B[i]
            col = UP if c >= o else DOWN
            ax.plot([i, i], [lo, h], color=col, lw=1)
            ax.bar(i, max(abs(c - o), .004), bottom=min(o, c), color=col, width=.7)
        low, high = min(b[3] for b in B[cut:]), max(b[2] for b in B[cut:])
        edge, names = (high - low) * .22, {}
        Y = [i for i in X if m["band"][i]]
        ax.fill_between(Y, [m["band"][i][0] for i in Y], [m["band"][i][1] for i in Y], color="#9cc3f5", alpha=.16, zorder=0, label="Bollinger")
        for key, col, lab in (("vwap", GOLD, "VWAP"), ("e9", "#7fd6ff", "EMA 9"), ("e21", "#d9b3ff", "EMA 21")):
            Z = [i for i in X if i >= chart.WARM[key]]
            ax.plot(Z, [m[key][i] for i in Z], color=col, lw=1.4, label=lab, gid=key if big else None)
        where = lambda k: (k - 570) / size
        for text, m1, p1, m2, p2 in lines:
            r = (p2 - p1) / (m2 - m1) if m2 > m1 else 0
            a, b = max(where(m1), cut), len(B) - .5
            f = lambda x: p1 + r * (x * size + 570 - m1)
            if not low - (high - low) * .1 <= f(b) <= high + (high - low) * .1 or a >= b:
                continue
            ax.plot([a, b], [f(a), f(b)], color=LOOK.get(text, WHITE), lw=1.8 if text in LOOK else .9, ls="-" if text in LOOK else (0, (4, 4)), alpha=1 if text in LOOK else .7, zorder=4)
            spot = (round(a), round(f(a), 2))              # two lines that start at one point share one label
            names.setdefault(spot, []).append(text)
            if big and len(names[spot]) == 1:
                both = " = ".join(x[0] for x in lines if (round(max(where(x[1]), cut)), round(x[2], 2)) == spot)
                ax.text(a, f(a), " " + both, fontsize=9, color=LOOK.get(text, WHITE), va="bottom" if text not in ("support", "low so far", "floor of the first half hour", "rising line") else "top", zorder=6)
        for t in T[-1:]:
            if t["end"] in ("never broke", "flat at the end"):
                s, e = (1 if t["side"] == "up" else -1), t["go"] or M[t["at"]][1]
                W = [("GO", e, GOLD), ("STOP", e * (1 - s * t["stop"] / 100), DOWN), ("TAKE", e * (1 + s * t["take"] / 100), UP)]
                S_ = [chart.edge(q, low - edge * .7, high + edge * .7) for _, q, _ in W]      # the same rule in every panel
                H = spread([y_ + (q - y_) * 1e-6 for (y_, _), (_, q, _) in zip(S_, W)], (high - low + 2 * edge) * (.06 if big else .11), low - edge * .7, high + edge * .7)
                for k, (word, q, col) in enumerate(W):
                    if not S_[k][1]:
                        ax.plot([cut, len(B)], [q, q], color=col, lw=1.2, ls=":")
                    ax.text(len(B) + .4, H[k], "%s%s %.2f" % (word, S_[k][1], q), color=col, fontsize=9, va="center", weight="bold", gid="label")
        ax.text(.5, .5, "REPLAY", transform=ax.transAxes, fontsize=120 if big else 52, weight="bold", color=GOLD, alpha=.16, ha="center", va="center", zorder=1)
        ax.set_ylim(low - edge, high + edge)
        ax.set_xlim(cut - 1, max(len(B) + 9, 79) if big else len(B) + (17 if size == 1 else 12))
        end, room = len(B) - 1, {5: 5, 3: 7, 1: 8}[size]
        ticks = [i for i in X if chart.local(B[i]).minute % (30 if size > 1 else 15) == 0 and end - i >= room] + [end]
        ax.set_xticks(ticks, [chart.local(B[i]).strftime("%H:%M") for i in ticks[:-1]] + ["now %02d:%02d" % (now.hour, now.minute)], fontsize=8, color=DIM)
        ax.yaxis.tick_right(), ax.tick_params(colors=DIM, labelsize=8), ax.grid(alpha=.12, color=WHITE)
        [x.set_color("#4d73a6") for x in ax.spines.values()]
        ax.set_title(name, fontsize=11, color=WHITE, loc="left")
        if big:
            ax.legend(fontsize=9, loc="lower right", facecolor=BACK, labelcolor=WHITE, edgecolor="#4d73a6", ncols=4)
            usual = chart.usual(B)      # under the chart, on the same minutes: volume, RSI, MACD (the owner, 30 Dec 2026)
            ax.tick_params(labelbottom=False)
            for k, what in enumerate(("Volume", "RSI", "MACD")):
                a = fig.add_axes((.025, .452 - .073 * k, .70, .066), facecolor=BACK, sharex=ax)
                if k:
                    chart.under(a, m, X, what, True)
                else:
                    a.bar(X, [B[i][5] for i in X], color=[UP if B[i][4] >= B[i][1] else DOWN for i in X], width=.7), a.plot(X, usual[cut:], color=GOLD, lw=1.2, gid="usual"), a.set_yticks([])
                    a.text(.004, .92, "Volume, and its average of 20 candles", transform=a.transAxes, fontsize=8, color=WHITE, va="top", zorder=8)
                a.yaxis.tick_right(), a.tick_params(colors=DIM, labelsize=8, labelbottom=k == 2), a.grid(alpha=.12, color=WHITE)
                [x.set_color("#4d73a6") for x in a.spines.values()]
            x, y = chart.macd([b[4] for b in B])
            five = dict(m, macd=x[-1], sig=y[-1], vol=B[-1][5] / usual[-1], at=chart.local(B[-1]).strftime("%H:%M"))
    fig.add_artist(plt.Rectangle((.765, .085), .215, .785, color=PANEL, transform=fig.transFigure, zorder=0))
    y = .845

    def say(text, size=12, col=WHITE, gap=.031, weight="normal"):
        nonlocal y
        fig.text(.777, y, text, fontsize=size, color=col, va="center", weight=weight)
        y -= gap
    say("POSITION (replay)", 13, GOLD, .036, "bold")
    t = T[-1] if T else None
    if t and t["r"] is None and t["end"] == "never broke":
        say("Waiting: %s if it touches %.2f" % (t["side"], t["go"])), say("Dead at %.2f" % t["dead"], col=DIM)
    elif t and t["end"] == "flat at the end":
        s, e = (1 if t["side"] == "up" else -1), t["go"] or M[t["at"]][1]
        say("%s from %.2f" % ("Long" if s > 0 else "Short", e), 14), say("Stop %.2f    Take %.2f" % (e * (1 - s * t["stop"] / 100), e * (1 + s * t["take"] / 100)), col=DIM, gap=.04)
        say("%+.2f risks now" % t["r"], 20, UP if t["r"] >= 0 else DOWN, .045, "bold")
    else:
        say("Nothing open", 14)
    y -= .012
    say("TRADES OF THIS DAY", 13, GOLD, .036, "bold")
    done = [x for x in T if x["end"] not in ("flat at the end", "never broke")]
    for x in done[-5:]:
        say("%02d:%02d %s: %s%s" % (*divmod(570 + x["at"], 60), x["side"], x["end"], "" if x["r"] is None else ", %+.2f" % x["r"]), 11, DIM if x["r"] is None else UP if x["r"] > 0 else DOWN, .027)
    say("Closed so far: %+.2f risks" % sum(x["r"] or 0 for x in done), 12, WHITE, .04)
    say("INDICATORS", 13, GOLD, .036, "bold")
    for text in ("VWAP %.2f, price is %s it" % (five["vwap"][-1], "over" if p > five["vwap"][-1] else "under"), "EMA 9 %s, EMA 21 %s" % tuple("%.2f" % five[k][-1] if len(five["B"]) > chart.WARM[k] else "not known yet" for k in ("e9", "e21")), "RSI %s" % ("not known yet" if five["rsi"][-1] is None else "%.0f" % five["rsi"][-1]),
                 "MACD not known yet" if five["macd"] is None else "MACD %.3f, signal %.3f" % (five["macd"], five["sig"]), "Volume, candle of %s: %.2f of its average" % (five["at"], five["vol"])):
        say(text, 11, WHITE, .027)
    y -= .012
    say("LINES, FROM THE CANDLES SO FAR", 13, GOLD, .036, "bold")
    for text, _, _, _, q in lines:
        say("%s %.2f" % (text, q), 11, LOOK.get(text, DIM), .025)
    fig.savefig(path, facecolor=BACK)
    plt.close(fig)
    return path
