#!/usr/bin/env python3
"""The strategy engine: rule cards, the strategy families and the picker.

A rule card (trader-desk/cards/*.json) names a family, its settings and a status:
  draft     runs in SHADOW mode only: its picks are logged and scored, never offered
  approved  its picks may be offered to you as trade candidates (still your YES)
  needs_card_text / not_buildable   listed, never run

Every family is long only, like the rest of the pack, and sees only bars that have
CLOSED by the moment it is asked about. A family returns the FIRST bar that met its
rule, so a pick never changes as later bars arrive: live and backtest agree.

Families, the five ideas plus the foundation strategies:
  orb                  opening-range breakout
  vwap_reclaim         below VWAP for a while, then a strong close back above it
  first_pullback       a strong move, the first pullback that holds VWAP, then a higher close
  trend_continuation   a trend day (mostly above VWAP), a new high of day after late morning
  liquidity_sweep      a dip under yesterday's low (or the range low) that is bought back fast
  volume_profile       a close above yesterday's value-area high (approximated from bars)
  noise_band           momentum out of the stock's usual intraday noise band (checked each 30 minutes)
  window30             the first 30 minutes' move, traded in the last 30 minutes
  basket               the strongest stocks of the basket against the index at a set time
  footprint            not buildable: needs bid/ask volume at each price, which bars do not carry
"""

import datetime
import glob
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import desk_core as core  # noqa: E402

STATUSES = ("draft", "approved", "needs_card_text", "not_buildable", "retired")
RUNNABLE = ("draft", "approved")
CARD_DIR = os.path.join(core.HERE, "cards")


# ---------------------------------------------------------------- cards

def load_cards(folder=None, only_runnable=False):
    folder = folder or CARD_DIR
    cards = []
    for path in sorted(glob.glob(os.path.join(folder, "*.json"))):
        if os.path.basename(path).startswith("_"):
            continue
        card = core.read_json(path)
        problems = validate_card(card)
        if problems:
            raise core.DeskError("%s: %s" % (os.path.basename(path), "; ".join(problems)))
        card["_file"] = os.path.basename(path)
        if only_runnable and card["status"] not in RUNNABLE:
            continue
        cards.append(card)
    ids = [c["id"] for c in cards]
    dup = sorted({i for i in ids if ids.count(i) > 1})
    if dup:
        raise core.DeskError("duplicate card ids: %s" % ", ".join(dup))
    return cards


def validate_card(card):
    p = []
    if not isinstance(card, dict):
        return ["a card is a JSON object"]
    for k in ("id", "name", "family", "status"):
        if not card.get(k):
            p.append("missing %s" % k)
    if card.get("status") and card["status"] not in STATUSES:
        p.append("status must be one of %s" % ", ".join(STATUSES))
    if card.get("status") in RUNNABLE and card.get("family") not in FAMILIES:
        p.append("unknown family %r" % card.get("family"))
    if card.get("status") == "approved" and not card.get("approved_by"):
        p.append("an approved card names who approved it (approved_by) and when (approved_on)")
    if card.get("side", "long") != "long":
        p.append("long only for now: the pack does not short")
    return p


# ---------------------------------------------------------------- context

class Ctx(object):
    """One symbol on one day at one moment: completed bars only."""

    def __init__(self, symbol, day, bars, now_ts, history=None, index_bars=None):
        self.symbol, self.day, self.now_ts = symbol, day, now_ts
        day_bars = core.regular(bars, day)
        self.sec = core.interval_of(day_bars) if len(day_bars) > 1 else 300
        self.bars = core.completed(day_bars, now_ts, self.sec)
        self.vwap = core.vwap_series(self.bars)
        self.history = history or {}          # {date: regular bars} for PRIOR days only
        self.index = core.completed(core.regular(index_bars or [], day), now_ts, self.sec) if index_bars else []
        prior = sorted(d for d in self.history if d < day)
        self.prev_day = prior[-1] if prior else None
        pb = self.history.get(self.prev_day) or []
        self.prev_close = pb[-1]["c"] if pb else None
        self.prev_high = max(b["h"] for b in pb) if pb else None
        self.prev_low = min(b["l"] for b in pb) if pb else None

    def end(self, i):
        return self.bars[i]["t"] + self.sec

    def at_or_after(self, i, hhmm):
        return self.end(i) >= core.ts_at(self.day, hhmm)

    def in_window(self, i, p):
        lo = core.ts_at(self.day, p.get("entries_from", "09:45"))
        hi = core.ts_at(self.day, p.get("entries_until", "15:30"))
        return lo <= self.end(i) <= hi


def _risk_exit(ctx, p, i, entry, natural_stop, or_rng=None):
    """Stop, target and time exit for a long entry. None if the stop is not below the entry."""
    spec = str(p.get("stop", "natural"))
    entry = round(float(entry), 2)          # prices in cents, like trader-exit
    stop = natural_stop
    if spec == "or_mid" and or_rng:
        stop = (or_rng[0] + or_rng[1]) / 2.0
    elif spec == "or_low" and or_rng:
        stop = or_rng[1]
    elif spec == "vwap":
        stop = ctx.vwap[i]
    elif spec.startswith("pct:"):
        stop = entry * (1 - float(spec[4:]) / 100.0)
    if stop is None:
        return None
    stop = core.cents_down(stop)
    if stop >= entry - 0.01:
        return None
    min_pct = float(p.get("min_stop_pct", 0.1))
    if (entry - stop) / entry * 100 < min_pct:
        return None
    if (entry - stop) / entry * 100 > float(p.get("max_stop_pct", 3.0)):
        return None                         # too wide for a day trade
    tgt = str(p.get("target", "2R")).upper()
    target = None
    if tgt.endswith("R"):
        e_c, risk_c = int(round(entry * 100)), int(round((entry - stop) * 100))
        target = int(round(e_c + float(tgt[:-1]) * risk_c)) / 100.0
    return {"entry": entry, "stop": stop, "target": target,
            "time_exit": p.get("time_exit", "15:55")}


def _pick(ctx, i, entry, natural_stop, score, why, p, or_rng=None):
    ex = _risk_exit(ctx, p, i, entry, natural_stop, or_rng)
    if not ex:
        return None
    b = ctx.bars[i]
    ex.update({"symbol": ctx.symbol, "signal_ts": ctx.end(i), "bar_ts": b["t"],
               "time": core.hm(ctx.end(i)), "score": round(float(score), 4), "why": why})
    return ex


def _avg_vol(bars, upto):
    vs = [b["v"] for b in bars[:upto]]
    return sum(vs) / float(len(vs)) if vs else 0.0


# ---------------------------------------------------------------- families (one symbol)

def fam_orb(ctx, p):
    mins = int(p.get("or_minutes", 15))
    rng = core.opening_range(ctx.bars, mins)
    if not rng:
        return None
    hi, lo, end = rng
    brk = float(p.get("min_break_pct", 0.0)) / 100.0
    vm = float(p.get("volume_mult", 0))
    for i, b in enumerate(ctx.bars):
        if b["t"] < end or not ctx.in_window(i, p):
            continue
        if b["c"] > hi * (1 + brk):
            if vm and b["v"] < vm * _avg_vol(ctx.bars, i):
                continue
            pct = (b["c"] / hi - 1) * 100
            return _pick(ctx, i, b["c"], (hi + lo) / 2.0, pct,
                         "closed %.2f above the %d-minute range high %.2f (+%.2f%%)" % (b["c"], mins, hi, pct),
                         p, (hi, lo))
    return None


def fam_vwap_reclaim(ctx, p):
    need = int(p.get("min_bars_below", 3))
    run, run_low = 0, None
    for i, b in enumerate(ctx.bars):
        v = ctx.vwap[i]
        if b["c"] < v:
            run += 1
            run_low = b["l"] if run_low is None else min(run_low, b["l"])
            continue
        if run >= need and b["c"] > b["o"] and ctx.in_window(i, p) and i > 0:
            rv = b["v"] / (_avg_vol(ctx.bars, i) or 1)
            return _pick(ctx, i, b["c"], run_low, rv,
                         "reclaimed VWAP %.2f after %d bars below; close %.2f, volume x%.1f"
                         % (v, run, b["c"], rv), p)
        run, run_low = 0, None
    return None


def fam_first_pullback(ctx, p):
    if not ctx.bars:
        return None
    o = ctx.bars[0]["o"]
    gain_need = float(p.get("min_gain_pct", 2.0)) / 100.0
    need_pb = int(p.get("pullback_bars", 2))
    hod, strong, pb, pb_low = 0.0, False, 0, None
    for i, b in enumerate(ctx.bars):
        if not strong:
            hod = max(hod, b["h"])
            if hod >= o * (1 + gain_need):
                strong = True
            continue
        if pb == 0 and b["h"] >= hod:
            hod = b["h"]
            continue
        if b["l"] <= ctx.vwap[i]:
            return None                     # the first pullback lost VWAP: no setup today
        prev = ctx.bars[i - 1]
        if pb >= need_pb and b["c"] > prev["h"] and ctx.in_window(i, p):
            g = (hod / o - 1) * 100
            return _pick(ctx, i, b["c"], pb_low, g,
                         "up %.1f%% from the open, %d-bar pullback held VWAP (low %.2f), close %.2f over %.2f"
                         % (g, pb, pb_low, b["c"], prev["h"]), p)
        pb += 1
        pb_low = b["l"] if pb_low is None else min(pb_low, b["l"])
    return None


def fam_trend_continuation(ctx, p):
    if not ctx.bars:
        return None
    o = ctx.bars[0]["o"]
    after = core.ts_at(ctx.day, p.get("after", "11:00"))
    count_from = core.ts_at(ctx.day, p.get("count_from", "10:00"))
    share = float(p.get("min_share_above_vwap", 0.9))
    gain = float(p.get("min_gain_pct", 1.0)) / 100.0
    hod = 0.0
    for i, b in enumerate(ctx.bars):
        prior_hod = hod
        hod = max(hod, b["h"])
        if ctx.end(i) <= after or not ctx.in_window(i, p):
            continue
        window = [k for k in range(i) if ctx.bars[k]["t"] >= count_from]
        if not window:
            continue
        above = sum(1 for k in window if ctx.bars[k]["c"] > ctx.vwap[k]) / float(len(window))
        if above >= share and b["c"] > prior_hod and b["c"] >= o * (1 + gain):
            g = (b["c"] / o - 1) * 100
            return _pick(ctx, i, b["c"], ctx.vwap[i], g,
                         "trend day: %.0f%% of bars above VWAP since %s, new high %.2f, +%.1f%% on the day"
                         % (above * 100, p.get("count_from", "10:00"), b["c"], g), p)
    return None


def fam_liquidity_sweep(ctx, p):
    ref_kind = p.get("reference", "prev_low")
    if ref_kind == "prev_low":
        ref = ctx.prev_low
        start = 0
    else:
        rng = core.opening_range(ctx.bars, int(p.get("or_minutes", 15)))
        if not rng:
            return None
        ref, start = rng[1], None
    if ref is None:
        return None
    within = int(p.get("reclaim_bars", 2))
    swept_at, low = None, None
    for i, b in enumerate(ctx.bars):
        if start is None and b["t"] < rng[2]:
            continue
        if swept_at is None:
            if b["l"] < ref:
                swept_at, low = i, b["l"]
                if b["c"] > ref and ctx.in_window(i, p):
                    return _pick(ctx, i, b["c"], low, (ref - low) / ref * 100,
                                 "swept %s %.2f to %.2f and closed back above in the same bar"
                                 % (ref_kind.replace("_", " "), ref, low), p)
            continue
        low = min(low, b["l"])
        if b["c"] > ref and i - swept_at <= within and ctx.in_window(i, p):
            return _pick(ctx, i, b["c"], low, (ref - low) / ref * 100,
                         "swept %s %.2f to %.2f, reclaimed it %d bar(s) later at %.2f"
                         % (ref_kind.replace("_", " "), ref, low, i - swept_at, b["c"]), p)
        if i - swept_at > within:
            return None
    return None


def value_area(bars, share=0.70, buckets=50):
    """(poc, val, vah) from bars: each bar's volume spread over its high-low range.
    An approximation: a real profile needs every trade's price."""
    if not bars:
        return None
    lo, hi = min(b["l"] for b in bars), max(b["h"] for b in bars)
    if hi <= lo:
        return lo, lo, hi
    step = (hi - lo) / buckets
    vol = [0.0] * buckets
    for b in bars:
        a = min(int((b["l"] - lo) / step), buckets - 1)
        z = min(int((b["h"] - lo) / step), buckets - 1)
        n = z - a + 1
        for k in range(a, z + 1):
            vol[k] += b["v"] / float(n)
    poc = max(range(buckets), key=lambda k: vol[k])
    total, have, a, z = sum(vol), vol[poc], poc, poc
    while total and have / total < share and (a > 0 or z < buckets - 1):
        left = vol[a - 1] if a > 0 else -1
        right = vol[z + 1] if z < buckets - 1 else -1
        if right >= left:
            z += 1
            have += vol[z]
        else:
            a -= 1
            have += vol[a]
    mid = lambda k: lo + (k + 0.5) * step  # noqa: E731
    return mid(poc), lo + a * step, lo + (z + 1) * step


def fam_volume_profile(ctx, p):
    va = value_area(ctx.history.get(ctx.prev_day) or [])
    if not va or not ctx.bars:
        return None
    poc, val, vah = va
    if ctx.bars[0]["o"] >= vah:
        return None                         # opened above value: not this setup
    for i, b in enumerate(ctx.bars):
        if b["c"] > vah and ctx.in_window(i, p):
            return _pick(ctx, i, b["c"], poc, (b["c"] / vah - 1) * 100,
                         "closed %.2f above yesterday's value-area high %.2f (POC %.2f, approximated from bars)"
                         % (b["c"], vah, poc), p)
    return None


def noise_sigma(history, day, lookback):
    """{minutes after the open: average |close/open - 1|} over the last `lookback` prior days."""
    prior = sorted(d for d in history if d < day)[-lookback:]
    acc = {}
    for d in prior:
        bars = history[d]
        if not bars:
            continue
        o = bars[0]["o"]
        sec = core.interval_of(bars) if len(bars) > 1 else 300
        open_ts = core.ts_at(d, core.OPEN)
        for b in bars:
            m = int((b["t"] + sec - open_ts) / 60)
            acc.setdefault(m, []).append(abs(b["c"] / o - 1))
    return {m: sum(v) / len(v) for m, v in acc.items() if len(v) >= max(3, lookback // 2)}


def fam_noise_band(ctx, p):
    sig = noise_sigma(ctx.history, ctx.day, int(p.get("lookback_days", 14)))
    if not sig or not ctx.bars or ctx.prev_close is None:
        return None
    o = ctx.bars[0]["o"]
    every = int(p.get("check_every_minutes", 30))
    mult = float(p.get("band_mult", 1.0))
    open_ts = core.ts_at(ctx.day, core.OPEN)
    for i, b in enumerate(ctx.bars):
        m = int((ctx.end(i) - open_ts) / 60)
        if m % every or m not in sig or not ctx.in_window(i, p):
            continue
        upper = max(o, ctx.prev_close) * (1 + mult * sig[m])
        if b["c"] > upper:
            natural = max(upper, ctx.vwap[i])
            return _pick(ctx, i, b["c"], natural, (b["c"] / upper - 1) * 100,
                         "closed %.2f above its noise band %.2f at %d minutes (usual move %.2f%%)"
                         % (b["c"], upper, m, sig[m] * 100), p)
    return None


def fam_window30(ctx, p):
    if ctx.prev_close is None or not ctx.bars:
        return None
    first = core.ts_at(ctx.day, p.get("first_until", "10:00"))
    enter = core.ts_at(ctx.day, p.get("enter_at", "15:30"))
    early = [k for k, b in enumerate(ctx.bars) if ctx.end(k) <= first]
    if not early:
        return None
    r1 = ctx.bars[early[-1]]["c"] / ctx.prev_close - 1
    if r1 * 100 < float(p.get("min_first_pct", 0.5)):
        return None
    for i, b in enumerate(ctx.bars):
        if ctx.end(i) == enter:
            return _pick(ctx, i, b["c"], None, r1 * 100,
                         "up %.2f%% from yesterday's close by %s; momentum into the close"
                         % (r1 * 100, p.get("first_until", "10:00")), dict(p, stop=p.get("stop", "pct:1")))
    return None


FAMILIES = {
    "orb": fam_orb, "vwap_reclaim": fam_vwap_reclaim, "first_pullback": fam_first_pullback,
    "trend_continuation": fam_trend_continuation, "liquidity_sweep": fam_liquidity_sweep,
    "volume_profile": fam_volume_profile, "noise_band": fam_noise_band, "window30": fam_window30,
    "basket": None,   # cross-sectional, below
    "orb_sip": None,  # cross-sectional, below
}


# ---------------------------------------------------------------- basket (whole universe)

def fam_basket(ctxs, p):
    """At `decide_at`, the stocks most ahead of the index since the open, above VWAP."""
    at = None
    out = []
    for ctx in ctxs:
        if not ctx.bars or not ctx.index:
            continue
        at = at or core.ts_at(ctx.day, p.get("decide_at", "10:00"))
        idx = [k for k, b in enumerate(ctx.bars) if ctx.end(k) == at]
        ii = [k for k, b in enumerate(ctx.index) if b["t"] + ctx.sec == at]
        if not idx or not ii:
            continue
        i = idx[0]
        b = ctx.bars[i]
        rs = (b["c"] / ctx.bars[0]["o"] - 1) - (ctx.index[ii[0]]["c"] / ctx.index[0]["o"] - 1)
        if rs * 100 < float(p.get("min_rel_pct", 0.5)) or b["c"] <= ctx.vwap[i]:
            continue
        rng = core.opening_range(ctx.bars, int(p.get("or_minutes", 30)))
        pk = _pick(ctx, i, b["c"], rng[1] if rng else ctx.vwap[i], rs * 100,
                   "%.2f%% ahead of the index since the open, above VWAP" % (rs * 100),
                   dict(p, stop=p.get("stop", "natural")), rng[:2] if rng else None)
        if pk:
            out.append(pk)
    return out


# ---------------------------------------------------------------- ORB on stocks in play

def daily_atr(history, day, n=14):
    """Average true range over the last n prior days, from intraday bars."""
    prior = sorted(d for d in history if d < day and history[d])[-(n + 1):]
    trs, prev_c = [], None
    for d in prior:
        b = history[d]
        h, l, c = max(x["h"] for x in b), min(x["l"] for x in b), b[-1]["c"]
        if prev_c is not None:
            trs.append(max(h, prev_c) - min(l, prev_c))
        prev_c = c
    trs = trs[-n:]
    return sum(trs) / len(trs) if len(trs) >= max(5, n // 2) else None


def fam_orb_sip(ctxs, p):
    """Zarattini, Barbon and Aziz (SSRN 4729284), long side: rank the stocks by the
    first 5 minutes' volume against their own last 14 days (relative volume), keep
    the top ones whose first bar is green, buy the moment price trades above that
    bar's high (a buy-stop), stop 0.10 x ATR(14) under the entry, hold to the close."""
    n = int(p.get("lookback_days", 14))
    cands = []
    for ctx in ctxs:
        if not ctx.bars:
            continue
        first = ctx.bars[0]
        if first["t"] != core.ts_at(ctx.day, core.OPEN) or ctx.end(0) > ctx.now_ts:
            continue
        prior = sorted(d for d in ctx.history if d < ctx.day and ctx.history[d])[-n:]
        if len(prior) < max(5, n // 2):
            continue
        firsts = [ctx.history[d][0]["v"] for d in prior]
        avg_first = sum(firsts) / float(len(firsts))
        daily_vol = sum(sum(x["v"] for x in ctx.history[d]) for d in prior) / float(len(prior))
        atr = daily_atr(ctx.history, ctx.day, n)
        if not avg_first or atr is None:
            continue
        rvol = first["v"] / avg_first
        if (first["o"] < float(p.get("min_price", 5)) or daily_vol < float(p.get("min_avg_volume", 1e6))
                or atr < float(p.get("min_atr", 0.5)) or rvol < float(p.get("min_rvol", 1.0))
                or first["c"] <= first["o"]):
            continue
        cands.append((rvol, ctx, atr))
    cands.sort(key=lambda x: (-x[0], x[1].symbol))
    out = []
    for rvol, ctx, atr in cands[:int(p.get("top_n", 5))]:
        level = ctx.bars[0]["h"]
        for i in range(1, len(ctx.bars)):
            b = ctx.bars[i]
            if not ctx.in_window(i, dict(p, entries_from=p.get("entries_from", "09:35"))):
                if ctx.end(i) > core.ts_at(ctx.day, p.get("entries_until", "15:30")):
                    break
                continue
            if b["h"] > level:
                entry = max(level + 0.01, b["o"])          # a gap over the level fills at the open
                pk = _pick(ctx, i, entry, entry - float(p.get("atr_stop", 0.10)) * atr, rvol,
                           "in play: first 5 minutes at %.1fx usual volume, green; broke %.2f; "
                           "stop 0.10 x ATR %.2f" % (rvol, level, atr),
                           dict(p, stop="natural", target=p.get("target", "none")))
                if pk:
                    pk["signal_ts"] = b["t"]              # filled inside this bar, not at its close
                    pk["time"] = core.hm(b["t"])
                    out.append(pk)
                break
    return out


# ---------------------------------------------------------------- the picker

def card_picks(card, ctxs, picks_per_card=3, regime_at=None):
    """The card's picks among the universe: first to trigger, best score on a tie.
    regime_at(ts) gives the market mood at the signal; a card with params.regimes
    only keeps picks made in one of those moods."""
    p = dict(card.get("params") or {})
    fam = card["family"]
    if fam == "basket":
        found = fam_basket(ctxs, p)
    elif fam == "orb_sip":
        found = fam_orb_sip(ctxs, p)
    else:
        f = FAMILIES[fam]
        found = [x for x in (f(c, p) for c in ctxs) if x]
    found.sort(key=lambda x: (x["signal_ts"], -x["score"], x["symbol"]))
    out, seen = [], set()
    for x in found:
        if x["symbol"] in seen:
            continue
        if regime_at:
            x["regime"] = regime_at(x["signal_ts"])
            if not allowed_by_regime(card, x["regime"]):
                continue
        seen.add(x["symbol"])
        x.update({"card": card["id"], "card_name": card["name"], "family": fam,
                  "card_status": card["status"], "mode": "offer" if card["status"] == "approved" else "shadow"})
        out.append(x)
        if len(out) >= int(card.get("picks_per_day", picks_per_card)):
            break
    return out


def build_contexts(symbols, day, now_ts, bars_by_symbol, history_by_symbol, index_bars):
    out = []
    for s in symbols:
        bars = bars_by_symbol.get(s) or []
        if not bars:
            continue
        out.append(Ctx(s, day, bars, now_ts, history_by_symbol.get(s) or {}, index_bars))
    return out


def run_cards(cards, ctxs, picks_per_card=3, regime_at=None):
    picks = []
    for card in cards:
        if card["status"] not in RUNNABLE:
            continue
        picks.extend(card_picks(card, ctxs, picks_per_card, regime_at))
    return picks


def regime(index_bars, day, at_ts, prev_close=None, sec=300):
    """Market mood from the index (QQQ) up to at_ts: trend_up, trend_down or chop."""
    bars = core.completed(core.regular(index_bars or [], day), at_ts, sec)
    if not bars:
        return {"label": "unknown"}
    o, c = bars[0]["o"], bars[-1]["c"]
    v = core.vwap_series(bars)[-1]
    ret = (c / o - 1) * 100
    crosses = 0
    vw = core.vwap_series(bars)
    for k in range(1, len(bars)):
        if (bars[k - 1]["c"] - vw[k - 1]) * (bars[k]["c"] - vw[k]) < 0:
            crosses += 1
    if ret > 0.3 and c > v and crosses <= 3:
        label = "trend_up"
    elif ret < -0.3 and c < v and crosses <= 3:
        label = "trend_down"
    else:
        label = "chop"
    gap = round((o / prev_close - 1) * 100, 2) if prev_close else None
    return {"label": label, "index_from_open_pct": round(ret, 2), "index_vs_vwap": "above" if c > v else "below",
            "vwap_crosses": crosses, "gap_pct": gap}


def allowed_by_regime(card, reg):
    want = (card.get("params") or {}).get("regimes")
    return not want or reg.get("label") in want


def day_of(ts):
    return core.ny_of_ts(ts).date()


def today_from(now):
    return now.date() if isinstance(now, datetime.datetime) else now
