"""Other symbols' 1-minute bars for W4 cards, cut at the same minute as the QQQ day the lab hands the card.

Same session rules as lab.load_year: New York minutes 09:30-15:59 (k = 0..389), a missing minute is a flat bar at the last
close (volume 0), minutes before the first trade are flat at the first trade's open, days with fewer than 300 real minutes
or early-close days are not sessions. Files: lab.DATA/<SYM>-1min-<YEAR>.json (xdata.py; outside git).

A card calls only:
  cut(sym, date, k)          -> dict o,h,l,c,v numpy arrays of length k+1 (copies), or None if sym has no session that date
  prev_sessions(sym, date, n)-> list of up to n complete earlier sessions of sym (dicts of full arrays), oldest first
Nothing after minute k of `date` is ever returned by cut(); prev_sessions() returns only dates before `date`.
lab.py is not changed, so every existing card gives identical results. selftest_xbars.py checks the cut and a leak test.
LIVE USE (not built): trader.py would need each symbol's minute bars every minute (IEX feed, thin prints on UUP/HYG).
"""
import bisect
import datetime as dt
import json
import math
import os
from zoneinfo import ZoneInfo

import numpy as np

import lab

NY = ZoneInfo("America/New_York")
_CACHE = {}          # (sym, year) -> {date: arrays (5, 390)}
_DATES = {}          # sym -> sorted list of loaded dates


def _load_year(sym, y):
    key = (sym, y)
    if key in _CACHE:
        return _CACHE[key]
    p = os.path.join(lab.DATA, "%s-1min-%d.json" % (sym, y))
    out = {}
    if os.path.exists(p):
        a = np.array([r[:6] for r in json.load(open(p))], float)
        if len(a):
            t = a[:, 0]
            for u in np.unique(t // 86400):
                m = t // 86400 == u
                when = dt.datetime.fromtimestamp(u * 86400 + 16 * 3600, NY)
                off, d = when.utcoffset().total_seconds(), when.date()
                k = ((t[m] + off) % 86400 // 60 - 570).astype(int)
                ok = (k >= 0) & (k < 390)
                if ok.sum() < 300 or lab.early_close(d):
                    continue
                x, k = a[m][ok], k[ok]
                g = np.full((5, 390), np.nan)
                g[:, k] = x[:, 1:6].T
                last = g[0, k[0]]
                for i in range(390):
                    if math.isnan(g[3, i]):
                        g[:4, i], g[4, i] = last, 0
                    last = g[3, i]
                out[d] = g
    _CACHE[key] = out
    _DATES[sym] = sorted(set(_DATES.get(sym, [])) | set(out))
    return out


def _session(sym, d):
    return _load_year(sym, d.year).get(d)


def cut(sym, date, k):
    g = _session(sym, date)
    if g is None or k < 0 or k > 389:
        return None
    return {f: g[i, :k + 1].copy() for i, f in enumerate("ohlcv")}


def prev_sessions(sym, date, n):
    for y in (date.year - 1, date.year):
        _load_year(sym, y)
    ds = _DATES.get(sym, [])
    i = bisect.bisect_left(ds, date)
    out = []
    for d in ds[max(0, i - n):i]:
        g = _session(sym, d)
        out.append({f: g[j].copy() for j, f in enumerate("ohlcv")})
    return out
