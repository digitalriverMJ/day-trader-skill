#!/usr/bin/env python3
"""Independent rebuild of four desk tests from their WRITTEN rules only (blind audit).

Written from the card files and pre-registration texts, without reading the original backtest code. It rebuilds:
  1. Card 2 MP QQQ and O1 on the $100-risk desk (the drift alarm baselines), plus plain Card 2 on the desk and the
     Original Cards v4 lines (Card 2 and O1 with pot sizing, own stops, +$100 take per line, flat 15:59).
  2. JB-1 (1-minute Bollinger 20/2 break, middle sloping the same way) with the G4 gate on the $100-risk desk.
  3. Batch 150 trial JB1_K4: on days with N90 >= 4 (1-minute close crosses of session VWAP 09:30-10:59), no new
     JB-1 entries at or after 11:00, against the same JB-1 without that rule.

Decisions use completed bars only. Bar-close signals fill at the OPEN of the next present 1-minute bar. Within a
minute the order is: at the open the flatten, a pending signal exit, an open through the stop, an open through the
take or target; then a pending entry; then a low / high through the stop fills at the stop; then the take / target.
A minute that reaches both the stop and the take counts as the stop. Costs are per share per side (0 and 1 cent).

Usage: python3 -I research/audit_cards_rebuild.py [--data DIR] [--out DIR]
No performance numbers live in this file; outputs go to the private folder trader/research/audit/cards/.
"""
import argparse
import bisect
import datetime
import json
import math
import os
import pickle
import sys
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEF_DATA = "/tmp/claude-0/-home-user-day-trader-skill/05541b74-e0c0-560d-8eac-ecdef0010b25/scratchpad/nas/qqq"
DEF_OUT = os.path.join(ROOT, "trader", "research", "audit", "cards")
NY = ZoneInfo("America/New_York")
FIRST_TRADE_DAY = datetime.date(2016, 4, 1)
LAST_TRADE_DAY = datetime.date(2026, 12, 10)
PERIODS = [("dev 2016-04..2021", datetime.date(2016, 1, 1), datetime.date(2021, 12, 31)),
           ("check 2022-2023", datetime.date(2022, 1, 1), datetime.date(2023, 12, 31)),
           ("hold 2024-2026", datetime.date(2024, 1, 1), datetime.date(2026, 12, 31))]

# minute index k = minutes after 09:30 (0 = the 09:30 bar, 389 = the 15:59 bar)
K_1100 = 90
K_1529 = 359
K_1530 = 360
K_1554 = 384
K_1559 = 389
CHECKS_00 = [29 + 30 * i for i in range(12)]  # bars stamped 09:59, 10:29, ... 15:29 (checks at 10:00 ... 15:30)


# ----------------------------------------------------------------------------------------------------------- data
class Day:
    __slots__ = ("date", "o", "h", "l", "c", "v", "present", "cff", "vwap", "open0", "nbars", "prev_close",
                 "div", "full", "wpp", "mpp")


def load(data_dir, cache):
    if cache and os.path.exists(cache):
        with open(cache, "rb") as f:
            return pickle.load(f)
    days = {}
    for y in range(2016, 2027):
        p = os.path.join(data_dir, "QQQ-1min-%d.json" % y)
        if not os.path.exists(p):
            continue
        with open(p) as f:
            rows = json.load(f)
        for r in rows:
            t = datetime.datetime.fromtimestamp(r[0], NY)
            k = (t.hour * 60 + t.minute) - (9 * 60 + 30)
            if k < 0 or k > K_1559:
                continue
            d = t.date()
            dd = days.get(d)
            if dd is None:
                dd = days[d] = {}
            dd[k] = (float(r[1]), float(r[2]), float(r[3]), float(r[4]), float(r[5]))
    with open(os.path.join(data_dir, "QQQ-daily.json")) as f:
        daily = json.load(f)
    out = []
    for d in sorted(days):
        bars = days[d]
        x = Day()
        x.date = d
        x.o = [None] * 390
        x.h = [None] * 390
        x.l = [None] * 390
        x.c = [None] * 390
        x.v = [0.0] * 390
        x.present = [False] * 390
        for k, b in bars.items():
            x.o[k], x.h[k], x.l[k], x.c[k], x.v[k] = b
            x.present[k] = True
        first = min(bars)
        x.open0 = x.o[0] if x.present[0] else x.o[first]
        x.nbars = len(bars)
        cff = [None] * 390
        vw = [None] * 390
        last = None
        pv = 0.0
        vv = 0.0
        for k in range(390):
            if x.present[k]:
                last = x.c[k]
                tp = (x.h[k] + x.l[k] + x.c[k]) / 3.0
                pv += tp * x.v[k]
                vv += x.v[k]
            cff[k] = last
            vw[k] = (pv / vv) if vv > 0 else last
        x.cff = cff
        x.vwap = vw
        x.full = (x.nbars >= 385 and x.present[K_1554])
        out.append(x)
    # daily file: previous close, dividends, pivots
    dmap = {datetime.date.fromisoformat(r[0]): r for r in daily}
    dl = sorted(dmap)
    for x in out:
        i = bisect.bisect_left(dl, x.date)
        x.prev_close = None
        x.div = 0.0
        if i > 0:
            pr = dmap[dl[i - 1]]
            x.prev_close = float(pr[4])
            if i < len(dl) and dl[i] == x.date:
                cur = dmap[dl[i]]
                f_prev = pr[6] / pr[4]
                f_cur = cur[6] / cur[4]
                dv = pr[4] * (1.0 - f_prev / f_cur)
                if dv > 0.08:
                    x.div = dv
        x.wpp, x.mpp = pivots(x.date, dl, dmap)
    if cache:
        with open(cache, "wb") as f:
            pickle.dump(out, f)
    return out


def pivots(d, dl, dmap):
    """(H + L + C) / 3 of the previous calendar week (Mon-Fri) and the previous calendar month, daily bars."""
    monday = d - datetime.timedelta(days=d.weekday())
    pw0 = monday - datetime.timedelta(days=7)
    pw1 = monday - datetime.timedelta(days=1)
    first_this = d.replace(day=1)
    pm1 = first_this - datetime.timedelta(days=1)
    pm0 = pm1.replace(day=1)

    def pp(a, b):
        i = bisect.bisect_left(dl, a)
        j = bisect.bisect_right(dl, b)
        rows = [dmap[z] for z in dl[i:j]]
        if not rows:
            return None
        return (max(r[2] for r in rows) + min(r[3] for r in rows) + rows[-1][4]) / 3.0
    return pp(pw0, pw1), pp(pm0, pm1)


def sigma_table(days):
    """sig[i][k] = mean over the 14 previous cached sessions of |close at k / that day's open - 1| (None if < 10)."""
    rel = []
    for x in days:
        r = [None] * 390
        for k in range(390):
            c = x.cff[k]
            if c is None:
                # before the first bar of that day: no value
                continue
            r[k] = abs(c / x.open0 - 1.0)
        # early closes: after the last bar the forward fill holds the last close ("the last bar before T")
        rel.append(r)
    sig = []
    for i in range(len(days)):
        lo = max(0, i - 14)
        prev = rel[lo:i]
        row = [None] * 390
        for k in CHECKS_00 + [44 + 30 * j for j in range(12)]:
            vals = [p[k] for p in prev if p[k] is not None]
            if len(vals) >= 10:
                row[k] = sum(vals) / len(vals)
        sig.append(row)
    return sig


def ema5_table(days, n=50):
    """5-minute EMA50 on 5-minute closes, continuous across days, regular hours only.
    Returns per day a list over k (minute index) of (ema_last, ema_prev) usable at the END of minute k
    (a 5-minute bucket counts once its clock end <= k + 1)."""
    alpha = 2.0 / (n + 1)
    closes_seen = 0
    seed = []
    ema = None
    hist = []  # list of ema values
    res = []
    for x in days:
        # buckets of this day with their close
        bucket_close = {}
        for j in range(78):
            cl = None
            for k in range(5 * j, 5 * j + 5):
                if x.present[k]:
                    cl = x.c[k]
            if cl is not None:
                bucket_close[j] = cl
        per_k = [None] * 390
        done_j = -1
        for k in range(390):
            # buckets whose end 5j+5 <= k+1  ->  j <= (k+1)//5 - 1
            jmax = (k + 1) // 5 - 1
            while done_j < jmax:
                done_j += 1
                if done_j in bucket_close:
                    cl = bucket_close[done_j]
                    closes_seen += 1
                    if ema is None:
                        seed.append(cl)
                        if len(seed) == n:
                            ema = sum(seed) / n
                            hist.append(ema)
                    else:
                        ema = alpha * cl + (1 - alpha) * ema
                        hist.append(ema)
            if closes_seen >= 3 * n and len(hist) >= 7:
                per_k[k] = (hist[-1], hist[-2], hist[-7])
        res.append(per_k)
    return res


# ------------------------------------------------------------------------------------------------- stats helpers
def tstat(xs):
    n = len(xs)
    if n < 2:
        return float("nan")
    m = sum(xs) / n
    var = sum((a - m) ** 2 for a in xs) / (n - 1)
    return m / math.sqrt(var / n) if var > 0 else float("nan")


def summarize(trades, cost_c):
    """trades: dicts with date, pnl0 (before costs), shares, risk. cost_c = cents per share per side."""
    rs, dollars = [], []
    for t in trades:
        net = t["pnl0"] - 2 * cost_c / 100.0 * t["shares"]
        dollars.append(net)
        rs.append(net / t["risk"])
    n = len(rs)
    wins = sum(1 for a in dollars if a > 0)
    s = {"trades": n, "win_rate": (wins / n if n else float("nan")),
         "avg_R": (sum(rs) / n if n else float("nan")), "t_R": tstat(rs),
         "total_usd": sum(dollars), "avg_usd": (sum(dollars) / n if n else float("nan"))}
    by = {}
    for name, a, b in PERIODS:
        sel = [(r, dl) for t, r, dl in zip(trades, rs, dollars) if a <= t["date"] <= b]
        by[name] = {"trades": len(sel), "usd": sum(dl for _, dl in sel),
                    "avg_R": (sum(r for r, _ in sel) / len(sel) if sel else float("nan"))}
    s["periods"] = by
    reasons = {}
    for t in trades:
        reasons[t["why"]] = reasons.get(t["why"], 0) + 1
    s["exit_reasons"] = reasons
    return s


def f1_read(x, entry_k):
    """F1: the last two COMPLETED 30-minute bars before the entry (from 09:30). DOWN (-1) if the later bar's high and
    low are both lower, UP (+1) if both higher, else 0. Entries before 10:30 are never blocked (0)."""
    if entry_k < 60:
        return 0
    jlast = entry_k // 30 - 1
    if jlast < 1:
        return 0

    def hl(j):
        hs = [x.h[k] for k in range(30 * j, 30 * j + 30) if x.present[k]]
        ls = [x.l[k] for k in range(30 * j, 30 * j + 30) if x.present[k]]
        return (max(hs), min(ls)) if hs else (None, None)
    h1, l1 = hl(jlast - 1)
    h2, l2 = hl(jlast)
    if h1 is None or h2 is None:
        return 0
    if h2 < h1 and l2 < l1:
        return -1
    if h2 > h1 and l2 > l1:
        return 1
    return 0


def f4_read(x, entry_k):
    """F4: from 10:00, the sign of (close of the 09:59 bar / yesterday's close - 1), fixed for the day."""
    if entry_k < 30 or x.prev_close is None or x.cff[29] is None:
        return 0
    r = x.cff[29] / x.prev_close - 1.0
    return 1 if r > 0 else (-1 if r < 0 else 0)


# ------------------------------------------------------------------------------------------- noise band family
def band(x, sig_k, k):
    pc = x.prev_close - x.div
    hi = max(x.open0, pc)
    lo = min(x.open0, pc)
    return hi, lo, hi * (1 + sig_k), lo * (1 - sig_k)


def nb_signal(x, sig, k, use_vwap, pivot, f2=None, f1=False):
    s = sig[k]
    if s is None or x.prev_close is None:
        return 0, None
    P = x.cff[k]
    if P is None:
        return 0, None
    hi, lo, U, L = band(x, s, k)
    want = 0
    if P > U and (not use_vwap or P > x.vwap[k]):
        want = 1
    elif P < L and (not use_vwap or P < x.vwap[k]):
        want = -1
    if f2 is not None and want != 0:
        e = f2[k]
        if e is not None:
            if want == 1 and P < x.vwap[k] and e[0] < e[2]:
                want = 0
            elif want == -1 and P > x.vwap[k] and e[0] > e[2]:
                want = 0
    if f1 and want != 0 and f1_read(x, k + 1) == -want:
        want = 0
    if pivot and want != 0:
        if x.wpp is None or x.mpp is None:
            want = 0
        elif want == 1 and not (P > x.wpp and P > x.mpp):
            want = 0
        elif want == -1 and not (P < x.wpp and P < x.mpp):
            want = 0
    return want, (P, s, hi, lo, U, L)


def sim_nb_day(x, sig, cfg, ema_day=None):
    """One noise-band line on one day. cfg keys:
    mode: 'check' (Card 2: exits / flips at checks) or 'bracket' (O1: exits only at stop / target / take / flat)
    use_vwap, pivot, stop: ('usd', 2.70) | ('pct_sig', p) | ('pct_fill', p) | ('o1',)
    target_sig (O1), take_usd (None or 100), sizing: 'risk100' or 'pot', flat_k, max_losses, day_limit
    """
    trades = []
    pos = None
    pending = None  # ('enter', side, info) or ('exit',) or ('flip', side, info)
    losers = 0
    realised = 0.0
    flat_k = cfg["flat_k"]
    checks = set(cfg.get("checks", CHECKS_00))
    skipped = 0

    def close(k, px, why):
        nonlocal pos, losers, realised
        pnl0 = pos["side"] * (px - pos["fill"]) * pos["shares"]
        if why == "stop" and pos.get("moved"):
            why = "keeper"
        trades.append({"date": x.date, "side": pos["side"], "ek": pos["k"], "xk": k, "fill": pos["fill"],
                       "exit": px, "stop": pos["stop0"], "shares": pos["shares"], "pnl0": pnl0,
                       "risk": pos["shares"] * abs(pos["fill"] - pos["stop0"]), "why": why})
        if pnl0 < 0:
            losers += 1
            realised += -pnl0
        pos = None

    def can_enter():
        if cfg.get("max_losses") is not None and losers >= cfg["max_losses"]:
            return False
        lim = cfg.get("day_limit")
        if lim is not None and realised + 100.0 > lim:
            return False
        return True

    def open_pos(k, side, info):
        nonlocal pos, skipped
        P, s, hi, lo, U, L = info
        fill = x.o[k]
        st = cfg["stop"]
        if st[0] == "usd":
            stop = P - side * st[1]
        elif st[0] == "pct_sig":
            stop = P * (1 - side * st[1] / 100.0)
        elif st[0] == "pct_fill":
            stop = fill * (1 - side * st[1] / 100.0)
        elif st[0] == "o1":
            line = hi * (1 + 0.76 * s) if side == 1 else lo * (1 - 0.76 * s)
            cap = P * (1 - side * 0.003)
            stop = max(line, cap) if side == 1 else min(line, cap)
        else:
            raise ValueError(st)
        if side * (fill - stop) <= 0:
            skipped += 1
            return
        if cfg["sizing"] == "risk100":
            ref = fill if st[0] == "pct_fill" else P
            shares = math.floor(100.0 / abs(ref - stop))
        else:
            shares = min(74, math.floor((200000.0 / 6.0) / fill))
        if shares < 1:
            skipped += 1
            return
        tgt = None
        if cfg.get("target_sig") is not None:
            tgt = fill * (1 + side * cfg["target_sig"] * s)
        take = None
        if cfg.get("take_usd") is not None:
            take = fill + side * cfg["take_usd"] / shares
        pos = {"side": side, "fill": fill, "stop": stop, "stop0": stop, "shares": shares, "tgt": tgt, "take": take,
               "k": k}

    for k in range(390):
        if x.present[k]:
            o, h, l = x.o[k], x.h[k], x.l[k]
            # at the open
            if pos is not None and k >= flat_k:
                close(k, o, "flat")
            if pending is not None and pending[0] in ("exit", "flip") and pos is not None:
                close(k, o, "signal")
            if pos is not None:
                sd = pos["side"]
                if sd * (o - pos["stop"]) <= 0:
                    close(k, o, "stop")
                elif pos["take"] is not None and sd * (o - pos["take"]) >= 0:
                    close(k, o, "take")
                elif pos["tgt"] is not None and sd * (o - pos["tgt"]) >= 0:
                    close(k, o, "target")
            if pending is not None and pending[0] in ("enter", "flip") and pos is None and k < flat_k:
                if can_enter():
                    open_pos(k, pending[1], pending[2])
            pending = None
            # inside the minute
            if pos is not None:
                sd = pos["side"]
                worst = l if sd == 1 else h
                if sd * (worst - pos["stop"]) <= 0:
                    close(k, pos["stop"], "stop")
                else:
                    best = h if sd == 1 else l
                    lv = []
                    if pos["take"] is not None and sd * (best - pos["take"]) >= 0:
                        lv.append((abs(pos["take"] - pos["fill"]), pos["take"], "take"))
                    if pos["tgt"] is not None and sd * (best - pos["tgt"]) >= 0:
                        lv.append((abs(pos["tgt"] - pos["fill"]), pos["tgt"], "target"))
                    if lv:
                        lv.sort()
                        close(k, lv[0][1], lv[0][2])
            if pos is not None and cfg.get("keeper"):
                keeper_step(pos, x.h[k], x.l[k])
        # at the end of minute k: a check decides for the next minute's open
        if k in checks and k + 1 < flat_k:
            want, info = nb_signal(x, sig, k, cfg["use_vwap"], cfg["pivot"], ema_day if cfg.get("f2") else None,
                                   cfg.get("f1", False))
            if cfg["mode"] == "check":
                if pos is not None:
                    if want != pos["side"]:
                        pending = ("flip", want, info) if want != 0 else ("exit",)
                elif want != 0:
                    pending = ("enter", want, info)
            else:
                if pos is None and want != 0:
                    pending = ("enter", want, info)
    if pos is not None:
        # only possible when flat_k is past the last bar (early close): close at the last close
        kk = max(k for k in range(390) if x.present[k])
        close(kk, x.c[kk], "flat")
    return trades, skipped


def keeper_step(pos, h, l):
    """The desk keeper: once the open profit reaches +$200 the stop locks +$100, then trails 0.5% behind the best
    price, only in the trade's favour. Moves the stop for the next minute."""
    sd = pos["side"]
    best = h if sd == 1 else l
    pos["best"] = best if pos.get("best") is None else (max(pos["best"], best) if sd == 1 else min(pos["best"], best))
    if sd * (pos["best"] - pos["fill"]) * pos["shares"] >= 200.0:
        lock = pos["fill"] + sd * 100.0 / pos["shares"]
        trail = pos["best"] * (1 - sd * 0.005)
        cand = max(lock, trail) if sd == 1 else min(lock, trail)
        if sd * (cand - pos["stop"]) > 0:
            pos["stop"] = cand
            pos["moved"] = True


def truncate_by_take(x, book_trades, take_usd, flat_k, keep_shares=False):
    """Original Cards v4: the line follows its book trade; the line is closed by the +$100 take (stop first),
    the book's own exit, or the 15:59 flat. Shares from the pot."""
    out = []
    for t in book_trades:
        sd = t["side"]
        shares = t["shares"] if keep_shares else min(74, math.floor((200000.0 / 6.0) / t["fill"]))
        take = t["fill"] + sd * take_usd / shares
        res = None
        for k in range(t["ek"], 390):
            if not x.present[k]:
                continue
            o, h, l = x.o[k], x.h[k], x.l[k]
            if k > t["ek"]:
                if k >= flat_k:
                    res = (k, o, "flat")
                    break
                if k == t["xk"] and t["why"] in ("signal", "flat"):
                    res = (k, t["exit"], t["why"])
                    break
                if sd * (o - t["stop"]) <= 0:
                    res = (k, o, "stop")
                    break
                if sd * (o - take) >= 0:
                    res = (k, o, "take")
                    break
            if k == t["xk"] and t["why"] == "stop":
                res = (k, t["exit"], t["why"])
                break
            best = h if sd == 1 else l
            if k == t["xk"] and t["why"] == "target":
                if sd * (best - take) >= 0 and abs(take - t["fill"]) < abs(t["exit"] - t["fill"]):
                    res = (k, take if k > t["ek"] or sd * (o - take) < 0 else o, "take")
                else:
                    res = (k, t["exit"], t["why"])
                break
            worst = l if sd == 1 else h
            if sd * (worst - t["stop"]) <= 0:
                res = (k, t["stop"], "stop")
                break
            best = h if sd == 1 else l
            if sd * (best - take) >= 0:
                res = (k, take, "take")
                break
            if k == t["xk"]:
                res = (k, t["exit"], t["why"])
                break
        k, px, why = res
        pnl0 = sd * (px - t["fill"]) * shares
        out.append({"date": x.date, "side": sd, "ek": t["ek"], "xk": k, "fill": t["fill"], "exit": px,
                    "stop": t["stop"], "shares": shares, "pnl0": pnl0,
                    "risk": shares * abs(t["fill"] - t["stop"]), "why": why})
    return out


# ------------------------------------------------------------------------------------------------------- JB-1
def bollinger(x, n=20, m=2.0):
    """Bollinger on the day's present 1-minute closes (no gap filling), population std. Returns per present-bar
    position lists: ks, mid, up, lo."""
    ks = [k for k in range(390) if x.present[k]]
    cl = [x.c[k] for k in ks]
    mid = [None] * len(ks)
    up = [None] * len(ks)
    lo = [None] * len(ks)
    for i in range(n - 1, len(ks)):
        w = cl[i - n + 1:i + 1]
        mu = sum(w) / n
        sd = math.sqrt(sum((a - mu) ** 2 for a in w) / n)
        mid[i], up[i], lo[i] = mu, mu + m * sd, mu - m * sd
    return ks, cl, mid, up, lo


def n90(x):
    """Crosses of session VWAP by the 1-minute close over the bars 09:30..10:59 (known at 11:00)."""
    cnt = 0
    prev = 0
    for k in range(K_1100):
        if not x.present[k]:
            continue
        d = x.c[k] - x.vwap[k]
        s = 1 if d > 0 else (-1 if d < 0 else 0)
        if s == 0:
            continue
        if prev != 0 and s != prev:
            cnt += 1
        prev = s
    return cnt


def sim_jb1_day(x, ema, cfg):
    """JB-1 v7 on one day. cfg: gate in {'none','g4','g4f2'}, first_sig_index (position in present bars),
    k4 (None or N90 threshold), last_entry_k (entries only at k < this), take_usd, flat_k, day_limit."""
    ks, cl, mid, up, lo = bollinger(x)
    trades = []
    pos = None
    pending = None
    realised = 0.0
    skipped = 0
    blocked_k4 = 0
    nn = n90(x) if cfg.get("k4") is not None else None
    sig_at = {}
    for i in range(max(cfg["first_sig_index"], 1), len(ks)):
        if mid[i] is None or mid[i - 1] is None:
            continue
        k = ks[i]
        side = 0
        if cl[i] > up[i] and mid[i] > mid[i - 1]:
            side = 1
        elif cl[i] < lo[i] and mid[i] < mid[i - 1]:
            side = -1
        if side and cfg.get("fresh") and up[i - 1] is not None:
            if (side == 1 and cl[i - 1] > up[i - 1]) or (side == -1 and cl[i - 1] < lo[i - 1]):
                side = 0
        if side:
            sig_at[k] = (side, mid[i], cl[i])
    flat_k = cfg["flat_k"]

    def gate_ok(k, side):
        g = cfg["gate"]
        if g == "none":
            return True
        e = ema[k]
        if e is None:
            return False
        P = x.c[k]
        if side == 1:
            ok = P > x.open0 and P > x.vwap[k] and e[0] > e[1]
        else:
            ok = P < x.open0 and P < x.vwap[k] and e[0] < e[1]
        if ok and cfg.get("f4") and f4_read(x, k + 1) == -side:
            ok = False
        if ok and g == "g4f2":
            # F2: DOWN if close < VWAP and EMA50 below its value 6 five-minute bars earlier; UP the mirror
            if side == 1 and (P < x.vwap[k] and e[0] < e[2]):
                ok = False
            if side == -1 and (P > x.vwap[k] and e[0] > e[2]):
                ok = False
        return ok

    def close(k, px, why):
        nonlocal pos, realised
        pnl0 = pos["side"] * (px - pos["fill"]) * pos["shares"]
        if why == "stop" and pos.get("moved"):
            why = "keeper"
        trades.append({"date": x.date, "side": pos["side"], "ek": pos["k"], "xk": k, "fill": pos["fill"],
                       "exit": px, "stop": pos["stop0"], "shares": pos["shares"], "pnl0": pnl0,
                       "risk": pos["shares"] * abs(pos["fill"] - pos["stop0"]), "why": why})
        if pnl0 < 0:
            realised += -pnl0
        pos = None

    for k in range(390):
        if x.present[k]:
            o, h, l = x.o[k], x.h[k], x.l[k]
            if pos is not None and k >= flat_k:
                close(k, o, "flat")
            if pos is not None:
                sd = pos["side"]
                if sd * (o - pos["stop"]) <= 0:
                    close(k, o, "stop")
                elif pos["take"] is not None and sd * (o - pos["take"]) >= 0:
                    close(k, o, "take")
            if pending is not None and pos is None and k < flat_k and k < cfg["last_entry_k"]:
                side, m_, P = pending
                lim = cfg.get("day_limit")
                if lim is None or realised + 100.0 <= lim:
                    stop = m_ - side * 0.10
                    cap = P * (1 - side * 0.0025)
                    stop = max(stop, cap) if side == 1 else min(stop, cap)
                    fill = o
                    if side * (P - stop) <= 0 or side * (fill - stop) <= 0:
                        skipped += 1
                    else:
                        shares = math.floor(100.0 / abs(P - stop))
                        if shares >= 1:
                            tk = cfg["take_usd"]
                            pos = {"side": side, "fill": fill, "stop": stop, "stop0": stop, "shares": shares,
                                   "k": k, "take": (fill + side * tk / shares) if tk is not None else None}
            pending = None
            if pos is not None:
                sd = pos["side"]
                worst = l if sd == 1 else h
                if sd * (worst - pos["stop"]) <= 0:
                    close(k, pos["stop"], "stop")
                else:
                    best = h if sd == 1 else l
                    if pos["take"] is not None and sd * (best - pos["take"]) >= 0:
                        close(k, pos["take"], "take")
            if pos is not None and cfg.get("keeper"):
                keeper_step(pos, h, l)
        # end of minute k: a signal on the completed bar k
        if k in sig_at and pos is None:
            side, m_, P = sig_at[k]
            if k + 1 < cfg["last_entry_k"] and gate_ok(k, side):
                cut = (nn is not None and nn >= cfg["k4"]) or (x.date in cfg.get("cut_days", ()))
                if cut and k + 1 >= K_1100:
                    blocked_k4 += 1
                else:
                    pending = (side, m_, P)
    if pos is not None:
        kk = max(k for k in range(390) if x.present[k])
        close(kk, x.c[kk], "flat")
    return trades, skipped, blocked_k4


# --------------------------------------------------------------------------------------------------------- main
def fmt(s):
    lines = ["  trades %d, win rate %.1f%%, avg R %+.4f (t %.2f), total $%.0f, avg $%.2f" % (
        s["trades"], 100 * s["win_rate"], s["avg_R"], s["t_R"], s["total_usd"], s["avg_usd"])]
    for name, v in s["periods"].items():
        lines.append("    %-20s trades %5d  $%10.0f  avg R %+.4f" % (name, v["trades"], v["usd"], v["avg_R"]))
    lines.append("    exits: " + ", ".join("%s %d" % kv for kv in sorted(s["exit_reasons"].items())))
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=os.environ.get("RESEARCH_DATA_QQQ", DEF_DATA))
    ap.add_argument("--out", default=DEF_OUT)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    cache = os.path.join(args.out, "_bars_cache.pkl")
    days = load(args.data, cache)
    sig = sigma_table(days)
    ema = ema5_table(days)
    tdays = [i for i, x in enumerate(days) if FIRST_TRADE_DAY <= x.date <= LAST_TRADE_DAY and x.full]
    report = []
    pr = report.append
    pr("Trade days used: %d (%s .. %s), full sessions only (>= 385 bars and a 15:54 bar)" % (
        len(tdays), days[tdays[0]].date, days[tdays[-1]].date))
    pr("Early-close or short sessions skipped in the range: %d" % sum(
        1 for x in days if FIRST_TRADE_DAY <= x.date <= LAST_TRADE_DAY and not x.full))
    pr("Ex-dividend days found from the daily adjusted close: %d" % sum(1 for x in days if x.div > 0))

    desk = dict(take_usd=100.0, sizing="risk100", flat_k=K_1554, day_limit=750.0)
    configs = {
        "card2_mp_desk": dict(desk, mode="check", use_vwap=True, pivot=True, stop=("usd", 2.70), max_losses=None),
        "card2_mp_desk_notake": dict(desk, mode="check", use_vwap=True, pivot=True, stop=("usd", 2.70),
                                     max_losses=None, take_usd=None),
        "card2_desk_0.40pct": dict(desk, mode="check", use_vwap=True, pivot=False, stop=("pct_sig", 0.40),
                                   max_losses=None),
        "o1_desk_maxloss4": dict(desk, mode="bracket", use_vwap=False, pivot=False, stop=("o1",), target_sig=1.5,
                                 max_losses=4),
        "o1_desk_nolimit": dict(desk, mode="bracket", use_vwap=False, pivot=False, stop=("o1",), target_sig=1.5,
                                max_losses=None, day_limit=None),
        "o1_desk_maxloss4_notake": dict(desk, mode="bracket", use_vwap=False, pivot=False, stop=("o1",),
                                        target_sig=1.5, max_losses=4, take_usd=None),
        "card2_mp_desk_keeper_notake": dict(desk, mode="check", use_vwap=True, pivot=True, stop=("usd", 2.70),
                                            max_losses=None, take_usd=None, keeper=True),
        "card2_mp_desk_keeper_take400": dict(desk, mode="check", use_vwap=True, pivot=True, stop=("usd", 2.70),
                                             max_losses=None, take_usd=400.0, keeper=True),
        "o1_desk_maxloss4_keeper_notake": dict(desk, mode="bracket", use_vwap=False, pivot=False, stop=("o1",),
                                               target_sig=1.5, max_losses=4, take_usd=None, keeper=True),
        "o1_desk_maxloss4_keeper_take400": dict(desk, mode="bracket", use_vwap=False, pivot=False, stop=("o1",),
                                                target_sig=1.5, max_losses=4, take_usd=400.0, keeper=True),
        "o1_desk_maxloss4_f2": dict(desk, mode="bracket", use_vwap=False, pivot=False, stop=("o1",), target_sig=1.5,
                                    max_losses=4, f2=True),
        "o1_desk_maxloss4_f2_keeper_notake": dict(desk, mode="bracket", use_vwap=False, pivot=False, stop=("o1",),
                                                  target_sig=1.5, max_losses=4, f2=True, take_usd=None, keeper=True),
        "card2_mp_desk_f1": dict(desk, mode="check", use_vwap=True, pivot=True, stop=("usd", 2.70), max_losses=None,
                                 f1=True),
        "card2_mp_desk_f1f2": dict(desk, mode="check", use_vwap=True, pivot=True, stop=("usd", 2.70),
                                   max_losses=None, f1=True, f2=True),
        "o1_desk_maxloss4_f1f2": dict(desk, mode="bracket", use_vwap=False, pivot=False, stop=("o1",), target_sig=1.5,
                                      max_losses=4, f1=True, f2=True),
        "o1mp_desk_maxloss4": dict(desk, mode="bracket", use_vwap=False, pivot=True, stop=("o1",), target_sig=1.5,
                                   max_losses=4),
    }
    allres = {}
    trade_dump = {}
    for name, cfg in configs.items():
        tr = []
        sk = 0
        for i in tdays:
            t, s = sim_nb_day(days[i], sig[i], cfg, ema[i])
            tr += t
            sk += s
        trade_dump[name] = tr
        allres[name] = {"cost0": summarize(tr, 0.0), "cost1": summarize(tr, 1.0), "skipped_fill_past_stop": sk}
    # Original Cards v4 (W3): book without take, line truncated by the +$100 take, pot sizing, flat 15:59
    w3 = {
        "w3_card2_v4": dict(mode="check", use_vwap=True, pivot=False, stop=("pct_fill", 1.0), take_usd=None,
                            sizing="pot", flat_k=K_1559, max_losses=None, day_limit=None),
        "w3_o1_v4": dict(mode="bracket", use_vwap=False, pivot=False, stop=("o1",), target_sig=1.5, take_usd=None,
                         sizing="pot", flat_k=K_1559, max_losses=4, day_limit=None),
    }
    w3["desk_card2_mp_take_no_reentry"] = dict(configs["card2_mp_desk"], take_usd=None, keep=True)
    w3["desk_o1_take_no_reentry"] = dict(configs["o1_desk_maxloss4"], take_usd=None, keep=True)
    for name, cfg in w3.items():
        tr = []
        for i in tdays:
            bk, _ = sim_nb_day(days[i], sig[i], cfg, ema[i])
            tr += truncate_by_take(days[i], bk, 100.0, cfg["flat_k"], cfg.get("keep", False))
        trade_dump[name] = tr
        allres[name] = {"cost0": summarize(tr, 0.0), "cost1": summarize(tr, 1.0)}

    # JB-1
    import random
    ALL_DAYS = set(days[i].date for i in tdays)
    n_k4 = sum(1 for i in tdays if n90(days[i]) >= 4)
    rng = random.Random(150)
    RANDOM_DAYS = set(rng.sample(sorted(ALL_DAYS), n_k4))
    jb_base = dict(take_usd=100.0, flat_k=K_1554, last_entry_k=K_1530, day_limit=750.0, first_sig_index=21,
                   gate="g4", k4=None)
    jbc = {
        "jb1_g4": jb_base,
        "jb1_g4_sig_from_20": dict(jb_base, first_sig_index=20),
        "jb1_g4_f2": dict(jb_base, gate="g4f2"),
        "jb1_g4_fresh": dict(jb_base, fresh=True),
        "jb1_g4_f4": dict(jb_base, f4=True),
        "jb1_g4_f4_k4": dict(jb_base, f4=True, k4=4),
        "jb1_g4_keeper_notake": dict(jb_base, take_usd=None, keeper=True),
        "jb1_g4_keeper_take400": dict(jb_base, take_usd=400.0, keeper=True),
        "jb1_g4_fresh_keeper_take400": dict(jb_base, take_usd=400.0, keeper=True, fresh=True),
        "jb1_g4_cut1100_alldays": dict(jb_base, cut_days=ALL_DAYS),
        "jb1_g4_cut1100_random": dict(jb_base, cut_days=RANDOM_DAYS),
        "jb1_g4_keeper_take400_k4": dict(jb_base, take_usd=400.0, keeper=True, k4=4),
        "jb1_nogate": dict(jb_base, gate="none"),
        "jb1_g4_k4": dict(jb_base, k4=4),
        "jb1_g4_k6": dict(jb_base, k4=6),
        "jb1_g4_k8": dict(jb_base, k4=8),
    }
    jbday = {}
    for name, cfg in jbc.items():
        tr = []
        sk = 0
        bl = 0
        perday = {}
        for i in tdays:
            t, s, b = sim_jb1_day(days[i], ema[i], cfg)
            tr += t
            sk += s
            bl += b
            perday[days[i].date] = t
        jbday[name] = perday
        trade_dump[name] = tr
        allres[name] = {"cost0": summarize(tr, 0.0), "cost1": summarize(tr, 1.0), "skipped_fill_past_stop": sk,
                        "blocked_by_k4": bl}

    # Batch 150 style paired daily comparison (variant minus base), JB-1 line only
    def daily_usd(perday, cost_c):
        return {d: sum(t["pnl0"] - 2 * cost_c / 100.0 * t["shares"] for t in ts) for d, ts in perday.items()}
    k4res = {}
    for base, var in (("jb1_g4", "jb1_g4_k4"), ("jb1_g4", "jb1_g4_k6"), ("jb1_g4", "jb1_g4_k8"),
                      ("jb1_g4_f4", "jb1_g4_f4_k4"), ("jb1_g4", "jb1_g4_cut1100_alldays"), ("jb1_g4", "jb1_g4_cut1100_random"),
                      ("jb1_g4_keeper_take400", "jb1_g4_keeper_take400_k4")):
        for c in (0.0, 1.0, 2.0):
            a = daily_usd(jbday[base], c)
            b = daily_usd(jbday[var], c)
            ds = sorted(a)
            diff = [b[d] - a[d] for d in ds]
            per = {}
            for pname, p0, p1 in PERIODS:
                sel = [b[d] - a[d] for d in ds if p0 <= d <= p1]
                per[pname] = {"days": len(sel), "diff_usd": sum(sel), "t": tstat(sel)}
            k4res["%s vs %s @%dc" % (var, base, int(c))] = {
                "days": len(diff), "diff_total_usd": sum(diff), "diff_mean": sum(diff) / len(diff),
                "t_daily_diff": tstat(diff), "days_changed": sum(1 for z in diff if abs(z) > 1e-9),
                "base_total": sum(a.values()), "variant_total": sum(b.values()), "periods": per}
    nn_days = [n90(days[i]) for i in tdays]
    k4info = {"days_N90_ge4": sum(1 for z in nn_days if z >= 4), "days_N90_ge6": sum(1 for z in nn_days if z >= 6),
              "days_N90_ge8": sum(1 for z in nn_days if z >= 8), "days": len(nn_days)}

    with open(os.path.join(args.out, "cards_rebuild_results.json"), "w") as f:
        json.dump({"results": allres, "k4": k4res, "k4_info": k4info,
                   "generated": datetime.datetime.now().isoformat()}, f, indent=1, default=str)
    with open(os.path.join(args.out, "cards_rebuild_trades.jsonl"), "w") as f:
        for name, tr in trade_dump.items():
            for t in tr:
                f.write(json.dumps(dict(t, line=name), default=str) + "\n")
    for name, r in allres.items():
        pr("\n== %s" % name)
        for c in ("cost0", "cost1"):
            pr(" %s:" % c)
            pr(fmt(r[c]))
        for kx in ("skipped_fill_past_stop", "blocked_by_k4"):
            if kx in r:
                pr("  %s: %d" % (kx, r[kx]))
    pr("\n== N90 days: %s" % json.dumps(k4info))
    for name, v in k4res.items():
        pr("\n== %s: days %d, changed %d, diff total $%.0f, mean $%.3f/day, t %.2f; base $%.0f, variant $%.0f" % (
            name, v["days"], v["days_changed"], v["diff_total_usd"], v["diff_mean"], v["t_daily_diff"],
            v["base_total"], v["variant_total"]))
        for pname, pv in v["periods"].items():
            pr("    %-20s diff $%9.0f  t %.2f" % (pname, pv["diff_usd"], pv["t"]))
    txt = "\n".join(report)
    with open(os.path.join(args.out, "cards_rebuild_out.txt"), "w") as f:
        f.write(txt + "\n")
    print(txt)


if __name__ == "__main__":
    sys.exit(main())
