#!/usr/bin/env python3
"""The shadow mix (index book, QQQ only, long and short). SHADOW ONLY: logged and scored, never
offered or placed.

MIX-A came out of research batch 40 (research/run_batch40.py, 5 Dec 2026). The members and weights
were chosen by a fixed rule on 2016-2022 results only and judged on 2023-2026. Jose said yes to a
shadow line on 5 Dec 2026. The members, their rules and the weights are FROZEN in the card
(mix_cards/m-qqq-mix-a.json): they never change during the test. Each member trades its own size
times its weight in one account; a day's result is the sum of the members' results.

Members (each copied from the research script that tested it; research/compare_mix.py checks that
this file reproduces them trade by trade on the research data):
  o1_cap25    O1 with the stop capped at 0.25% of the entry (batch 24, R7 cap 0.25%): risk 1%, at most 4x.
  f1_div15    follow QQQ's divergence from SPY, z 1.5 (batch 22): 1x.
  card40      VWAP rebound after a weak day, long (batch 17): 1x.
  card46      Card 46 base, narrow-range opening breakout (risk 1%, at most 4x).
  n3_big5     the 5-minute opening-range breakout K1 on days the big five agree (batch 6, N3): risk 1%, 4x.
  bd_mirror   the MIRROR of "bull/bear day persists" (batch 39): after a bull day short the next day,
              after a bear day buy it, official open to official close: 1x.
  card42      third-Friday short, open to the close (batch 17): 1x.
  m2l         long after a -2% day, open to the close (batch 5): 1x.

Costs as in the research engine: per member trade, shares = |size| x weight x equity / entry; costs
2 x max($0.35, $0.0035 x shares) + 2 x slippage x shares.
"""

import bisect
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import desk_core as core  # noqa: E402

BIG5 = ("AAPL", "GOOGL", "MSFT", "AMZN", "META")
OTHER_SYMBOLS = ("SPY",) + BIG5
MEMBERS = ("o1_cap25", "f1_div15", "card40", "card46", "n3_big5", "bd_mirror", "card42", "m2l")
RISK, LEV = 0.01, 4.0
F1_DAYS = 60


# ---------------------------------------------------------------- small helpers (research conventions)

def last_i(day, bars, early):
    """Index of the last bar before 15:59 (12:59 on early closes)."""
    t = core.ts_at(day, "12:59" if early else "15:59")
    k = len(bars) - 1
    while k > 0 and bars[k]["t"] >= t:
        k -= 1
    return k


def idx_at(bars, day, hhmm):
    t = core.ts_at(day, hhmm)
    for k, b in enumerate(bars):
        if b["t"] >= t:
            return k if b["t"] < t + 300 else None
    return None


def risk_size(entry, stop):
    return min(LEV, RISK * entry / abs(entry - stop))


def vwap_line(bars):
    pv = vv = 0.0
    out = []
    for b in bars:
        pv += (b["h"] + b["l"] + b["c"]) / 3.0 * b["v"]
        vv += b["v"]
        out.append(pv / vv if vv else b["c"])
    return out


def rsi_wilder(closes, n=5):
    out = [None] * len(closes)
    if len(closes) <= n:
        return out
    gains = [max(0.0, closes[i] - closes[i - 1]) for i in range(1, n + 1)]
    losses = [max(0.0, closes[i - 1] - closes[i]) for i in range(1, n + 1)]
    ag, al = sum(gains) / n, sum(losses) / n
    out[n] = 100.0 if al == 0 else 100 - 100 / (1 + ag / al)
    for i in range(n + 1, len(closes)):
        ch = closes[i] - closes[i - 1]
        ag = (ag * (n - 1) + max(0.0, ch)) / n
        al = (al * (n - 1) + max(0.0, -ch)) / n
        out[i] = 100.0 if al == 0 else 100 - 100 / (1 + ag / al)
    return out


def oc(day, bars, early):
    """(open, close of the last bar before 15:59) of one session, as research's oc_table."""
    return bars[0]["o"], bars[last_i(day, bars, early)]["c"]


def beta_sigma(xs, ys):
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    vy = sum((y - my) ** 2 for y in ys)
    if vy <= 0:
        return None, None
    b = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / vy
    res = [x - b * y for x, y in zip(xs, ys)]
    mr = sum(res) / n
    return b, math.sqrt(sum((r - mr) ** 2 for r in res) / (n - 1))


# ---------------------------------------------------------------- the members
# Each returns a list of trades {"entry", "exit", "size", "entry_t", "exit_t", "why_exit"} (size signed).

def m_o1_cap25(ctx, dix):
    p = {"stop_sigma": 0.24, "target_sigma": 1.5, "stop_cap_pct": 0.25, "max_losses": 4, "vwap": False,
         "last_check_min": 360}
    sig = dix.sigma_from(ctx["history"], 14, 10)
    if not sig or ctx["prev_close"] is None or len(ctx["history"]) < 14:
        return []
    bars = ctx["bars"]
    o = bars[0]["o"]
    pc = ctx["prev_close"] - (ctx["div"] or 0.0)
    trades, _open, _checks = dix.band_stop_target_day(bars, sig, max(o, pc), min(o, pc), vwap_line(bars), p, True)
    return [dict(t, size=t["side"] * risk_size(t["entry"], t["stop"])) for t in trades]


def m_f1_div15(ctx, dix, thr=1.5):
    bars, sb, day, early = ctx["bars"], ctx["spy"], ctx["day"], ctx["early"]
    hist = ctx["oc_hist"]
    if not sb or len(hist) < F1_DAYS:
        return []
    beta, sig = beta_sigma([h[0] for h in hist[-F1_DAYS:]], [h[1] for h in hist[-F1_DAYS:]])
    if beta is None or not sig or sig <= 0:
        return []
    sclose = {x["t"]: x["c"] for x in sb}
    ao, bo = bars[0]["o"], sb[0]["o"]
    t10, t15 = core.ts_at(day, "10:00"), core.ts_at(day, "15:00")
    end = last_i(day, bars, early)
    blast = bo
    side, k_in, k_out = 0, None, None
    for k in range(0, end):
        t = bars[k]["t"]
        blast = sclose.get(t, blast)
        if t < t10:
            continue
        el = (t - bars[0]["t"]) / 60.0 + 1
        z = ((bars[k]["c"] / ao - 1) - beta * (blast / bo - 1)) / (sig * math.sqrt(el / 390.0))
        if k_in is None:
            if t >= t15:
                break
            if abs(z) > thr:
                side = 1 if z > 0 else -1
                k_in = k + 1
        elif (z <= 0) if side > 0 else (z >= 0):
            k_out = k + 1
            break
    if k_in is None or k_in > end:
        return []
    if k_out is not None and k_out <= end:
        x, xt, why = bars[k_out]["o"], bars[k_out]["t"], "divergence closed"
    else:
        x, xt, why = bars[end]["c"], bars[end]["t"] + 60, "close"
    return [{"entry": bars[k_in]["o"], "entry_t": bars[k_in]["t"], "exit": x, "exit_t": xt, "why_exit": why,
             "size": float(side)}]


def fives(bars):
    vw = vwap_line(bars)
    t0 = bars[0]["t"]
    g = {}
    for k, b in enumerate(bars):
        g.setdefault((b["t"] - t0) // 300, []).append(k)
    out = []
    for key in sorted(g):
        ks = g[key]
        out.append({"t": bars[ks[0]]["t"], "o": bars[ks[0]]["o"], "h": max(bars[k]["h"] for k in ks),
                    "l": min(bars[k]["l"] for k in ks), "c": bars[ks[-1]]["c"], "vw": vw[ks[-1]]})
    return out


def m_card40(ctx, dix):
    rows = ctx["daily_rows"]             # every daily row before today, oldest first, then today's
    i = len(rows) - 1
    rsi = ctx["rsi"]
    if i < 7 or rsi[i - 1] is None:
        return []
    y = rows[i - 1]
    if not (rsi[i - 1] < 35 and y["h"] > y["l"] and (y["c"] - y["l"]) / (y["h"] - y["l"]) <= 0.2):
        return []
    bars, day = ctx["bars"], ctx["day"]
    fb = fives(bars)
    t10, t13 = core.ts_at(day, "10:00"), core.ts_at(day, "13:00")
    for j, f in enumerate(fb):
        if f["t"] < t10 or j == 0:
            continue
        if f["t"] >= t13:
            break
        if not (f["c"] < f["vw"] * (1 - 0.001) and f["c"] > fb[j - 1]["h"]):
            continue
        hi, lo = max(x["h"] for x in fb[:j + 1]), min(x["l"] for x in fb[:j + 1])
        pos = (f["c"] - lo) / (hi - lo) if hi > lo else 1.0
        ok = all(x["c"] < x["vw"] * 1.01 for x in fb[:j])
        if pos <= 0.4 and ok and j + 1 < len(fb):
            e, et = fb[j + 1]["o"], fb[j + 1]["t"]
            x, xt, why = bars[-1]["c"], bars[-1]["t"] + 60, "close"
            for k in range(j + 1, len(fb)):
                if fb[k]["c"] >= fb[k]["vw"] * 1.00025:
                    if k + 1 < len(fb):
                        x, xt = fb[k + 1]["o"], fb[k + 1]["t"]
                    else:
                        x, xt = fb[k]["c"], bars[-1]["t"] + 60
                    why = "back at VWAP"
                    break
            return [{"entry": e, "entry_t": et, "exit": x, "exit_t": xt, "why_exit": why, "size": 1.0}]
        break
    return []


def m_card46(ctx, dix):
    card = {"params": {"stretch_days": 10, "entry_until": "10:30", "flat_at": "15:59", "max_trades": 1}}
    if len(ctx["daily_rows"]) < 13:      # research needs 12 earlier daily rows
        return []
    trades, _open, _info = dix.narrow_range_day(card, ctx["bars"], ctx["daily_prev"], ctx["day"], True)
    return [dict(t, size=t["side"] * risk_size(t["entry"], t["stop"])) for t in trades]


def first5_sign(bars, day):
    i5 = idx_at(bars, day, "09:35")
    if i5 is None or i5 < 1:
        return None
    o, c = bars[0]["o"], bars[i5 - 1]["c"]
    return (c > o) - (c < o)


def m_n3_big5(ctx, dix):
    bars, day = ctx["bars"], ctx["day"]
    s = first5_sign(bars, day)
    signs = [first5_sign(ctx["big5"][sym], day) for sym in BIG5 if ctx["big5"].get(sym)]
    signs = [x for x in signs if x is not None]
    if s is None or s == 0 or len(signs) < 5 or sum(1 for x in signs if x == s) < 4:
        return []
    i5 = idx_at(bars, day, "09:35")
    o, c = bars[0]["o"], bars[i5 - 1]["c"]
    hi, lo = max(b["h"] for b in bars[:i5]), min(b["l"] for b in bars[:i5])
    side = 1 if c > o else -1
    entry = bars[i5]["o"]
    stop = lo if side > 0 else hi
    r = (entry - stop) * side
    if r <= 0.01:
        return []
    tg = entry + side * 10.0 * r
    end = last_i(day, bars, ctx["early"])
    px, xt, how = bars[end]["c"], bars[end]["t"] + 60, "close"
    for i in range(i5, end + 1):
        b = bars[i]
        if i > i5 and ((side > 0 and b["o"] <= stop) or (side < 0 and b["o"] >= stop)):
            px, xt, how = b["o"], b["t"], "gap"
            break
        if (side > 0 and b["l"] <= stop) or (side < 0 and b["h"] >= stop):
            px, xt, how = stop, b["t"], "stop"
            break
        if (side > 0 and b["h"] >= tg) or (side < 0 and b["l"] <= tg):
            px, xt, how = tg, b["t"], "target"
            break
    return [{"entry": entry, "entry_t": bars[i5]["t"], "exit": px, "exit_t": xt, "why_exit": how, "stop": stop,
             "size": side * risk_size(entry, stop)}]


def day_type(r):
    mid = (r["h"] + r["l"]) / 2
    if r["c"] > r["o"] and r["c"] > mid:
        return 1
    if r["c"] < r["o"] and r["c"] < mid:
        return -1
    return 0


def m_bd_mirror(ctx, dix):
    rows = ctx["daily_rows"]
    if len(rows) < 2 or rows[-1].get("date") != ctx["day"].isoformat():
        return []                                       # today's official bar is not in yet
    side = -day_type(rows[-2])                          # the MIRROR: opposite to yesterday's type
    if not side:
        return []
    t = rows[-1]
    day = ctx["day"]
    return [{"entry": t["o"], "entry_t": core.ts_at(day, "09:30"), "exit": t["c"],
             "exit_t": core.ts_at(day, "13:00" if ctx["early"] else "16:00"), "why_exit": "official close",
             "size": float(side)}]


def m_card42(ctx, dix):
    day, bars = ctx["day"], ctx["bars"]
    if day.weekday() != 4 or not 15 <= day.day <= 21:
        return []
    return [{"entry": bars[0]["o"], "entry_t": bars[0]["t"], "exit": bars[-1]["c"], "exit_t": bars[-1]["t"] + 60,
             "why_exit": "close", "size": -1.0}]


def m_m2l(ctx, dix):
    rows = ctx["daily_rows"]
    i = len(rows) - 1
    if i < 4:
        return []
    a, b = rows[i - 2], rows[i - 1]
    r = b["c"] / (a["c"] - (b.get("div") or 0.0)) - 1       # yesterday's return, dividend included
    if r > -0.02:
        return []
    bars = ctx["bars"]
    return [{"entry": bars[0]["o"], "entry_t": bars[0]["t"], "exit": bars[-1]["c"], "exit_t": bars[-1]["t"] + 60,
             "why_exit": "close", "size": 1.0}]


FUNCS = {"o1_cap25": m_o1_cap25, "f1_div15": m_f1_div15, "card40": m_card40, "card46": m_card46,
         "n3_big5": m_n3_big5, "bd_mirror": m_bd_mirror, "card42": m_card42, "m2l": m_m2l}
TODAY = "today's official daily bar"
NEEDS = {"f1_div15": ("SPY",), "n3_big5": BIG5, "card40": (TODAY,), "card46": (TODAY,), "bd_mirror": (TODAY,),
         "m2l": (TODAY,)}


# ---------------------------------------------------------------- scoring

def member_return(entry, exit_, size, costs, equity):
    """The research engine's day_return for one trade of `size` (signed fraction of equity)."""
    slip = float(costs.get("slippage_cents", 1)) / 100.0
    comm = float(costs.get("commission_per_share", 0.0035))
    mn = float(costs.get("min_commission", 0.35))
    shares = abs(size) * equity / entry
    side = 1 if size > 0 else -1
    gross = side * (exit_ - entry) * shares
    return (gross - 2 * max(mn, comm * shares) - 2 * slip * shares) / equity


def missing_data(ctx):
    out = []
    if not ctx.get("spy"):
        out.append("SPY")
    out += [s for s in BIG5 if not (ctx.get("big5") or {}).get(s)]
    if not ctx["daily_rows"] or ctx["daily_rows"][-1].get("date") != ctx["day"].isoformat():
        out.append(TODAY)
    return out


def mix_day(card, ctx, dix, book, equity, final=True):
    """{card, date, trades, open, ret, info} for the mix on one day. Scored after the close only."""
    day = ctx["day"]
    res = {"kind": "index_day", "card": card["id"], "date": day.isoformat(), "symbol": card["symbol"],
           "trades": [], "open": None, "ret": 0.0, "mode": "shadow"}
    if not final:
        res["info"] = {"note": "the mix is scored after the close only"}
        return res
    costs = book.get("costs", dix.DEFAULT_BOOK["costs"])
    members = (card.get("params") or {}).get("members") or []
    miss = missing_data(ctx)
    skipped = []
    ret = 0.0
    for m in members:
        mid, w = m["id"], float(m["weight"])
        need = NEEDS.get(mid, ())
        lacking = [x for x in need if x in miss]
        if lacking:
            skipped.append("%s (missing %s)" % (mid, ", ".join(lacking)))
            continue
        for t in FUNCS[mid](ctx, dix):
            r = member_return(t["entry"], t["exit"], t["size"] * w, costs, equity)
            res["trades"].append({"member": mid, "side": 1 if t["size"] > 0 else -1, "size": round(t["size"] * w, 6),
                                  "entry_t": t["entry_t"], "entry": t["entry"], "exit_t": t["exit_t"],
                                  "exit": t["exit"], "why_exit": "%s: %s" % (mid, t["why_exit"]), "ret": round(r, 8),
                                  "entry_time": core.hm(t["entry_t"]), "exit_time": core.hm(t["exit_t"])})
            ret += r
    res["ret"] = round(ret, 8)
    res["info"] = {"members": len(members), "skipped": skipped}
    return res


# ---------------------------------------------------------------- the day's context

class MixData(object):
    """Builds each day's context from the index Series (QQQ minute and daily bars) plus the other
    symbols' minute bars (series.others: {symbol: function(day) -> bars})."""

    def __init__(self, series, dix):
        self.s, self.dix = series, dix
        self.keys = sorted(series.daily)
        self.rows = [dict(series.daily[k], date=k) for k in self.keys]
        self.rsi = rsi_wilder([r["c"] for r in self.rows])
        self._oc = {}

    def _session(self, sym, day):
        fn = (getattr(self.s, "others", None) or {}).get(sym)
        if not fn:
            return None
        bars = self.dix.session_bars(fn(day) or [], day)
        need = 150 if self.dix.is_early_close(day) else 300
        return bars if len(bars) >= need else None

    def _oc_pair(self, day):
        if day not in self._oc:
            early = self.dix.is_early_close(day)
            q = self.dix.session_bars(self.s.minute_bars_for(day), day)
            s = self._session("SPY", day)
            pair = None
            if len(q) >= (150 if early else 300) and s:
                qo, qc = oc(day, q, early)
                so, sc = oc(day, s, early)
                pair = (qc / qo - 1, sc / so - 1)
            self._oc[day] = pair
        return self._oc[day]

    def oc_history(self, day, n=F1_DAYS):
        """(QQQ, SPY) open-to-close returns of the last n full sessions before `day`, oldest first."""
        k = bisect.bisect_left(self.s.days, day)
        out = []
        while k > 0 and len(out) < n:
            k -= 1
            p = self._oc_pair(self.s.days[k])
            if p:
                out.append(p)
        return out[::-1]

    def context(self, day, bars, history, prev_close, div, daily_prev):
        iso = day.isoformat()
        j = bisect.bisect_right(self.keys, iso)
        rows, rsi = self.rows[:j], self.rsi[:j]
        if not (j and self.keys[j - 1] == iso):
            rows, rsi = rows + [{"date": None}], rsi + [None]     # today's official bar is not in yet
        return {"day": day, "bars": bars, "history": history, "prev_close": prev_close, "div": div,
                "daily_prev": daily_prev, "daily_rows": rows, "rsi": rsi, "early": self.dix.is_early_close(day),
                "spy": self._session("SPY", day), "big5": {s: self._session(s, day) for s in BIG5},
                "oc_hist": self.oc_history(day)}
