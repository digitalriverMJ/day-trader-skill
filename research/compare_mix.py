"""Check that the desk's shadow mix (trader-desk/desk_mix.py, card mix_cards/m-qqq-mix-a.json)
reproduces research batch 40's MIX-A, member by member and day by day, on the research files.

    RESEARCH_DATA=... python3 compare_mix.py [research.json]

research.json (optional) holds the research side already built: {"members": [{key, weight}],
"trades": {key: {iso: [[entry, exit, size]]}}, "mix_1c": {iso: return}}. Without it, pool_series.build()
rebuilds it (about two and a half minutes). The desk side runs with a fixed $100,000 account each day,
as the research engine does. Prints, per member, the days that match, the days only one side traded and
the largest price difference, then the mix's daily returns side by side."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "trader-desk"))
sys.path.insert(0, HERE)
import compare_desk as cd  # noqa: E402
import desk_core as core  # noqa: E402
import desk_index as di  # noqa: E402
import desk_mix as dm  # noqa: E402

KEYS = {"o1_cap25": "b24_R7c25", "f1_div15": "b22_F1-1.5", "card40": "b17_C40", "card46": "card46",
        "n3_big5": "b6_N3", "bd_mirror": "b39_BD~mirror", "card42": "b17_C42", "m2l": "b5_M2L"}


def research_side(path=None):
    if path:
        doc = json.load(open(path))
        return doc["trades"], doc["mix_1c"]
    import pool_series as ps
    import run_batch40 as b
    base = ps.build()
    days = ps.qqq_days()
    full = b.with_mirrors(base)
    w = {k: m["weight"] for k, m in zip(KEYS.values(), card()["params"]["members"])}
    trades = {k: {d.isoformat(): v for d, v in full[k]["trades"].items()} for k in KEYS.values()}
    return trades, dict(zip([d.isoformat() for d in days], b.mix(full, w, days, 0.01)))


def card():
    return core.read_json(os.path.join(os.path.dirname(HERE), "trader-desk", "mix_cards", "m-qqq-mix-a.json"))


def minute_map(sym):
    by = {}
    for y in range(2016, 2027):
        p = os.path.join(cd.ROOT, "qqq", "%s-1min-%d.json" % (sym, y))
        if os.path.exists(p):
            for b in json.load(open(p)):
                by.setdefault(core.ny_of_ts(b[0]).date(), []).append(
                    {"t": b[0], "o": b[1], "h": b[2], "l": b[3], "c": b[4], "v": b[5]})
    return by


def desk_side():
    series = cd.load_series()
    series.others = {s: (lambda d, m=minute_map(s): m.get(d, [])) for s in dm.OTHER_SYMBOLS}
    c = card()
    book = di.book_cfg({})
    mix = dm.MixData(series, di)
    out, history = {}, []
    for i, day in enumerate(series.days):
        bars = di.session_bars(series.minute_bars_for(day), day)
        if len(bars) < (150 if di.is_early_close(day) else 300):
            continue
        day, prev_close, div, daily_prev = series.context(i, history)
        out[day.isoformat()] = di.day_result(c, day, bars, history, prev_close, div, daily_prev, book, 100000.0,
                                             mix=mix)
        history.append(di.moves(bars))
        history = history[-30:]
    return out


def main():
    rtrades, rmix = research_side(sys.argv[1] if len(sys.argv) > 1 else None)
    desk = desk_side()
    weights = {m["id"]: m["weight"] for m in card()["params"]["members"]}
    print("member        both  same  only-desk  only-research  largest price gap  size gap")
    for mid, key in KEYS.items():
        w = weights[mid]
        mine = {}
        for iso, r in desk.items():
            ts = [t for t in r["trades"] if t["member"] == mid]
            if ts:
                mine[iso] = ts
        theirs = {iso: v for iso, v in rtrades[key].items() if iso in desk}
        both = sorted(set(mine) & set(theirs))
        same, gap, sgap = 0, 0.0, 0.0
        for iso in both:
            a, b = mine[iso], theirs[iso]
            if len(a) == len(b):
                g = max(max(abs(x["entry"] - y[0]), abs(x["exit"] - y[1])) for x, y in zip(a, b))
                s = max(abs(x["size"] - y[2] * w) for x, y in zip(a, b))
                gap, sgap = max(gap, g), max(sgap, s)
                same += g < 1e-6 and s < 1e-6
        od, orr = sorted(set(mine) - set(theirs)), sorted(set(theirs) - set(mine))
        print("%-12s %5d %5d %10d %14d %18.4f %9.6f" % (mid, len(both), same, len(od), len(orr), gap, sgap))
        if od[:3] or orr[:3]:
            print("     first only-desk %s; first only-research %s" % (od[:3], orr[:3]))
    days = sorted(set(desk) & set(rmix))
    diffs = [abs(desk[d]["ret"] - rmix[d]) for d in days]
    tot_d = tot_r = 1.0
    for d in days:
        tot_d *= 1 + desk[d]["ret"]
        tot_r *= 1 + rmix[d]
    print("\nmix daily returns on %d common days: largest gap %.6f%%, days off by > 0.001%%: %d" % (
        len(days), max(diffs) * 100, sum(1 for x in diffs if x > 1e-5)))
    print("compounded: desk %+.2f%%, research %+.2f%%" % ((tot_d - 1) * 100, (tot_r - 1) * 100))
    post = [d for d in days if d >= "2023-01-01"]
    a = [desk[d]["ret"] for d in post]
    b = [rmix[d] for d in post]
    print("2023+: desk t %.2f, research t %.2f (%d days)" % (di.stats(a, post)["t"], di.stats(b, post)["t"], len(post)))


if __name__ == "__main__":
    main()
