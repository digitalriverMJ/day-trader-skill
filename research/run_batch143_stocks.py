"""Batch 143: DO THE DESK'S MAIN QQQ CARDS WORK ON INDIVIDUAL NASDAQ STOCKS? (stocks desk, research only)

Jose, Wed 16 Dec 2026 ~11:20 ET: a separate window "just for stocks and shares" with agents working on it. This batch
asks one question: do Card 2, the Card 2 control, O1, Card 46/46C and JB-1, run EXACTLY as on QQQ (no new tuning), make
money on individual Nasdaq stocks under Major's rule (trader-desk/MAJOR_RULE.md)?
Research only: NO orders, no account or broker calls (market-data GETs from data.alpaca.markets, Alpaca's asset list
from paper-api.alpaca.markets/v2/assets (read only), and SEC EDGAR filing indexes). Nothing here changes trader-desk/,
a card in force, the keeper, a trigger or the live desk.
THESE RULES, PARAMETERS, SAMPLES AND PASS CRITERIA WERE WRITTEN AND COMMITTED BEFORE THE FIRST RUN.
Any later change is added below as a labelled AMENDMENT (a new commit) and counted as an extra variant.

THE CARDS (signals exactly as research/free_shadow.py LINES, i.e. as the live paper lines run today with every trend
block off; the trend gate, F1/F2/F4, G4 and the chop-day block are QQQ readings and are not used):
  c2   Card 2 (i2-noise-band-qqq): checks at the bars closing 10:00, 10:30 ... 15:30; close beyond the noise band
       (sigma = mean |close / open - 1| of the same minute over the 14 earlier sessions of THAT STOCK, at least 10)
       AND the same side of VWAP. WANT line: a check wanting flat or the other side exits at the next minute's open
       (a flip enters the other side at once). Stop entry -/+ 0.40%.
  ctl  Card 2 control (i2c-noise-band-qqq-control): the same rule checked at 10:15 ... 15:45. Stop 0.75%.
  o1   O1 (variant_cards/v-qqq-o1.json via desk_index.noise_band_day): noise band without VWAP, entries at the
       checks 10:00 ... 15:30, stop past the band line (0.24 sigma) capped at 0.3%, exits only at the stop, the
       keeper or 15:54. No loser limit (as live since 15 Dec).
  c46  Card 46/46C (one line, re-entries): armed after an NR4, NR7 or inside day (the stock's own earlier sessions);
       bands = 09:30 open +/- stretch (mean min(h - o, o - l) of the last 10 sessions); the first band touch before
       10:30 enters (upper long, lower short) at the band (or the minute's open if it opened beyond it); stop at the
       other band; shares floor(100 / (2 x stretch)); after any exit a later touch before 10:30 enters again; a
       minute touching both bands ends the morning.
  jb1  JB-1 (research/jb1_bb.py raw signal, free_shadow.jb1_events): Bollinger(20, 2, population std) on the
       stock's 1-minute closes; close below the lower band with the middle falling = short, above the upper band with
       the middle rising = long; entry at the next minute's open; stop middle band +/- 0.10 capped at 0.25% of the
       entry (the same $0.10 and 0.25% as on QQQ, no rescaling); no entry from the 15:30 bar; one position at a time.
MAJOR'S RULE (engine research/run_batch108.py sim_desk, mode P400, as free_shadow._engine: no daily loss limit,
  Card 46 re-entry after any exit; each card on each stock run ALONE, as if it had its own account):
  shares = floor(100 / |entry - stop|) ($100 risk at the card's stop; stop rounded to the cent toward the entry;
  under 1 share = no trade); at +$200 open profit lock +$100, then trail 0.5% behind the best price (from the next
  minute, only in the trade's favour); take +$400 per line; flat at the open of the 15:54 minute. Fills as
  free_shadow: bar-close signals at the next minute's open; a stop at its price or the open if gapped through; one
  minute reaching stop and take = the stop.
COSTS: each side $0.0035 a share (minimum $0.35 an order, as batch 74) + 1 cent a share slippage; 2x-cost check =
  both doubled. The engine runs at zero cost and the costs are applied per trade from its shares.

DATA: 1-minute SIP bars from Alpaca (data.alpaca.markets, feed=sip, adjustment=raw, regular session 09:30-15:59 New
  York), 2016-01-04 to 2026-12-15 (ends before today; today, 16 Dec, is not used). Daily SIP bars, raw and
  all-adjusted, for the previous close: pc = the previous session's official raw close x (a(prev) / a(day)) where
  a = all-adjusted close / raw close (this takes out splits and cash dividends, Card 2's "previous close minus
  dividend"); dividend passed as 0. Card 46 daily rows = each earlier session's 1-minute (open, high, low, close),
  scaled by the split factor so a split does not break the stretch. A stock-day is used when it is not an NYSE early
  close (desk_index.is_early_close), has >= 385 raw minutes, starts at 09:30, has a bar at or after 15:54 and has
  >= 14 earlier usable sessions of that stock; missing minutes are filled flat at the last close (run_batch107
  fill_minutes). Downloads are kept in the scratchpad (B143_DATA), parsed with python3 -I, never committed.

SAMPLE A (main, no hindsight): each calendar year, the 10 biggest Nasdaq-100 members by market value at the start of
  that year (one share class; Alpaca maps FB history to META). 2016 is batch 74's Sample B list. The later years are
  written here from public year-end market values (Reported, from memory; close calls marked *):
  2016 AAPL GOOGL MSFT AMZN META INTC CMCSA CSCO GILD AMGN
  2017 AAPL GOOGL MSFT AMZN META INTC CMCSA CSCO AMGN KHC*
  2018 AAPL GOOGL MSFT AMZN META INTC CSCO CMCSA AMGN NVDA
  2019 MSFT AAPL AMZN GOOGL META INTC CSCO PEP CMCSA AMGN
  2020 AAPL MSFT GOOGL AMZN META INTC CMCSA CSCO PEP ADBE
  2021 AAPL MSFT AMZN GOOGL META TSLA NVDA PYPL CMCSA* ADBE*
  2022 AAPL MSFT GOOGL AMZN TSLA META NVDA AVGO ADBE CSCO*
  2023 AAPL MSFT GOOGL AMZN TSLA NVDA META PEP AVGO AZN*
  2024 AAPL MSFT GOOGL AMZN NVDA META TSLA AVGO ASML COST
  2025 AAPL NVDA MSFT GOOGL AMZN META TSLA AVGO COST NFLX
  2026 NVDA AAPL GOOGL MSFT AMZN AVGO META TSLA PLTR NFLX*
SAMPLE B (travel, no hindsight): 200 trading days drawn at random (seed 143) from 2016-02-01..2026-12-15 (not early
  close); on each, that morning's 20 most-traded Nasdaq stocks = the 20 highest PREVIOUS-session dollar volumes
  (raw close x volume) among Alpaca's Nasdaq us_equity assets, active AND inactive (to cut survivorship), previous
  close >= $5, at least 25 earlier daily bars, funds and non-common lines dropped by name (ETF, ETN, Fund, Trust,
  ProShares, Direxion, iShares, Invesco, Leveraged, Warrant, Unit, Right, Depositary... see FUND_WORDS), symbols
  with a dot dropped, and an exact duplicate of another symbol's previous-day bar dropped (a renamed symbol). Each
  of those stock-days is run as in Sample A (14 earlier sessions of the stock are fetched for the sigma).

EARNINGS DAYS: from SEC EDGAR (data.sec.gov submissions, User-Agent from SEC_USER_AGENT in the environment only):
  every 8-K with item 2.02 (results of operations); the reaction session = the first session whose 09:30 open is
  after the filing's acceptance time (accepted before 09:30 = that day; during or after the session = the next
  session; EDGAR's acceptanceDateTime is UTC and is converted to New York). A stock with no CIK in SEC's ticker file (a delisted name): its earnings flag falls back to a gap of
  >= 5% at the open (|open / pc - 1|), counted and reported.

VARIANTS (all reported; PRIMARY = BOTH sides, earnings days INCLUDED):
  BOTH-IN (primary), LONG-IN (a SEPARATE engine run with only the long signals: a short signal is no trade, so it
  never blocks a later long; a WANT line's short or flat check still exits a long), BOTH-EX (earnings reaction days dropped), LONG-EX.
PERIODS (reported): dev 2016-2021, check 2022-2023, hold-out 2024-2026; and 2023+.

GATES per card and variant, Sample A, as the QQQ batches (t on per-trade $ after costs, research/run_batch105.stats):
  G1 t >= 3 at 1x costs (full sample).
  G2 2023-01-01.. total > 0 with t >= 2.
  G3 bootstrap: moving blocks of 20 trade dates (the card's $ summed across stocks per date, dates with no trade = 0),
     2,000 draws, seed 143: share of draws with total > 0 >= 0.95.
  G4 beats a random-entry control: each trade gets 20 random twins (seed 143 + k): same stock, day and side, entry at
     the open of a minute drawn uniformly from the card's own entry window (c2 / o1 10:01-15:31, ctl 10:16-15:46,
     c46 09:30-10:29, jb1 09:51-15:30), stop the same % distance from the twin's entry, the same Major's rule
     management (no signal exit), same costs. Paired difference (trade $ minus the mean of its twins' $):
     mean > 0 with t >= 2.
  G5 total > 0 at 2x costs.
  Sample B check (travel): total > 0 at 1x costs with t >= 2.
VERDICT per card (PRIMARY variant): PASSES ON STOCKS = G1..G5 on Sample A AND the Sample B check. A non-primary
  variant passing when the primary does not is reported as "variant only" (four variants per card were looked at,
  so it is a lead, not a pass). Nothing is approved here: a pass is a reason to shadow, a decision for Jose and
  Major. Labels in the report: Verified (computed in this run), Reported (taken from elsewhere, e.g. the Sample A
  lists), Judgment (interpretation).
CHECKS: on the first 30 Sample A stock-days, the engine's Card 2 wanted positions are compared with
  desk_index.noise_band_day's own checks (as run_batch107.engine_check); differences are printed.
OUTPUT: trades per card / sample to B143_DATA/results (JSON, outside git); `report` writes
  reports/batch143_stocks.md (outside git). No numbers in git.

Usage (APCA keys = the literal placeholder, the proxy injects the real ones):
  export APCA_API_KEY_ID=placeholder APCA_API_SECRET_KEY=placeholder B143_DATA=<scratchpad>/b143
  python3 -I research/run_batch143_stocks.py fetch-a          # Sample A minute + daily bars
  python3 -I research/run_batch143_stocks.py universe-b       # assets, daily volumes, the 200 days and their top 20
  python3 -I research/run_batch143_stocks.py fetch-b          # Sample B minute bars (day + 22 sessions before)
  python3 -I research/run_batch143_stocks.py earnings         # SEC 8-K 2.02 dates
  python3 -I research/run_batch143_stocks.py run --card c2 [--sample A|B]
  python3 -I research/run_batch143_stocks.py report

AMENDMENTS:
  P1 (plumbing, before any card run): downloads retry up to 14 times with waits capped at 60 s and use 2 threads
     (Alpaca answered HTTP 429 to 2 x 4 threads). No rule, sample or gate changed.
  P2 (plumbing, before any card run): the Alpaca key is shared with the live desk, which got HTTP 429 from these
     downloads; at the Trading Desk's request (16 Dec ~11:38 ET) downloads stopped until after 16:00 ET and now
     use 1 thread, at least 1 s between calls and a 60 s wait on 429. No rule, sample or gate changed.
  P3 (before any result was seen; a code-path smoke test on 40 AAPL days printed no $): the twins' entry windows
     are given as the ENTRY bar's start minute (m = 570 for 09:30), so Card 2 / O1 enter on bars 10:00-15:30
     (m 600-930), the control 10:15-15:45 (615-945), JB-1 09:52-15:29 (592-929); they were one minute late.
  A1 (Jose's order relayed by the Trading Desk, 16 Dec ~11:42 ET, live in trader-desk/trail_watch.py TAKE_USD = 100,
     commit 65d7192; written before any card run): the take per line is +$100 ("Every time we are plus 100 in the
     trade, you bank it, regardless of anything"). P100 (sim mode with take 100, everything else as P400; the +$200
     arm then never comes into play) is now the MAIN rule and P400 the comparison. Every card, side mode, variant,
     gate, twin and verdict is run and reported for both takes; the twins use the same take as their trade.
  A2 (Jose, 16 Dec ~12:36 ET: "TEST NOW"; written before any card run): a PRELIMINARY run now, before the 16:00
     download restart, on the Sample A symbol-years already downloaded (77 of 112; MSFT, NVDA, TSLA, PEP, NFLX,
     PYPL, PLTR and some later years missing) with Sample A daily bars fetched now (fetch-daily-a, about 20 paced
     calls; the shared key's limit is respected). Flag --partial; results PRE_A_<card>.json and
     reports/batch143_stocks_preliminary.md. Same rules and gates, no Sample B, so no card can PASS on it; the
     verdict stays the full frozen run after 16:00 ET.
  A3 (written AFTER the preliminary results of c2, ctl, o1 and c46 were seen; a design fault, counted as such): the
     pre-registered twins drew their entry from the WHOLE window, so a twin could enter before the card's signal in
     the direction the card later chose, which is hindsight (the twins of every card showed a large profit). G4 now
     draws each twin's entry at or after the card trade's own entry bar, to the end of the window (batch 74's
     control: "a random entry on the same day at or after its signal"). The original control is still computed and
     shown as "orig twins diff"; both are reported. No other rule changed.
  A4 (Jose, 16 Dec ~14:07 ET via the Trading Desk: "we need to be banking $200 a day"; reporting only, no gate or
     verdict changes): per card, take and variant, all Sample A stocks of the day together (each card on each stock
     at $100 risk, no daily limit), at 2x costs, over every trading day from the first trade on (no trade = $0):
     share of days >= +$200, average $ a day, worst day, 5th percentile day.
  P4 (before any Sample B card run): a drawn Sample B day with no eligible name is skipped (2016-02-08: Alpaca's
     daily history starts 2016-01-04, so no name had 25 earlier bars; fetch-b stopped on it with HTTP 400), and GOOG
     is dropped on days that also list GOOGL (one company; batch 74 did the same). Reported, not changed: Alpaca's
     exchange field is the CURRENT listing, so a few names (e.g. GM) count as Nasdaq in years they were not.
"""
import argparse
import bisect
import datetime as dt
import json
import math
import os
import random
import re
import statistics as st
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(REPO, "trader-desk"))
os.environ.setdefault("RESEARCH_DATA", os.environ.get("B143_DATA", "/nonexistent"))  # run_batch95 reads it at import

NY = ZoneInfo("America/New_York")
DATA = os.environ.get("B143_DATA") or os.path.join(REPO, "trader", "research", "b143")
RES = os.path.join(DATA, "results")
REPORT = os.path.join(REPO, "reports", "batch143_stocks.md")
START, END = dt.date(2016, 1, 4), dt.date(2026, 12, 15)
SEED = 143
NB_DAYS, TOPN = 200, 20
B_FROM = dt.date(2016, 2, 1)
HIST_SESSIONS = 22
COMM, COMM_MIN, SLIP = 0.0035, 0.35, 0.01
NTWIN, BLOCK, NBOOT = 20, 20, 2000
GAP_PROXY = 0.05
THREADS = 1
PARTIAL = False
PAUSE = 1.0
VARIANTS = ("BOTH-IN", "LONG-IN", "BOTH-EX", "LONG-EX")
TAKES = ("P100", "P400")      # amendment A1: P100 is the main rule, P400 the comparison
PERIODS = (("dev", dt.date(2016, 1, 1), dt.date(2021, 12, 31)), ("check", dt.date(2022, 1, 1), dt.date(2023, 12, 31)),
           ("hold", dt.date(2024, 1, 1), dt.date(2099, 1, 1)), ("2023+", dt.date(2023, 1, 1), dt.date(2099, 1, 1)))
TOP10 = {
    2016: "AAPL GOOGL MSFT AMZN META INTC CMCSA CSCO GILD AMGN",
    2017: "AAPL GOOGL MSFT AMZN META INTC CMCSA CSCO AMGN KHC",
    2018: "AAPL GOOGL MSFT AMZN META INTC CSCO CMCSA AMGN NVDA",
    2019: "MSFT AAPL AMZN GOOGL META INTC CSCO PEP CMCSA AMGN",
    2020: "AAPL MSFT GOOGL AMZN META INTC CMCSA CSCO PEP ADBE",
    2021: "AAPL MSFT AMZN GOOGL META TSLA NVDA PYPL CMCSA ADBE",
    2022: "AAPL MSFT GOOGL AMZN TSLA META NVDA AVGO ADBE CSCO",
    2023: "AAPL MSFT GOOGL AMZN TSLA NVDA META PEP AVGO AZN",
    2024: "AAPL MSFT GOOGL AMZN NVDA META TSLA AVGO ASML COST",
    2025: "AAPL NVDA MSFT GOOGL AMZN META TSLA AVGO COST NFLX",
    2026: "NVDA AAPL GOOGL MSFT AMZN AVGO META TSLA PLTR NFLX",
}
TOP10 = {y: s.split() for y, s in TOP10.items()}
FUND_WORDS = re.compile(r"\b(ETF|ETFs|ETN|ETNs|Fund|Funds|Trust|ProShares|Direxion|iShares|Invesco|Leveraged|"
                        r"Warrants?|Units?|Rights?|Depositary Shares|Preferred|Notes|Debentures|Index|Ultra|"
                        r"Daily|2X|3X|Bull|Bear|Inverse)\b", re.I)
# the card's own entry window (minute of the day of the ENTRY bar, inclusive) for the random twins
WINDOW = {"c2": (600, 930), "ctl": (615, 945), "o1": (600, 930), "c46": (570, 629), "jb1": (592, 929)}
CARD_KEYS = ("c2", "ctl", "o1", "c46", "jb1")

ALPACA = "https://data.alpaca.markets/v2/stocks/bars"
ASSETS = "https://paper-api.alpaca.markets/v2/assets"
HDR = {"APCA-API-KEY-ID": os.environ.get("APCA_API_KEY_ID", "placeholder"),
       "APCA-API-SECRET-KEY": os.environ.get("APCA_API_SECRET_KEY", "placeholder"), "Accept": "application/json"}
_lock = threading.Lock()


def log(*a):
    with _lock:
        print(*a, flush=True)


# ---------------------------------------------------------------- downloads (GETs only)

def get_json(url, headers, tries=14):
    for k in range(tries):
        time.sleep(PAUSE)
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read().decode("utf-8", "replace"))
        except urllib.error.HTTPError as e:
            code = e.code
            e.close()
            if code == 429 and k < tries - 1:
                time.sleep(60)
                continue
            if code in (500, 502, 503, 504) and k < tries - 1:
                time.sleep(min(60, 2 ** k))
                continue
            raise RuntimeError("%s answered HTTP %d" % (url.split("?")[0], code))
        except (urllib.error.URLError, OSError, ValueError):
            if k < tries - 1:
                time.sleep(min(60, 2 ** k))
                continue
            raise


def utc(d, hhmm):
    h, m = hhmm
    x = dt.datetime(d.year, d.month, d.day, h, m, tzinfo=NY).astimezone(dt.timezone.utc)
    return x.strftime("%Y-%m-%dT%H:%M:%SZ")


def bars(symbols, start, end, tf="1Min", adj="raw"):
    """{sym: [[t, o, h, l, c, v], ...]} New York dates start..end; minute bars regular session only."""
    if tf == "1Min":
        s, e = utc(start, (9, 30)), utc(end, (16, 0))
    else:
        s, e = utc(start, (0, 0)), utc(end, (16, 0))
    out = {x: [] for x in symbols}
    token = None
    while True:
        p = {"symbols": ",".join(symbols), "timeframe": tf, "start": s, "end": e, "limit": 10000, "adjustment": adj,
             "feed": "sip"}
        if token:
            p["page_token"] = token
        doc = get_json(ALPACA + "?" + urllib.parse.urlencode(p), HDR)
        for sym, rows in (doc.get("bars") or {}).items():
            o = out.setdefault(sym, [])
            for r in rows:
                t = int(dt.datetime.strptime(r["t"][:19], "%Y-%m-%dT%H:%M:%S").replace(
                    tzinfo=dt.timezone.utc).timestamp())
                o.append([t, float(r["o"]), float(r["h"]), float(r["l"]), float(r["c"]), float(r["v"])])
        token = doc.get("next_page_token")
        if not token:
            return out


def jdump(obj, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(obj, f, separators=(",", ":"))
    os.replace(tmp, path)


def jload(path, default=None):
    try:
        with open(path) as f:
            return json.load(f)
    except OSError:
        return default


def daily_both(symbols, start, end):
    """{sym: {iso: [o, h, l, c, v, a]}} with a = all-adjusted close / raw close."""
    raw = bars(symbols, start, end, "1Day", "raw")
    adj = bars(symbols, start, end, "1Day", "all")
    out = {}
    for sym in symbols:
        am = {dt.datetime.fromtimestamp(r[0], NY).date().isoformat(): r[4] for r in adj.get(sym, [])}
        d = {}
        for r in raw.get(sym, []):
            k = dt.datetime.fromtimestamp(r[0], NY).date().isoformat()
            a = am.get(k)
            d[k] = [r[1], r[2], r[3], r[4], r[5], (a / r[4]) if (a and r[4]) else 1.0]
        out[sym] = d
    return out


def cmd_fetch_daily_a(_a):
    """Amendment A2: Sample A daily bars only (about 20 paced calls), for the preliminary run."""
    syms = sorted(set(s for v in TOP10.values() for s in v))
    path = os.path.join(DATA, "A", "daily.json")
    jdump(daily_both(syms, START - dt.timedelta(days=90), END), path)
    log("Sample A daily bars: %d symbols" % len(syms))


def cmd_fetch_a(_a):
    years = {}
    for y, names in TOP10.items():
        for s in names:
            years.setdefault(s, []).append(y)
    jobs = []
    for s, ys in sorted(years.items()):
        for y in ys:
            jobs.append((s, y))

    def one(job):
        s, y = job
        path = os.path.join(DATA, "A", "%s_%d.json" % (s, y))
        if os.path.exists(path):
            return
        a = max(START - dt.timedelta(days=45), dt.date(y - 1, 11, 10))
        b = min(END, dt.date(y, 12, 31))
        got = bars([s], a, b)[s]
        jdump(got, path)
        log("A %s %d: %d bars" % (s, y, len(got)))

    with ThreadPoolExecutor(THREADS) as ex:
        list(ex.map(one, jobs))
    syms = sorted(years)
    path = os.path.join(DATA, "A", "daily.json")
    if not os.path.exists(path):
        jdump(daily_both(syms, START - dt.timedelta(days=90), END), path)
    log("Sample A: %d symbol-years, %d symbols" % (len(jobs), len(syms)))


# ---------------------------------------------------------------- Sample B universe

def cmd_universe_b(_a):
    path = os.path.join(DATA, "B", "assets.json")
    assets = jload(path)
    if assets is None:
        assets = []
        for status in ("active", "inactive"):
            q = urllib.parse.urlencode({"status": status, "asset_class": "us_equity"})
            assets += get_json(ASSETS + "?" + q, HDR)
        jdump(assets, path)
    cand = {}
    for x in assets:
        sym, name = x.get("symbol") or "", x.get("name") or ""
        if x.get("exchange") != "NASDAQ" or "." in sym or "/" in sym or not sym.isalpha():
            continue
        if FUND_WORDS.search(name):
            continue
        cand[sym] = name
    syms = sorted(cand)
    log("Nasdaq candidates after the name filter: %d" % len(syms))
    vdir = os.path.join(DATA, "B", "dvol")
    chunks = [syms[i:i + 100] for i in range(0, len(syms), 100)]

    def one(k):
        p = os.path.join(vdir, "%03d.json" % k)
        if os.path.exists(p):
            return
        got = bars(chunks[k], START - dt.timedelta(days=60), END, "1Day", "raw")
        jdump({s: [[r[0], r[4], r[5]] for r in rows] for s, rows in got.items() if rows}, p)
        log("dvol chunk %d/%d" % (k + 1, len(chunks)))

    with ThreadPoolExecutor(THREADS) as ex:
        list(ex.map(one, range(len(chunks))))
    # per date: {sym: (close, volume)}, and each symbol's count of earlier bars
    byday, seen = {}, {}
    for k in range(len(chunks)):
        for s, rows in jload(os.path.join(vdir, "%03d.json" % k)).items():
            for i, (t, c, v) in enumerate(rows):
                d = dt.datetime.fromtimestamp(t, NY).date().isoformat()
                byday.setdefault(d, {})[s] = (c, v, i)
    dates = sorted(byday)
    pool = [d for d in dates if B_FROM.isoformat() <= d <= END.isoformat()
            and not dix.is_early_close(dt.date.fromisoformat(d))]
    rng = random.Random(SEED)
    pick = sorted(rng.sample(pool, NB_DAYS))
    out = {}
    for d in pick:
        prev = dates[dates.index(d) - 1]
        rows = [(c * v, s, c, v) for s, (c, v, i) in byday[prev].items() if c >= 5.0 and i >= 25]
        rows.sort(reverse=True)
        top, keys = [], set()
        for dv, s, c, v in rows:
            if (c, v) in keys:
                continue
            keys.add((c, v))
            if s in byday[d]:            # it traded on the day itself (else it cannot be run)
                top.append(s)
            if len(top) == TOPN:
                break
        out[d] = top
    jdump({"days": out, "names": cand}, os.path.join(DATA, "B", "universe.json"))
    log("Sample B: %d days, %d stock-days, %d distinct names" % (
        len(out), sum(len(v) for v in out.values()), len(set().union(*out.values()))))


def b_names(U, d):
    """Amendment P4: the day's names with GOOG dropped when GOOGL is listed (one company, as batch 74)."""
    names = U["days"][d]
    return [s for s in names if not (s == "GOOG" and "GOOGL" in names)]


def cmd_fetch_b(_a):
    U = jload(os.path.join(DATA, "B", "universe.json"))
    days = sorted(d for d in U["days"] if b_names(U, d))
    cal = trading_calendar()

    def one(d):
        p = os.path.join(DATA, "B", "min", d + ".json")
        if os.path.exists(p):
            return
        day = dt.date.fromisoformat(d)
        i = bisect.bisect_left(cal, day)
        a = cal[max(0, i - HIST_SESSIONS)]
        syms = b_names(U, d)
        got = bars(syms, a, day)
        dl = daily_both(syms, a - dt.timedelta(days=60), day)
        jdump({"min": got, "daily": dl}, p)
        log("B %s: %d symbols, %d bars" % (d, len(syms), sum(len(v) for v in got.values())))

    with ThreadPoolExecutor(THREADS) as ex:
        list(ex.map(one, days))


def trading_calendar():
    path = os.path.join(DATA, "calendar.json")
    c = jload(path)
    if c is None:
        got = bars(["AAPL"], START - dt.timedelta(days=90), END, "1Day", "raw")["AAPL"]
        c = sorted({dt.datetime.fromtimestamp(r[0], NY).date().isoformat() for r in got})
        jdump(c, path)
    return [dt.date.fromisoformat(x) for x in c]


# ---------------------------------------------------------------- earnings (SEC EDGAR 8-K item 2.02)

def cmd_earnings(_a):
    ua = os.environ.get("SEC_USER_AGENT")
    if not ua:
        raise SystemExit("SEC_USER_AGENT is not set in the environment")
    h = {"User-Agent": ua, "Accept": "application/json"}
    tick = get_json("https://www.sec.gov/files/company_tickers.json", h)
    cik = {v["ticker"].upper(): int(v["cik_str"]) for v in tick.values()}
    syms = set(s for v in TOP10.values() for s in v)
    U = jload(os.path.join(DATA, "B", "universe.json"))
    if U:
        syms |= set(s for v in U["days"].values() for s in v)
    out = jload(os.path.join(DATA, "earnings.json"), {})
    for s in sorted(syms):
        if s in out:
            continue
        c = cik.get(s)
        if c is None:
            out[s] = None
            continue
        acc = []
        doc = get_json("https://data.sec.gov/submissions/CIK%010d.json" % c, h)
        parts = [doc["filings"]["recent"]]
        for f in doc["filings"].get("files", []):
            time.sleep(0.15)
            parts.append(get_json("https://data.sec.gov/submissions/" + f["name"], h))
        for p in parts:
            for form, items, at in zip(p.get("form", []), p.get("items", []), p.get("acceptanceDateTime", [])):
                if form.startswith("8-K") and "2.02" in (items or "") and at[:4] >= "2015":
                    acc.append(at[:19])
        out[s] = sorted(set(acc))
        time.sleep(0.15)
        log("earnings %s: %d filings" % (s, len(out[s])))
    jdump(out, os.path.join(DATA, "earnings.json"))


def reaction_days(stamps, cal):
    """First session whose 09:30 open is after each acceptance time (EDGAR's acceptanceDateTime is UTC: Apple's
    16:30 ET results 8-Ks read 20:30Z / 21:30Z; converted to New York here)."""
    out = set()
    for a in stamps or ():
        t = dt.datetime.strptime(a, "%Y-%m-%dT%H:%M:%S").replace(tzinfo=dt.timezone.utc).astimezone(NY)
        t = t.replace(tzinfo=None)
        d = t.date()
        i = bisect.bisect_left(cal, d)
        if i < len(cal) and cal[i] == d and t.time() < dt.time(9, 30):
            out.add(cal[i])
        else:
            j = bisect.bisect_right(cal, d)
            if j < len(cal):
                out.add(cal[j])
    return out


# ---------------------------------------------------------------- the engine (imported, unchanged rules)

def _imports():
    global fs, b107, b108, dix, core
    import free_shadow as _fs
    fs = _fs
    b107, b108, dix, core = fs.b107, fs.b108, fs.dix, fs.core


fs = b107 = b108 = dix = core = None
try:
    import desk_index as dix  # noqa: E402  (calendar helpers for the fetch steps)
except Exception:  # pragma: no cover
    dix = None


def engine():
    """free_shadow._engine with the cost set to zero (costs are applied per trade below)."""
    import inspect
    src = inspect.getsource(b108.sim_desk)
    old = 'not c.get("reentry") or l["last_why"] != "stop"'
    assert src.count(old) == 1
    src = src.replace(old, 'not c.get("reentry") or l["last_why"] not in ("stop", "trail", "take")')
    src = src.replace("def sim_desk(", "def sim143(")
    ns = dict(vars(b108))
    ns["DAY_LIMIT"] = float("inf")
    ns["COST"] = 0.0
    ns["MODES"] = dict(b108.MODES)
    ns["MODES"]["P100"] = {"shared": False, "take": 100.0, "half": False}   # amendment A1
    exec(compile(src, "<sim143>", "exec"), ns)
    return ns["sim143"]


def card_of(key):
    m = {"c2": "c2", "ctl": "ctl", "o1": "o1", "c46": "c46", "jb1": "jb1"}
    for k, _n, _ids, c in fs.LINES:
        if k == m[key]:
            return dict(c)
    raise KeyError(key)


def cost(q, P, x, mult=1.0):
    side = lambda px: max(COMM_MIN, COMM * q) + SLIP * q
    return mult * (side(P) + side(x))


def to_bars(rows, day):
    lo = int(dt.datetime(day.year, day.month, day.day, 9, 30, tzinfo=NY).timestamp())
    out = []
    for t, o, h, l, c, v in rows:
        if lo <= t < lo + 390 * 60:
            m = 570 + (t - lo) // 60
            out.append({"t": t, "m": m, "o": o, "h": h, "l": l, "c": c, "v": v})
    return out


def sessions(rows):
    by = {}
    for r in rows:
        d = dt.datetime.fromtimestamp(r[0], NY).date()
        by.setdefault(d, []).append(r)
    out = {}
    for d, rs in by.items():
        b = to_bars(sorted(rs), d)
        if b:
            out[d] = b
    return out


def usable(d, b):
    return (not dix.is_early_close(d) and len(b) >= 385 and b[0]["m"] == 570 and b[-1]["m"] >= 954)


def stock_days(sym, sess, daily, want):
    """Yield (d, D) for the days in `want` (a set of dates) with everything prep_day needs."""
    dates = sorted(sess)
    dk = sorted(daily)
    cards_json = {k: core.read_json(os.path.join(REPO, "trader-desk", v)) for k, v in b107.CARD_FILES.items()}
    hist = []
    for d in dates:
        b = sess[d]
        ok = usable(d, b)
        if d in want and ok and len(hist) >= 14:
            iso = d.isoformat()
            i = bisect.bisect_left(dk, iso)
            if 0 < i <= len(dk) and i - 1 >= 0 and (i < len(dk) and dk[i] == iso):
                prev = daily[dk[i - 1]]
                a_now = daily[iso][5]
                pc = prev[3] * (prev[5] / a_now) if a_now else prev[3]
                # Card 46 rows: earlier sessions' (o, h, l, c) on today's split basis
                dprev = []
                for x in [y for y in dates if y < d][-30:]:
                    xb = sess[x]
                    xr = daily.get(x.isoformat())
                    f = split_factor(daily, x.isoformat(), iso)
                    dprev.append({"o": xb[0]["o"] * f, "h": max(z["h"] for z in xb) * f,
                                  "l": min(z["l"] for z in xb) * f, "c": xb[-1]["c"] * f})
                    del xr
                fb = b107.fill_minutes([dict(z) for z in b])
                D = b107.prep_day(d, fb, [h for h in hist[-14:]], pc, 0.0, None, dprev, None, None, cards_json)
                D["raw"] = b
                D["sym"] = sym
                D["pc"] = pc
                yield d, D
        if ok:
            hist.append(dix.moves(b))
            hist = hist[-20:]


def split_factor(daily, x, d):
    """Price factor from date x's raw prices to date d's raw basis (splits only; dividends ignored here)."""
    rx, rd = daily.get(x), daily.get(d)
    if not rx or not rd:
        return 1.0
    # a = all-adjusted / raw; a ratio far from 1 between two dates is a split (dividends move it < 3% a year)
    r = rx[5] / rd[5] if rd[5] else 1.0
    for k in (2, 3, 4, 5, 8, 10, 15, 20, 1 / 2.0, 1 / 3.0, 1 / 4.0, 1 / 5.0, 1 / 8.0, 1 / 10.0, 1 / 15.0, 1 / 20.0):
        if abs(r / k - 1) < 0.08:
            return k
    return 1.0 if abs(r - 1) < 0.15 else r


def run_day(D, key, card, sim):
    """Trades of one card on one stock-day, both sides (mode "both") and long signals only (mode "long", its own
    engine run): list of dicts (before costs)."""
    if key == "jb1":
        D["ev"]["jb1"] = fs.jb1_events(D["raw"], D["B"], D["F"])
    B = D["B"]
    src = card["src"]
    allev = D["ev"].get(src) or []
    out = []
    for tk in TAKES:
      for mode in ("both", "long"):
        D["ev"][src] = list(allev) if mode == "both" else [x for x in allev if x[1] > 0]
        lg = []
        sim([card], fs.no_gate, [D], tk, lg)
        for x in lg:
            out.append({"d": D["d"].isoformat(), "s": D["sym"], "mode": mode, "tk": tk, "e": x["e"],
                        "m": B[x["e"]]["m"],
                        "side": x["side"], "P": x["P"], "S0": x["S0"], "q": x["q"], "x": x["x"], "why": x["why"],
                        "g": x["pnl"]})
    D["ev"][src] = allev
    return out


def twins(D, tr, key, sim, k, after=True):
    tk = tr.get("tk", "P400")
    """Random-entry twins of one trade (seeded), managed by Major's rule only (no signal exit)."""
    lo, hi = WINDOW[key]
    B = D["B"]
    idx = [i for i, b in enumerate(B) if lo <= b["m"] <= hi and i < D["F"] and i >= 1 and (not after or i >= tr["e"])]
    if not idx:
        return []
    rng = random.Random("%d|%s|%s|%s|%d|%d" % (SEED + k, D["sym"], tr["d"], key, tr["e"], tr["side"]))
    out = []
    dist = abs(tr["P"] - tr["S0"]) / tr["P"]
    for kk in range(NTWIN):
        e = rng.choice(idx)
        P = B[e]["o"]
        side = tr["side"]
        istop = P * (1 - side * dist)
        card = {"cid": "twin", "name": "twin", "kind": "enter", "src": "twin", "stop": ("index",), "sym": "QQQ"}
        D2 = dict(D)
        D2["ev"] = {"twin": [(e - 1, side, istop)]}
        D2["chk"] = {}
        lg = []
        sim([card], fs.no_gate, [D2], tk, lg)
        if lg:
            x = lg[0]
            out.append(x["pnl"] - cost(x["q"], x["P"], x["x"]))
        else:
            out.append(None)
    return out


def engine_check(Ds):
    c2 = core.read_json(os.path.join(REPO, "trader-desk", "index_cards", "i2-noise-band-qqq.json"))
    n = bad = 0
    for D in Ds:
        _, _, checks = dix.noise_band_day(c2, D["B"], D["_h14"], D["pc"], 0.0, True, None)
        tix = {b["t"]: k for k, b in enumerate(D["B"])}
        for ck in checks:
            k = tix.get(ck["t"] - 60)
            if k is not None and k in D["chk"].get("c2", {}):
                n += 1
                bad += D["chk"]["c2"][k] != ck["position"]
    return n, bad


def iter_sample(sample):
    """Yield (sym, sess, daily, want) blocks."""
    if sample == "A":
        dl = jload(os.path.join(DATA, "A", "daily.json"))
        bysym = {}
        for y, names in TOP10.items():
            for s in names:
                bysym.setdefault(s, []).append(y)
        for s, ys in sorted(bysym.items()):
            rows = []
            have = [y for y in ys if os.path.exists(os.path.join(DATA, "A", "%s_%d.json" % (s, y)))]
            if PARTIAL:
                ys = have
            elif len(have) < len(ys):
                raise SystemExit("Sample A file missing for %s (run fetch-a, or use --partial)" % s)
            if not ys:
                continue
            for y in ys:
                rows += jload(os.path.join(DATA, "A", "%s_%d.json" % (s, y)), [])
            rows = sorted({r[0]: r for r in rows}.values())
            sess = sessions(rows)
            want = {d for d in sess if d.year in ys and START <= d <= END}
            yield s, sess, dl.get(s, {}), want
    else:
        U = jload(os.path.join(DATA, "B", "universe.json"))
        for d in sorted(U["days"]):
            X = jload(os.path.join(DATA, "B", "min", d + ".json"))
            if not X:
                continue
            day = dt.date.fromisoformat(d)
            for s in b_names(U, d):
                rows = X["min"].get(s) or []
                if not rows:
                    continue
                yield s, sessions(rows), X["daily"].get(s, {}), {day}


def cmd_run(a):
    _imports()
    sim = engine()
    key, sample = a.card, a.sample
    card = card_of(key)
    card["sym"] = "QQQ"            # the engine reads D["B"] for any non-TQQQ line
    out = []
    nsd = 0
    first = []
    t0 = time.time()
    for sym, sess, daily, want in iter_sample(sample):
        for d, D in stock_days(sym, sess, daily, want):
            nsd += 1
            if key == "c2" and sample == "A" and len(first) < 30:
                D["_h14"] = [dix.moves(sess[x]) for x in sorted(sess) if x < d and usable(x, sess[x])][-14:]
                first.append(D)
            trs = run_day(D, key, card, sim)
            memo = {}
            for tr in trs:
                k = (tr["tk"], tr["e"], tr["side"], tr["P"], tr["S0"])
                if sample == "A" and k not in memo:
                    memo[k] = (twins(D, tr, key, sim, 0), twins(D, tr, key, sim, 0, after=False))
                tr["tw"], tr["tw0"] = memo.get(k, ([], []))
                tr["gap"] = D["B"][0]["o"] / D["pc"] - 1 if D["pc"] else 0.0
            out += trs
        log("%s %s %s: %d stock-days, %d trades, %.0fs" % (sample, key, sym, nsd, len(out), time.time() - t0))
    chk = engine_check(first) if first else None
    jdump({"card": key, "sample": sample, "stock_days": nsd, "trades": out, "engine_check": chk},
          os.path.join(RES, "%s%s_%s.json" % ("PRE_" if PARTIAL else "", sample, key)))
    log("DONE %s %s: %d stock-days, %d trades; engine check %s" % (sample, key, nsd, len(out), chk))


# ---------------------------------------------------------------- judging

def tstat(xs):
    n = len(xs)
    if n < 2:
        return 0.0
    sd = st.stdev(xs)
    return (sum(xs) / n) / (sd / n ** 0.5) if sd else 0.0


def boot_share(daily_vals, rng):
    N = len(daily_vals)
    if N == 0:
        return float("nan")
    b = min(BLOCK, N)
    nb = -(-N // b)
    pos = 0
    for _ in range(NBOOT):
        tot = 0.0
        for _k in range(nb):
            s0 = rng.randrange(0, N - b + 1)
            tot += sum(daily_vals[s0:s0 + b])
        # trim the overshoot proportionally (blocks x b may exceed N)
        tot *= N / float(nb * b)
        pos += tot > 0
    return pos / float(NBOOT)


def variant_rows(trs, v, earn, tk="P100"):
    out = []
    want = "long" if v.startswith("LONG") else "both"
    for t in trs:
        if t.get("mode", "both") != want or t.get("tk", "P400") != tk:
            continue
        if v.endswith("EX") and is_earn(t, earn):
            continue
        out.append(t)
    return out


def is_earn(t, earn):
    e = earn.get(t["s"])
    if e is None:
        return abs(t.get("gap", 0.0)) >= GAP_PROXY
    return t["d"] in e


def net(t, mult=1.0):
    return t["g"] - cost(t["q"], t["P"], t["x"], mult)


def judge(trs, cal_dates, rng, with_twins=True):
    xs = [net(t) for t in trs]
    s = {"n": len(xs), "total": sum(xs), "avg": (sum(xs) / len(xs)) if xs else 0.0, "t": tstat(xs),
         "long_n": sum(1 for t in trs if t["side"] > 0), "short_n": sum(1 for t in trs if t["side"] < 0),
         "total2x": sum(net(t, 2.0) for t in trs)}
    for name, a, b in PERIODS:
        ys = [net(t) for t in trs if a.isoformat() <= t["d"] <= b.isoformat()]
        s[name] = {"n": len(ys), "total": sum(ys), "t": tstat(ys)}
    byd = {}
    for t, x in zip(trs, xs):
        byd[t["d"]] = byd.get(t["d"], 0.0) + x
    s["boot"] = boot_share([byd.get(d, 0.0) for d in cal_dates], rng)
    # amendment A4: Jose's $200 a day goal, at 2x costs, every trading day of the sample (no trade = $0)
    d2 = {}
    for t in trs:
        d2[t["d"]] = d2.get(t["d"], 0.0) + net(t, 2.0)
    first = min(byd) if byd else None
    days = [d2.get(d, 0.0) for d in cal_dates if first and d >= first]
    s["goal"] = {"days": len(days), "hit": sum(1 for x in days if x >= 200) / float(len(days) or 1),
                 "avg": sum(days) / float(len(days) or 1), "worst": min(days) if days else 0.0,
                 "p5": sorted(days)[len(days) // 20] if days else 0.0}
    if with_twins:
        diffs, tw_tot = [], 0.0
        for t, x in zip(trs, xs):
            tw = [y for y in t.get("tw") or [] if y is not None]
            if tw:
                m = sum(tw) / len(tw)
                diffs.append(x - m)
                tw_tot += m
        s["twin_total"] = tw_tot
        s["diff_avg"] = (sum(diffs) / len(diffs)) if diffs else 0.0
        s["diff_t"] = tstat(diffs)
        d0 = []
        for t, x in zip(trs, xs):
            tw = [y for y in t.get("tw0") or [] if y is not None]
            if tw:
                d0.append(x - sum(tw) / len(tw))
        s["g4_orig"] = bool(d0) and sum(d0) > 0 and tstat(d0) >= 2
        s["diff0_avg"], s["diff0_t"] = ((sum(d0) / len(d0)) if d0 else 0.0), tstat(d0)
    ex = {}
    for t in trs:
        ex[t["why"]] = ex.get(t["why"], 0) + 1
    s["exits"] = ex
    s["gates"] = {
        "G1": s["t"] >= 3,
        "G2": s["2023+"]["total"] > 0 and s["2023+"]["t"] >= 2,
        "G3": s["boot"] >= 0.95,
        "G4": bool(with_twins) and s.get("diff_avg", 0) > 0 and s.get("diff_t", 0) >= 2,
        "G5": s["total2x"] > 0,
    }
    return s


def cmd_report(_a):
    _imports()
    cal = trading_calendar()
    earn_raw = jload(os.path.join(DATA, "earnings.json"), {})
    earn = {s: (None if v is None else {d.isoformat() for d in reaction_days(v, cal)}) for s, v in earn_raw.items()}
    caldates = [d.isoformat() for d in cal if START <= d <= END]
    L = []
    W = L.append
    W("# Batch 143: the desk's QQQ cards on individual Nasdaq stocks")
    W("")
    W("Research only, no orders. Rules pre-registered in research/run_batch143_stocks.py (committed before the run).")
    W("Costs $0.0035/share (min $0.35) + 1 cent each side; 2x check doubles both. Major's rule, $100 risk; take +$100 (main, A1) and +$400 (comparison).")
    W("")
    verdicts = []
    for tk in TAKES:
        W("# Take %s per line%s" % (tk[1:], " (MAIN rule, amendment A1)" if tk == "P100" else " (comparison)"))
        W("")
        for key in CARD_KEYS:
            A = jload(os.path.join(RES, "%sA_%s.json" % ("PRE_" if PARTIAL else "", key)))
            B = None if PARTIAL else jload(os.path.join(RES, "B_%s.json" % key))
            if not A:
                W("## %s: no Sample A result file" % key)
                continue
            W("## %s (%s), take %s" % (key, card_of(key)["name"], tk))
            W("")
            W("Sample A stock-days %d, trades %d (both sides); engine check %s" % (A["stock_days"], len(variant_rows(A["trades"], "BOTH-IN", {}, tk)),
                                                                      A.get("engine_check")))
            W("")
            W("| variant | n | L/S | avg $ | t | total $ | 2x total $ | dev $ | check $ | hold $ | 2023+ $ (t) | boot | "
              "twins total $ | diff avg $ (t) | G1-G5 | orig twins diff (t) |")
            W("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
            res = {}
            for v in VARIANTS:
                rng = random.Random(SEED)
                s = judge(variant_rows(A["trades"], v, earn, tk), caldates, rng)
                res[v] = s
                g = "".join("Y" if s["gates"][k] else "n" for k in ("G1", "G2", "G3", "G4", "G5"))
                W("| %s | %d | %d/%d | %+.2f | %.2f | %+.0f | %+.0f | %+.0f | %+.0f | %+.0f | %+.0f (%.2f) | %.3f | %+.0f | "
                  "%+.2f (%.2f) | %s | %+.2f (%.2f) |" % (v, s["n"], s["long_n"], s["short_n"], s["avg"], s["t"],
                                           s["total"], s["total2x"], s["dev"]["total"], s["check"]["total"],
                                           s["hold"]["total"], s["2023+"]["total"], s["2023+"]["t"], s["boot"],
                                           s["twin_total"], s["diff_avg"], s["diff_t"], g, s["diff0_avg"],
                                           s["diff0_t"]))
            W("")
            W("Exits (primary): " + ", ".join("%s %d" % kv for kv in sorted(res["BOTH-IN"]["exits"].items())))
            W("")
            W("$200-a-day goal (A4; all Sample A stocks together, 2x costs, every trading day): " + "; ".join(
                "%s %.1f%% of days >= +$200, avg %+.0f a day, worst %+.0f, 5th pct %+.0f" % (
                    v, 100 * res[v]["goal"]["hit"], res[v]["goal"]["avg"], res[v]["goal"]["worst"], res[v]["goal"]["p5"])
                for v in VARIANTS))
            bres = {}
            if B:
                W("")
                W("Sample B (travel) stock-days %d, trades %d (both sides)" % (B["stock_days"], len(variant_rows(B["trades"], "BOTH-IN", {}, tk))))
                W("")
                W("| variant | n | avg $ | t | total $ | 2x total $ | B check |")
                W("|---|---|---|---|---|---|---|")
                for v in VARIANTS:
                    s = judge(variant_rows(B["trades"], v, earn, tk), caldates, random.Random(SEED), with_twins=False)
                    s["bpass"] = s["total"] > 0 and s["t"] >= 2
                    bres[v] = s
                    W("| %s | %d | %+.2f | %.2f | %+.0f | %+.0f | %s |" % (v, s["n"], s["avg"], s["t"], s["total"],
                                                                          s["total2x"], "Y" if s["bpass"] else "n"))
            W("")
            prim = res["BOTH-IN"]
            okA = all(prim["gates"].values())
            okB = bool(bres) and bres["BOTH-IN"]["bpass"]
            others = [v for v in VARIANTS[1:] if all(res[v]["gates"].values()) and bres and bres[v]["bpass"]]
            verdict = "PASSES ON STOCKS" if (okA and okB) else ("variant only: %s" % ", ".join(others) if others
                                                               else "FAILS")
            why = [k for k, ok in prim["gates"].items() if not ok] + ([] if okB else ["B check"])
            W("**Verdict (frozen rule, Verified): %s**%s" % (verdict, "" if okA and okB else " (primary misses: %s)"
                                                             % ", ".join(why)))
            W("")
            verdicts.append((key, card_of(key)["name"] + " " + tk, verdict, prim, why))
    W("## Ranking (primary variant, Sample A total $ after costs; both takes)")
    W("")
    for key, name, verdict, prim, why in sorted(verdicts, key=lambda r: (r[2] != "PASSES ON STOCKS", -r[3]["total"])):
        W("- %s: %s; t %.2f, total %+.0f, 2023+ %+.0f, beats twins by %+.2f a trade (t %.2f)" % (
            name, verdict, prim["t"], prim["total"], prim["2023+"]["total"], prim["diff_avg"], prim["diff_t"]))
    nb = sum(1 for v in earn.values() if v is None)
    W("")
    W("Earnings: SEC 8-K item 2.02 for %d symbols; %d symbols had no CIK and used the 5%% gap proxy." % (
        len(earn) - nb, nb))
    os.makedirs(os.path.dirname(REPORT), exist_ok=True)
    rp = REPORT.replace(".md", "_preliminary.md") if PARTIAL else REPORT
    if PARTIAL:
        L.insert(1, "\nPRELIMINARY (amendment A2): only the Sample A symbol-years downloaded by 11:39 ET; no Sample B. "
                    "Not the verdict; the full frozen run follows after 16:00 ET.")
    with open(rp, "w") as f:
        f.write("\n".join(L) + "\n")
    print("\n".join(L))


def main():
    ap = argparse.ArgumentParser(description="Batch 143: QQQ cards on Nasdaq stocks (research only, no orders)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for c in ("fetch-a", "fetch-daily-a", "universe-b", "fetch-b", "earnings"):
        sub.add_parser(c)
    rp = sub.add_parser("report")
    rp.add_argument("--partial", action="store_true")
    r = sub.add_parser("run")
    r.add_argument("--partial", action="store_true")
    r.add_argument("--card", choices=CARD_KEYS, required=True)
    r.add_argument("--sample", choices=("A", "B"), default="A")
    a = ap.parse_args()
    global PARTIAL
    PARTIAL = bool(getattr(a, "partial", False))
    {"fetch-a": cmd_fetch_a, "fetch-daily-a": cmd_fetch_daily_a, "universe-b": cmd_universe_b, "fetch-b": cmd_fetch_b, "earnings": cmd_earnings,
     "run": cmd_run, "report": cmd_report}[a.cmd](a)


if __name__ == "__main__":
    main()
