#!/usr/bin/env python3
"""Shared pieces for trader-desk: New York time, the session, bars, VWAP, the
opening range and small JSON helpers. Standard library only, Python 3.8+.

A bar is a dict {"t": unix seconds of the bar's START, "o", "h", "l", "c", "v"}.
Every function that looks at a day takes the bars UP TO a moment and never
peeks past it: the strategies and the backtest depend on that.
"""

import datetime
import json
import os

EPOCH = datetime.datetime(1970, 1, 1)
OPEN = datetime.time(9, 30)
CLOSE = datetime.time(16, 0)
EARLY = datetime.time(13, 0)

# Live trading days only. Backtests take trading days from the data itself
# (a day with regular-session bars traded), so no historical table is needed.
NYSE_HOLIDAYS = {
    "2026-01-01", "2026-01-19", "2026-02-16", "2026-04-03", "2026-05-25", "2026-06-19",
    "2026-07-03", "2026-09-07", "2026-11-26", "2026-12-25",
    "2027-01-01", "2027-01-18", "2027-02-15", "2027-03-26", "2027-05-31", "2027-06-18",
    "2027-07-05", "2027-09-06", "2027-11-25", "2027-12-24",
}
NYSE_EARLY_CLOSE = {"2026-11-27", "2026-12-24", "2027-11-26"}


class DeskError(Exception):
    pass


# ---------------------------------------------------------------- time

def _nth_sunday(year, month, n):
    d = datetime.date(year, month, 1)
    d += datetime.timedelta(days=(6 - d.weekday()) % 7)
    return d + datetime.timedelta(weeks=n - 1)


def eastern_offset(utc):
    """-4 in daylight time, -5 otherwise (US rule since 2007)."""
    y = utc.year
    start = datetime.datetime.combine(_nth_sunday(y, 3, 2), datetime.time(7, 0))
    end = datetime.datetime.combine(_nth_sunday(y, 11, 1), datetime.time(6, 0))
    return -4 if start <= utc.replace(tzinfo=None) < end else -5


def to_eastern(utc):
    return utc.replace(tzinfo=None) + datetime.timedelta(hours=eastern_offset(utc))


def eastern_to_utc(local):
    for off in (-4, -5):
        utc = local - datetime.timedelta(hours=off)
        if eastern_offset(utc) == off:
            return utc
    return local + datetime.timedelta(hours=5)


def utc_of(ts):
    return EPOCH + datetime.timedelta(seconds=int(ts))


def ts_of(utc):
    return int((utc.replace(tzinfo=None) - EPOCH).total_seconds())


def ny_of_ts(ts):
    return to_eastern(utc_of(ts))


def ts_at(day, hhmm):
    """Unix seconds for HH:MM New York time on a date."""
    t = parse_hhmm(hhmm) if isinstance(hhmm, str) else hhmm
    return ts_of(eastern_to_utc(datetime.datetime.combine(day, t)))


def parse_hhmm(text):
    try:
        h, m = str(text).strip().split(":")
        return datetime.time(int(h), int(m))
    except (ValueError, TypeError):
        raise DeskError("a time wants HH:MM (New York), got %r" % (text,))


def parse_date(text):
    try:
        return datetime.datetime.strptime(str(text), "%Y-%m-%d").date()
    except ValueError:
        raise DeskError("a date wants YYYY-MM-DD, got %r" % (text,))


def now_ny():
    return to_eastern(datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None, microsecond=0))


def parse_now(text):
    """--now "2026-10-19 10:15" (New York) -> naive New York datetime; None -> the real clock."""
    if not text:
        return now_ny()
    text = str(text).strip().replace("T", " ")
    for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.datetime.strptime(text, fmt)
        except ValueError:
            pass
    raise DeskError('--now wants "YYYY-MM-DD HH:MM" New York time, got %r' % (text,))


def session(day):
    """(open, close) New York times for a live trading day, or None. 2026-2027 only."""
    iso = day.isoformat()
    if day.weekday() >= 5 or iso in NYSE_HOLIDAYS:
        return None
    if day.year not in (2026, 2027):
        raise DeskError("the live calendar covers 2026 and 2027 only; backtests read days from the data")
    return OPEN, (EARLY if iso in NYSE_EARLY_CLOSE else CLOSE)


def hm(ts):
    return ny_of_ts(ts).strftime("%H:%M")


# ---------------------------------------------------------------- bars

def regular(bars, day):
    """The regular-session bars of one New York date, sorted, no duplicates."""
    lo, hi = ts_at(day, OPEN), ts_at(day, CLOSE)
    seen, out = set(), []
    for b in sorted(bars, key=lambda x: x["t"]):
        if lo <= b["t"] < hi and b["t"] not in seen:
            seen.add(b["t"])
            out.append(b)
    return out


def days_in(bars):
    """The New York dates that have regular-session bars, oldest first."""
    found = set()
    for b in bars:
        n = ny_of_ts(b["t"])
        if OPEN <= n.time() < CLOSE:
            found.add(n.date())
    return sorted(found)


def interval_of(bars):
    """Bar length in seconds (the most common gap), 300 if it cannot tell."""
    gaps = {}
    for a, b in zip(bars, bars[1:]):
        g = b["t"] - a["t"]
        if 0 < g <= 3600:
            gaps[g] = gaps.get(g, 0) + 1
    return max(gaps, key=gaps.get) if gaps else 300


def aggregate(bars, seconds):
    """Roll bars up to a longer interval (1-minute -> 5-minute), aligned to the clock."""
    out, cur = [], None
    for b in sorted(bars, key=lambda x: x["t"]):
        start = b["t"] - (b["t"] % seconds)
        if cur is None or cur["t"] != start:
            if cur:
                out.append(cur)
            cur = {"t": start, "o": b["o"], "h": b["h"], "l": b["l"], "c": b["c"], "v": b["v"]}
        else:
            cur["h"] = max(cur["h"], b["h"])
            cur["l"] = min(cur["l"], b["l"])
            cur["c"] = b["c"]
            cur["v"] += b["v"]
    if cur:
        out.append(cur)
    return out


def completed(bars, now_ts, seconds=None):
    """Bars that have CLOSED by now_ts. A bar starting at t closes at t + interval."""
    seconds = seconds or interval_of(bars)
    return [b for b in bars if b["t"] + seconds <= now_ts]


def vwap_series(bars):
    """Running VWAP after each bar (typical price weighted by volume)."""
    pv = vol = 0.0
    out = []
    for b in bars:
        tp = (b["h"] + b["l"] + b["c"]) / 3.0
        pv += tp * b["v"]
        vol += b["v"]
        out.append(pv / vol if vol else b["c"])
    return out


def opening_range(day_bars, minutes):
    """(high, low, end_ts) of the first `minutes`, or None if the range is not complete."""
    if not day_bars:
        return None
    start = day_bars[0]["t"]
    day = ny_of_ts(start).date()
    end = ts_at(day, OPEN) + minutes * 60
    sec = interval_of(day_bars)
    inside = [b for b in day_bars if b["t"] < end]
    if not inside or inside[-1]["t"] + sec < end:
        return None
    return max(b["h"] for b in inside), min(b["l"] for b in inside), end


def cents_down(x):
    return int(x * 100 + 1e-9) / 100.0


def r2(x):
    return None if x is None else round(float(x) + 0.0, 2)


# ---------------------------------------------------------------- files

def read_json(path, default=None):
    if not os.path.exists(path):
        return default
    with open(path, encoding="utf-8") as fh:
        try:
            return json.load(fh)
        except ValueError as e:
            raise DeskError("%s is not valid JSON: %s" % (path, e))


def write_json(path, doc):
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, indent=2, sort_keys=False)
        fh.write("\n")
    os.replace(tmp, path)


def append_jsonl(path, rec):
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, sort_keys=True) + "\n")


def read_jsonl(path):
    out = []
    if not os.path.exists(path):
        return out
    with open(path, encoding="utf-8") as fh:
        for n, line in enumerate(fh, 1):
            line = line.strip()
            if not line:
                continue
            try:
                out.append(json.loads(line))
            except ValueError:
                raise DeskError("%s line %d is not valid JSON" % (path, n))
    return out


HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_CONFIG = os.path.join(HERE, "desk.example.json")


def load_config(path=None):
    """The desk config: desk.example.json overlaid with trader/desk/config.json if present."""
    base = read_json(DEFAULT_CONFIG, {})
    path = path or os.path.join("trader", "desk", "config.json")
    mine = read_json(path, None)
    if mine:
        for k, v in mine.items():
            if isinstance(v, dict) and isinstance(base.get(k), dict):
                merged = dict(base[k])
                merged.update(v)
                base[k] = merged
            else:
                base[k] = v
    return base
