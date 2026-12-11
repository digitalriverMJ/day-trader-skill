#!/usr/bin/env python3
"""The index book: rule cards that trade ONE instrument (QQQ), long and short.
SHADOW ONLY: every signal is logged and scored, nothing is ever offered or placed.

Approved by Jose on 3 Dec 2026 as a shadow forward test of library Cards 2 and 46,
with a control line for Card 2 (same rule, checks moved 15 minutes).

Families
  noise_band        Card 2, Zarattini, Aziz and Barbon (SSRN 4824172).
                    sigma(m) = mean over the previous 14 days of |close at minute m / day open - 1|.
                    UB = max(open, prev close - dividend) x (1 + sigma); LB = min(...) x (1 - sigma).
                    At each check (minute closes at 10:00, 10:30, ... by default): long if the close
                    is above UB and above VWAP, short if below LB and below VWAP, else flat.
                    The change is made at the next minute's open. Flat at the close.
  narrow_range_orb  Card 46, Crabel narrow range (Ewan Li rule). Armed if yesterday was NR4, NR7
                    or an inside day. stretch = mean over the previous 10 sessions of
                    min(high - open, open - low). Bands = today's open +/- stretch. From 09:30 to
                    10:29 the first touch of a band enters (long upper, short lower; a minute that
                    touches both is skipped). Stop at the other band (1R). Once 1R in profit the stop
                    trails 1R behind the best price. Flat at 15:59.
  mix               a frozen mix of already-tested lines in one account (desk_mix.py; research batch 40).

Scoring: 1-minute bars, costs (commission per share with a minimum, slippage per share each
side), a bar touching the stop counts as stopped, a minute opening through the stop exits at
its open. Sizing: "1x" (full equity at the entry price) or "risk_1pct_4x" (risk 1% of
equity at the stop, at most 4x). Results are the account's daily return per card.

Book rules (Rule 5 for index cards, approved 3 Dec 2026): a card is FLAGGED for Jose and
Major at a 5% drawdown and STOPPED at 10%. No verdict before 60 trading days. Graduation
bar: 60+ trading days, 100+ trades, positive after costs; then Jose decides. Rules never
change during a test: a change restarts the count.
"""

import datetime
import glob
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import desk_core as core  # noqa: E402
import desk_mix as mixm  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
CARD_DIR = os.path.join(HERE, "index_cards")
VARIANT_DIR = os.path.join(HERE, "variant_cards")   # Jose's altered versions: shadow only, never traded
MIX_DIR = os.path.join(HERE, "mix_cards")           # shadow mixes of tested lines (research batch 40)
BOOK_DIR = os.path.join("trader", "desk", "index")
JOURNAL = os.path.join(BOOK_DIR, "journal.jsonl")
STATE = os.path.join(BOOK_DIR, "state.json")
REPORTS = os.path.join("trader", "desk", "reports")
FAMILIES = ("noise_band", "narrow_range_orb", "mix")
STATUSES = ("draft", "approved", "retired")
SIZING = ("1x", "risk_1pct_4x")

DEFAULT_BOOK = {
    "symbol": "QQQ",
    "start_equity": 100000,
    "costs": {"slippage_cents": 1, "commission_per_share": 0.0035, "min_commission": 0.35},
    "flag_drawdown_pct": 5,
    "stop_drawdown_pct": 10,
    "min_days_before_verdict": 60,
    "graduation": {"min_trading_days": 60, "min_trades": 100},
}


# ---------------------------------------------------------------- calendar

def _thanksgiving_friday(y):
    d = datetime.date(y, 11, 1)
    d += datetime.timedelta(days=(3 - d.weekday()) % 7)
    return d + datetime.timedelta(days=22)


def is_early_close(day):
    """1:00 p.m. closes: the day after Thanksgiving, Christmas Eve and July 3 when the
    exchange opens that day. History back to 2016, then the live calendar."""
    if day.year >= 2026:
        return day.isoformat() in core.NYSE_EARLY_CLOSE
    if day == _thanksgiving_friday(day.year):
        return True
    return day in {datetime.date(y, 12, 24) for y in (2018, 2019, 2020, 2024, 2025)} | \
        {datetime.date(y, 7, 3) for y in (2017, 2018, 2019, 2023, 2024, 2025)}


def close_hhmm(day):
    return "13:00" if is_early_close(day) else "16:00"


def session_bars(bars, day):
    """Regular-session 1-minute bars of one date (early closes respected)."""
    lo, hi = core.ts_at(day, "09:30"), core.ts_at(day, close_hhmm(day))
    seen, out = set(), []
    for b in sorted(bars, key=lambda x: x["t"]):
        if lo <= b["t"] < hi and b["t"] not in seen:
            seen.add(b["t"])
            out.append(b)
    return out


# ---------------------------------------------------------------- cards

def validate(card):
    p = []
    for k in ("id", "name", "family", "status", "symbol"):
        if not card.get(k):
            p.append("missing %s" % k)
    if card.get("book") != "index":
        p.append('an index card says "book": "index"')
    if card.get("family") not in FAMILIES:
        p.append("family must be one of %s" % ", ".join(FAMILIES))
    if card.get("status") not in STATUSES:
        p.append("status must be one of %s" % ", ".join(STATUSES))
    if card.get("status") == "approved" and not card.get("approved_by"):
        p.append("an approved card names who approved it (approved_by) and when (approved_on)")
    if card.get("family") == "mix":
        ms = (card.get("params") or {}).get("members") or []
        if not ms or any(m.get("id") not in mixm.MEMBERS for m in ms):
            p.append("a mix lists its members, each one of %s" % ", ".join(mixm.MEMBERS))
        elif abs(sum(float(m.get("weight", 0)) for m in ms) - 1.0) > 1e-6:
            p.append("a mix's weights add up to 1")
    if (card.get("params") or {}).get("sizing", "1x") not in SIZING:
        p.append("sizing must be one of %s" % ", ".join(SIZING))
    return p


def load_cards(folder=None, only_running=False):
    """The cards in folder; by default the original cards plus the variants (variant_cards/)."""
    out = []
    folders = [folder] if folder else [CARD_DIR, VARIANT_DIR, MIX_DIR]
    paths = [p for f in folders for p in sorted(glob.glob(os.path.join(f, "*.json")))]
    for path in paths:
        card = core.read_json(path)
        bad = validate(card)
        if bad:
            raise core.DeskError("%s: %s" % (os.path.basename(path), "; ".join(bad)))
        if only_running and card["status"] == "retired":
            continue
        out.append(card)
    return out


# ---------------------------------------------------------------- helpers

def vwap_line(bars):
    pv = vv = 0.0
    out = []
    for b in bars:
        pv += (b["h"] + b["l"] + b["c"]) / 3.0 * b["v"]
        vv += b["v"]
        out.append(pv / vv if vv else b["c"])
    return out


def minute_of(b, t0):
    """1 for the 09:30 bar (it closes at 09:31), 30 for the bar closing at 10:00."""
    return (b["t"] - t0) // 60 + 1


def moves(bars):
    o, t0 = bars[0]["o"], bars[0]["t"]
    return {minute_of(b, t0): abs(b["c"] / o - 1) for b in bars}


def sigma_from(history, n=14, min_n=10):
    """history: list of {minute: |move|} for the previous days, oldest first."""
    last = history[-n:]
    sig = {}
    for m in set().union(*last) if last else ():
        vals = [h[m] for h in last if m in h]
        if len(vals) >= min_n:
            sig[m] = sum(vals) / len(vals)
    return sig


def positions_to_trades(bars, target, final=True):
    """target[i] = position wanted after minute i closes (1 long, -1 short, 0 flat).
    Changes fill at the next minute's open; at the close everything is flat (if final)."""
    trades, pos, entry, et = [], 0, None, None
    n = len(bars)
    for i in range(n):
        want = target[i]
        last = i == n - 1
        if last and final:
            want = 0
        if want == pos:
            continue
        if last and not final:
            break  # the next minute has not happened yet
        px, t = (bars[i]["c"], bars[i]["t"] + 60) if last else (bars[i + 1]["o"], bars[i + 1]["t"])
        if pos != 0:
            trades.append({"side": pos, "entry_t": et, "entry": entry, "exit_t": t, "exit": px,
                           "why_exit": "close" if last else "signal"})
        pos, entry, et = want, px, t
    open_pos = None
    if pos != 0:
        open_pos = {"side": pos, "entry_t": et, "entry": entry}
    return trades, open_pos


# ---------------------------------------------------------------- Card 2

def pivots_for(daily, day):
    """Major's floor pivots (batch 88): the PP of the previous calendar week and of the previous calendar
    month, from daily rows {iso date: {h, l, c}} before `day`. None if a full previous period is missing."""
    keys = sorted(k for k in daily if k < day.isoformat())
    if not keys:
        return None
    out = {}
    for name, f in (("w", lambda d: d.isocalendar()[:2]), ("m", lambda d: (d.year, d.month))):
        cur = f(day)
        rows = [(k, daily[k]) for k in keys if f(datetime.date.fromisoformat(k)) != cur]
        if not rows:
            return None
        pk = f(datetime.date.fromisoformat(rows[-1][0]))
        per = [r for k, r in rows if f(datetime.date.fromisoformat(k)) == pk]
        first = datetime.date.fromisoformat(keys[0])
        if f(first) == pk:               # the data starts inside that period: not a full period
            return None
        h, lo, c = max(r["h"] for r in per), min(r["l"] for r in per), per[-1]["c"]
        out[name] = (h + lo + c) / 3.0
    return out


def pivot_ok(side, close, pv):
    """Card 2 MP / O1 MP side filter: longs only above BOTH the weekly and monthly PP, shorts only below both."""
    if not pv:
        return False
    return (close > pv["w"] and close > pv["m"]) if side > 0 else (close < pv["w"] and close < pv["m"])


def noise_band_day(card, bars, history, prev_close, dividend=0.0, final=True, pivots=None):
    """One day of Card 2. history = list of moves() dicts for the previous days. pivots: pivots_for(), used
    only by cards with params.pivot_filter (Card 2 MP, O1 MP)."""
    p = card.get("params") or {}
    every = int(p.get("check_every_min", 30))
    offset = int(p.get("check_offset_min", 0))
    n = int(p.get("sigma_days", 14))
    sig = sigma_from(history, n, int(p.get("sigma_min_days", 10)))
    if not bars or not sig or prev_close is None or len(history) < n:
        return [], None, []
    o, t0 = bars[0]["o"], bars[0]["t"]
    pc = prev_close - (dividend or 0.0)
    up, lo = max(o, pc), min(o, pc)
    vw = vwap_line(bars)
    pf = bool(p.get("pivot_filter"))
    if p.get("exit") == "band_stop_target":
        return band_stop_target_day(bars, sig, up, lo, vw, p, final, pivots if pf else None, pf)
    target, cur, checks = [], 0, []
    for i, b in enumerate(bars):
        m = minute_of(b, t0)
        if m >= 30 + offset and (m - offset) % every == 0:
            s = sig.get(m)
            if s is None:
                cur = 0
            else:
                ub, lb = up * (1 + s), lo * (1 - s)
                cur = 1 if (b["c"] > ub and b["c"] > vw[i]) else (-1 if (b["c"] < lb and b["c"] < vw[i]) else 0)
                if card.get("long_only") and cur < 0:
                    cur = 0
                if cur and pf and not pivot_ok(cur, b["c"], pivots):
                    cur = 0
                checks.append({"t": b["t"] + 60, "close": b["c"], "upper": round(ub, 4), "lower": round(lb, 4),
                               "vwap": round(vw[i], 4), "position": cur})
        target.append(cur)
    if p.get("bracket_stop_pct") is not None:
        at_check = {c["t"] - 60: c["position"] for c in checks}
        sig_i = {i: at_check[bars[i]["t"]] for i in range(len(bars)) if bars[i]["t"] in at_check}
        for i in range(len(bars)):
            m = minute_of(bars[i], t0)
            if m >= 30 + offset and (m - offset) % every == 0 and i not in sig_i:
                sig_i[i] = 0                     # a check without sigma wants flat, as Card 2
        trades, open_pos = checks_bracket_trades(bars, sig_i, float(p["bracket_stop_pct"]) / 100.0,
                                                 float(p["bracket_target_pct"]) / 100.0, final)
        return trades, open_pos, checks
    if p.get("exit") == "stop_target":
        at_check = {c["t"] - 60: c["position"] for c in checks}
        sig = {i: at_check[bars[i]["t"]] for i in range(len(bars)) if bars[i]["t"] in at_check}
        trades, open_pos = stop_target_trades(bars, sig, float(p.get("stop_pct", 1.0)) / 100.0,
                                              float(p.get("target_pct", 2.0)) / 100.0, final)
        return trades, open_pos, checks
    trades, open_pos = positions_to_trades(bars, target, final)
    return trades, open_pos, checks


def checks_bracket_trades(bars, sig, sp, tp, final=True):
    """Card 2 MP (batch 89 C2-MP-BR): Card 2's check exits PLUS a bracket on every entry: stop entry -/+ sp,
    take-profit entry +/- tp. At a check the wanted position (sig = {minute index: 1, -1, 0}) fills at the
    next minute's open: flat or the other side closes the trade (a flip enters the other side at once); after
    a stop or target, a later check that wants long or short enters again. A minute opening through the stop
    exits at its open; stop first if one minute touches both. Flat at the last minute's close (if final)."""
    n = len(bars)
    trades, pos, entry, et, st, tg, ek = [], 0, None, None, None, None, 0

    def done(px, t, why):
        trades.append({"side": pos, "entry_t": et, "entry": entry, "stop": round(st, 4), "target": round(tg, 4),
                       "exit_t": t, "exit": px, "why_exit": why})

    for k in range(n):
        b = bars[k]
        if pos:
            if k > ek and ((pos > 0 and b["o"] <= st) or (pos < 0 and b["o"] >= st)):
                done(b["o"], b["t"], "stop")
                pos = 0
            elif (pos > 0 and b["l"] <= st) or (pos < 0 and b["h"] >= st):
                done(st, b["t"], "stop")
                pos = 0
            elif (pos > 0 and b["h"] >= tg) or (pos < 0 and b["l"] <= tg):
                done(max(tg, b["o"]) if pos > 0 else min(tg, b["o"]), b["t"], "target")
                pos = 0
        if k == n - 1:
            if pos and final:
                done(b["c"], b["t"] + 60, "close")
                pos = 0
            break
        if k in sig:
            w, nb = sig[k], bars[k + 1]
            if pos and w != pos:
                done(nb["o"], nb["t"], "signal")
                pos = 0
            if w and not pos:
                pos, entry, et, ek = w, nb["o"], nb["t"], k + 1
                st, tg = entry * (1 - pos * sp), entry * (1 + pos * tp)
    open_pos = {"side": pos, "entry_t": et, "entry": entry, "stop": round(st, 4), "target": round(tg, 4)} if pos else None
    return trades, open_pos


def stop_target_trades(bars, sig, sp, tp, final=True):
    """Variant exit (Mauricio v1): enter on the noise-band signal at a check (next minute's open); exit
    ONLY at the stop (entry -/+ sp), the target (entry +/- tp) or the close. After an exit, a later check
    may enter again. A minute touching both levels counts as the stop; a gap through a level fills at
    the open. sig = {minute index of a check: wanted position (1, -1, 0)}."""
    trades, n, k = [], len(bars), 0
    for i in sorted(sig):
        if i < k or sig[i] == 0:
            continue
        if i + 1 >= n:
            break
        side, j0 = sig[i], i + 1
        entry, et = bars[j0]["o"], bars[j0]["t"]
        st, tg = entry * (1 - side * sp), entry * (1 + side * tp)
        done = None
        for j in range(j0, n):
            b = bars[j]
            if j > j0 and ((side > 0 and b["o"] <= st) or (side < 0 and b["o"] >= st)):
                done = (b["o"], b["t"], "stop")
            elif j > j0 and ((side > 0 and b["o"] >= tg) or (side < 0 and b["o"] <= tg)):
                done = (b["o"], b["t"], "target")
            elif (side > 0 and b["l"] <= st) or (side < 0 and b["h"] >= st):
                done = (st, b["t"], "stop")
            elif (side > 0 and b["h"] >= tg) or (side < 0 and b["l"] <= tg):
                done = (tg, b["t"], "target")
            elif j == n - 1 and final:
                done = (b["c"], b["t"] + 60, "close")
            if done:
                trades.append({"side": side, "entry_t": et, "entry": entry, "stop": round(st, 4),
                               "target": round(tg, 4), "exit_t": done[1], "exit": done[0], "why_exit": done[2]})
                k = j + 1
                break
        if not done:
            return trades, {"side": side, "entry_t": et, "entry": entry, "stop": round(st, 4), "target": round(tg, 4)}
        if done[2] == "close":
            break
    return trades, None


def band_stop_target_day(bars, sig, up, lo, vw, p, final=True, pivots=None, pivot_filter=False):
    """Variant exit (O1, research batches 23-24): at each check from minute 30 to 360 (10:00 ... 15:30)
    a close above UB goes long, below LB short (VWAP only if p["vwap"]), at the next minute's open.
    Stop = the band line -/+ stop_sigma x sigma, never farther than stop_cap_pct of the entry; target =
    entry +/- target_sigma x sigma. Exits ONLY at the stop, the target or the close of the minute before
    15:59 (12:59 on early closes). A minute touching both counts as the stop; a minute opening through
    the stop exits at its open. A later check may enter again; no new entry after max_losses losers."""
    sk, tk = float(p.get("stop_sigma", 0.24)), float(p.get("target_sigma", 1.5))
    cap = float(p.get("stop_cap_pct", 0.3)) / 100.0
    max_losses, last_check = int(p.get("max_losses", 4)), int(p.get("last_check_min", 360))
    use_vwap = bool(p.get("vwap", False))
    t0, n = bars[0]["t"], len(bars)
    day = core.ny_of_ts(t0).date()
    end_ts = core.ts_at(day, "12:59" if is_early_close(day) else "15:59")
    end = max([k for k in range(n) if bars[k]["t"] < end_ts] or [0])
    day_done = final or bars[end]["t"] >= end_ts - 60          # the minute before 15:59 is here
    trades, checks, losses, i = [], [], 0, 0
    while i < end:
        b = bars[i]
        m = minute_of(b, t0)
        s = sig.get(m)
        if losses < max_losses and 30 <= m <= last_check and m % 30 == 0 and s:
            ub, lb = up * (1 + s), lo * (1 - s)
            side = 1 if b["c"] > ub else -1 if b["c"] < lb else 0
            if side and use_vwap and not ((side > 0 and b["c"] > vw[i]) or (side < 0 and b["c"] < vw[i])):
                side = 0
            if side and pivot_filter and not pivot_ok(side, b["c"], pivots):
                side = 0
            checks.append({"t": b["t"] + 60, "close": b["c"], "upper": round(ub, 4), "lower": round(lb, 4),
                           "vwap": round(vw[i], 4), "position": side})
            if side:
                ke = i + 1
                entry, et = bars[ke]["o"], bars[ke]["t"]
                stop = (ub if side > 0 else lb) * (1 - side * sk * s)
                if (entry - stop) * side > cap * entry:
                    stop = entry - side * cap * entry
                if (entry - stop) * side > 0.01:
                    target = entry * (1 + side * tk * s)
                    done = None
                    for k in range(ke, end + 1):
                        x = bars[k]
                        if k > ke and ((side > 0 and x["o"] <= stop) or (side < 0 and x["o"] >= stop)):
                            done = (x["o"], x["t"], "stop", k)
                        elif (side > 0 and x["l"] <= stop) or (side < 0 and x["h"] >= stop):
                            done = (stop, x["t"], "stop", k)
                        elif (side > 0 and x["h"] >= target) or (side < 0 and x["l"] <= target):
                            done = (target, x["t"], "target", k)
                        if done:
                            break
                    if done is None:
                        lvl = {"side": side, "entry_t": et, "entry": entry, "stop": round(stop, 4),
                               "target": round(target, 4)}
                        if not day_done:
                            return trades, lvl, checks
                        done = (bars[end]["c"], bars[end]["t"] + 60, "close", end)
                    trades.append({"side": side, "entry_t": et, "entry": entry, "stop": round(stop, 4),
                                   "target": round(target, 4), "exit_t": done[1], "exit": done[0],
                                   "why_exit": done[2]})
                    if (done[0] - entry) * side < 0:
                        losses += 1
                    i = done[3] + 1
                    continue
        i += 1
    return trades, None, checks


# ---------------------------------------------------------------- Card 46

def armed(daily_prev):
    """daily_prev: previous sessions [{o,h,l,c}], oldest first, yesterday last."""
    if len(daily_prev) < 10:
        return False, None
    y = daily_prev[-1]

    def rng(r):
        return r["h"] - r["l"]
    nr4 = rng(y) <= min(rng(r) for r in daily_prev[-4:])
    nr7 = len(daily_prev) >= 7 and rng(y) <= min(rng(r) for r in daily_prev[-7:])
    inside = y["h"] <= daily_prev[-2]["h"] and y["l"] >= daily_prev[-2]["l"]
    why = [w for w, ok in (("NR4", nr4), ("NR7", nr7), ("inside day", inside)) if ok]
    return bool(why), why


def walk(bars, k, side, entry, stop, trail=False, target=None, last=None):
    r0 = abs(entry - stop)
    best = entry
    last = len(bars) - 1 if last is None else last
    for i in range(k, last + 1):
        b = bars[i]
        if i > k and ((side > 0 and b["o"] <= stop) or (side < 0 and b["o"] >= stop)):
            return b["o"], b["t"], "gap"
        if (side > 0 and b["l"] <= stop) or (side < 0 and b["h"] >= stop):
            return stop, b["t"], "stop"
        if target is not None and ((side > 0 and b["h"] >= target) or (side < 0 and b["l"] <= target)):
            return target, b["t"], "target"
        if trail:
            best = max(best, b["h"]) if side > 0 else min(best, b["l"])
            if side > 0 and best - entry >= r0:
                stop = max(stop, best - r0)
            if side < 0 and entry - best >= r0:
                stop = min(stop, best + r0)
    return bars[last]["c"], bars[last]["t"] + 60, "close"


def narrow_range_day(card, bars, daily_prev, day, final=True):
    p = card.get("params") or {}
    ok, why = armed(daily_prev)
    if not ok or not bars:
        return [], None, {"armed": False}
    n = int(p.get("stretch_days", 10))
    stretch = sum(min(r["h"] - r["o"], r["o"] - r["l"]) for r in daily_prev[-n:]) / n
    if stretch <= 0:
        return [], None, {"armed": False}
    o = bars[0]["o"]
    up, dn = o + stretch, o - stretch
    info = {"armed": True, "why": why, "upper": round(up, 4), "lower": round(dn, 4), "stretch": round(stretch, 4)}
    end_entry = core.ts_at(day, p.get("entry_until", "10:30"))
    flat = core.ts_at(day, "12:59" if is_early_close(day) else p.get("flat_at", "15:59"))
    last = len(bars) - 1
    while last > 0 and bars[last]["t"] >= flat:
        last -= 1
    max_trades = int(p.get("max_trades", 1))      # 1 = Card 46 as tested; more = re-entries (Card 46C)
    trades, k = [], 0
    while k < len(bars) and len(trades) < max_trades:
        b = bars[k]
        if b["t"] >= end_entry:
            break
        hu, hd = b["h"] >= up, b["l"] <= dn
        if hu and hd:
            info["skipped"] = "both bands in one minute"
            break
        if not (hu or hd):
            k += 1
            continue
        side = 1 if hu else -1
        if card.get("long_only") and side < 0:
            info["skipped"] = "short signal, long-only card"
            break
        entry = max(up, b["o"]) if side > 0 else min(dn, b["o"])
        stop = dn if side > 0 else up
        day_over = final and bars[-1]["t"] >= flat - 60
        if not day_over and not final:
            # live: report the open position, exit decided later
            px, t, how = walk(bars, k, side, entry, stop, trail=True, last=len(bars) - 1)
            if how == "close":
                return trades, {"side": side, "entry_t": b["t"], "entry": entry, "stop": stop}, info
        else:
            px, t, how = walk(bars, k, side, entry, stop, trail=True, last=last)
        trades.append({"side": side, "entry_t": b["t"], "entry": entry, "stop": stop, "exit_t": t,
                       "exit": px, "why_exit": how})
        if how == "close":
            break
        k = next((i for i in range(k + 1, len(bars)) if bars[i]["t"] > t), len(bars))
    return trades, None, info


# ---------------------------------------------------------------- scoring

def trade_return(tr, sizing, costs, equity):
    """Account return of one trade, costs included."""
    slip = float(costs.get("slippage_cents", 1)) / 100.0
    comm = float(costs.get("commission_per_share", 0.0035))
    mn = float(costs.get("min_commission", 0.35))
    side = tr["side"]
    e = tr["entry"] + side * slip
    x = tr["exit"] - side * slip
    if sizing == "risk_1pct_4x" and tr.get("stop") is not None and abs(tr["entry"] - tr["stop"]) > 0:
        shares = min(4.0 * equity / e, 0.01 * equity / abs(tr["entry"] - tr["stop"]))
    else:
        shares = equity / e
    gross = side * (x - e) * shares
    cost = 2 * max(mn, comm * shares)
    return (gross - cost) / equity


def day_result(card, day, bars, history, prev_close, dividend, daily_prev, book, equity, final=True, mix=None,
               pivots=None):
    """{card, date, trades, open, ret, info} for one card on one day. mix: a desk_mix.MixData (mix cards)."""
    fam = card["family"]
    if fam == "mix":
        ctx = mix.context(day, bars, history, prev_close, dividend, daily_prev)
        return mixm.mix_day(card, ctx, sys.modules[__name__], book, equity, final)
    if fam == "noise_band":
        trades, open_pos, info = noise_band_day(card, bars, history, prev_close, dividend, final, pivots)
        info = {"checks": info}
        if (card.get("params") or {}).get("pivot_filter"):
            info["pivots"] = {k: round(v, 2) for k, v in pivots.items()} if pivots else None
    else:
        trades, open_pos, info = narrow_range_day(card, bars, daily_prev, day, final)
    sizing = (card.get("params") or {}).get("sizing", "1x")
    costs = book.get("costs", DEFAULT_BOOK["costs"])
    eq, ret = equity, 0.0
    for tr in trades:
        r = trade_return(tr, sizing, costs, eq)
        tr["ret"] = round(r, 6)
        tr["entry_time"] = core.hm(tr["entry_t"])
        tr["exit_time"] = core.hm(tr["exit_t"])
        ret = (1 + ret) * (1 + r) - 1
        eq *= 1 + r
    return {"kind": "index_day", "card": card["id"], "date": day.isoformat(), "symbol": card["symbol"],
            "trades": trades, "open": open_pos, "ret": round(ret, 6), "info": info,
            "mode": "shadow"}


# ---------------------------------------------------------------- the book

def book_cfg(cfg):
    b = dict(DEFAULT_BOOK)
    b.update(cfg.get("index_book") or {})
    return b


def apply(state, res, book):
    """Update one card's running account; returns the status change, if any."""
    s = state.setdefault(res["card"], {"equity": float(book["start_equity"]), "peak": float(book["start_equity"]),
                                       "status": "running", "days": 0, "trades": 0, "dates": [],
                                       "max_dd_pct": 0.0, "started": res["date"]})
    if res["date"] in s["dates"]:
        return None
    s["dates"].append(res["date"])
    s["days"] += 1
    s["trades"] += len(res["trades"])
    s["equity"] *= 1 + res["ret"]
    s["peak"] = max(s["peak"], s["equity"])
    dd = (1 - s["equity"] / s["peak"]) * 100
    s["dd_pct"] = round(dd, 2)
    s["max_dd_pct"] = round(max(s["max_dd_pct"], dd), 2)
    change = None
    if dd >= float(book["stop_drawdown_pct"]) and s["status"] != "stopped":
        s["status"], change = "stopped", "STOPPED: drawdown %.1f%% reached the %s%% stop" % (dd, book["stop_drawdown_pct"])
    elif dd >= float(book["flag_drawdown_pct"]) and s["status"] == "running":
        s["status"], change = "flagged", "FLAGGED: drawdown %.1f%% reached %s%%" % (dd, book["flag_drawdown_pct"])
    return change


def graduation(s, book):
    g = book.get("graduation", {})
    if not s:
        return "not started"
    if s.get("status") == "stopped":
        return "stopped at the drawdown limit: the test failed"
    net = s["equity"] / float(book["start_equity"]) - 1
    need = []
    if s["days"] < int(g.get("min_trading_days", 60)):
        need.append("%d more trading days" % (int(g.get("min_trading_days", 60)) - s["days"]))
    if s["trades"] < int(g.get("min_trades", 100)):
        need.append("%d more trades" % (int(g.get("min_trades", 100)) - s["trades"]))
    if need:
        return "too early (%s)" % ", ".join(need)
    if net <= 0:
        return "meets the size bar but is not positive after costs"
    return "meets the graduation bar: Jose decides"


def stats(rets, dates):
    n = len(rets)
    if n < 2:
        return {"days": n}
    m = sum(rets) / n
    sd = math.sqrt(sum((r - m) ** 2 for r in rets) / (n - 1)) or 1e-12
    eq = pk = 1.0
    mdd = 0.0
    years = {}
    for r, d in zip(rets, dates):
        eq *= 1 + r
        pk = max(pk, eq)
        mdd = max(mdd, 1 - eq / pk)
        years.setdefault(d[:4], []).append(r)
    by_year = {}
    for y, v in sorted(years.items()):
        e = 1.0
        for r in v:
            e *= 1 + r
        by_year[y] = round((e - 1) * 100, 1)
    return {"days": n, "total_pct": round((eq - 1) * 100, 1), "sharpe": round(m / sd * math.sqrt(252), 2),
            "t": round(m / (sd / math.sqrt(n)), 2), "max_dd_pct": round(mdd * 100, 1), "by_year": by_year}


# ---------------------------------------------------------------- running over many days

class Series(object):
    """Everything the cards need, built day by day from 1-minute bars and daily bars.
    minute_bars_for(day) -> that day's bars; daily: {iso: {o,h,l,c,div}} (official daily bars);
    others: {symbol: function(day) -> bars} for the other symbols a mix needs (SPY, the big five)."""

    def __init__(self, days, minute_bars_for, daily, others=None):
        self.days = list(days)
        self.minute_bars_for = minute_bars_for
        self.daily = daily
        self.dkeys = sorted(daily)
        self.others = others or {}

    def context(self, i, history):
        day = self.days[i]
        iso = day.isoformat()
        prev = [k for k in self.dkeys if k < iso]
        prev_close = self.daily[prev[-1]]["c"] if prev else None
        div = (self.daily.get(iso) or {}).get("div", 0.0)
        daily_prev = [self.daily[k] for k in prev[-12:]]
        return day, prev_close, div, daily_prev


def run_days(cards, series, book, journal_path=None, state=None, progress=None):
    """Score every card on every day in order. Returns {card: (rets, dates)} and the state."""
    state = {} if state is None else state
    out = {c["id"]: ([], []) for c in cards}
    mix = mixm.MixData(series, sys.modules[__name__]) if any(c["family"] == "mix" for c in cards) else None
    history = []
    for i, day in enumerate(series.days):
        bars = session_bars(series.minute_bars_for(day), day)
        if len(bars) < (150 if is_early_close(day) else 300):
            continue
        day, prev_close, div, daily_prev = series.context(i, history)
        for c in cards:
            st = state.get(c["id"])
            eq = st["equity"] if st else float(book["start_equity"])
            res = day_result(c, day, bars, history, prev_close, div, daily_prev, book, eq, mix=mix,
                             pivots=pivots_for(series.daily, day))
            change = apply(state, res, book)
            if change:
                res["status_change"] = change
            out[c["id"]][0].append(res["ret"])
            out[c["id"]][1].append(res["date"])
            if journal_path:
                core.append_jsonl(journal_path, res)
        history.append(moves(bars))
        history = history[-30:]
        if progress:
            progress(i + 1, len(series.days), day)
    return out, state


def history_before(series, day, keep=30):
    """moves() of the full sessions before `day`, oldest first."""
    hist = []
    for d in series.days:
        if d >= day:
            break
        bars = session_bars(series.minute_bars_for(d), d)
        if len(bars) >= (150 if is_early_close(d) else 300):
            hist.append(moves(bars))
    return hist[-keep:]


def score_one_day(cards, series, day, book, state, today_bars=None, final=True):
    """Results for one day (end of day when final, or the session so far when not)."""
    hist = history_before(series, day)
    bars = session_bars(today_bars if today_bars is not None else series.minute_bars_for(day), day)
    iso = day.isoformat()
    prev = [k for k in series.dkeys if k < iso]
    prev_close = series.daily[prev[-1]]["c"] if prev else None
    div = (series.daily.get(iso) or {}).get("div", 0.0)
    daily_prev = [series.daily[k] for k in prev[-12:]]
    mix = mixm.MixData(series, sys.modules[__name__]) if any(c["family"] == "mix" for c in cards) else None
    out = []
    for c in cards:
        st = state.get(c["id"])
        eq = st["equity"] if st else float(book["start_equity"])
        out.append(day_result(c, day, bars, hist, prev_close, div, daily_prev, book, eq, final, mix=mix,
                              pivots=pivots_for(series.daily, day)))
    return out, len(bars)


def report(day, results, state, book):
    iso = day.isoformat()
    L = ["# Index book %s (SHADOW: nothing was placed)" % iso, "",
         "QQQ only, long and short, scored on full-market 1-minute bars with costs "
         "(%(slippage_cents)s cent slippage each side, $%(commission_per_share)s a share)." % book["costs"], ""]
    for r in results:
        s = state.get(r["card"], {})
        L.append("## %s: %+.2f%% today" % (r["card"], r["ret"] * 100))
        if s.get("status") != "running":
            L.append("**Status: %s**" % s.get("status", "?").upper())
        for tr in r["trades"]:
            L.append("- %s %s at %.2f, out %s at %.2f (%s): %+.3f%%" % (
                "LONG" if tr["side"] > 0 else "SHORT", tr["entry_time"], tr["entry"], tr["exit_time"], tr["exit"],
                tr["why_exit"], tr["ret"] * 100))
        if not r["trades"]:
            L.append("- no trade")
        if r.get("status_change"):
            L.append("- **%s: for Jose and Major**" % r["status_change"])
        L.append("- running: %d days, %d trades, %+.2f%% since %s, drawdown %.1f%% (worst %.1f%%). %s" % (
            s.get("days", 0), s.get("trades", 0), (s.get("equity", book["start_equity"]) / float(book["start_equity"]) - 1) * 100,
            s.get("started", iso), s.get("dd_pct", 0), s.get("max_dd_pct", 0), graduation(s, book)))
        L.append("")
    path = os.path.join(REPORTS, "index-%s.md" % iso)
    text = "\n".join(L)
    os.makedirs(REPORTS, exist_ok=True)
    with open(path, "w") as f:
        f.write(text + "\n")
    return path, text
