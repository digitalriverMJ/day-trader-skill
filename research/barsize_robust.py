"""Bar-size robustness check of the lines on paper (Jose, 5 Dec 2026: "yes 1 and 2"). Information only:
no card, rule or desk file changes, and no verdict on any card comes from this run.

Question: the desk scores every rule on 1-minute bars. Would a trader watching 2-, 3- or 5-minute bars
get about the same result? The desk's own index book (trader-desk/desk_index.py and desk_mix.py) is run
unchanged on N-minute bars built from the 1-minute files:
  - the 09:30 minute stays its own bar (the day's official open), then clock-aligned N-minute bars
    (09:31-09:34, 09:35-09:39, ... for N=5); open = first minute's open, high/low = max/min, close = last
    minute's close, volume = sum; each bar is stamped with its LAST minute, so "the minute that closes at
    10:00" is the bar ending 09:59 and the next bar's open is the 10:00 open, as on 1-minute bars;
  - only the full-day bar-count thresholds (300 / 150 one-minute bars) are scaled to N-minute bars, in a
    copy of the two modules loaded in memory; the files on disk are not touched.
What changes on coarser bars: stops and targets are seen once a bar (a bar touching both counts as the
stop), trailing stops move once a bar, band touches are seen at the bar, a check whose minute is not a
bar end cannot be made (the :15/:45 control on 2-minute bars), and the 15:59 close becomes the close of
the last full bar before 15:59.

    RESEARCH_DATA=... python3 barsize_robust.py N [card_id ...]     (N = 1 runs the same path unchanged)
Numbers print to the screen only; they stay out of git.
"""
import math
import os
import sys
import types

HERE = os.path.dirname(os.path.abspath(__file__))
DESK = os.path.join(os.path.dirname(HERE), "trader-desk")
sys.path.insert(0, DESK)
sys.path.insert(0, HERE)
import desk_core as core  # noqa: E402

N = int(sys.argv[1]) if len(sys.argv) > 1 else 1

FULL_DAY = {
    "desk_index.py": [("(150 if is_early_close(day) else 300)", "(_MIN_EARLY if is_early_close(day) else _MIN_FULL)"),
                      ("(150 if is_early_close(d) else 300)", "(_MIN_EARLY if is_early_close(d) else _MIN_FULL)")],
    "desk_mix.py": [("150 if self.dix.is_early_close(day) else 300", "_MIN_EARLY if self.dix.is_early_close(day) else _MIN_FULL"),
                    ("(150 if early else 300)", "(_MIN_EARLY if early else _MIN_FULL)")],
}


def load_patched(name):
    path = os.path.join(DESK, name)
    src = open(path).read()
    for old, new in FULL_DAY[name]:
        if src.count(old) < 1:
            raise SystemExit("barsize_robust: %r not found in %s (desk code changed?)" % (old, name))
        src = src.replace(old, new)
    mod = types.ModuleType(name[:-3])
    mod.__file__ = path
    mod._MIN_FULL, mod._MIN_EARLY = 300 // N, 150 // N
    sys.modules[name[:-3]] = mod
    exec(compile(src, path, "exec"), mod.__dict__)
    return mod


def aggregate(bars, day, n):
    """1-minute session bars (dicts, sorted) -> the 09:30 bar alone, then clock-aligned n-minute bars."""
    if n <= 1 or not bars:
        return bars
    t930 = core.ts_at(day, "09:30")
    groups, order = {}, []
    for b in bars:
        k = (b["t"] - t930) // 60
        g = -1 if k <= 0 else k // n
        if g not in groups:
            groups[g] = []
            order.append(g)
        groups[g].append(b)
    out = []
    for g in order:
        bs = groups[g]
        out.append({"t": bs[-1]["t"], "o": bs[0]["o"], "h": max(x["h"] for x in bs), "l": min(x["l"] for x in bs),
                    "c": bs[-1]["c"], "v": sum(x["v"] for x in bs)})
    return out


dm = load_patched("desk_mix.py")
di = load_patched("desk_index.py")
_orig_session = di.session_bars
di.session_bars = lambda bars, day: aggregate(_orig_session(bars, day), day, N)

import compare_desk as cd  # noqa: E402
import compare_mix as cmx  # noqa: E402

assert cd.di is di and cmx.dm is dm


def stats(rets, dates, since=None):
    xs = [r for r, d in zip(rets, dates) if since is None or str(d) >= since]
    if not xs:
        return 0, 0.0, 0.0, 0.0
    m = sum(xs) / len(xs)
    sd = math.sqrt(sum((x - m) ** 2 for x in xs) / max(1, len(xs) - 1)) or 1e-12
    tot = 1.0
    for x in xs:
        tot *= 1 + x
    return len(xs), tot - 1, m / (sd / math.sqrt(len(xs))), sum(1 for x in xs if x != 0)


def main():
    want = sys.argv[2:]
    cards = [c for c in di.load_cards() if not want or c["id"] in want]
    series = cd.load_series()
    others = {s: (lambda d, mm=cmx.minute_map(s): mm.get(d, [])) for s in dm.OTHER_SYMBOLS} \
        if any(c["family"] == "mix" for c in cards) else {}
    s = di.Series(series.days, series.minute_bars_for, series.daily, others=others)
    s.others = others
    res, _st = di.run_days(cards, s, di.book_cfg({}))
    print("bar size %d minute(s)" % N)
    for c in cards:
        r, d = res[c["id"]]
        n, tot, t, act = stats(r, d)
        n2, tot2, t2, _ = stats(r, d, "2023-01-01")
        print("  %-36s days %4d  days with a trade %4d  total %+8.1f%%  t %+5.2f | 2023+ %+7.1f%% t %+5.2f"
              % (c["id"], n, act, tot * 100, t, tot2 * 100, t2), flush=True)


if __name__ == "__main__":
    main()
