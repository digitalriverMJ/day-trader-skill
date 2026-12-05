"""Replay check for the MIX-A minute watcher (trader-desk/desk_mix.py live_events). For sample days on
the research files, walk the session minute by minute: at each minute T the live events (only bars that
had closed by T) must equal the full-day rule's events dated T or earlier (member, entry or exit, time,
side). Any difference means the watcher would see the future or miss a signal.

    RESEARCH_DATA=... python3 compare_mix_live.py [n_random_days] [seed]
"""
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "trader-desk"))
sys.path.insert(0, HERE)
import compare_desk as cd  # noqa: E402
import compare_mix as cmx  # noqa: E402
import desk_index as di  # noqa: E402
import desk_mix as dm  # noqa: E402


def full_events(card, ctx):
    w = {m["id"]: m["weight"] for m in card["params"]["members"]}
    out = set()
    for mid in dm.INTRADAY:
        for tr in dm.FUNCS[mid](ctx, di):
            side = 1 if tr["size"] > 0 else -1
            out.add((mid, "enter", tr["entry_t"], side))
            if not tr["why_exit"].endswith("close"):
                out.add((mid, "exit", tr["exit_t"], side))
    return out, w


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 40
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    series = cd.load_series()
    series.others = {s: (lambda d, m=cmx.minute_map(s): m.get(d, [])) for s in dm.OTHER_SYMBOLS}
    card = cmx.card()
    mix = dm.MixData(series, di)
    rng = random.Random(seed)
    idx = sorted(rng.sample(range(80, len(series.days)), n))
    history, want = [], set(idx)
    checked = bad = events = 0
    for i, day in enumerate(series.days):
        bars = di.session_bars(series.minute_bars_for(day), day)
        if len(bars) < (150 if di.is_early_close(day) else 300):
            continue
        if i in want:
            d, prev_close, div, daily_prev = series.context(i, history)
            ctx = mix.context(d, bars, history, prev_close, div, daily_prev)
            full, _w = full_events(card, ctx)
            events += len(full)
            for b in bars[1:]:
                t = b["t"]
                live = {(e["member"], e["kind"], e["t"], e["side"]) for e in dm.live_events(card, ctx, di, t)}
                # a touch inside a minute (bracket legs, Card 46's band) is known when that minute closes
                expect = {e for e in full if e[2] + (60 if (e[0] in dm.BROKER_EXITS and e[1] == "exit") or
                                                     (e[0] == "card46" and e[1] == "enter") else 0) <= t}
                checked += 1
                if live != expect:
                    bad += 1
                    if bad <= 10:
                        print("MISMATCH %s at %s: live-only %s, full-only %s" % (
                            d, di.core.hm(t), sorted(live - expect)[:3], sorted(expect - live)[:3]))
        history.append(di.moves(bars))
        history = history[-30:]
    print("days %d, minutes checked %d, full-day events %d, minutes with a mismatch %d" % (n, checked, events, bad))


if __name__ == "__main__":
    main()
