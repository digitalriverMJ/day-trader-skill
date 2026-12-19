#!/usr/bin/env python3
"""Independent re-test of the EMA cards (batch 148 rules) and of the EMA chop-exit Test 3.

Written from the pre-registration text only (research/batch148_prereg.md, research/ema_cards_prereg.md,
research/ema_chop_exit_prereg.md and the card files). It does not import or copy any other research module.
Purpose: an audit by a second coder, so that the grader is not the author.

Outputs (numbers) go ONLY to trader/research/audit/ema/ (outside git). This file holds no results.

Usage:
  python3 -I research/audit_ema_rebuild.py run DATA_DIR [--tag=_x] [switch=0|1 ...]   # simulate every line
  python3 -I research/audit_ema_rebuild.py causal DATA_DIR   # truncation check of every card's signals
DATA_DIR holds QQQ-1min-{year}.json (rows [unix_ts, o, h, l, c, v, vwap]); an optional
../qqq_ext/QQQ-1min-2026-ext.json extends 2026 to 10 Dec.

Reading choices (each is listed again in the audit report):
- regular session = bars stamped 09:30..15:59 New York time; minute index m = minutes since 09:30.
- early-close sessions (NYSE calendar list below) keep only bars before 13:00; they feed the indicators only.
- trade days: 2016-04-01..2026-12-10, not an early close, >= 385 regular bars, a 15:54 bar.
- 5/15/60-minute bucket k = m // tf; it closes at clock end tf*(k+1) and is read only at a bar open at or after it.
- on a 1-minute bar m (E5), the "last closed 5-minute bar" is the last bucket with end <= m (the bucket that
  contains m is still forming).
- stop order entry level is not rounded; stops are rounded to the cent away from the entry.
- a signal opens an order only when the line is flat after the exits at that open; otherwise it is ignored.
- $750 limit: realised loss = max(0, -sum of today's net P&L at the run's cost level).
- market entries (E4, E5, E8): no trade when the fill open is at or beyond the stop.
"""
import json
import math
import os
import random
import sys
import datetime as dt
from zoneinfo import ZoneInfo

NY = ZoneInfo("America/New_York")
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(REPO, "trader", "research", "audit", "ema")

FIRST_TRADE = "2016-04-01"
LAST_TRADE = "2026-12-10"
FLAT_M = 384          # 15:54
NAN = float("nan")

EARLY_CLOSES = {
    "2016-11-25",
    "2017-07-03", "2017-11-24",
    "2018-07-03", "2018-11-23", "2018-12-24",
    "2019-07-03", "2019-11-29", "2019-12-24",
    "2020-11-27", "2020-12-24",
    "2021-11-26",
    "2022-11-25",
    "2023-07-03", "2023-11-24",
    "2024-07-03", "2024-11-29", "2024-12-24",
    "2025-07-03", "2025-11-28", "2025-12-24",
    "2026-11-27", "2026-12-24",
}


def floorc(x):
    return math.floor(x * 100 + 1e-6) / 100


def ceilc(x):
    return math.ceil(x * 100 - 1e-6) / 100


# ----------------------------------------------------------------------------------------------------------------
# data
# ----------------------------------------------------------------------------------------------------------------

def load_sessions(data_dir):
    files = [os.path.join(data_dir, "QQQ-1min-%d.json" % y) for y in range(2016, 2027)]
    ext = os.path.join(os.path.dirname(os.path.normpath(data_dir)), "..", "qqq_ext", "QQQ-1min-2026-ext.json")
    ext = os.path.normpath(ext)
    if not os.path.exists(ext):
        ext = os.path.normpath(os.path.join(data_dir, "..", "..", "qqq_ext", "QQQ-1min-2026-ext.json"))
    if os.path.exists(ext):
        files.append(ext)
    hour_cache = {}
    days = {}
    for f in files:
        with open(f) as fh:
            rows = json.load(fh)
        for r in rows:
            ts = int(r[0])
            hk = ts // 3600
            base = hour_cache.get(hk)
            if base is None:
                t = dt.datetime.fromtimestamp(hk * 3600, NY)
                base = (t.strftime("%Y-%m-%d"), t.hour * 60 + t.minute)
                hour_cache[hk] = base
            mo = base[1] + (ts % 3600) // 60 - 570
            if mo < 0 or mo >= 390:
                continue
            d = days.setdefault(base[0], {})
            if mo not in d:
                d[mo] = (float(r[1]), float(r[2]), float(r[3]), float(r[4]), float(r[5]))
    sessions = []
    for date in sorted(days):
        bars = days[date]
        early = date in EARLY_CLOSES
        ms = sorted(m for m in bars if (m < 210 or not early))
        if not ms:
            continue
        s = {"date": date, "early": early, "m": ms,
             "o": [bars[m][0] for m in ms], "h": [bars[m][1] for m in ms], "l": [bars[m][2] for m in ms],
             "c": [bars[m][3] for m in ms], "v": [bars[m][4] for m in ms]}
        # session VWAP on typical price, cumulative from 09:30
        cpv = 0.0
        cv = 0.0
        vw = []
        for i in range(len(ms)):
            tp = (s["h"][i] + s["l"][i] + s["c"][i]) / 3.0
            cpv += tp * s["v"][i]
            cv += s["v"][i]
            vw.append(cpv / cv if cv > 0 else tp)
        s["vwap"] = vw
        s["hi"] = max(s["h"])
        s["lo"] = min(s["l"])
        sessions.append(s)
    return sessions


def is_trade_day(s):
    return (FIRST_TRADE <= s["date"] <= LAST_TRADE and not s["early"] and len(s["m"]) >= 385
            and FLAT_M in set(s["m"]))


# ----------------------------------------------------------------------------------------------------------------
# bar series and EMAs (one implementation shared by every card)
# ----------------------------------------------------------------------------------------------------------------

class Series:
    def clone(self):
        o = Series(self.tf, self.ns)
        for key in ("day", "k", "end", "o", "h", "l", "c", "v", "vwap"):
            setattr(o, key, list(getattr(self, key)))
        o.ema = {n: list(v) for n, v in self.ema.items()}
        o._sum = dict(self._sum)
        o._last = dict(self._last)
        o.day_start = dict(self.day_start)
        return o

    def __init__(self, tf, ns):
        self.tf = tf
        self.ns = ns
        self.day = []
        self.k = []
        self.end = []
        self.o = []
        self.h = []
        self.l = []
        self.c = []
        self.v = []
        self.vwap = []
        self.ema = {n: [] for n in ns}
        self._sum = {n: 0.0 for n in ns}
        self._last = {n: NAN for n in ns}
        self.day_start = {}

    def add_day(self, di, s, upto=None):
        """Append the buckets of session s (bars with m < upto when upto is given)."""
        tf = self.tf
        self.day_start[di] = len(self.c)
        cur = None
        ms = s["m"]
        for i in range(len(ms)):
            m = ms[i]
            if upto is not None and m >= upto:
                break
            k = m // tf
            if cur is None or cur[0] != k:
                if cur is not None:
                    self._push(di, cur)
                cur = [k, s["o"][i], s["h"][i], s["l"][i], s["c"][i], s["v"][i], s["vwap"][i]]
            else:
                if s["h"][i] > cur[2]:
                    cur[2] = s["h"][i]
                if s["l"][i] < cur[3]:
                    cur[3] = s["l"][i]
                cur[4] = s["c"][i]
                cur[5] += s["v"][i]
                cur[6] = s["vwap"][i]
        if cur is not None:
            self._push(di, cur)

    def _push(self, di, b):
        idx = len(self.c)
        self.day.append(di)
        self.k.append(b[0])
        self.end.append(self.tf * (b[0] + 1))
        self.o.append(b[1])
        self.h.append(b[2])
        self.l.append(b[3])
        self.c.append(b[4])
        self.v.append(b[5])
        self.vwap.append(b[6])
        close = b[4]
        for n in self.ns:
            if idx < n:
                self._sum[n] += close
                if idx == n - 1:
                    self._last[n] = self._sum[n] / n
                val = self._last[n] if idx == n - 1 else NAN
            else:
                a = 2.0 / (n + 1)
                self._last[n] = a * close + (1 - a) * self._last[n]
                val = self._last[n]
            # warm-up: usable only from index 3n-1
            self.ema[n].append(val if idx >= 3 * n - 1 else NAN)

    def last_closed(self, di, t):
        """Index of the last bar whose clock end <= t on day di, else the last bar of an earlier day."""
        st = self.day_start.get(di, len(self.c))
        j = st - 1
        i = st
        while i < len(self.c) and self.day[i] == di:
            if self.end[i] <= t:
                j = i
            else:
                break
            i += 1
        return j


def build_series(sessions, upto_day=None, upto_min=None):
    s5 = Series(5, (8, 9, 20, 21, 50, 200))
    s15 = Series(15, (9, 20))
    s60 = Series(60, (8, 21))
    for di, s in enumerate(sessions):
        if upto_day is not None and di > upto_day:
            break
        up = upto_min if (upto_day is not None and di == upto_day) else None
        s5.add_day(di, s, up)
        s15.add_day(di, s, up)
        s60.add_day(di, s, up)
    return s5, s15, s60


# ----------------------------------------------------------------------------------------------------------------
# card signals.  A signal = (E, kind, side, level, stop, wstart, wend)
#   E: minute index of the first bar open at which it may act; kind 'stop' (stop order working minutes
#   wstart..wend) or 'mkt' (market at the first bar open at or after E).
# Exit flags: dict E -> (exit_long, exit_short) from 5-minute closes.
# ----------------------------------------------------------------------------------------------------------------

def today_idx(S, di):
    st = S.day_start[di]
    out = []
    i = st
    while i < len(S.c) and S.day[i] == di:
        out.append(i)
        i += 1
    return out


def gt(a, b):
    return a > b  # nan-safe: any nan -> False


def sig_e1like(S, S15, S60, sess, di, which):
    e9, e20, e200 = S.ema[9], S.ema[20], S.ema[200]
    lo_e, hi_e = (15, 330) if which in ("E1", "E1-200") else (15, 360)
    sigs = []
    xf = {}
    for g in today_idx(S, di):
        E = S.end[g]
        xf[E] = (gt(e20[g], e9[g]), gt(e9[g], e20[g]))
        if not (lo_e <= E <= hi_e):
            continue
        if g < 1:
            continue
        c, h, l = S.c[g], S.h[g], S.l[g]
        up = gt(e9[g], e20[g]) and e9[g - 1] <= e20[g - 1] and gt(c, e20[g])
        dn = gt(e20[g], e9[g]) and e9[g - 1] >= e20[g - 1] and gt(e20[g], c)
        if which == "E1-200":
            up = up and gt(c, e200[g])
            dn = dn and gt(e200[g], c)
        if which == "E7":
            up = up and gt(c, S.vwap[g])
            dn = dn and gt(S.vwap[g], c)
        if up:
            lev = h + 0.01
            st = l - 0.01
            if which == "E7":
                st = max(st, lev * 0.99)
            sigs.append((E, "stop", 1, lev, floorc(st), E, E + 4))
        elif dn:
            lev = l - 0.01
            st = h + 0.01
            if which == "E7":
                st = min(st, lev * 1.01)
            sigs.append((E, "stop", -1, lev, ceilc(st), E, E + 4))
    return sigs, xf


def sig_e3(S, S15, S60, sess, di):
    e8, e21 = S.ema[8], S.ema[21]
    h8, h21 = S60.ema[8], S60.ema[21]

    def zone(g, side):
        if side == 1:
            return S.c[g] <= e8[g] and S.c[g] >= e21[g]
        return S.c[g] >= e8[g] and S.c[g] <= e21[g]

    sigs = []
    for g in today_idx(S, di):
        E = S.end[g]
        for side in (1, -1):
            if not zone(g, side):
                continue
            L = 0
            j = g
            while j >= 0 and zone(j, side) and L < 6:
                L += 1
                j -= 1
            if L < 2 or L > 4:
                continue
            s = g - L
            if s < 3:
                continue
            if side == 1:
                ok = (gt(e8[s], e21[s]) and gt(e8[s], e8[s - 3]) and gt(e21[s], e21[s - 3])
                      and gt(e8[s] - e21[s], e8[s - 3] - e21[s - 3]))
            else:
                ok = (gt(e21[s], e8[s]) and gt(e8[s - 3], e8[s]) and gt(e21[s - 3], e21[s])
                      and gt(e21[s] - e8[s], e21[s - 3] - e8[s - 3]))
            if not ok:
                continue
            zb = range(s + 1, g + 1)
            if side == 1:
                lev = max(S.h[x] for x in zb) + 0.01
                st = floorc(min(min(S.l[x] for x in zb), e21[g]) - 0.01)
            else:
                lev = min(S.l[x] for x in zb) - 0.01
                st = ceilc(max(max(S.h[x] for x in zb), e21[g]) + 0.01)
            if math.isnan(st):
                continue
            R = abs(lev - st)
            hj = S60.last_closed(di, E)
            if hj >= 0 and not math.isnan(h8[hj]) and not math.isnan(h21[hj]):
                if side == 1:
                    edge = min(h8[hj], h21[hj])
                    if lev < edge and edge - lev < 2 * R:
                        continue
                else:
                    edge = max(h8[hj], h21[hj])
                    if lev > edge and lev - edge < 2 * R:
                        continue
            else:
                continue
            sigs.append((E, "stop", side, lev, st, E, E + 4))
    return sigs, {}


def sig_e5(S, S15, S60, sess, di, prev_sess):
    e9, e21, e50 = S.ema[9], S.ema[21], S.ema[50]
    ms, o, h, l, c, v = sess["m"], sess["o"], sess["h"], sess["l"], sess["c"], sess["v"]
    pv = (prev_sess["v"][-20:] if prev_sess else [])
    allv = pv + v
    off = len(pv)
    st0 = S.day_start[di]
    idxs = today_idx(S, di)
    xf = {}
    for g in idxs:
        xf[S.end[g]] = (gt(e21[g], S.c[g]), gt(S.c[g], e21[g]))

    def setup(g, side):
        if g < 3:
            return False
        if side == 1:
            return (gt(e9[g], e21[g]) and gt(e21[g], e50[g]) and gt(e9[g], e9[g - 3]) and gt(e21[g], e21[g - 3])
                    and gt(e50[g], e50[g - 3]) and gt(S.c[g], e21[g]) and gt(S.c[g], e50[g]))
        return (gt(e21[g], e9[g]) and gt(e50[g], e21[g]) and gt(e9[g - 3], e9[g]) and gt(e21[g - 3], e21[g])
                and gt(e50[g - 3], e50[g]) and gt(e21[g], S.c[g]) and gt(e50[g], S.c[g]))

    sigs = []
    arms = {1: None, -1: None}  # side -> (arm_minute, extreme); one arm per side, independent
    gi = 0
    lastg = st0 - 1
    for i in range(len(ms)):
        m = ms[i]
        while gi < len(idxs) and S.end[idxs[gi]] <= m:
            lastg = idxs[gi]
            gi += 1
        g = lastg
        if g < 0:
            continue
        ref = e21[g]
        if math.isnan(ref):
            arms = {1: None, -1: None}
            continue
        j = off + i
        volok = j >= 20 and v[i] > sum(allv[j - 20:j]) / 20.0
        fired = {1: False, -1: False}
        for side in (1, -1):
            a = arms[side]
            if a is None:
                continue
            am, ext = a
            if m - am > 5:
                arms[side] = None
                continue
            ext = min(ext, l[i]) if side == 1 else max(ext, h[i])
            arms[side] = (am, ext)
            if side == 1:
                trig = c[i] > o[i] and c[i] > ref and volok and setup(g, 1)
                cancel = c[i] < ref
            else:
                trig = c[i] < o[i] and c[i] < ref and volok and setup(g, -1)
                cancel = c[i] > ref
            if trig:
                if side == 1:
                    st = floorc(max(e50[g], ext - 0.01))
                else:
                    st = ceilc(min(e50[g], ext + 0.01))
                sigs.append((m + 1, "mkt", side, None, st, m + 1, m + 1))
                if not OPT["e5_arm_survives_trigger"]:
                    arms[side] = None
                fired[side] = True
            elif cancel:
                arms[side] = None
        need = OPT["e5_setup_at_arm"]
        if not fired[1] and l[i] <= ref and c[i] >= ref and (setup(g, 1) or not need):
            arms[1] = (m, l[i])
        if not fired[-1] and h[i] >= ref and c[i] <= ref and (setup(g, -1) or not need):
            arms[-1] = (m, h[i])
    return sigs, xf


def sig_e4(S, S15, S60, sess, di):
    e20 = S.ema[20]
    orh = max(sess["h"][i] for i in range(len(sess["m"])) if sess["m"][i] < 30)
    orl = min(sess["l"][i] for i in range(len(sess["m"])) if sess["m"][i] < 30)
    sigs = []
    for g in today_idx(S, di):
        E = S.end[g]
        if not (35 <= E <= 145) or g < 2:
            continue
        c, o = S.c[g], S.o[g]
        if OPT["e4_pull_own_bar"]:
            pl = S.l[g - 1] <= e20[g - 1] or S.l[g] <= e20[g]
            ph = S.h[g - 1] >= e20[g - 1] or S.h[g] >= e20[g]
        else:
            pl = min(S.l[g - 1], S.l[g]) <= e20[g]
            ph = max(S.h[g - 1], S.h[g]) >= e20[g]
        if gt(c, orh) and pl and gt(c, e20[g]) and c > o:
            sigs.append((E, "mkt", 1, None, floorc(min(S.l[g - 2], S.l[g - 1], S.l[g]) - 0.01), E, E))
        elif gt(orl, c) and ph and gt(e20[g], c) and c < o:
            sigs.append((E, "mkt", -1, None, ceilc(max(S.h[g - 2], S.h[g - 1], S.h[g]) + 0.01), E, E))
    return sigs, {}


def sig_e8(S, S15, S60, sess, di):
    e9 = S.ema[9]
    sigs = []
    xf = {}
    for g in today_idx(S, di):
        E = S.end[g]
        vw = S.vwap[g]
        xf[E] = (gt(vw, e9[g]), gt(e9[g], vw))
        if not (10 <= E <= 360) or g < 1 or S.day[g - 1] != di:
            continue
        if gt(e9[g], vw) and e9[g - 1] <= S.vwap[g - 1]:
            sigs.append((E, "mkt", 1, None, floorc(S.l[g] - 0.01), E, E))
        elif gt(vw, e9[g]) and e9[g - 1] >= S.vwap[g - 1]:
            sigs.append((E, "mkt", -1, None, ceilc(S.h[g] + 0.01), E, E))
    return sigs, xf


def sig_e2(S, S15, S60, sess, di, prev_sess):
    e9, e20 = S.ema[9], S.ema[20]
    f9, f20 = S15.ema[9], S15.ema[20]
    ms = sess["m"]
    sigs = []
    xf = {}
    hs = sess["h"]
    ls = sess["l"]
    for g in today_idx(S, di):
        E = S.end[g]
        xf[E] = (gt(e9[g], S.c[g]), gt(S.c[g], e9[g]))
        if not (15 <= E <= 360) or g < 14:
            continue
        j15 = S15.last_closed(di, E)
        for side in (1, -1):
            if side == 1:
                ok = (gt(e9[g], e20[g]) and gt(e9[g], e9[g - 3]) and gt(e20[g], e20[g - 3])
                      and j15 >= 0 and gt(f9[j15], f20[j15]))
            else:
                ok = (gt(e20[g], e9[g]) and gt(e9[g - 3], e9[g]) and gt(e20[g - 3], e20[g])
                      and j15 >= 0 and gt(f20[j15], f9[j15]))
            if not ok:
                continue

            def inzone(x):
                if side == 1:
                    return S.c[x] <= e9[x] and S.c[x] >= e20[x]
                return S.c[x] >= e9[x] and S.c[x] <= e20[x]

            L = 0
            x = g - 1
            while x >= 0 and inzone(x) and L < 13:
                L += 1
                x -= 1
            if L < 1 or L > 12:
                continue
            if side == 1 and not gt(S.c[g], e9[g]):
                continue
            if side == -1 and not gt(e9[g], S.c[g]):
                continue
            run = range(g - L, g + 1)
            if side == 1:
                if S.c[g] < S.vwap[g]:
                    continue
                lev = S.h[g] + 0.01
                st = floorc(min(S.l[x] for x in run) - 0.05)
            else:
                if S.c[g] > S.vwap[g]:
                    continue
                lev = S.l[g] - 0.01
                st = ceilc(max(S.h[x] for x in run) + 0.05)
            # tangle: sign of EMA9 - EMA20 changed 2+ times over the last 12 bars
            sg = [1 if e9[x] > e20[x] else (-1 if e9[x] < e20[x] else 0) for x in range(g - 11, g + 1)]
            ch = sum(1 for a in range(1, 12) if sg[a] != sg[a - 1])
            if ch >= 2:
                continue
            R = abs(lev - st)
            if side == 1:
                th = max(hs[i] for i in range(len(ms)) if ms[i] < E)
                ph = prev_sess["hi"] if prev_sess else NAN
                if (lev < th < lev + 2 * R) or (lev < ph < lev + 2 * R):
                    continue
            else:
                tl = min(ls[i] for i in range(len(ms)) if ms[i] < E)
                pl = prev_sess["lo"] if prev_sess else NAN
                if (lev - 2 * R < tl < lev) or (lev - 2 * R < pl < lev):
                    continue
            sigs.append((E, "stop", side, lev, st, E, E + 4))
    return sigs, xf


CARDS = ["E1", "E1-200", "E7", "E3", "E5", "E4", "E8", "E2"]

# Reading switches (see the audit report). Defaults = this audit's own first reading.
OPT = {"e5_setup_at_arm": True,   # E5: the 9/21/50 stack must hold when the arm bar prints (False: only at trigger)
       "e4_room": True,           # E4: room filter on the previous session's regular-hours high / low
       "e4_pull_own_bar": False,  # E4: pullback = low[k-1] <= EMA20[k-1] or low[k] <= EMA20[k] (each bar's own EMA)
       "e5_arm_survives_trigger": False}  # E5: one arm may give several triggers within its 5 minutes


def card_signals(card, S, S15, S60, sessions, di):
    sess = sessions[di]
    prev = sessions[di - 1] if di > 0 else None
    if card in ("E1", "E1-200", "E7"):
        return sig_e1like(S, S15, S60, sess, di, card)
    if card == "E3":
        return sig_e3(S, S15, S60, sess, di)
    if card == "E5":
        return sig_e5(S, S15, S60, sess, di, prev)
    if card == "E4":
        return sig_e4(S, S15, S60, sess, di)
    if card == "E8":
        return sig_e8(S, S15, S60, sess, di)
    if card == "E2":
        return sig_e2(S, S15, S60, sess, di, prev)
    raise ValueError(card)


def fill_ok(card, m):
    if m >= FLAT_M:
        return False
    if card == "E3":
        return m <= 179 or 330 <= m <= 383
    if card == "E5":
        return 30 <= m <= 119 or 270 <= m <= 359
    if card == "E4":
        return 30 <= m <= 149
    return True


# ----------------------------------------------------------------------------------------------------------------
# simulator (fill order as the prereg's "Common trade rules")
# ----------------------------------------------------------------------------------------------------------------

def sim_day(card, sess, S, di, sigs, xf, mode, cost, stop_after_first_stop=False, prev_sess=None):
    ms, O, H, L = sess["m"], sess["o"], sess["h"], sess["l"]
    sigs = sorted(sigs, key=lambda s: s[0])
    bidx = today_idx(S, di)
    trail = card == "E3"
    trades = []
    pos = None
    order = None
    realised = 0.0
    e4_done = False
    blocked = False
    si = 0
    bi = 0

    def close(px, why, m):
        nonlocal pos, realised
        side = pos["side"]
        gross = side * (px - pos["fill"]) * pos["sh"]
        c = 2 * cost * pos["sh"]
        net = gross - c
        realised += net
        risk = pos["sh"] * abs(pos["fill"] - pos["stop0"])
        trades.append({"date": sess["date"], "card": card, "side": side, "em": pos["em"], "xm": m,
                       "level": pos["level"], "fill": pos["fill"], "stop0": pos["stop0"], "stop": pos["stop"],
                       "take": pos["take"], "exit": px, "why": why, "sh": pos["sh"], "gross": gross,
                       "cost": c, "net": net, "risk": risk, "cap": pos["cap"]})
        pos = None

    def can_enter(m):
        if blocked:
            return False
        if card == "E4" and e4_done:
            return False
        if not fill_ok(card, m):
            return False
        return max(0.0, -realised) + 100 <= 750

    def open_pos(side, fill, size_px, stop, m, level):
        nonlocal pos, e4_done
        d = abs(size_px - stop)
        if d <= 0:
            return False
        rs = int(math.floor(100.0 / d + 1e-9))
        cap = int(math.floor(200000.0 / size_px))
        sh = min(rs, cap)
        if sh < 1:
            return False
        takes = []
        if mode == "T100":
            takes.append(fill + side * 100.0 / sh)
        if card == "E4":
            takes.append(fill + side * 2 * abs(fill - stop))
        take = None
        if takes:
            take = min(takes) if side == 1 else max(takes)
        pos = {"side": side, "fill": fill, "stop0": stop, "stop": stop, "take": take, "sh": sh, "em": m,
               "level": level, "cap": cap < rs}
        if card == "E4":
            e4_done = True
        return True

    for i in range(len(ms)):
        m = ms[i]
        o, h, l = O[i], H[i], L[i]
        if m >= FLAT_M:
            if pos is not None:
                close(o, "flat", m)
            break
        # 5-minute closes now known: trails and signal exits
        while bi < len(bidx) and S.end[bidx[bi]] <= m:
            g = bidx[bi]
            E = S.end[g]
            bi += 1
            if pos is None:
                continue
            if trail and g - 2 >= 0:
                j = g - 1
                ej = S.end[j] if S.day[j] == di else -1
                if ej > pos["em"]:
                    if pos["side"] == 1 and S.l[j] < S.l[j - 1] and S.l[j] < S.l[g]:
                        ns = floorc(S.l[j] - 0.01)
                        if ns > pos["stop"]:
                            pos["stop"] = ns
                    if pos["side"] == -1 and S.h[j] > S.h[j - 1] and S.h[j] > S.h[g]:
                        ns = ceilc(S.h[j] + 0.01)
                        if ns < pos["stop"]:
                            pos["stop"] = ns
            f = xf.get(E)
            if f is not None and E > pos["em"]:
                if (pos["side"] == 1 and f[0]) or (pos["side"] == -1 and f[1]):
                    close(o, "signal", m)
        # stop or take gapped through at the open
        if pos is not None:
            sd = pos["side"]
            if sd * (o - pos["stop"]) <= 0:
                close(o, "stop", m)
                if stop_after_first_stop:
                    blocked = True
            elif pos["take"] is not None and sd * (o - pos["take"]) >= 0:
                close(o, "take", m)
        # entries at this open
        entered_by_stop_order = False
        while si < len(sigs) and sigs[si][0] <= m:
            s = sigs[si]
            si += 1
            if pos is not None:
                continue
            if s[1] == "mkt":
                side, st = s[2], s[4]
                if card == "E4" and OPT["e4_room"] and prev_sess is not None:
                    tgt = o + side * 2 * abs(o - st)
                    if side == 1 and o < prev_sess["hi"] < tgt:
                        continue
                    if side == -1 and tgt < prev_sess["lo"] < o:
                        continue
                if can_enter(m) and side * (o - st) > 0:
                    if open_pos(side, o, o, st, m, None):
                        order = None
            else:
                order = s
        if pos is None and order is not None:
            if m > order[6]:
                order = None
            elif m >= order[5] and can_enter(m):
                side, lev, st = order[2], order[3], order[4]
                fill = None
                if side == 1:
                    if o >= lev:
                        fill = o
                    elif h >= lev:
                        fill = lev
                else:
                    if o <= lev:
                        fill = o
                    elif l <= lev:
                        fill = lev
                if fill is not None:
                    if open_pos(side, fill, lev, st, m, lev):
                        entered_by_stop_order = True
                    order = None
        # inside the bar: stop first, then take (stop-order entry minute: stop only)
        if pos is not None:
            sd = pos["side"]
            if (sd == 1 and l <= pos["stop"]) or (sd == -1 and h >= pos["stop"]):
                close(pos["stop"], "stop", m)
                if stop_after_first_stop:
                    blocked = True
            elif (not entered_by_stop_order) and pos["take"] is not None and (
                    (sd == 1 and h >= pos["take"]) or (sd == -1 and l <= pos["take"])):
                close(pos["take"], "take", m)
    if pos is not None:  # cannot happen on a trade day (15:54 bar exists)
        close(sess["c"][-1], "eod", ms[-1])
    return trades


# ----------------------------------------------------------------------------------------------------------------
# stats
# ----------------------------------------------------------------------------------------------------------------

def tstat(x):
    n = len(x)
    if n < 2:
        return NAN
    mu = sum(x) / n
    var = sum((a - mu) ** 2 for a in x) / (n - 1)
    return mu / math.sqrt(var / n) if var > 0 else NAN


def maxdd(daily):
    peak = 0.0
    cum = 0.0
    dd = 0.0
    for x in daily:
        cum += x
        peak = max(peak, cum)
        dd = max(dd, peak - cum)
    return dd


def block_boot_means(x, block, draws, seed):
    """Moving block bootstrap of the mean: blocks of `block` consecutive days, start drawn uniformly."""
    import numpy as np
    x = np.asarray(x, dtype=float)
    n = len(x)
    rng = np.random.default_rng(seed)
    nb = int(math.ceil(n / block))
    starts = rng.integers(0, n - block + 1, size=(draws, nb))
    idx = (starts[:, :, None] + np.arange(block)[None, None, :]).reshape(draws, -1)[:, :n]
    return list(x[idx].mean(axis=1))


def summarize(trades, days, lo, hi, field="net"):
    ds = [d for d in days if lo <= d <= hi]
    tr = [t for t in trades if lo <= t["date"] <= hi]
    pn = [t[field] for t in tr]
    daily = {d: 0.0 for d in ds}
    for t in tr:
        daily[t["date"]] += t[field]
    dser = [daily[d] for d in ds]
    wins = [x for x in pn if x > 0]
    loss = [x for x in pn if x <= 0]
    rw = [t[field] / t["risk"] for t in tr if t[field] > 0 and t["risk"] > 0]
    rl = [t[field] / t["risk"] for t in tr if t[field] <= 0 and t["risk"] > 0]
    return {"days": len(ds), "trades": len(tr), "win": (len(wins) / len(pn) if pn else NAN),
            "total": sum(pn), "per_day": (sum(pn) / len(ds) if ds else NAN), "t": tstat(pn),
            "pf": (sum(wins) / -sum(loss) if loss and sum(loss) < 0 else NAN),
            "avgwR": (sum(rw) / len(rw) if rw else NAN), "avglR": (sum(rl) / len(rl) if rl else NAN),
            "exp": (sum(pn) / len(pn) if pn else NAN), "maxdd": maxdd(dser),
            "longs": sum(1 for t in tr if t["side"] == 1), "shorts": sum(1 for t in tr if t["side"] == -1),
            "dser": dser}


# ----------------------------------------------------------------------------------------------------------------
# runs
# ----------------------------------------------------------------------------------------------------------------

def run_all(data_dir, tag=""):
    os.makedirs(OUT, exist_ok=True)
    log = []

    def p(*a):
        line = " ".join(str(x) for x in a)
        print(line)
        log.append(line)

    sessions = load_sessions(data_dir)
    tdays = [di for di, s in enumerate(sessions) if is_trade_day(s)]
    p("sessions loaded:", len(sessions), "first", sessions[0]["date"], "last", sessions[-1]["date"])
    p("trade days:", len(tdays), sessions[tdays[0]]["date"], "..", sessions[tdays[-1]]["date"])
    S, S15, S60 = build_series(sessions)
    # EMA definition check: seed and recursion against a direct formula on the first bars
    c = S.c
    n = 9
    seed = sum(c[:n]) / n
    a = 2.0 / (n + 1)
    e = seed
    for x in c[n:40]:
        e = a * x + (1 - a) * e
    p("EMA9 definition check (index 39): recursion", round(e, 9), "series", round(S.ema[9][39], 9))
    dates = [sessions[di]["date"] for di in tdays]
    costs = (0.0, 0.01, 0.02, 0.03)
    allres = {}
    sigcache = {}
    for card in CARDS:
        sigcache[card] = {di: card_signals(card, S, S15, S60, sessions, di) for di in tdays}
        p("signals built", card, "days with a signal:", sum(1 for di in tdays if sigcache[card][di][0]))
    for card in CARDS:
        for mode in ("OWN", "T100"):
            for cost in costs:
                tr = []
                for di in tdays:
                    sg, xf = sigcache[card][di]
                    tr.extend(sim_day(card, sessions[di], S, di, sg, xf, mode, cost, prev_sess=sessions[di - 1]))
                allres[(card, mode, cost)] = tr
            p("simulated", card, mode)
    # Test 3 run inside the simulator as a cross-check of the drop method
    t3sim = {}
    for card in CARDS:
        for mode in ("OWN", "T100"):
            tr = []
            for di in tdays:
                sg, xf = sigcache[card][di]
                tr.extend(sim_day(card, sessions[di], S, di, sg, xf, mode, 0.02, stop_after_first_stop=True,
                                  prev_sess=sessions[di - 1]))
            t3sim[(card, mode)] = tr
    # save trades at 2 cents
    import csv
    with open(os.path.join(OUT, "audit_trades_2c%s.csv" % tag), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["date", "card", "mode", "side", "entry_min", "exit_min", "level", "fill", "stop0", "stop_final",
                    "take", "exit", "why", "shares", "gross", "cost", "net", "risk", "cap_bound"])
        for card in CARDS:
            for mode in ("OWN", "T100"):
                for t in allres[(card, mode, 0.02)]:
                    w.writerow([t["date"], card, mode, t["side"], t["em"], t["xm"], t["level"], t["fill"],
                                t["stop0"], t["stop"], t["take"], t["exit"], t["why"], t["sh"],
                                round(t["gross"], 4), round(t["cost"], 4), round(t["net"], 4),
                                round(t["risk"], 4), int(t["cap"])])
    p("reading switches:", OPT)
    report_b148(allres, dates, p)
    report_chop(allres, t3sim, dates, sessions, tdays, p, tag)
    with open(os.path.join(OUT, "audit_out%s.txt" % tag), "w") as fh:
        fh.write("\n".join(log) + "\n")


PERIODS_148 = [("FULL", "2016-04-01", "2026-12-10"), ("IS", "2016-04-01", "2022-12-31"),
               ("OOS", "2023-01-01", "2026-12-10"), ("2016-2020", "2016-04-01", "2020-12-31"),
               ("2021-2026", "2021-01-01", "2026-12-10")]


def report_b148(allres, dates, p):
    p("")
    p("=== BATCH 148 REBUILD: per line, per period, per cost ===")
    hdr = "line cost period trades win% total per_day t pf avgwR avglR exp maxdd longs shorts"
    p(hdr)
    oos_daily = {}
    for card in CARDS:
        for mode in ("OWN", "T100"):
            for cost in (0.0, 0.01, 0.02, 0.03):
                tr = allres[(card, mode, cost)]
                for name, lo, hi in PERIODS_148:
                    r = summarize(tr, dates, lo, hi)
                    p("%s-%s %.2f %s %d %.1f %.0f %.2f %.2f %.2f %.2f %.2f %.2f %.0f %d %d" % (
                        card, mode, cost, name, r["trades"], 100 * r["win"], r["total"], r["per_day"], r["t"],
                        r["pf"], r["avgwR"], r["avglR"], r["exp"], r["maxdd"], r["longs"], r["shorts"]))
                    if name == "OOS" and cost == 0.02:
                        oos_daily[(card, mode)] = r["dser"]
    p("")
    p("=== per calendar year, 2 cents ($ total / trades) ===")
    for card in CARDS:
        for mode in ("OWN", "T100"):
            tr = allres[(card, mode, 0.02)]
            parts = []
            for y in range(2016, 2027):
                r = summarize(tr, dates, "%d-01-01" % y, "%d-12-31" % y)
                parts.append("%d:%.0f/%d" % (y, r["total"], r["trades"]))
            p("%s-%s %s" % (card, mode, " ".join(parts)))
    p("")
    p("=== exit mix and cap binding, FULL, 2 cents ===")
    for card in CARDS:
        for mode in ("OWN", "T100"):
            tr = allres[(card, mode, 0.02)]
            mix = {}
            for t in tr:
                mix[t["why"]] = mix.get(t["why"], 0) + 1
            p("%s-%s exits %s cap_bound %d" % (card, mode, mix, sum(1 for t in tr if t["cap"])))
    p("")
    p("=== pass rule parts that need no JB1-V7 (OOS, 2 cents) ===")
    p("line P2(total>0) P4(years+ of 4) P5(>=100) P6(t>=3) P7(t>=3.3) P8(boot share>=0.996875) P9(>E1 per day)")
    for card in CARDS:
        for mode in ("OWN", "T100"):
            tr = allres[(card, mode, 0.02)]
            r = summarize(tr, dates, "2023-01-01", "2026-12-10")
            yrs = 0
            for y in (2023, 2024, 2025, 2026):
                if summarize(tr, dates, "%d-01-01" % y, "%d-12-10" % y if y == 2026 else "%d-12-31" % y)["total"] > 0:
                    yrs += 1
            bm = block_boot_means(r["dser"], 20, 1000, 148)
            share = sum(1 for x in bm if x > 0) / len(bm)
            e1 = summarize(allres[("E1", mode, 0.02)], dates, "2023-01-01", "2026-12-10")
            p9 = "n/a" if card == "E1" else str(r["per_day"] > e1["per_day"])
            p("%s-%s total=%.0f(%s) years=%d(%s) trades=%d(%s) t=%.2f(%s) (%s) share=%.4f(%s) P9=%s" % (
                card, mode, r["total"], r["total"] > 0, yrs, yrs >= 3, r["trades"], r["trades"] >= 100,
                r["t"], r["t"] >= 3.0, r["t"] >= 3.3, share, share >= 0.996875, p9))


CHOP_PERIODS = [("dev", "2016-04-01", "2021-12-31"), ("check", "2022-01-01", "2023-12-31"),
                ("hold", "2024-01-01", "2026-12-10")]


def drop_after_first(trades, pred):
    """Keep, per card and day, every trade up to and including the first one matching pred."""
    keep = []
    dropped = []
    seen = set()
    for t in sorted(trades, key=lambda x: (x["card"], x["date"], x["em"])):
        key = (t["card"], t["date"])
        if key in seen:
            dropped.append(t)
            continue
        keep.append(t)
        if pred(t):
            seen.add(key)
    return keep, dropped


def daily_sum(trades, dates, field="net"):
    d = {x: 0.0 for x in dates}
    for t in trades:
        d[t["date"]] += t[field]
    return [d[x] for x in dates]


def report_chop(allres, t3sim, dates, sessions, tdays, p, tag=""):
    p("")
    p("=== EMA CHOP-EXIT TEST 3 REBUILD: first stop ends the line's day (8-card sum) ===")
    for mode in ("T100", "OWN"):
        for cost in (0.02, 0.01, 0.03, 0.0):
            base = []
            for card in CARDS:
                base.extend(allres[(card, mode, cost)])
            keep, dropped = drop_after_first(base, lambda t: t["why"] == "stop")
            if cost == 0.02:
                sim = []
                for card in CARDS:
                    sim.extend(t3sim[(card, mode)])
                k1 = sorted((t["card"], t["date"], t["em"], round(t["net"], 6)) for t in keep)
                k2 = sorted((t["card"], t["date"], t["em"], round(t["net"], 6)) for t in sim)
                p("T3-%s drop method vs in-simulator rule: %s (%d vs %d trades)" % (
                    mode, "SAME" if k1 == k2 else "DIFFERENT", len(k1), len(k2)))
            bser = daily_sum(base, dates)
            vser = daily_sum(keep, dates)
            diff = [v - b for v, b in zip(vser, bser)]
            bm = block_boot_means(diff, 20, 2000, 20261218)
            mu = sum(diff) / len(diff)
            sd = math.sqrt(sum((x - sum(bm) / len(bm)) ** 2 for x in bm) / (len(bm) - 1))
            per = []
            for name, lo, hi in CHOP_PERIODS:
                dd = [x for x, d in zip(diff, dates) if lo <= d <= hi]
                per.append("%s mean %.2f" % (name, sum(dd) / len(dd)))
            g_drop = sum(t["gross"] for t in dropped)
            c_drop = sum(t["cost"] for t in dropped)
            p("T3-%s cost %.2f: base trades %d, variant trades %d, dropped %d; daily diff mean %.2f, boot SE %.3f, "
              "t_boot %.2f, t_iid %.2f; %s; dropped trades gross %.0f, cost %.0f, net %.0f; base total %.0f, "
              "variant total %.0f; variant maxdd %.0f base maxdd %.0f" % (
                  mode, cost, len(base), len(keep), len(dropped), mu, sd, mu / sd if sd > 0 else NAN,
                  tstat(diff), "; ".join(per), g_drop, c_drop, g_drop - c_drop, sum(bser), sum(vser),
                  maxdd(vser), maxdd(bser)))
            if cost == 0.02:
                # per card information
                for card in CARDS:
                    b = [t for t in base if t["card"] == card]
                    k, dr = drop_after_first(b, lambda t: t["why"] == "stop")
                    dd = [v - x for v, x in zip(daily_sum(k, dates), daily_sum(b, dates))]
                    p("   %s-%s: base %d trades, dropped %d, dropped gross %.0f cost %.0f net %.0f, diff t_iid %.2f"
                      % (card, mode, len(b), len(dr), sum(t["gross"] for t in dr), sum(t["cost"] for t in dr),
                         sum(t["net"] for t in dr), tstat(dd)))
                # placebo controls: drop after the first trade of any kind / after the first non-stop trade
                for lab, pred in (("after first trade (any exit)", lambda t: True),
                                  ("after first trade that did NOT stop", lambda t: t["why"] != "stop"),
                                  ("after first winning trade", lambda t: t["net"] > 0)):
                    k, dr = drop_after_first(base, pred)
                    dd = [v - b for v, b in zip(daily_sum(k, dates), bser)]
                    bm2 = block_boot_means(dd, 20, 2000, 20261218)
                    m2 = sum(dd) / len(dd)
                    s2 = math.sqrt(sum((x - sum(bm2) / len(bm2)) ** 2 for x in bm2) / (len(bm2) - 1))
                    p("   placebo %s (%s): dropped %d, gross %.0f cost %.0f, diff mean %.2f t_boot %.2f" % (
                        lab, mode, len(dr), sum(t["gross"] for t in dr), sum(t["cost"] for t in dr), m2,
                        m2 / s2 if s2 > 0 else NAN))
                # next trade after a losing vs winning trade (same card, same day)
                nxt_l = []
                nxt_w = []
                byk = {}
                for t in sorted(base, key=lambda x: (x["card"], x["date"], x["em"])):
                    byk.setdefault((t["card"], t["date"]), []).append(t)
                for lst in byk.values():
                    for a, b in zip(lst, lst[1:]):
                        (nxt_l if a["net"] <= 0 else nxt_w).append(b["net"])
                p("   next trade same day: after a loss n=%d mean %.2f; after a win n=%d mean %.2f" % (
                    len(nxt_l), sum(nxt_l) / max(1, len(nxt_l)), len(nxt_w), sum(nxt_w) / max(1, len(nxt_w))))
                # what the dropped trades look like vs all trades (gross per trade, cost per trade)
                allg = [t["gross"] for t in base]
                p("   all base trades: gross mean %.2f cost mean %.2f; dropped: gross mean %.2f cost mean %.2f "
                  "mean shares all %.0f dropped %.0f" % (
                      sum(allg) / len(allg), sum(t["cost"] for t in base) / len(base),
                      g_drop / max(1, len(dropped)), c_drop / max(1, len(dropped)),
                      sum(t["sh"] for t in base) / len(base), sum(t["sh"] for t in dropped) / max(1, len(dropped))))
                with open(os.path.join(OUT, "t3_%s_diff_2c%s.csv" % (mode, tag)), "w") as fh:
                    fh.write("date,base,variant,diff\n")
                    for d, b, v in zip(dates, bser, vser):
                        fh.write("%s,%.4f,%.4f,%.4f\n" % (d, b, v, v - b))


# ----------------------------------------------------------------------------------------------------------------
# causal check: signals and exit flags built from data truncated at T equal the full-day ones for E <= T
# ----------------------------------------------------------------------------------------------------------------

def causal(data_dir, ndays=12, seed=7):
    sessions = load_sessions(data_dir)
    tdays = [di for di, s in enumerate(sessions) if is_trade_day(s)]
    S, S15, S60 = build_series(sessions)
    rng = random.Random(seed)
    pick = rng.sample(tdays, ndays)
    bad = 0
    checked = 0
    for di in pick:
        full = {c: card_signals(c, S, S15, S60, sessions, di) for c in CARDS}
        P5, P15, P60 = build_series(sessions, upto_day=di - 1)
        for T in (20, 47, 95, 150, 211, 288, 333, 361, 384):
            St, St15, St60 = P5.clone(), P15.clone(), P60.clone()
            for ser in (St, St15, St60):
                ser.add_day(di, sessions[di], T)
            # truncate the session itself so no card can read later 1-minute bars
            s = sessions[di]
            n = sum(1 for m in s["m"] if m < T)
            tr = dict(s)
            for key in ("m", "o", "h", "l", "c", "v", "vwap"):
                tr[key] = s[key][:n]
            ses2 = list(sessions[:di]) + [tr]
            for c in CARDS:
                sg, xf = card_signals(c, St, St15, St60, ses2, di)
                fs = [x for x in full[c][0] if x[0] <= T]
                ts = [x for x in sg if x[0] <= T]
                fx = {k: v for k, v in full[c][1].items() if k <= T}
                tx = {k: v for k, v in xf.items() if k <= T}
                checked += 1
                if fs != ts or fx != tx:
                    bad += 1
                    print("MISMATCH", sessions[di]["date"], T, c, fs[-3:], ts[-3:])
    print("causal check: %d card-day-cuts checked, %d mismatches" % (checked, bad))
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "audit_causal.txt"), "a") as fh:
        fh.write("causal check (%s): %d card-day-cuts checked on %d random trade days, %d mismatches\n"
                 % (OPT, checked, ndays, bad))


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)
    if sys.argv[1] == "run":
        tag = ""
        for a in sys.argv[3:]:
            if a.startswith("--tag="):
                tag = a[6:]
            elif "=" in a:
                k, v = a.split("=")
                OPT[k] = v == "1"
        run_all(sys.argv[2], tag)
    elif sys.argv[1] == "causal":
        for a in sys.argv[3:]:
            k, v = a.split("=")
            OPT[k] = v == "1"
        causal(sys.argv[2])
