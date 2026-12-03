"""Shared helpers for the research runs: New York time, early closes, daily indicators."""
import datetime
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "trader-desk"))
import desk_core as core  # noqa: E402

D = datetime.date


def _thanksgiving_friday(y):
    d = D(y, 11, 1)
    d += datetime.timedelta(days=(3 - d.weekday()) % 7)  # first Thursday
    return d + datetime.timedelta(days=22)


EARLY = {_thanksgiving_friday(y) for y in range(2015, 2027)}
EARLY |= {D(y, 12, 24) for y in (2018, 2019, 2020, 2024, 2025, 2026)}
EARLY |= {D(y, 7, 3) for y in (2017, 2018, 2019, 2023, 2024, 2025)}


def close_hhmm(day):
    return "13:00" if day in EARLY else "16:00"


def ts_at(day, hhmm):
    return core.ts_at(day, hhmm)


def ny_date(ts):
    return core.ny_of_ts(ts).date()


def ny_hm(ts):
    t = core.ny_of_ts(ts)
    return t.hour * 100 + t.minute


def pdate(s):
    return D(int(s[:4]), int(s[5:7]), int(s[8:10]))


def daily_stats(rows, i, n=14):
    """From daily rows [date,o,h,l,c,v,adjc] strictly before index i: (prev_close, avg_vol, atr, split_free)."""
    if i < n + 1:
        return None
    win = rows[i - n:i]
    trs = []
    for k in range(i - n, i):
        h, l, pc = rows[k][2], rows[k][3], rows[k - 1][4]
        trs.append(max(h - l, abs(h - pc), abs(l - pc)))
    ratios = [r[4] / r[6] if r[6] else 1.0 for r in rows[i - n - 1:i + 1]]
    split_free = max(ratios) / min(ratios) < 1.02 if min(ratios) > 0 else False
    return rows[i - 1][4], sum(r[5] for r in win) / n, sum(trs) / n, split_free
