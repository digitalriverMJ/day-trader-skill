"""Batch 95: the trend permission filter (card research/cards/filter-trend-v1.json) on every QQQ trading card.
Jose, 11 Dec 2026 after the close: on a down market, short more than buy; test "no longs in a downtrend" on
every card. Research only. THE FILTER CARD (and the two new cards it also covers) WAS WRITTEN AND COMMITTED
(commit db1c082; F4 added in commit a0594f1 and F5, F6 in commit e2acbd6, each before any filter result
was seen) BEFORE THIS SCRIPT WAS FIRST RUN. Nothing here changes a card or a running line; no orders,
no broker calls.

THE FILTER (exactly the card). At a trade's ENTRY time E (the start of the minute in which the entry fills)
only data available then is used: the regular-session 1-minute bars that have CLOSED (bar start + 60 s <= E).
  F1  30-minute bars 09:30, 10:00, ... built from those 1-minute bars. The last two COMPLETED 30-minute bars
      (start + 30 min <= E): DOWN if the later bar's high < the earlier bar's high AND its low < the earlier
      low; UP if both higher; else NEUTRAL. Entries before 10:30 are never blocked.
  F2  DOWN if the last completed 1-minute close < session VWAP (typical price (h + l + c) / 3 x volume, through
      that bar) AND the 5-minute EMA50 (alpha 2/51 on regular-session 5-minute closes, bars 09:30 + 5k,
      carried across days from the first 5-minute bar of 2016) of the last 5-minute bar completed by E is
      below its value 6 five-minute bars earlier. UP is the mirror. Else NEUTRAL. No completed 1-minute bar
      today (an entry at 09:30) = NEUTRAL (no session VWAP yet).
  F3  DOWN if the last completed 1-minute close < yesterday's regular-session close (the close of yesterday's
      last regular-session 1-minute bar, 13:00 on early closes); UP if above. An entry before 09:31 uses
      today's first 1-minute open instead.
  F4  opening direction: the first half-hour return, yesterday's regular-session close to the close of the
      09:59 1-minute bar (the last bar before 10:00 if 09:59 is missing). DOWN if negative, UP if positive,
      fixed for the rest of the day. Entries before 10:00 are never blocked.
  F5  week direction: DOWN if yesterday's regular-session close < the close 5 sessions before it, UP if above;
      fixed all day. F6 month direction: the same with 21 sessions. (Sessions = every day with regular-session
      bars in the filter data, early closes included.) F5 and F6 are for comparison with the day filters.
  A long is DROPPED when the filter says DOWN; a short is DROPPED when it says UP. Exits unchanged; a dropped
  trade is not replaced. Filter data: QQQ 1-minute SIP files plus the 3-10 Dec 2026 extension (as batch 88).
  The TQQQ lines are filtered on QQQ (their signal symbol) at the same minute.

CARDS AND THE TRADE GENERATOR REUSED FOR EACH (unfiltered numbers are printed next to the card's own
earlier batch, read from its output file at run time, as a check):
  desk route (trader-desk/desk_index.py day_result, as research/compare_desk.py and compare_mix.py run it;
  research files 2016-01-04..2026-12-02, a fixed $100,000 account, trade $ = its return x $100,000, desk
  costs 1 cent a side + $0.0035 a share, min $0.35):
    i2-noise-band-qqq (Card 2), i2c-noise-band-qqq-control, v-qqq-mauricio-v1, v-qqq-o1 (index_cards/,
    variant_cards/), i46-narrow-range-orb-qqq and i46c-narrow-range-orb-qqq-reentry (1% risk, at most 4x),
    m-qqq-mix-a (mix_cards/; each member at its own size x $100,000 on its own line, the mix with the frozen
    weights on the mix line).
  batch 88/90/92 route (research/run_batch88.py, run_batch89.py, run_batch90.py, run_batch92.py; QQQ
  2016-01-04..2026-12-10, early closes not traded, int(notional / entry) shares, 1 cent + commission):
    v-qqq-card2-mp and v-qqq-o1-mp as they run from 11 Dec (exit_live: $200 risk and trail, batch 92
    C2-MP-200 / O1-MP-200, $100,000 a trade); v-tqqq-card2-mp and v-tqqq-o1-mp as they run ($100 risk and
    trail, batch 90 C2-MP-T100 / O1-MP-T100, TQQQ 2024-12-03..2026-12-10, $33,333 a trade).
    Batch 88's C2 and O1 are rerun as an engine check only.
  research route:
    v-qqq-vc-lag1 (research/vc_shadow.py rule = run_batch76.run with lag 1 as run_batch78.py; 1x $100,000).
    v-qqq-m-retest (run_batch66.collect: E4, stop "retest", 5-minute, drop 0.20%, filter A, as run_batch66b.py
    chose and m_shadow_watch.py watches; 1x $100,000).
    v-qqq-jb1-bb (research/jb1_bb.py; JB-1x has identical rules) = run_batch85 "JB1" (2R target) and
    v-qqq-jb2-bb (research/jb2_bb.py) = run_batch87 "JB2": their run_day copied here only to keep the entry
    minute and checked against the originals day by day; 74 shares, 1 cent a side, no commission (batch 85).
    v-qqq-bb-bounce = run_batch93 day_trade variant A (mid-band target), copied to keep the entry minute and
    checked day by day; batch 93 costs.
    v-qqq-m-touch-short = research/m_touch_realtime_check.py "realtime" (the card is OFF PAPER because the
    quick look had a look-ahead; the real-time version is the faithful one), copied to keep the entry minute,
    checked against the original script's own output.
    v-qqq-j2g-bounce and v-qqq-reject-short = research/run_batch94.py variant A (2016-01-04..2026-12-10).

REPORT per card: unfiltered and F1..F6 kept trades and the dropped trades; also, for each filter, the
unfiltered trades in buckets: longs when it said UP / DOWN / NEUTRAL, shorts when DOWN / UP / NEUTRAL: trades, win %, total $, avg $
per trade, per-trade t = mean / (sample sd / sqrt(n)); all years, 2016-2021 and 2022-2026 (the TQQQ lines:
their own two years split at 2025-12-02). GATE (the filter card): a filter helps a card only if the filtered
average per trade beats the unfiltered average in BOTH halves AND the dropped trades are net negative.
Even then: a new card version, pre-registered, then paper. Never edit a running card.
Usage: python3 -I research/run_batch95.py > trader/research/batch95_out.txt
"""
import bisect
import datetime as dt
import glob
import json
import math
import os
import statistics as st
import subprocess
import sys

SCRATCH = "/tmp/claude-0/-home-user-day-trader-skill/05541b74-e0c0-560d-8eac-ecdef0010b25/scratchpad"
os.environ.setdefault("RESEARCH_DATA", os.path.join(SCRATCH, "nas"))
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(REPO, "trader-desk"))
sys.path.insert(0, HERE)
import desk_core as core  # noqa: E402
import desk_data as ddata  # noqa: E402
import desk_index as di  # noqa: E402
import desk_mix as dm  # noqa: E402
import index_engine as ie  # noqa: E402
import run_batch66 as b66  # noqa: E402
import run_batch76 as b76  # noqa: E402
import run_batch85 as b85  # noqa: E402
import run_batch87 as b87  # noqa: E402
import run_batch88 as b88  # noqa: E402
import run_batch89 as b89  # noqa: E402
import run_batch90 as b90  # noqa: E402
import run_batch92 as b92  # noqa: E402
import run_batch93 as b93  # noqa: E402
import run_batch94 as b94  # noqa: E402

ROOT = os.environ["RESEARCH_DATA"]
QDIR = os.path.join(ROOT, "qqq")
OUTS = os.path.join(REPO, "trader", "research")
EQ = 100000.0
SPLIT_TQ = dt.date(2025, 12, 2)


def ts_min(d, m):
    return core.ts_at(d, "%02d:%02d" % (m // 60, m % 60))


def ref(path, *pats, n=1):
    """Print the first n lines of an earlier output that contain all of pats (reference for the check)."""
    if not os.path.exists(path):
        print("   reference: %s not found" % path)
        return
    k = 0
    for line in open(path):
        if all(p in line for p in pats):
            print("   reference (%s): %s" % (os.path.basename(path), line.rstrip()))
            k += 1
            if k >= n:
                return
    if not k:
        print("   reference: no line with %s in %s" % (pats, os.path.basename(path)))


# ---------------------------------------------------------------- the filter

class Trend(object):
    def __init__(self, days):
        """days: {date: [bar dicts with t, m, o, h, l, c, v]} (run_batch88.load)."""
        self.D = {}
        self.ema_end, self.ema = [], []
        e, prevc = None, None
        closes = []
        for d in sorted(days):
            end = 780 if di.is_early_close(d) else 960
            b = [x for x in days[d] if 570 <= x["m"] < end]
            if not b:
                continue
            ts, cl, vw, b30 = [], [], [], {}
            pv = vv = 0.0
            for x in b:
                ts.append(x["t"])
                cl.append(x["c"])
                pv += (x["h"] + x["l"] + x["c"]) / 3.0 * x["v"]
                vv += x["v"]
                vw.append(pv / vv if vv else x["c"])
                k = (x["m"] - 570) // 30
                h, lo = b30.get(k, (-1e18, 1e18))
                b30[k] = (max(h, x["h"]), min(lo, x["l"]))
            t930 = ts_min(d, 570)
            g = {}
            for x in b:
                g[(x["m"] - 570) // 5] = x            # the bucket's last minute gives the close
            for k in sorted(g):
                c = g[k]["c"]
                e = c if e is None else e + 2.0 / 51 * (c - e)
                self.ema_end.append(t930 + 300 * k + 300)
                self.ema.append(e)
            early = [x["c"] for x in b if x["m"] <= 599]
            self.D[d] = {"ts": ts, "c": cl, "vw": vw, "b30": b30, "o0": b[0]["o"], "t930": t930, "pc": prevc,
                         "c959": early[-1] if early else None,
                         "wk": closes[-6] if len(closes) >= 6 else None,
                         "mo": closes[-22] if len(closes) >= 22 else None}
            prevc = b[-1]["c"]
            closes.append(prevc)

    def get(self, d, E):
        D = self.D.get(d)
        if D is None:
            return (0, 0, 0, 0, 0, 0)
        em = (E - D["t930"]) // 60 + 570
        f1 = 0
        if em >= 630:
            c = (em - 570) // 30
            a, b = D["b30"].get(c - 2), D["b30"].get(c - 1)
            if a and b:
                f1 = -1 if (b[0] < a[0] and b[1] < a[1]) else (1 if (b[0] > a[0] and b[1] > a[1]) else 0)
        n = bisect.bisect_right(D["ts"], E - 60)
        f2 = 0
        if n:
            c, v = D["c"][n - 1], D["vw"][n - 1]
            k = bisect.bisect_right(self.ema_end, E) - 1
            if k >= 6:
                fall, rise = self.ema[k] < self.ema[k - 6], self.ema[k] > self.ema[k - 6]
                f2 = -1 if (c < v and fall) else (1 if (c > v and rise) else 0)
        f3 = 0
        if D["pc"] is not None:
            px = D["c"][n - 1] if n else D["o0"]
            f3 = -1 if px < D["pc"] else (1 if px > D["pc"] else 0)
        f4 = 0
        if em >= 600 and D["pc"] is not None and D["c959"] is not None:
            f4 = -1 if D["c959"] < D["pc"] else (1 if D["c959"] > D["pc"] else 0)
        f5 = f6 = 0
        if D["pc"] is not None:
            if D["wk"] is not None:
                f5 = -1 if D["pc"] < D["wk"] else (1 if D["pc"] > D["wk"] else 0)
            if D["mo"] is not None:
                f6 = -1 if D["pc"] < D["mo"] else (1 if D["pc"] > D["mo"] else 0)
        return (f1, f2, f3, f4, f5, f6)


def kept(f, side):
    return not ((side > 0 and f == -1) or (side < 0 and f == 1))


# ---------------------------------------------------------------- statistics and report

def stats(xs):
    n = len(xs)
    if not n:
        return {"n": 0, "win": 0.0, "total": 0.0, "avg": 0.0, "t": 0.0}
    a = sum(xs) / n
    sd = st.stdev(xs) if n > 1 else 0.0
    return {"n": n, "win": 100.0 * sum(1 for x in xs if x > 0) / n, "total": sum(xs), "avg": a,
            "t": a / (sd / n ** 0.5) if sd else 0.0}


def f_all(s):
    return "n %5d win %5.1f%% total $%+10.0f avg $%+8.2f t %+5.2f" % (s["n"], s["win"], s["total"], s["avg"], s["t"])


def f_half(s):
    return "n %5d avg $%+8.2f total $%+9.0f t %+5.2f" % (s["n"], s["avg"], s["total"], s["t"])


SUMMARY = []
FILTERS = ("F1", "F2", "F3", "F4", "F5", "F6")


def report(cid, rows, trend, h1=None, note=""):
    """rows: [(date, entry_ts, side, dollars)]. h1(date) -> True for the first half."""
    h1 = h1 or (lambda d: d.year <= 2021)
    lab = ("2016-2021", "2022-2026") if h1(dt.date(2021, 6, 1)) and not h1(dt.date(2022, 6, 1)) else \
        ("first half", "second half")
    F = [(r, trend.get(r[0], r[1])) for r in rows]
    nl = sum(1 for r in rows if r[2] > 0)
    print("   %d trades (%d long, %d short)%s" % (len(rows), nl, len(rows) - nl, note))
    print("   %-13s %-66s | %-10s %-41s | %s" % ("", "all years", "", lab[0], lab[1]))

    def line(tag, sel):
        a = stats([r[3] for r in sel])
        x = stats([r[3] for r in sel if h1(r[0])])
        y = stats([r[3] for r in sel if not h1(r[0])])
        print("   %-13s %s | %s | %s" % (tag, f_all(a), f_half(x), f_half(y)))
        return a, x, y

    base = line("none", rows)
    out = {"card": cid, "n": base[0]["n"], "base": base, "f": {}}
    for k, name in enumerate(FILTERS):
        keep = [r for r, f in F if kept(f[k], r[2])]
        drop = [r for r, f in F if not kept(f[k], r[2])]
        fk = line(name + " kept", keep)
        fd = line(name + " dropped", drop)
        ok = (fk[1]["n"] > 0 and fk[2]["n"] > 0 and fk[1]["avg"] > base[1]["avg"] and fk[2]["avg"] > base[2]["avg"]
              and fd[0]["n"] > 0 and fd[0]["total"] < 0)
        print("   %s gate: avg %s %+.2f vs %+.2f, %s %+.2f vs %+.2f, dropped net $%+.0f -> %s" % (
            name, lab[0], fk[1]["avg"], base[1]["avg"], lab[1], fk[2]["avg"], base[2]["avg"], fd[0]["total"],
            "PASS" if ok else "FAIL"))
        out["f"][name] = (fk, fd, ok)
        for side, sname, order in ((1, "long", (1, -1, 0)), (-1, "short", (-1, 1, 0))):
            for fv in order:
                sel = [r for r, f in F if r[2] == side and f[k] == fv]
                line("  %s %s" % (sname, {1: "UP", -1: "DOWN", 0: "NEUT"}[fv]), sel)
    SUMMARY.append(out)
    print()


def summary_table():
    print("SUMMARY (per-trade $, all years; gate = filter card's rule)")
    print("%-34s %6s %9s %6s | %-4s %6s %9s %6s %9s %9s %10s | %s" % (
        "card", "n", "avg", "t", "best", "n", "avg", "t", "avg H1", "avg H2", "dropped $", "gates " + " ".join(FILTERS)))
    for o in SUMMARY:
        b = o["base"]
        best = max(FILTERS, key=lambda k: (o["f"][k][2], o["f"][k][0][0]["avg"]))
        fk, fd, ok = o["f"][best]
        print("%-34s %6d %+9.2f %+6.2f | %-4s %6d %+9.2f %+6.2f %+9.2f %+9.2f %+10.0f | %s" % (
            o["card"][:34], b[0]["n"], b[0]["avg"], b[0]["t"], best, fk[0]["n"], fk[0]["avg"], fk[0]["t"],
            fk[1]["avg"], fk[2]["avg"], fd[0]["total"],
            " ".join("PASS" if o["f"][k][2] else "fail" for k in FILTERS)))
        print("%-34s unfiltered avg H1 %+.2f H2 %+.2f" % ("", b[1]["avg"], b[2]["avg"]))


def check_line(label, rows, daily_all=None):
    """Unfiltered check: trades, total $, and when daily_all (list of (date, return)) is given, the compounded
    total and t of the daily returns (all sessions and traded sessions), as the earlier research printed."""
    s = stats([r[3] for r in rows])
    msg = "   check %s: trades %d, total $%+.0f" % (label, s["n"], s["total"])
    if daily_all:
        rets = [x for _, x in daily_all]
        sa = ie.stats(rets, [d for d, _ in daily_all])
        tr = [x for _, x in daily_all if x != 0.0]
        m = sum(tr) / len(tr)
        sd = math.sqrt(sum((x - m) ** 2 for x in tr) / (len(tr) - 1))
        msg += ", compounded %+.1f%%, t all sessions %.2f, t traded days %.2f (%d days)" % (
            sa["total_pct"], sa["t"], m / (sd / math.sqrt(len(tr))), len(tr))
    print(msg)


# ---------------------------------------------------------------- desk route

def compact_minutes(sym):
    by = {}
    for y in range(2016, 2027):
        p = os.path.join(QDIR, "%s-1min-%d.json" % (sym, y))
        if not os.path.exists(p):
            continue
        for r in json.load(open(p)):
            t = core.ny_of_ts(r[0])
            m = t.hour * 60 + t.minute
            if 570 <= m < 960:
                by.setdefault(t.date(), []).append((r[0], r[1], r[2], r[3], r[4], r[5]))
    return by


def as_dicts(rows):
    return [{"t": a, "o": b, "h": c, "l": d, "c": e, "v": f} for a, b, c, d, e, f in rows or []]


def desk_route(days, trend):
    rows = json.load(open(os.path.join(QDIR, "QQQ-daily.json")))
    daily = ddata.with_dividends({r[0]: {"o": r[1], "h": r[2], "l": r[3], "c": r[4], "adj_c": r[6]} for r in rows})
    last = dt.date.fromisoformat(max(daily))
    dl = [d for d in sorted(days) if d <= last]
    series = di.Series(dl, lambda d: days[d], daily)
    others = {}
    for s in dm.OTHER_SYMBOLS:
        m = compact_minutes(s)
        others[s] = (lambda d, m=m: as_dicts(m.get(d)))
    series.others = others
    paths = {"i2-noise-band-qqq": "index_cards/i2-noise-band-qqq.json",
             "i2c-noise-band-qqq-control": "index_cards/i2c-noise-band-qqq-control.json",
             "v-qqq-mauricio-v1": "variant_cards/v-qqq-mauricio-v1.json",
             "v-qqq-o1": "variant_cards/v-qqq-o1.json",
             "i46-narrow-range-orb-qqq": "index_cards/i46-narrow-range-orb-qqq.json",
             "i46c-narrow-range-orb-qqq-reentry": "index_cards/i46c-narrow-range-orb-qqq-reentry.json",
             "m-qqq-mix-a": "mix_cards/m-qqq-mix-a.json"}
    cards = {k: core.read_json(os.path.join(REPO, "trader-desk", v)) for k, v in paths.items()}
    book = di.book_cfg({})
    mix = dm.MixData(series, di)
    weights = {m["id"]: float(m["weight"]) for m in cards["m-qqq-mix-a"]["params"]["members"]}
    T = {k: [] for k in cards}
    T.update({"m-qqq-mix-a:" + k: [] for k in weights})
    daily_ret = {k: [] for k in cards}
    history = []
    for i, day in enumerate(series.days):
        bars = di.session_bars(series.minute_bars_for(day), day)
        if len(bars) < (150 if di.is_early_close(day) else 300):
            continue
        day, prev_close, div, daily_prev = series.context(i, history)
        for cid, c in cards.items():
            res = di.day_result(c, day, bars, history, prev_close, div, daily_prev, book, EQ,
                                mix=mix if c["family"] == "mix" else None)
            daily_ret[cid].append((day, res["ret"]))
            for t in res["trades"]:
                T[cid].append((day, t["entry_t"], t["side"], t["ret"] * EQ))
                if c["family"] == "mix":
                    w = weights[t["member"]]
                    own = dm.member_return(t["entry"], t["exit"], t["size"] / w, book["costs"], EQ) * EQ
                    T["m-qqq-mix-a:" + t["member"]].append((day, t["entry_t"], t["side"], own))
        history.append(di.moves(bars))
        history = history[-30:]
    print("DESK ROUTE: trader-desk/desk_index.py day_result, QQQ %s..%s, fixed $100,000 account, desk costs.\n"
          % (series.days[0], last))
    scr = SCRATCH
    refs = {"i2-noise-band-qqq": [(os.path.join(scr, "nas", "card2.txt"), ("CARD2 long+short 1x", "slip $0.010"))],
            "i2c-noise-band-qqq-control": [],
            "v-qqq-mauricio-v1": [(os.path.join(scr, "card2_2to1.txt"), ("J2 ", "1 cent"))],
            "v-qqq-o1": [],
            "i46-narrow-range-orb-qqq": [(os.path.join(scr, "card46_reentry.txt"), ("A ", "1 cent"))],
            "i46c-narrow-range-orb-qqq-reentry": [(os.path.join(scr, "card46_reentry.txt"), ("C ", "+ 1 cent"))],
            "m-qqq-mix-a": [(os.path.join(scr, "batch40.txt"), ("1 c | 2016-22 (in-sample)   +53",))]}
    for cid in cards:
        print("== %s (%s)" % (cid, cards[cid]["name"]))
        check_line("unfiltered", T[cid], daily_ret[cid])
        if cid == "m-qqq-mix-a":
            post = [(d, r) for d, r in daily_ret[cid] if d.year >= 2023]
            sp = ie.stats([r for _, r in post], [d for d, _ in post])
            print("   check mix 2023+ (all sessions): compounded %+.1f%%, t %.2f" % (sp["total_pct"], sp["t"]))
        print("   card's own backtest text: %s" % cards[cid].get("backtest", "")[:300])
        for p, pats in refs[cid]:
            ref(p, *pats)
        report(cid, T[cid], trend, note="; mix line = members at their frozen weights" if cid == "m-qqq-mix-a" else "")
        if cid == "m-qqq-mix-a":
            for k in weights:
                mid = "m-qqq-mix-a:" + k
                print("== %s (member at its own size x $100,000)" % mid)
                report(mid, T[mid], trend)
    return T


# ---------------------------------------------------------------- batch 88 / 90 / 92 route

def b88_route(days, trend):
    dv = b88.divs()
    pvt = b88.pivot_table(days)
    tq = b89.load_tqqq()
    hist, prev_last = [], None
    R = {k: [] for k in ("C2", "O1", "C2-MP-200", "O1-MP-200", "C2-MP-T100", "O1-MP-T100")}
    for d in sorted(days):
        bars = days[d]
        ok = b88.START <= d <= b88.END and not di.is_early_close(d) and len(bars) >= 385 and bars[-1]["m"] >= 954
        if ok and d in pvt and len(hist) >= 14:
            pc, div = dv.get(d, (prev_last, 0.0))
            pv, h14 = pvt[d], hist[-14:]
            out = {"C2": b88.card2_trades(bars, h14, pc, div), "O1": b88.o1_trades(bars, h14, pc, div)}
            wants = b89.card2_wants(bars, h14, pc, div, pv)
            if wants is not None:
                out["C2-MP-200"] = b90.card2_trail(bars, bars, wants, b92.TR_Q2)
                out["O1-MP-200"] = b90.o1_trail(bars, bars, h14, pc, div, pv, b92.TR_Q2)
                if b89.T0 <= d <= b89.T1 and d in tq:
                    ib = b89.align(bars, tq[d])
                    out["C2-MP-T100"] = b90.card2_trail(bars, ib, wants, b90.TR_T)
                    out["O1-MP-T100"] = b90.o1_trail(bars, ib, h14, pc, div, pv, b90.TR_T)
            for k, v in out.items():
                if v:
                    R[k].append((d, v))
        hist.append(di.moves(bars))
        prev_last = bars[-1]["c"]
    print("BATCH 88/90/92 ROUTE: QQQ %s..%s (TQQQ %s..%s), int(notional / entry) shares, 1 cent + commission.\n"
          % (b88.START, b88.END, b89.T0, b89.T1))
    names = {"C2": ("batch 88 Card 2 (engine check only)", 100000.0, "batch88_out.txt", "C2     trades"),
             "O1": ("batch 88 O1 (engine check only)", 100000.0, "batch88_out.txt", "O1     trades"),
             "C2-MP-200": ("v-qqq-card2-mp (live exit: $200 risk + trail, batch 92 C2-MP-200)", 100000.0,
                           "batch92_out.txt", "C2-MP-200  trades"),
             "O1-MP-200": ("v-qqq-o1-mp (live exit: $200 risk + trail, batch 92 O1-MP-200)", 100000.0,
                           "batch92_out.txt", "O1-MP-200  trades"),
             "C2-MP-T100": ("v-tqqq-card2-mp (live exit: $100 risk + trail, batch 90 C2-MP-T100)", b89.TQ_NOTIONAL,
                            "batch90_out.txt", "C2-MP-T100 trades"),
             "O1-MP-T100": ("v-tqqq-o1-mp (live exit: $100 risk + trail, batch 90 O1-MP-T100)", b89.TQ_NOTIONAL,
                            "batch90_out.txt", "O1-MP-T100 trades")}
    for k, (name, notional, outf, pat) in names.items():
        rows = [(d, t["entry_t"], t["side"], b89.pnl(t, 0.01, notional)) for d, ts in R[k] for t in ts]
        dsum = [(d, sum(b89.pnl(t, 0.01, notional) for t in ts)) for d, ts in R[k]]
        f = b88.summary(dsum)
        cid = name.split(" ")[0]
        print("== %s" % name)
        print("   check unfiltered: trades %d, days %d, total $%.0f, t (daily P&L on traded days) %.2f" % (
            len(rows), f["days"], f["total"], f["t"]))
        ref(os.path.join(OUTS, outf), pat)
        if k in ("C2", "O1"):
            print()
            continue
        h1 = (lambda d: d <= SPLIT_TQ) if "T100" in k else None
        report(cid, rows, trend, h1=h1)


# ---------------------------------------------------------------- research route

def vc_route(trend):
    dates, X = b76.exposure()
    fl = b76.flows(dates, X, 1)
    q, _p = ie.load("QQQ")
    res, alld = b76.run(q, fl)
    rows = [(d, core.ts_at(d, "15:30"), int(v[0][2]), ie.day_return(v, 0.0035, 0.01) * EQ) for d, v in sorted(res.items())]
    per = {d: ie.day_return(v, 0.0035, 0.01) for d, v in res.items()}
    print("== v-qqq-vc-lag1 (vc_shadow.py rule: run_batch76.run, lag 1, QQQ %s..%s, 1x $100,000)" % (alld[0], alld[-1]))
    check_line("unfiltered", rows, [(d, per.get(d, 0.0)) for d in alld])
    ref(os.path.join(SCRATCH, "batch78.out"), "S28-1 lag 1, 15:30 to close, QQQ", "1 c")
    report("v-qqq-vc-lag1", rows, trend)
    del q


def mretest_route(trend):
    b66.E4_STOP = "retest"
    ctx, alld, _days = b66.contexts("QQQ", 5)
    res, tr = b66.collect(ctx, 0.002, "E4", 5, "A")
    rows = [(d, tr[d]["t"], -1, ie.day_return(v, 0.0035, 0.01) * EQ) for d, v in sorted(res.items())]
    per = {d: ie.day_return(v, 0.0035, 0.01) for d, v in res.items()}
    print("== v-qqq-m-retest (run_batch66.collect E4, stop retest, 5-minute, drop 0.20%%, filter A; QQQ %s..%s, 1x)"
          % (alld[0], alld[-1]))
    check_line("unfiltered", rows, [(d, per.get(d, 0.0)) for d in alld])
    ref(os.path.join(SCRATCH, "batch66b.out"), "M retest (modori-uri): stop retest filter A 5-min drop 0.20% 1 c")
    report("v-qqq-m-retest", rows, trend)


def jb_day(var, b):
    """run_batch85.run_day for "JB1" (2R) / run_batch87.run_day for "JB2" (+$100), non-JX, non-FT path,
    with the entry minute kept: [(entry minute, side, P&L a share)]."""
    up, mid, lo, strong = b85.prep(b)
    trades, pos, entries, n = [], None, 0, len(b)
    for i in range(19, n):
        m = b[i]["m"]
        if pos:
            x = b[i]
            s, e, stop, tp = pos["s"], pos["e"], pos["stop"], pos["tp"]
            out = None
            if m >= 954:
                out = x["o"]
            elif s == 1:
                if x["o"] <= stop:
                    out = x["o"]
                elif x["l"] <= stop:
                    out = stop
                elif x["o"] >= tp:
                    out = x["o"]
                elif x["h"] >= tp:
                    out = tp
            else:
                if x["o"] >= stop:
                    out = x["o"]
                elif x["h"] >= stop:
                    out = stop
                elif x["o"] <= tp:
                    out = x["o"]
                elif x["l"] <= tp:
                    out = tp
            if out is not None:
                trades.append((pos["m"], s, (out - e) * s))
                pos = None
            continue
        if entries < 3 and i + 1 < n and b[i + 1]["m"] < 930 and m >= 589:
            s = b85.signal(var, b, i, up, mid, lo, strong, [])
            if s:
                e = b[i + 1]["o"]
                ref_ = b[i]["c"]
                raw = mid[i] - 0.10 if s == 1 else mid[i] + 0.10
                cap = ref_ * 0.0025
                stop = max(raw, ref_ - cap) if s == 1 else min(raw, ref_ + cap)
                if (s == 1 and stop >= e) or (s == -1 and stop <= e):
                    stop = e - 0.01 * s
                tp = e + s * 2 * abs(e - stop) if var == "JB1" else e + s * 100.0 / 74
                pos = {"s": s, "e": e, "stop": stop, "tp": tp, "m": b[i + 1]["m"]}
                entries += 1
    return trades


def jb_route(trend):
    for var, cid in (("JB1", "v-qqq-jb1-bb (and JB-1x)"), ("JB2", "v-qqq-jb2-bb")):
        if var == "JB1":
            days = b85.load()
            items = [(d, days[d], None) for d in sorted(days)]
        else:
            days = b87.load()
            items = [(d, days[d][0], days[d][1]) for d in sorted(days)]
        rows, bad = [], 0
        for d, b, pdc in items:
            mine = jb_day(var, b)
            orig = b85.run_day(var, b) if var == "JB1" else b87.run_day(var, b, pdc)
            if [(s, p) for _, s, p in mine] != list(orig):
                bad += 1
            rows += [(d, ts_min(d, m), s, p * 74 - 2 * 0.01 * 74) for m, s, p in mine]
        main2 = [r for r in rows if b85.MAIN[0] <= r[0] <= b85.MAIN[1]]
        lng = [r for r in rows if b85.LONG[0] <= r[0] <= b85.LONG[1]]
        a, b_ = stats([r[3] for r in main2]), stats([r[3] for r in lng])
        print("== %s (run_batch8%s %s; QQQ %s..%s, 74 shares, 1 cent a side, no commission)" % (
            cid, "5" if var == "JB1" else "7", var, rows[0][0], rows[-1][0]))
        print("   check: days where the copy differs from the original run_day: %d" % bad)
        print("   check two years %s..%s: n %d total $%.2f; 2016-2024: n %d total $%.2f" % (
            b85.MAIN[0], b85.MAIN[1], a["n"], a["total"], b_["n"], b_["total"]))
        if var == "JB1":
            ref(os.path.join(OUTS, "batch85_out.txt"), "2y  cost 1c  n  1459")
            ref(os.path.join(OUTS, "batch85_out.txt"), "2016-2024 1c n  6303")
        else:
            ref(os.path.join(OUTS, "batch87_out.txt"), "2y 1c      n  1130")
            ref(os.path.join(OUTS, "batch87_out.txt"), "2016-2024  n  4759")
        report(cid.split(" ")[0], rows, trend)
        del days


def bb_day(b, prevc):
    """run_batch93.day_trade, copied only to return the entry minute too."""
    pv = v = pv2 = 0.0
    closes, hi, lo, armed = [], 0.0, 1e9, None
    for i, (hm, o, h, l, c, vol) in enumerate(b):
        tp = (h + l + c) / 3
        pv += tp * vol
        v += vol
        pv2 += tp * tp * vol
        vw = pv / v if v else c
        sd = max(pv2 / v - vw * vw, 0) ** 0.5 if v else 0
        closes.append(c)
        hi, lo = max(hi, h), min(lo, l)
        if len(closes) < 21:
            continue
        w = closes[-20:]
        m = sum(w) / 20
        lob = m - 2 * st.pstdev(w)
        if armed is None:
            rng = hi - lo
            if (630 <= hm <= 870 and c > prevc and c > vw and c < lob and (hi - c) / hi >= 0.004
                    and rng > 0 and (hi - l) / rng < 0.5):
                armed = {"i": i, "low": l, "vw": vw, "sd": sd, "lows": [l]}
            continue
        a = armed
        a["low"] = min(a["low"], l)
        a["lows"].append(l)
        if i - a["i"] > 10:
            armed = None
            continue
        if not (c > o and c > lob) or i + 1 >= len(b) or b[i + 1][0] > 955:
            continue
        entry = b[i + 1][1]
        stop = a["low"] * 0.9995
        risk = entry - stop
        if risk <= 0 or m <= entry:
            armed = None
            continue
        px = None
        for (hm2, o2, h2, l2, c2, _) in b[i + 1:i + 31]:
            if hm2 >= 955:
                px = o2
                break
            if o2 <= stop:
                px = o2
                break
            if l2 <= stop:
                px = stop
                break
            if h2 >= m:
                px = m
                break
        if px is None:
            px = b[min(i + 30, len(b) - 1)][4]
        gross = (px - entry) * b93.SHARES
        cost = 2 * b93.SLIP * b93.SHARES + 2 * max(b93.COMM * b93.SHARES, 0.35)
        return b[i + 1][0], gross - cost
    return None


def bb_route(trend):
    rows, bad = [], 0
    for f in sorted(glob.glob(QDIR + "/QQQ-1min-20*.json")):
        days = {}
        for r in json.load(open(f)):
            t = dt.datetime.fromtimestamp(r[0], b93.NY)
            hm = t.hour * 60 + t.minute
            if 570 <= hm < 960:
                days.setdefault(t.date(), []).append((hm, r[1], r[2], r[3], r[4], r[5]))
        prevc = None
        for day in sorted(days):
            b = days[day]
            if len(b) < 300 or prevc is None:
                prevc = b[-1][4] if b else prevc
                continue
            mine = bb_day(b, prevc)
            orig = b93.day_trade(b, prevc)
            if (mine is None) != (orig is None) or (mine and abs(mine[1] - orig["res"]["mid"][0]) > 1e-9):
                bad += 1
            if mine:
                rows.append((day, ts_min(day, mine[0]), 1, mine[1]))
            prevc = b[-1][4]
    print("== v-qqq-bb-bounce (run_batch93 day_trade, variant A, mid-band target; QQQ %s..%s)" % (rows[0][0], rows[-1][0]))
    print("   check: days where the copy differs from run_batch93.day_trade: %d" % bad)
    check_line("unfiltered", rows)
    ref(os.path.join(OUTS, "batch93_out.txt"), "A target mid band, all years")
    report("v-qqq-bb-bounce", rows, trend)


def mtouch_route(trend):
    """research/m_touch_realtime_check.py, MODE realtime, THRU 0, copied with the entry minute kept."""
    SHn = 74
    COST = 0.01 * 2 + max(0.35, 0.0035 * SHn) * 2 / SHn
    rows = []

    def sim(b, i0, e, stop, tgt):
        for j in range(i0, len(b)):
            hm, o, h, l, c, v = b[j]
            if hm >= 955:
                return e - o
            if o >= stop:
                return e - o
            if h >= stop:
                return e - stop
            if l <= tgt:
                return e - min(tgt, o)
        return e - b[-1][4]

    def trade(day, b, j, P1, neck):
        L, S = P1 * 0.999, P1 * 1.0015
        hm, o, h, l, c, v = b[j]
        e = max(L, o)
        p = e - max(S, o) if h >= S else sim(b, j + 1, e, S, neck)
        rows.append((day, ts_min(day, hm), -1, (p - COST) * SHn))

    for f in sorted(glob.glob(QDIR + "/QQQ-1min-20*.json")):
        d = {}
        for r in json.load(open(f)):
            t = dt.datetime.fromtimestamp(r[0], b93.NY)
            hm = t.hour * 60 + t.minute
            if 570 <= hm < 960:
                d.setdefault(t.date(), []).append((hm, r[1], r[2], r[3], r[4], r[5]))
        for day in sorted(d):
            b = d[day]
            if len(b) < 370:
                continue
            op = b[0][1]
            fv = [(b[i][0], b[i][1], max(x[2] for x in b[i:i + 5]), min(x[3] for x in b[i:i + 5]), b[i + 4][4], i)
                  for i in range(0, len(b) - 4, 5)]
            hi, p1, P1, neck, done = -1, None, None, 1e9, False
            for k, (hm, o, h, l, c, i0) in enumerate(fv):
                if done or hm >= 840:
                    break
                if p1 is not None and k >= p1 + 4:
                    nk = neck
                    for j in range(i0, i0 + 5):
                        m = b[j]
                        if m[2] >= P1 * 0.999 and 0.004 <= (P1 - nk) / P1 <= 0.012:
                            trade(day, b, j, P1, nk)
                            done = True
                            break
                        nk = min(nk, m[3])
                    if done:
                        break
                if h > hi:
                    hi = h
                    if P1 is not None and h <= P1 * 1.001 and hm >= 780:
                        pass
                    elif 600 <= hm < 780 and h >= op * 1.004:
                        P1, p1, neck = h, k, 1e9
                        continue
                    else:
                        P1, p1 = None, None
                        continue
                if p1 is not None and k > p1:
                    neck = min(neck, l)
    print("== v-qqq-m-touch-short (m_touch_realtime_check.py realtime; card OFF PAPER; QQQ %s..%s, 74 shares)"
          % (rows[0][0], rows[-1][0]))
    check_line("unfiltered", rows)
    try:
        r = subprocess.run([sys.executable, "-I", os.path.join(HERE, "m_touch_realtime_check.py"), QDIR, "QQQ",
                            "realtime"], capture_output=True, text=True, timeout=600)
        for line in r.stdout.splitlines():
            if line.strip().startswith("all"):
                print("   reference (the original script, run now): %s" % line.strip())
    except Exception as e:  # noqa: BLE001
        print("   reference: the original script did not run (%s)" % e)
    report("v-qqq-m-touch-short", rows, trend)


def new_cards_route(trend):
    days = b94.load()
    res = b94.run_all(days)
    for key, cid in (("j2g", "v-qqq-j2g-bounce"), ("rej", "v-qqq-reject-short")):
        rows = [(d, t["entry_t"], t["side"], b94.pnl(t["entry"], t["exit"], t["side"])) for d, t, _ in res[key]]
        print("== %s variant A (research/run_batch94.py; QQQ %s..%s)" % (cid, rows[0][0], rows[-1][0]))
        check_line("unfiltered", rows)
        ref(os.path.join(OUTS, "batch94_out.txt"), "A all years", n=2)
        report(cid, rows, trend)


def main():
    days = b88.load()
    trend = Trend(days)
    print("Batch 95: trend permission filter (research/cards/filter-trend-v1.json) on every QQQ card.")
    print("Filter data QQQ 1-minute %s..%s. Per-trade dollars after each card's own costs. Rules committed before"
          " the run.\n" % (min(trend.D), max(trend.D)))
    sys.stdout.flush()
    desk_route(days, trend)
    sys.stdout.flush()
    b88_route(days, trend)
    sys.stdout.flush()
    del days
    print("RESEARCH ROUTE\n")
    vc_route(trend)
    mretest_route(trend)
    jb_route(trend)
    bb_route(trend)
    mtouch_route(trend)
    new_cards_route(trend)
    summary_table()


if __name__ == "__main__":
    main()
