"""Batch 96b: options walls on Card 2 trades (card research/cards/opt-walls-v1.json, amendment 2, commit ac8b129).

Jose, 12 Dec 2026: "Back test it on card 2". Research only. Uses the cached chains from batch 96.
Usage: python3 -I research/run_batch96b.py   Output: trader/research/batch96b_out.txt (outside git).
"""
import datetime as dt
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_batch96 as b96  # noqa: E402


def card2_full(days):
    import desk_data as ddata
    import desk_index as di
    import run_batch95 as b95
    import json
    rows = json.load(open(os.path.join(os.environ["RESEARCH_DATA"], "qqq", "QQQ-daily.json")))
    daily = ddata.with_dividends({r[0]: {"o": r[1], "h": r[2], "l": r[3], "c": r[4], "adj_c": r[6]} for r in rows})
    last = dt.date.fromisoformat(max(daily))
    dl = [d for d in sorted(days) if b96.START - dt.timedelta(days=120) <= d <= last]
    series = di.Series(dl, lambda d: days[d], daily)
    series.others = {}
    card = b95.core.read_json(os.path.join(b96.REPO, "trader-desk", "index_cards/i2-noise-band-qqq.json"))
    book = di.book_cfg({})
    out, history = [], []
    for i, day in enumerate(series.days):
        bars = di.session_bars(series.minute_bars_for(day), day)
        if len(bars) < (150 if di.is_early_close(day) else 300):
            continue
        day, prev_close, div, daily_prev = series.context(i, history)
        res = di.day_result(card, day, bars, history, prev_close, div, daily_prev, book, b96.EQ)
        for t in res["trades"]:
            if day >= b96.START:
                out.append((day, t, t["ret"] * b96.EQ))
        history.append(di.moves(bars))
        history = history[-30:]
    trend = b95.Trend(days)
    f1 = [x for x in out if b95.kept(trend.get(x[0], x[1]["entry_t"])[0], x[1]["side"])]
    return out, f1


def avg(xs):
    return sum(xs) / len(xs) if xs else 0.0


def line(lbl, rows):
    v = [r[2] for r in rows]
    h1 = [r[2] for r in rows if b96.first(r[0])]
    h2 = [r[2] for r in rows if not b96.first(r[0])]
    w = sum(1 for x in v if x > 0)
    print("  %-30s n %4d win %5.1f%% total $%+8.0f avg $%+7.2f t %+5.2f | H1 n %3d avg $%+7.2f | H2 n %3d avg $%+7.2f"
          % (lbl, len(v), 100.0 * w / len(v) if v else 0, sum(v), avg(v), b96.tstat(v), len(h1), avg(h1), len(h2),
             avg(h2)))
    return avg(h1), avg(h2), sum(v), avg(v)


def gate_filter(name, base, keep, drop):
    bh1, bh2, _, _ = line("Card 2 (F1), all", base)
    kh1, kh2, _, _ = line(name + " kept", keep)
    _, _, dtot, _ = line(name + " dropped", drop)
    ok = keep and kh1 > bh1 and kh2 > bh2 and drop and dtot < 0
    print("  gate %s: H1 %+.2f vs %+.2f, H2 %+.2f vs %+.2f, dropped net $%+.0f -> %s\n" % (
        name, kh1, bh1, kh2, bh2, dtot, "PASS" if ok else "FAIL"))


def main():
    days = b96.minute_days()
    chains = {}
    for d in sorted(days):
        if b96.START <= d <= b96.END:
            c = b96.load_chain(d)
            if c and c["rows"]:
                chains[d] = c
    allv1, f1 = card2_full(days)
    W = {}
    for d in chains:
        w = b96.walls(chains[d], days[d][0]["o"])
        if w:
            W[d] = (w[0], w[1])
    base = [x for x in f1 if x[0] in W]
    print("Batch 96b: options walls on Card 2 (F1) trades, QQQ from %s; H1 = first period, H2 = second (%d trades on %d days with walls; %d Card 2"
          " F1 trades in all)\n" % (b96.START, len(base), len(set(x[0] for x in base)), len(f1)))

    keep, drop = [], []
    for x in base:
        pw, cw = W[x[0]]
        e, s = x[1]["entry"], x[1]["side"]
        near = (s > 0 and 0 <= (cw - e) / e < 0.0025) or (s < 0 and 0 <= (e - pw) / e < 0.0025)
        (drop if near else keep).append(x)
    print("W-F room filter (skip entries within 0.25% of the wall in their way)")
    gate_filter("W-F", base, keep, drop)

    keep, drop = [], []
    for x in base:
        pw, cw = W[x[0]]
        e, s = x[1]["entry"], x[1]["side"]
        ((keep if ((s > 0 and e > cw) or (s < 0 and e < pw)) else drop)).append(x)
    print("W-B breakout only (longs above the call wall, shorts below the put wall)")
    gate_filter("W-B", base, keep, drop)

    print("W-T wall target (take profit at the wall in the trade's way)")
    newrows, hits = [], 0
    for x in base:
        d, t, pnl = x
        pw, cw = W[d]
        s, e = t["side"], t["entry"]
        wall = cw if s > 0 else pw
        new = pnl
        if (s > 0 and wall > e) or (s < 0 and wall < e):
            for y in days[d]:
                if y["t"] < t["entry_t"] or y["t"] >= t["exit_t"]:
                    continue
                if s > 0 and y["h"] >= wall:
                    px = max(y["o"], wall)
                elif s < 0 and y["l"] <= wall:
                    px = min(y["o"], wall)
                else:
                    continue
                new = pnl + s * (px - t["exit"]) * (b96.EQ / e)
                hits += 1
                break
        newrows.append((d, t, new))
    bh1, bh2, btot, bavg = line("Card 2 (F1), as is", base)
    nh1, nh2, ntot, navg = line("Card 2 (F1) + wall target", newrows)
    print("  wall reached in %d of %d trades" % (hits, len(base)))
    print("  gate W-T: H1 %+.2f vs %+.2f, H2 %+.2f vs %+.2f, total $%+.0f vs $%+.0f -> %s\n" % (
        nh1, bh1, nh2, bh2, ntot, btot, "PASS" if (nh1 > bh1 and nh2 > bh2 and ntot > btot) else "FAIL"))

    print("G-v1 (information): Card 2 WITHOUT F1, split by same-day gamma")
    neg = {}
    for d in chains:
        g, n = b96.same_day_gex(d, chains[d])
        if n >= 10:
            neg[d] = g < 0
    rows = [(x[0], x[1]["entry_t"], x[1]["side"], x[2]) for x in allv1 if x[0] in neg]
    b96.gate_split("Card 2 v1 (no F1)", rows, neg)


if __name__ == "__main__":
    main()
