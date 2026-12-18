"""DAY CARDS: one card per regular QQQ session, saying what the market was and what the conditions were.
Jose, Thu 17 Dec 2026 ~20:20 ET: "have this analysis of every day ... every day that the market has been open, compile
one of these cards, and we get exactly what the market was and what the conditions were. Maybe ... mathematically
find a way to give us an edge."
Research only: no orders, no broker calls, nothing here changes trader-desk/, a card, a gate or a scheduled task.
This file only DESCRIBES days. The condition search that scores the cards against these fields is a separate,
pre-registered script (research/day_conditions_prereg.md, research/day_conditions.py).

OUTPUT: trader/research/day_cards.csv (outside git), one row per session, from the first 1-minute session
  (2016-01-04) to the last day in the desk's bar cache. Field groups carry a prefix so they are never mixed up:
  pre_   known at 09:30, before any entry (built from earlier sessions, the open, and calendar facts).
  m1030_ known at 10:30 only (the 09:30..10:29 bars, i.e. the price at 10:30:00).
  eod_   HINDSIGHT (the whole session). NEVER a filter or an entry rule; description and scoring labels only.
  pnl_   each strategy's backtest $ on trades ENTERED that day (0 = it did not trade; blank = the day is outside
         the trade file). pnl_<card>_after1030 = only trades entered at or after 10:30 (for m1030_ questions).

DATA (read, never written):
  1-minute bars: run_batch88.load() (RESEARCH_DATA QQQ-1min-YYYY.json files + the 2026 extension file), New York
    09:30..15:59; days after the last research day from the desk's SIP cache trader/desk/cache/60/QQQ (as
    chop_scoreboard.cache_days reads it; src = desk_cache).
  trader/research/day_cards_inputs/ (outside git, written by `fetch`; the raw downloads go to a new folder under
    DAYCARDS_RAW, default the session scratchpad daycards_dl/): qqq_daily.json (Yahoo QQQ daily, used ONLY for
    the sessions before the first 1-minute day, so the 200-day / 252-day fields have history in 2016),
    vix.json and vix3m.json (Yahoo ^VIX and ^VIX3M daily closes), fomc.json (scheduled FOMC statement days from the
    Federal Reserve calendar pages, as research/fomc_dates.py builds it; copied from RESEARCH_DATA/fomc.json).
  CPI release days are NOT in the cards: bls.gov answered "Access Denied" to scripts and the FRED release calendar
    could not be read from here (17 Dec 2026). Add them only from an official list.
  Trades: trader/research/newbase_trades.csv (chop_scoreboard.newbase: the NEWBASE desk of run_batch133, i.e.
    run_batch131.sim with batch 108's ten lines + JB-1 v6, $100 risk at each card's stop, the P400 keeper (arm +$200,
    lock +$100, 0.5% trail, take +$400 per line, NOT the +$100 take of 16 Dec), the $750 daily limit, batch 115's
    live gate, the XONLY chop block on JB-1, flat 15:54; usd is AFTER 1 cent a share a side), and
    trader/research/batch148_trades.csv (EMA cards E1..E8, modes OWN and T100; pnl_2c = after 2 cents a share).

DEFINITIONS
  Session close c = the last 1-minute bar's close; open o = the first bar's open; high / low over the session.
  pre_gap_pct        (o / previous session close - 1) x 100.
  pre_prev_label     the previous session's eod_label.
  pre_prev_range_rel previous session's range / the median range of the 60 sessions before it.
  pre_rv20           standard deviation of the last 20 daily log returns (close to close, ending at the previous
                     close) x sqrt(252) x 100 (annualised %).
  pre_rv20_rank      share of the previous 252 sessions' pre_rv20 values that are below today's (0..1; blank until
                     252 earlier values exist).
  pre_vs_sma20/50/200  (previous close / mean of the last 20 / 50 / 200 closes, ending at the previous close - 1) x 100.
  pre_ret20          (previous close / the close 20 sessions before it - 1) x 100.
  pre_dd252          (previous close / the highest daily high of the last 252 sessions, ending at the previous
                     session - 1) x 100 (0 = at the high).
  pre_vix            ^VIX close of the latest VIX date before today; pre_vix_ts = that VIX / ^VIX3M the same date
                     (above 1 = inverted, stress).
  pre_dow            Mon..Fri. pre_fomc 1 on a scheduled FOMC statement day; pre_fomc_next 1 on the session after one.
  pre_month_end      1 on the last session of the month (the next session in the data is in another month; for the
                     newest day, the next weekday that is not an NYSE holiday in desk_core).
  pre_opex           1 on the third Friday of the month.
  pre_wtd_ret        (previous close / the last close of the previous calendar week - 1) x 100; 0 on the week's first
                     session. pre_wk_chop / pre_wk_trend / pre_wk_mixed: label counts of the EARLIER sessions this week.
  m1030_range        high - low of the 09:30..10:29 bars; m1030_range_med60 its median over the 60 previous sessions;
                     m1030_range_rel = range / median.
  m1030_move         (close of the 10:29 bar - o) / m1030_range (signed, -1..+1).
  m1030_vwap_x       VWAP crosses over the 09:30..10:29 bars (chop_scoreboard.vwap_crosses on those bars).
  m1030_eff          path efficiency |close 10:29 bar - o| / sum of |1-minute close changes| (the first change from o).
  eod_range, eod_range_med60 (60 previous sessions), eod_range_rel, eod_body_ratio |c - o| / range,
  eod_close_pos (c - low) / range, eod_vwap_x (whole-day crosses), eod_dir up / down / flat (c vs o),
  eod_ret_pct (c / previous close - 1) x 100, eod_oc_pct (c / o - 1) x 100, eod_wtd_ret (week to date incl. today).
  eod_label (the desk's frozen definitions, chop_scoreboard.py): CHOP if body <= 0.30 and the close is inside the
    middle 60% of the range; TREND if the close is in the top or bottom 10% of the range and the range >= the median
    range of the 60 previous sessions (T1); else MIXED. Blank when there is no 60-session median yet and it is not
    CHOP. eod_label_dir +1 / -1 for TREND up / down.
  desk_day           1 if the desk's backtest engine trades the day (run_batch107.build_days: not a 1 p.m. early
                     close, at least 385 bars, last bar at 15:54 or later), else 0.
  Medians and every pre_ field use earlier sessions only. Sessions before 2016-01-04 come from the Yahoo daily file
  and feed only the close / high based pre_ fields (never the range medians or labels).

Usage:
  python3 -I research/day_cards.py fetch                 Yahoo ^VIX, ^VIX3M, QQQ daily -> day_cards_inputs/
  RESEARCH_DATA=<dir> python3 -I research/day_cards.py build   full rebuild of day_cards.csv
  python3 -I research/day_cards.py --update              append the desk-cache days after the CSV's last day
                                                         (no research data needed; run after the close). Its
                                                         history is read back from the CSV (4 decimals), so a
                                                         60-day median can differ from a full build in the 4th
                                                         decimal; checked on 11..17 Dec 2026: one such field.
  python3 -I research/day_cards.py show --date 2026-12-17      one day's card in plain words
  python3 -I research/day_cards.py show --week 2026-12-14      the week holding that date, one line a day
  python3 -I research/day_cards.py check                 label counts vs day_labels.csv, P&L column totals vs
                                                         the trade files
Library: load_cards(path) -> list of dict rows (numbers as float, blanks as None).
"""
import csv
import datetime as dt
import json
import math
import os
import shutil
import statistics
import sys
import urllib.request
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(REPO, "trader-desk"))
OUT = os.path.join(REPO, "trader", "research")
CARDS_CSV = os.path.join(OUT, "day_cards.csv")
INPUTS = os.path.join(OUT, "day_cards_inputs")
RAW_ROOT = os.environ.get("DAYCARDS_RAW", "/tmp/claude-0/-home-user-day-trader-skill/05541b74-e0c0-560d-8eac-ecdef0010b25/"
                          "scratchpad/daycards_dl")
NEWBASE = os.path.join(OUT, "newbase_trades.csv")
B148 = os.path.join(OUT, "batch148_trades.csv")
LABELS = os.path.join(OUT, "day_labels.csv")
NY = ZoneInfo("America/New_York")
TRADE_FROM = dt.date(2016, 4, 1)
MED_N = 60
M1030 = 630            # bars with minute < 630 = 09:30..10:29
DOW = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")

# card slug -> (source, name in the trade file, mode)
NEWBASE_LINES = [("c2", "Card 2"), ("control", "Control"), ("v1", "Mauricio v1"), ("o1", "O1"),
                 ("c46c", "Card 46C"), ("c2mp_qqq", "Card 2 MP QQQ"), ("o1mp_qqq", "O1 MP QQQ"),
                 ("c2mp_tqqq", "Card 2 MP TQQQ"), ("o1mp_tqqq", "O1 MP TQQQ"), ("lag1", "Lag-1"), ("jb1", "JB-1")]
EMA_CARDS = ["E1", "E1-200", "E2", "E3", "E4", "E5", "E7", "E8"]
EMA_SLUGS = [(c.lower().replace("-", "_") + "_" + m.lower(), c, m) for m in ("OWN", "T100") for c in EMA_CARDS]
CARD_SLUGS = [s for s, _n in NEWBASE_LINES] + [s for s, _c, _m in EMA_SLUGS]
CARD_NAMES = dict(NEWBASE_LINES)
CARD_NAMES.update({s: "%s %s" % (c, m) for s, c, m in EMA_SLUGS})

PRE = ["pre_gap_pct", "pre_prev_label", "pre_prev_range_rel", "pre_rv20", "pre_rv20_rank", "pre_vs_sma20",
       "pre_vs_sma50", "pre_vs_sma200", "pre_ret20", "pre_dd252", "pre_vix", "pre_vix_ts", "pre_dow", "pre_fomc",
       "pre_fomc_next", "pre_month_end", "pre_opex", "pre_wtd_ret", "pre_wk_chop", "pre_wk_trend", "pre_wk_mixed"]
M10 = ["m1030_range", "m1030_range_med60", "m1030_range_rel", "m1030_move", "m1030_vwap_x", "m1030_eff"]
EOD = ["eod_range", "eod_range_med60", "eod_range_rel", "eod_body_ratio", "eod_close_pos", "eod_vwap_x",
       "eod_label", "eod_label_dir", "eod_dir", "eod_ret_pct", "eod_oc_pct", "eod_wtd_ret"]
PNL = ["pnl_newbase_all", "pnl_ema_own_all"] + ["pnl_" + s for s in CARD_SLUGS] + \
      ["pnl_" + s + "_after1030" for s in CARD_SLUGS]
COLS = ["date", "src", "desk_day", "open", "high", "low", "close", "prev_close", "n_bars"] + PRE + M10 + EOD + PNL
TEXT = {"date", "src", "pre_prev_label", "pre_dow", "eod_label", "eod_dir"}


# ---------------------------------------------------------------- inputs


def _get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (research script)"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))


def fetch():
    """Yahoo chart JSON for ^VIX, ^VIX3M and QQQ (daily, 2014 on) -> a new raw folder, then parsed files."""
    stamp = dt.datetime.now(NY).strftime("%Y%m%d_%H%M%S")
    raw = os.path.join(RAW_ROOT, "raw_" + stamp)       # downloads: a new folder of their own, outside the repo
    os.makedirs(raw, exist_ok=False)
    os.makedirs(INPUTS, exist_ok=True)
    p2 = int(dt.datetime.now(NY).timestamp()) + 86400
    for sym, name in (("%5EVIX", "vix"), ("%5EVIX3M", "vix3m"), ("QQQ", "qqq_daily")):
        url = ("https://query1.finance.yahoo.com/v8/finance/chart/%s?period1=1388534400&period2=%d&interval=1d"
               % (sym, p2))
        j = _get_json(url)
        with open(os.path.join(raw, name + ".json"), "w") as f:
            json.dump(j, f)
        res = j["chart"]["result"][0]
        q = res["indicators"]["quote"][0]
        out = {}
        path = os.path.join(INPUTS, name + ".json")
        if os.path.exists(path):
            out = json.load(open(path))
        for i, t in enumerate(res["timestamp"]):
            c = q["close"][i]
            if c is None:
                continue
            d = dt.datetime.fromtimestamp(t, NY).date().isoformat()
            out[d] = {"o": q["open"][i], "h": q["high"][i], "l": q["low"][i], "c": float(c)}
        with open(path, "w") as f:
            json.dump(out, f, sort_keys=True)
        k = sorted(out)
        print("fetch %-9s %d days %s..%s" % (name, len(k), k[0], k[-1]))
    fomc = os.path.join(INPUTS, "fomc.json")
    src = os.path.join(os.environ.get("RESEARCH_DATA", ""), "fomc.json")
    if not os.path.exists(fomc) and os.path.exists(src):
        shutil.copy(src, fomc)
        print("fomc.json copied from", src)


def load_inputs():
    def rd(name):
        p = os.path.join(INPUTS, name + ".json")
        return json.load(open(p)) if os.path.exists(p) else {}
    vix = {dt.date.fromisoformat(k): v["c"] for k, v in rd("vix").items()}
    v3 = {dt.date.fromisoformat(k): v["c"] for k, v in rd("vix3m").items()}
    qd = {dt.date.fromisoformat(k): v for k, v in rd("qqq_daily").items()}
    fp = os.path.join(INPUTS, "fomc.json")
    fomc = {dt.date.fromisoformat(x) for x in json.load(open(fp))} if os.path.exists(fp) else set()
    return vix, v3, qd, fomc


def load_trades():
    """{slug: {date: [total, after1030]}} and {slug: (first, last) date covered by its file}."""
    pnl, cover = {}, {}
    name2slug = {n: s for s, n in NEWBASE_LINES}
    if os.path.exists(NEWBASE):
        dates = []
        for r in csv.DictReader(open(NEWBASE)):
            d = dt.date.fromisoformat(r["date"])
            dates.append(d)
            s = name2slug[r["line"]]
            x = pnl.setdefault(s, {}).setdefault(d, [0.0, 0.0])
            v = float(r["usd"])
            x[0] += v
            if r["entry_time"] >= "10:30":
                x[1] += v
        for s, _n in NEWBASE_LINES:
            cover[s] = (TRADE_FROM, max(dates))
    if os.path.exists(B148):
        dates = []
        for r in csv.DictReader(open(B148)):
            d = dt.date.fromisoformat(r["date"])
            dates.append(d)
            s = r["card"].lower().replace("-", "_") + "_" + r["mode"].lower()
            x = pnl.setdefault(s, {}).setdefault(d, [0.0, 0.0])
            v = float(r["pnl_2c"])
            x[0] += v
            if r["time"] >= "10:30":
                x[1] += v
        for s, _c, _m in EMA_SLUGS:
            cover[s] = (TRADE_FROM, max(dates))
    return pnl, cover


def research_days():
    import run_batch88 as b88
    import chop_scoreboard as cs
    days = b88.load()
    last = max(days)
    src = {d: "research" for d in days}
    for d, b in cs.cache_days().items():
        if d > last:
            days[d] = b
            src[d] = "desk_cache"
    return days, src


# ---------------------------------------------------------------- one day


def vwap_crosses(bars):
    import chop_scoreboard as cs
    return cs.vwap_crosses(bars)


def is_desk_day(d, bars):
    import desk_index as dix
    return int((not dix.is_early_close(d)) and len(bars) >= 385 and bars[-1]["m"] >= 954)


def eod_label(o, hi, lo, c, rmed):
    """('CHOP' | 'TREND' | 'MIXED' | '', +1/-1/0) by the frozen chop_scoreboard definitions."""
    R = hi - lo
    body = abs(c - o) / R if R > 0 else 0.0
    if body <= 0.30 and lo + 0.2 * R <= c <= lo + 0.8 * R:
        return "CHOP", 0
    if rmed is None or R <= 0:
        return "", 0
    if R >= rmed:
        if c >= lo + 0.9 * R:
            return "TREND", 1
        if c <= lo + 0.1 * R:
            return "TREND", -1
    return "MIXED", 0


def med60(xs):
    return float(statistics.median(xs[-MED_N:])) if len(xs) >= MED_N else None


def rv20(closes):
    if len(closes) < 21:
        return None
    rs = [math.log(closes[i] / closes[i - 1]) for i in range(len(closes) - 20, len(closes))]
    return statistics.stdev(rs) * math.sqrt(252) * 100


class History:
    """Earlier sessions, in date order. Close / high lists include the Yahoo days before 2016; range lists only
    1-minute sessions."""

    def __init__(self):
        self.dates, self.closes, self.highs, self.rv = [], [], [], []
        self.ranges, self.m10 = [], []
        self.rows = []          # card rows of the 1-minute sessions

    def add_daily(self, d, h, c):
        self.rv.append(rv20(self.closes))      # pre_rv20 as known at that day's open
        self.dates.append(d)
        self.closes.append(c)
        self.highs.append(h)


def week_key(d):
    y, w, _ = d.isocalendar()
    return (y, w)


def next_session_guess(d):
    try:
        import desk_core as core
        hol = set(core.NYSE_HOLIDAYS)
    except Exception:
        hol = set()
    x = d + dt.timedelta(days=1)
    while x.weekday() >= 5 or x.isoformat() in hol:
        x += dt.timedelta(days=1)
    return x


def make_row(d, bars, src, H, vix, v3, fomc, next_d, pnl, cover):
    o, c = bars[0]["o"], bars[-1]["c"]
    hi, lo = max(b["h"] for b in bars), min(b["l"] for b in bars)
    R = hi - lo
    pc = H.closes[-1] if H.closes else None
    r = {"date": d.isoformat(), "src": src, "desk_day": is_desk_day(d, bars), "open": o, "high": hi, "low": lo,
         "close": c, "prev_close": pc, "n_bars": len(bars)}
    # ---- pre_
    prev = H.rows[-1] if H.rows else None
    r["pre_gap_pct"] = (o / pc - 1) * 100 if pc else None
    r["pre_prev_label"] = prev["eod_label"] if prev else ""
    r["pre_prev_range_rel"] = prev["eod_range_rel"] if prev else None
    cur_rv = rv20(H.closes)
    r["pre_rv20"] = cur_rv
    past = [x for x in H.rv[-252:] if x is not None]
    r["pre_rv20_rank"] = (sum(1 for x in past if x < cur_rv) / 252.0) if (cur_rv is not None and len(past) >= 252) \
        else None
    for n in (20, 50, 200):
        r["pre_vs_sma%d" % n] = (pc / (sum(H.closes[-n:]) / n) - 1) * 100 if len(H.closes) >= n else None
    r["pre_ret20"] = (pc / H.closes[-21] - 1) * 100 if len(H.closes) >= 21 else None
    r["pre_dd252"] = (pc / max(H.highs[-252:]) - 1) * 100 if len(H.highs) >= 252 else None
    vd = [k for k in vix if k < d]
    vk = max(vd) if vd else None
    r["pre_vix"] = vix[vk] if vk else None
    r["pre_vix_ts"] = (vix[vk] / v3[vk]) if (vk and vk in v3 and v3[vk]) else None
    r["pre_dow"] = DOW[d.weekday()]
    r["pre_fomc"] = int(d in fomc)
    r["pre_fomc_next"] = int(bool(H.dates) and H.dates[-1] in fomc)
    nd = next_d or next_session_guess(d)
    r["pre_month_end"] = int(nd.month != d.month)
    r["pre_opex"] = int(d.weekday() == 4 and 15 <= d.day <= 21)
    wk = week_key(d)
    prev_week_close = None
    for dd, cc in zip(reversed(H.dates), reversed(H.closes)):
        if week_key(dd) != wk:
            prev_week_close = cc
            break
    r["pre_wtd_ret"] = (pc / prev_week_close - 1) * 100 if (pc and prev_week_close) else None
    same = [x for x in H.rows if week_key(dt.date.fromisoformat(x["date"])) == wk]
    for lab in ("CHOP", "TREND", "MIXED"):
        r["pre_wk_" + lab.lower()] = sum(1 for x in same if x["eod_label"] == lab)
    # ---- m1030_
    mb = [b for b in bars if b["m"] < M1030]
    if mb:
        mr = max(b["h"] for b in mb) - min(b["l"] for b in mb)
        mm = med60(H.m10)
        r["m1030_range"] = mr
        r["m1030_range_med60"] = mm
        r["m1030_range_rel"] = mr / mm if mm else None
        c10 = mb[-1]["c"]
        r["m1030_move"] = (c10 - o) / mr if mr > 0 else 0.0
        r["m1030_vwap_x"] = vwap_crosses(mb)
        path, last = 0.0, o
        for b in mb:
            path += abs(b["c"] - last)
            last = b["c"]
        r["m1030_eff"] = abs(c10 - o) / path if path > 0 else 0.0
    else:
        mr = None
        for k in M10:
            r[k] = None
    # ---- eod_
    rm = med60(H.ranges)
    lab, ldir = eod_label(o, hi, lo, c, rm)
    r["eod_range"] = R
    r["eod_range_med60"] = rm
    r["eod_range_rel"] = R / rm if rm else None
    r["eod_body_ratio"] = abs(c - o) / R if R > 0 else 0.0
    r["eod_close_pos"] = (c - lo) / R if R > 0 else 0.5
    r["eod_vwap_x"] = vwap_crosses(bars)
    r["eod_label"] = lab
    r["eod_label_dir"] = ldir
    r["eod_dir"] = "up" if c > o else ("down" if c < o else "flat")
    r["eod_ret_pct"] = (c / pc - 1) * 100 if pc else None
    r["eod_oc_pct"] = (c / o - 1) * 100
    r["eod_wtd_ret"] = (c / prev_week_close - 1) * 100 if prev_week_close else None
    # ---- pnl_
    tot_nb = tot_ema = None
    for s in CARD_SLUGS:
        a, b = cover.get(s, (None, None))
        if a is None or not (a <= d <= b):
            r["pnl_" + s] = r["pnl_" + s + "_after1030"] = None
            continue
        v = pnl.get(s, {}).get(d, [0.0, 0.0])
        r["pnl_" + s], r["pnl_" + s + "_after1030"] = v[0], v[1]
        if s in CARD_NAMES and s in dict(NEWBASE_LINES):
            tot_nb = (tot_nb or 0.0) + v[0]
        elif s.endswith("_own"):
            tot_ema = (tot_ema or 0.0) + v[0]
    r["pnl_newbase_all"], r["pnl_ema_own_all"] = tot_nb, tot_ema
    # ---- history
    H.add_daily(d, hi, c)
    H.ranges.append(R)
    if mr is not None:
        H.m10.append(mr)
    H.rows.append(r)
    return r


# ---------------------------------------------------------------- build / update


def fmt(v):
    if v is None:
        return ""
    if isinstance(v, float):
        return "%.6g" % v if abs(v) < 1e-3 and v != 0 else "%.4f" % v
    return str(v)


def write_rows(rows, path=None, mode="w"):
    path = path or CARDS_CSV
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, mode, newline="") as f:
        w = csv.writer(f)
        if mode == "w":
            w.writerow(COLS)
        for r in rows:
            w.writerow([fmt(r.get(k)) for k in COLS])


def load_cards(path=None):
    path = path or CARDS_CSV
    out = []
    with open(path) as f:
        for r in csv.DictReader(f):
            x = {}
            for k, v in r.items():
                if k in TEXT:
                    x[k] = v
                elif v == "":
                    x[k] = None
                else:
                    x[k] = float(v)
            out.append(x)
    return out


def seed_history(H, qd, first_bar_day):
    for d in sorted(k for k in qd if k < first_bar_day):
        H.add_daily(d, qd[d]["h"], qd[d]["c"])


def build():
    days, src = research_days()
    vix, v3, qd, fomc = load_inputs()
    pnl, cover = load_trades()
    order = sorted(d for d in days if days[d])
    H = History()
    seed_history(H, qd, order[0])
    rows = []
    for i, d in enumerate(order):
        nd = order[i + 1] if i + 1 < len(order) else None
        rows.append(make_row(d, days[d], src[d], H, vix, v3, fomc, nd, pnl, cover))
    write_rows(rows)
    print("day_cards build: %d sessions %s..%s -> %s" % (len(rows), rows[0]["date"], rows[-1]["date"], CARDS_CSV))
    return rows


def update():
    """Append the desk-cache days after the CSV's last day. History comes from the CSV itself (and the Yahoo days
    before 2016), so no research data is needed. The last existing row's pre_month_end is not rewritten."""
    import chop_scoreboard as cs
    if not os.path.exists(CARDS_CSV):
        raise SystemExit("no %s yet: run build first" % CARDS_CSV)
    old = load_cards()
    last = dt.date.fromisoformat(old[-1]["date"])
    cdays = cs.cache_days()
    new = sorted(d for d in cdays if d > last and cdays[d])
    if not new:
        print("day_cards update: nothing new after %s" % last)
        return []
    vix, v3, qd, fomc = load_inputs()
    pnl, cover = load_trades()
    H = History()
    seed_history(H, qd, dt.date.fromisoformat(old[0]["date"]))
    for r in old:
        d = dt.date.fromisoformat(r["date"])
        H.add_daily(d, r["high"], r["close"])
        H.ranges.append(r["eod_range"])
        if r["m1030_range"] is not None:
            H.m10.append(r["m1030_range"])
        H.rows.append(r)
    rows = []
    for i, d in enumerate(new):
        nd = new[i + 1] if i + 1 < len(new) else None
        rows.append(make_row(d, cdays[d], "desk_cache", H, vix, v3, fomc, nd, pnl, cover))
    write_rows(rows, mode="a")
    print("day_cards update: added %s" % ", ".join(r["date"] for r in rows))
    return rows


# ---------------------------------------------------------------- show


def f2(v, f="%.2f", none="n/a"):
    return none if v is None else f % v


def sgn(v, f="%+.2f", none="n/a"):
    return none if v is None else f % v


def card_text(r):
    L = []
    d = dt.date.fromisoformat(r["date"])
    L.append("DAY CARD  %s %s  (QQQ regular session, bars: %s, %d bars%s)" % (
        r["pre_dow"], r["date"], r["src"], int(r["n_bars"]), "" if r["desk_day"] else ", not a desk backtest day"))
    L.append("")
    L.append("BEFORE THE OPEN (known at 09:30)")
    L.append("  Gap %s%% vs the prior close %s (open %s)." % (sgn(r["pre_gap_pct"]), f2(r["prev_close"]),
                                                              f2(r["open"])))
    L.append("  Yesterday: %s day, range %s x its 60-day median." % (r["pre_prev_label"] or "unlabelled",
                                                                     f2(r["pre_prev_range_rel"])))
    L.append("  Trend: prior close vs SMA20 %s%%, SMA50 %s%%, SMA200 %s%%; 20-day return %s%%; %s%% from the "
             "252-day high." % (sgn(r["pre_vs_sma20"]), sgn(r["pre_vs_sma50"]), sgn(r["pre_vs_sma200"]),
                                sgn(r["pre_ret20"]), sgn(r["pre_dd252"])))
    ts = r["pre_vix_ts"]
    tsw = "" if ts is None else (" (inverted: stress)" if ts > 1 else " (normal)")
    L.append("  Volatility: 20-day realised %s%% a year, rank %s of the last 252 days; VIX %s, VIX/VIX3M %s%s." % (
        f2(r["pre_rv20"], "%.1f"), f2(r["pre_rv20_rank"]), f2(r["pre_vix"]), f2(ts, "%.3f"), tsw))
    cal = []
    if r["pre_fomc"]:
        cal.append("FOMC statement day")
    if r["pre_fomc_next"]:
        cal.append("day after FOMC")
    if r["pre_month_end"]:
        cal.append("last session of the month")
    if r["pre_opex"]:
        cal.append("options expiry Friday")
    L.append("  Calendar: %s%s. CPI days are not in the cards (no official list could be read)." % (
        r["pre_dow"], (", " + ", ".join(cal)) if cal else ", nothing special"))
    L.append("  Week so far: %s%%; earlier days this week CHOP %d, TREND %d, MIXED %d." % (
        sgn(r["pre_wtd_ret"]), int(r["pre_wk_chop"]), int(r["pre_wk_trend"]), int(r["pre_wk_mixed"])))
    L.append("")
    L.append("AT 10:30 (09:30..10:29 bars)")
    if r["m1030_range"] is None:
        L.append("  no bars")
    else:
        L.append("  First-hour range %s = %s x its 60-day median; at 10:30 price was %s of that range from the open;"
                 " %d VWAP crosses; path efficiency %s (1 = straight line)." % (
                     f2(r["m1030_range"]), f2(r["m1030_range_rel"]), sgn(r["m1030_move"]),
                     int(r["m1030_vwap_x"]), f2(r["m1030_eff"])))
    L.append("")
    L.append("AFTER THE CLOSE (hindsight: description only, never a filter)")
    lab = r["eod_label"] or "unlabelled"
    if lab == "TREND":
        lab += " up" if r["eod_label_dir"] and r["eod_label_dir"] > 0 else " down"
    L.append("  %s day. Range %s = %s x median; body %s of the range; closed at %s%% of the range; %d VWAP crosses."
             % (lab, f2(r["eod_range"]), f2(r["eod_range_rel"]), f2(r["eod_body_ratio"]),
                f2(None if r["eod_close_pos"] is None else 100 * r["eod_close_pos"], "%.0f"),
                int(r["eod_vwap_x"])))
    L.append("  Close %s: day %s%% (open to close %s%%), week to date %s%%." % (
        f2(r["close"]), sgn(r["eod_ret_pct"]), sgn(r["eod_oc_pct"]), sgn(r["eod_wtd_ret"])))
    L.append("")
    L.append("STRATEGIES THAT DAY (backtest $ on trades entered that day; newbase after 1c a share, EMA after 2c)")
    if r["pnl_newbase_all"] is None and r["pnl_ema_own_all"] is None:
        L.append("  no backtest trades for this day (the trade files end before it; live results are in the trade "
                 "table)")
    else:
        parts = []
        for s, n in NEWBASE_LINES:
            v = r["pnl_" + s]
            if v:
                parts.append("%s %+.0f" % (n, v))
        L.append("  Desk cards (newbase): total %s; %s." % (sgn(r["pnl_newbase_all"], "%+.0f"),
                                                            "; ".join(parts) if parts else "no trades"))
        parts = []
        for s, c, m in EMA_SLUGS:
            v = r["pnl_" + s]
            if v:
                parts.append("%s %s %+.0f" % (c, m, v))
        L.append("  EMA cards: OWN total %s; %s." % (sgn(r["pnl_ema_own_all"], "%+.0f"),
                                                     "; ".join(parts) if parts else "no trades"))
    del d
    return "\n".join(L)


def week_text(rows, anchor):
    wk = week_key(anchor)
    sel = [r for r in rows if week_key(dt.date.fromisoformat(r["date"])) == wk]
    if not sel:
        return "no sessions in the week of %s" % anchor
    L = ["WEEK OF %s (ISO week %d-%02d)" % (sel[0]["date"], wk[0], wk[1]),
         "  %-3s %-10s | %7s %-6s %6s %6s | %6s %6s %3s | %-9s %7s %6s | %8s %8s" % (
             "day", "date", "gap%", "prev", "VIX", "rvRk", "fhRel", "move", "vx", "label", "day%", "range",
             "desk$", "EMA$")]
    for r in sel:
        lab = r["eod_label"] or "-"
        if lab == "TREND":
            lab += "+" if (r["eod_label_dir"] or 0) > 0 else "-"
        L.append("  %-3s %-10s | %7s %-6s %6s %6s | %6s %6s %3s | %-9s %7s %6s | %8s %8s" % (
            r["pre_dow"], r["date"], sgn(r["pre_gap_pct"]), (r["pre_prev_label"] or "-")[:6], f2(r["pre_vix"]),
            f2(r["pre_rv20_rank"]), f2(r["m1030_range_rel"]), sgn(r["m1030_move"]),
            "-" if r["m1030_vwap_x"] is None else int(r["m1030_vwap_x"]), lab, sgn(r["eod_ret_pct"]),
            f2(r["eod_range"]), sgn(r["pnl_newbase_all"], "%+.0f", "-"), sgn(r["pnl_ema_own_all"], "%+.0f", "-")))
    L.append("  gap / prev / VIX / rvRk = known at 09:30; fhRel / move / vx = at 10:30; label / day% / range / $ ="
             " hindsight.")
    return "\n".join(L)


# ---------------------------------------------------------------- checks


def check():
    rows = load_cards()
    out = []
    lab = {r["date"]: r for r in csv.DictReader(open(LABELS))} if os.path.exists(LABELS) else {}
    same = diff = 0
    for r in rows:
        x = lab.get(r["date"])
        if not x:
            continue
        t1 = x["T1"]
        want = "CHOP" if x["CHOP"] == "1" else ("" if t1 == "" else ("TREND" if t1 in ("1", "-1") else "MIXED"))
        if want == r["eod_label"]:
            same += 1
        else:
            diff += 1
    out.append("LABELS vs day_labels.csv: %d same, %d different (of %d rows in both)" % (same, diff, same + diff))
    a, b = "2016-04-01", "2026-12-10"
    for name, sel in (("all sessions", [r for r in rows if a <= r["date"] <= b]),
                      ("desk days", [r for r in rows if a <= r["date"] <= b and r["desk_day"]])):
        c = {k: sum(1 for r in sel if r["eod_label"] == k) for k in ("CHOP", "TREND", "MIXED", "")}
        out.append("  %s %s..%s: %d sessions, CHOP %d, TREND %d, MIXED %d, unlabelled %d" % (
            name, a, b, len(sel), c["CHOP"], c["TREND"], c["MIXED"], c[""]))
    pnl, cover = load_trades()
    out.append("P&L COLUMN TOTALS vs the trade files (cards csv / trade file / trades on dates not in the cards):")
    dates = {r["date"] for r in rows}
    for s in CARD_SLUGS:
        col = sum(r["pnl_" + s] or 0.0 for r in rows)
        col2 = sum(r["pnl_" + s + "_after1030"] or 0.0 for r in rows)
        src = sum(v[0] for v in pnl.get(s, {}).values())
        src2 = sum(v[1] for v in pnl.get(s, {}).values())
        miss = sum(1 for d2 in pnl.get(s, {}) if d2.isoformat() not in dates)
        out.append("  %-14s %12.2f %12.2f | after 10:30 %12.2f %12.2f | missing days %d %s" % (
            s, col, src, col2, src2, miss, "OK" if abs(col - src) < 0.01 and abs(col2 - src2) < 0.01 and not miss
            else "MISMATCH"))
    txt = "\n".join(out)
    print(txt)
    return txt


def main(argv):
    if not argv:
        print(__doc__)
        return 1
    cmd = argv[0]
    if cmd in ("--update", "update"):
        update()
    elif cmd == "build":
        build()
    elif cmd == "fetch":
        fetch()
    elif cmd == "check":
        check()
    elif cmd == "show":
        rows = load_cards()
        if "--date" in argv:
            d = argv[argv.index("--date") + 1]
            r = [x for x in rows if x["date"] == d]
            print(card_text(r[0]) if r else "no session on %s in %s" % (d, CARDS_CSV))
        elif "--week" in argv:
            print(week_text(rows, dt.date.fromisoformat(argv[argv.index("--week") + 1])))
        else:
            print(card_text(rows[-1]))
    else:
        print(__doc__)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
