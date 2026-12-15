"""Batch 134: BREADTH-EXHAUSTION BOUNCE ON QQQ (a Nasdaq-100 TICK stand-in), FOR JOSE'S BOUNCE PROGRAMME.
Jose, Tue 15 Dec 2026: build a line that catches the bounces (sellers exhausted -> buy; buyers exhausted -> short).
Every price-only version failed (batches 126-133). The outside research (reports/Choppy market intraday
strategies.md, rank 7, "breadth-exhaustion fade using a Nasdaq-100 TICK stand-in"; research_notes/Choppy market
intraday strategies/practitioner_playbooks.md on NYSE TICK extremes) names breadth as the main family not yet tested,
because we had no breadth data. This batch builds a breadth series from the largest Nasdaq-100 stocks and tests six
pre-registered breadth lines. Card id r-qqq-breadth134.
Research only: no orders, no broker calls (the only network calls are GET requests to Alpaca's MARKET DATA host
data.alpaca.markets/v2/stocks/bars; never a trading or account endpoint), nothing here changes trader-desk/,
trail_watch.py, research/jb1_bb.py, a card file or a scheduled task. THESE RULES, VARIANTS, PERIODS AND THE PASS RULE
WERE WRITTEN AND COMMITTED BEFORE THE FIRST TEST RUN. The data download (mode B134_DOWNLOAD=1) ran BEFORE the commit:
it fetches and stores bars and looks at no outcome. Any later change is added below as a labelled AMENDMENT,
committed before the re-run.

STEP 1, DATA (new download, kept outside git)
  Symbols, a FIXED list chosen before looking at any outcome: AAPL, MSFT, AMZN, NVDA, GOOGL, META, TSLA, AVGO, COST,
    PEP (ten of the largest Nasdaq-100 weights). SURVIVORSHIP BIAS: these are TODAY's large names; in 2016 several of
    them (NVDA, TSLA, AVGO) were much smaller weights and some 2016 leaders (for example CSCO, INTC, CMCSA) are not
    in the list. The breadth read is therefore a stand-in, not the real Nasdaq-100 TICK, and the bias is larger in
    the early years. META's history before June 2022 is FB's (Alpaca maps it to the current ticker; checked with one
    request on 2016-01-04).
  Source: Alpaca market data, GET https://data.alpaca.markets/v2/stocks/bars, timeframe 5Min, feed sip (fallback
    feed iex only if sip is refused; the coverage report says which feed each symbol used), adjustment all, limit
    10000, page_token paging, headers APCA-API-KEY-ID / APCA-API-SECRET-KEY set to "placeholder" (the session proxy
    injects the keys; no key is stored anywhere). 0.35 s pause between requests; on HTTP 429 / 5xx / network errors
    retry with backoff 2, 4, 8 .. 60 s, 8 tries. Period 2016-01-01..2026-12-10 (end 2026-12-11T00:00Z), one symbol
    per request, one calendar year per paging chain.
  FEASIBILITY (checked before writing this, one symbol one month, AAPL 2016-01): HTTP 200 on feed sip; a page held
    2,438 bars (about three weeks of one symbol including extended hours), so about 185 pages per symbol and about
    1,900 requests in all, about 20-40 minutes at the pause above. Stored size: regular-session bars only, about
    78 a day x 2,750 days x 10 symbols = about 2.1 million bars, well under 100 MB as compressed .npz. Both limits
    (3 hours, 2 GB) are far away, so the FULL 2016-2026 period is kept (no shortening).
  Storage: /tmp/claude-0/-home-user-day-trader-skill/05541b74-e0c0-560d-8eac-ecdef0010b25/scratchpad/b134/<SYM>.npz
    (env B134_DATA overrides), arrays d (yyyymmdd, New York date), m (minute of the New York day of the bar START),
    o, h, l, c, v; only bars starting 09:30..15:55 New York are kept. <SYM>.meta.json: feed, requests, bar count.
    Parsed with json only (python3 -I); nothing from the download is executed. Not committed.

BREADTH (per 5-minute slot q = (start minute - 570) // 5; slot q covers 09:30 + 5q .. 09:30 + 5q + 5)
  B[q] = (number of the ten whose 5-minute close at q > their previous regular-session 5-minute close) - (number
    below), range -10..+10. "Previous" is the symbol's last regular-session 5-minute bar before q, carried across
    days, so slot 0 (09:30) compares with the previous session's last bar (it carries the opening gap, like the first
    TICK prints against the previous close). A symbol with no bar at q counts 0 and keeps its last close. A day with
    no bar of any symbol has no breadth (no signal).
  CB[q] = running sum of B over the day's slots from slot 0 up to q (the cumulative day line).
  z[q] = (B[q] - mean) / std of B at the same slot q over the previous 20 trade days that have that slot (today
    excluded; population std); none when fewer than 20 such days or std < 1e-9.
  medCB[q] = median of |CB| at slot q over the same previous 20 days (none when fewer than 20).
  Timing: B[q] uses closes at the END of slot q, the same instant as the close of QQQ's 5-minute bar q (QQQ 1-minute
    bars 570 + 5q .. 570 + 5q + 4). A signal read at slot q enters at the open of the next 1-minute bar: no
    look-ahead.

QQQ 5-MINUTE BARS: today's research 1-minute bars (run_batch88.load via run_batch107.build_days) grouped by
  (minute - 570) // 5; a 5-minute bar exists only when its last minute 570 + 5q + 4 is present (as batch 128). k =
  its last 1-minute index; entry at the open of 1-minute bar k + 1. Day range so far at bar s = max high / min low of
  today's 5-minute bars 0..s; lower half = close[s] < (range high + range low) / 2 (upper half: >).

STEP 2, THE SIX VARIANTS (exactly these; everything not named is shared)
  Shared: entry minute 10:30..15:29 (run_batch128.entry_ok_e), $100 risk at the line's stop, the live keeper exit
  (P400: arm +$200, lock +$100, trail 0.5%, take +$400 per line) and the 15:54 flat, at most 2 entries a day
  (maxtr 2, as batches 128 / 131), one position at a time (a signal while in a position is ignored), the desk's $750
  daily limit applies, not gated by Rule One (batch 120's chopline_gate, as batches 126-133), every day (no chop
  condition). Stop: long raw = min(low of the signal bar, low of the trigger bar) - 0.05 (short: max of the highs +
  0.05); its distance from the entry is floored at 0.15% of the entry and CAPPED at 0.40% (a wider stop is placed at
  0.40%) (run_batch128.stop_from(side, P, raw, 0.15, cap=0.40)). Judgment: the two-bar extreme, so the stop is
  beyond the whole pattern, not inside the trigger bar.
  1. B-EXT       signal bar s (5-minute): B[s] <= -8 (8+ of 10 down) AND QQQ close[s] in the lower half of the
                 day's range so far; trigger bar s + 1 (the next slot, q + 1, both bars present): B[s + 1] >= 0 AND
                 QQQ close[s + 1] > high[s] -> long at the next 1-minute open. Mirror short: B[s] >= +8 in the upper
                 half; then B[s + 1] <= 0 AND close[s + 1] < low[s].
  2. B-Z         as B-EXT with z[s] <= -2 (short: z[s] >= +2) in place of B[s] <= -8 (>= +8); trigger unchanged.
  3. B-DIV       QQQ makes a new day low at 5-minute bar s (low[s] < every earlier low today, s >= 1) AND CB[s] >
                 CB[a], a = the bar that set the previous day low (the latest bar holding the earlier minimum);
                 this ARMS a long setup (a new day low later today replaces it, divergent or not). Trigger: the first
                 later bar t (t > s, bar t - 1 the previous slot, both present) with close[t] > high[t - 1] -> long
                 at the next 1-minute open; one signal per setup. Stop raw = the day low - 0.05 (floor 0.15%, cap
                 0.40%). Mirror short on a new day high with CB[s] < CB[a] and a close below the prior bar's low.
                 A setup and its trigger need breadth at s and a; an armed setup whose trigger's entry minute falls
                 outside 10:30..15:29 is used up (no later trigger).
  4. B-FLAT      B-EXT only when |CB[s]| < medCB[s] (a flat breadth day; the practitioner rule: fade TICK extremes
                 only when cumulative TICK is flat). No signal when medCB[s] is missing.
  5. B-EXT-LONG  B-EXT, longs only.
  6. B-FLAT-LONG B-FLAT, longs only.

ENGINE, DESK, PERIODS: batch 131 / 133's (run_batch131.sim = batch 108's sim_desk with the batch 120 / 128 / 131
  additions; only maxtr is used by the new card). NEWBASE = batch 133's NEWBASE (batch 108's ten lines with no daily
  trade limits, run_batch119.no_limit, + JB-1 v6, P400, batch 115's live_gate; JB-1 takes no new entry while the
  XONLY CHOP read is on). Each variant = NEWBASE + the new line, gated with run_batch120.chopline_gate.
  PERIODS: dev 2016-01-01..2021-12-31, check 2022-01-01..2023-12-31, hold-out 2024-01-01..end.
REPRODUCTION CHECK (printed first): NEWBASE with this engine must give batch 133's NEWBASE row (trades equal; total,
  max drawdown, dev, check and hold-out each within $1), read from trader/research/batch133_out.txt. If not, the
  script prints FAILED CHECK and stops; no variant is run.
PASS RULE (frozen, batch 115's): a variant PASSES when the desk total $ beats NEWBASE's in EACH of dev, check and
  hold-out AND its full-sample max drawdown (desk trades in entry order, run_batch108d.maxdd) is at most NEWBASE's.
LUCK CONTROL (reported, not part of the rule): moving block bootstrap of the day-by-day desk difference vs NEWBASE,
  blocks of 20 trade days, 1,000 draws (run_batch108.boot_share), seed 134, one generator drawn in variant order
  (full then hold-out per variant); share of draws ahead. A pass under 0.90 is flagged "could be luck".
REPORTED, in this order: (0) data coverage: feed per symbol, bars, first / last date, share of QQQ 5-minute bars
  with all ten symbols present, per year; days without breadth; B distribution (share of slots with B <= -8 and
  >= +8). (1) MOVE-AFTER SCREEN per variant on every signal (after the entry window and stop rule, before the desk):
  move in the trade direction from the entry price to the close of the minute entry + 15 / 30 / 60 (the last bar at
  or before it; run_batch128.move3), mean QQQ points and % > 0, all / longs / shorts, and each horizon per period
  (dev / check / hold); the review's screen mark (information only): >= 53% right way at +30m with a positive +30m
  mean in all three periods. (2) Desk table vs NEWBASE: trades, won %, total, max drawdown, dev / check / hold,
  PASS / fail, bootstrap full / hold. (3) Per variant: the line's trades, won %, line $ (longs / shorts), exits, line
  dev / check / hold $, desk difference per period. (4) DEV-ONLY RANKING (2016-2021): variants by desk dev $ vs
  NEWBASE, with the line's dev $ and dev +30m mean move. (5) YEAR BY YEAR for the best variant by that dev ranking
  (the choice uses dev only): line trades, won %, line $ (longs / shorts), desk vs NEWBASE. (6) Verdict.
MULTIPLE TESTING: about 55 variants were tried in the bounce programme before this batch (126:10, 127:10, 128:14,
  129:10, 131:8, 133:3). These 6 raise it to about 61. A pass is taken seriously only with a full-sample bootstrap
  well above 0.99 (about 0.999, 0.05 / 61); the output says so.
CODE CHECK BEFORE THE FIRST RUN: B134_SMOKE=1 builds the breadth on all data and prints coverage counts only, then
  runs the signal code on 2016-04..2016-09 and prints signal counts per variant and the new line alone (ungated)
  trade counts, exit labels and engine checks (shorts in the longs-only variants, entries outside 10:30..15:29, max
  entries a day); no $ and no move is printed. No outcome was looked at.
A PASS is evidence only: nothing is approved here; a new line goes to SHADOW first and live paper only on Jose's or
  Major's yes.
Usage:
  B134_DOWNLOAD=1 python3 -I research/run_batch134.py      (download; resumable: a symbol whose .npz exists is kept)
  B134_SMOKE=1 nice -n 10 python3 -I research/run_batch134.py
  nice -n 10 python3 -I research/run_batch134.py > trader/research/batch134_out.txt

AMENDMENTS: none.
"""
import datetime as dt
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import deque
from zoneinfo import ZoneInfo

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

SYMBOLS = ["AAPL", "MSFT", "AMZN", "NVDA", "GOOGL", "META", "TSLA", "AVGO", "COST", "PEP"]
DATA_DIR = os.environ.get(
    "B134_DATA", "/tmp/claude-0/-home-user-day-trader-skill/05541b74-e0c0-560d-8eac-ecdef0010b25/scratchpad/b134")
URL = "https://data.alpaca.markets/v2/stocks/bars"
NY = ZoneInfo("America/New_York")
DL_START_YEAR, DL_END = 2016, "2026-12-11T00:00:00Z"
PAUSE = 0.35
SEED = 134
MODE = "P400"
CID = "r-qqq-breadth134"
MAXTR = 2
PAD = 0.05
FLOOR, CAP = 0.15, 0.40
EXT_N = 8
Z_LIM = 2.0
HIST = 20
PROGRAMME_BEFORE = 55

# name: (trigger, longs only)
VARIANTS = [
    ("B-EXT", "EXT", False),
    ("B-Z", "Z", False),
    ("B-DIV", "DIV", False),
    ("B-FLAT", "FLAT", False),
    ("B-EXT-LONG", "EXT", True),
    ("B-FLAT-LONG", "FLAT", True),
]


def card(v):
    return {"cid": CID, "name": v[0], "kind": "enter", "src": "b134_" + v[0], "stop": ("index",), "sym": "QQQ",
            "chopline": True, "maxtr": MAXTR}


# ---------------------------------------------------------------- STEP 1: download (market data GET only)

def fetch(params):
    """One GET of the bars endpoint. (json, None) or (None, error text)."""
    req = urllib.request.Request(URL + "?" + urllib.parse.urlencode(params), headers={
        "APCA-API-KEY-ID": "placeholder", "APCA-API-SECRET-KEY": "placeholder", "Accept": "application/json"})
    last = ""
    for attempt in range(8):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read().decode("utf-8")), None
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", errors="replace")[:400]
            last = "HTTP %d: %s" % (e.code, body)
            if e.code == 429 or e.code >= 500:
                time.sleep(min(60, 2 ** (attempt + 1)))
                continue
            return None, last
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as e:
            last = "network: %s" % e
            time.sleep(min(60, 2 ** (attempt + 1)))
    return None, "gave up after 8 tries: " + last


def download_symbol(sym, log):
    path = os.path.join(DATA_DIR, sym + ".npz")
    if os.path.exists(path):
        log("%s: kept existing file" % sym)
        return
    feed = "sip"
    cols = {k: [] for k in ("d", "m", "o", "h", "l", "c", "v")}
    nreq = 0
    end_year = int(DL_END[:4])
    for y in range(DL_START_YEAR, end_year + 1):
        start = "%d-01-01T00:00:00Z" % y
        end = DL_END if y == end_year else "%d-01-01T00:00:00Z" % (y + 1)
        token = None
        while True:
            params = {"symbols": sym, "timeframe": "5Min", "start": start, "end": end, "feed": feed,
                      "adjustment": "all", "limit": 10000}
            if token:
                params["page_token"] = token
            js, err = fetch(params)
            nreq += 1
            time.sleep(PAUSE)
            if js is None and feed == "sip" and nreq == 1 and err and err.startswith(("HTTP 403", "HTTP 422")):
                log("%s: feed sip refused (%s); falling back to feed iex" % (sym, err))
                feed = "iex"
                continue
            if js is None:
                raise SystemExit("DOWNLOAD FAILED %s %s: %s" % (sym, start[:4], err))
            for b in (js.get("bars") or {}).get(sym, []) or []:
                t = dt.datetime.fromisoformat(b["t"].replace("Z", "+00:00")).astimezone(NY)
                m = t.hour * 60 + t.minute
                if not (570 <= m < 960):
                    continue
                cols["d"].append(t.year * 10000 + t.month * 100 + t.day)
                cols["m"].append(m)
                for k in ("o", "h", "l", "c", "v"):
                    cols[k].append(float(b[k]))
            token = js.get("next_page_token")
            if not token:
                break
        log("%s: %d done, %d regular-session bars so far, %d requests" % (sym, y, len(cols["d"]), nreq))
    arr = {"d": np.array(cols["d"], dtype=np.int64), "m": np.array(cols["m"], dtype=np.int64)}
    for k in ("o", "h", "l", "c", "v"):
        arr[k] = np.array(cols[k], dtype=np.float64)
    order = np.lexsort((arr["m"], arr["d"]))
    for k in arr:
        arr[k] = arr[k][order]
    tmp = os.path.join(DATA_DIR, sym + ".tmp.npz")
    np.savez_compressed(tmp, **arr)
    os.replace(tmp, path)
    with open(os.path.join(DATA_DIR, sym + ".meta.json"), "w") as f:
        json.dump({"symbol": sym, "feed": feed, "requests": nreq, "bars": int(len(arr["d"])),
                   "adjustment": "all", "timeframe": "5Min", "end": DL_END}, f)
    log("%s: saved %d bars, feed %s, %d requests" % (sym, len(arr["d"]), feed, nreq))


def download():
    os.makedirs(DATA_DIR, exist_ok=True)
    logf = open(os.path.join(DATA_DIR, "download_log.txt"), "a")
    t0 = time.time()

    def log(s):
        line = "%s %6.0fs %s" % (dt.datetime.now(NY).strftime("%H:%M:%S"), time.time() - t0, s)
        print(line)
        logf.write(line + "\n")
        logf.flush()
        sys.stdout.flush()

    for sym in SYMBOLS:
        download_symbol(sym, log)
    log("all done")


# ---------------------------------------------------------------- breadth

def load_symbols():
    out, feeds = {}, {}
    for sym in SYMBOLS:
        z = np.load(os.path.join(DATA_DIR, sym + ".npz"), allow_pickle=False)
        out[sym] = {k: z[k] for k in ("d", "m", "c")}
        try:
            feeds[sym] = json.load(open(os.path.join(DATA_DIR, sym + ".meta.json")))["feed"]
        except (OSError, ValueError, KeyError):
            feeds[sym] = "?"
    return out, feeds


def build_breadth():
    """date -> {"B": {q: b}, "CB": {q: cb}, "n": {q: symbols with a bar}, "z": {q: z}, "med": {q: median |CB|}}."""
    raw, feeds = load_symbols()
    per = {}
    for sym, a in raw.items():
        for d, m, c in zip(a["d"].tolist(), a["m"].tolist(), a["c"].tolist()):
            if m % 5:
                continue
            per.setdefault(d, {}).setdefault((m - 570) // 5, {})[sym] = c
    last = {}
    hb, hc = {}, {}
    BR = {}
    for d in sorted(per):
        slots = per[d]
        Bq, CBq, Nq, Zq, Mq = {}, {}, {}, {}, {}
        cb = 0
        for q in sorted(slots):
            row = slots[q]
            b = 0
            for sym, c in row.items():
                p = last.get(sym)
                if p is not None:
                    b += 1 if c > p else (-1 if c < p else 0)
                last[sym] = c
            cb += b
            Bq[q], CBq[q], Nq[q] = b, cb, len(row)
            hq, hcq = hb.get(q), hc.get(q)
            if hq is not None and len(hq) >= HIST:
                arr = np.array(hq, dtype=float)
                sd = float(arr.std())
                if sd >= 1e-9:
                    Zq[q] = (b - float(arr.mean())) / sd
                Mq[q] = float(np.median(np.array(hcq, dtype=float)))
        for q in Bq:
            hb.setdefault(q, deque(maxlen=HIST)).append(Bq[q])
            hc.setdefault(q, deque(maxlen=HIST)).append(abs(CBq[q]))
        y, mo, da = d // 10000, (d // 100) % 100, d % 100
        BR[dt.date(y, mo, da)] = {"B": Bq, "CB": CBq, "n": Nq, "z": Zq, "med": Mq}
    return BR, raw, feeds


def coverage(BR, raw, feeds, DAYS):
    print("(0) DATA COVERAGE (Alpaca 5-minute bars, adjustment all, regular session 09:30..15:55 starts)")
    for sym in SYMBOLS:
        a = raw[sym]
        d0, d1 = int(a["d"][0]), int(a["d"][-1])
        print("   %-6s feed %-4s bars %8d | %d..%d | days %d" % (sym, feeds[sym], len(a["d"]), d0, d1,
                                                                 len(np.unique(a["d"]))))
    years = sorted({D["d"].year for D in DAYS})
    nob = [D["d"] for D in DAYS if D["d"] not in BR]
    print("   QQQ trade days %d; days with no breadth %d%s" % (
        len(DAYS), len(nob), (" (" + ", ".join(str(x) for x in nob[:10]) + (" ..." if len(nob) > 10 else "") + ")")
        if nob else ""))
    for y in years:
        tot = full = low = hi = nz = 0
        for D in DAYS:
            if D["d"].year != y or D["d"] not in BR:
                continue
            br = BR[D["d"]]
            for x in five(D):
                q = x["q"]
                if q not in br["n"]:
                    continue
                tot += 1
                full += br["n"][q] == len(SYMBOLS)
                low += br["B"][q] <= -EXT_N
                hi += br["B"][q] >= EXT_N
                nz += q in br["z"]
        if tot:
            print("   %d  QQQ 5-min bars with breadth %6d | all ten present %5.1f%% | B <= -%d %4.1f%% | B >= +%d"
                  " %4.1f%% | z available %5.1f%%" % (y, tot, 100.0 * full / tot, EXT_N, 100.0 * low / tot, EXT_N,
                                                      100.0 * hi / tot, 100.0 * nz / tot))


# ---------------------------------------------------------------- QQQ 5-minute bars and signals

def five(D):
    B = D["B"]
    groups = {}
    for i, b in enumerate(B):
        if b is None or not (570 <= b["m"] < 960):
            continue
        groups.setdefault((b["m"] - 570) // 5, []).append(i)
    f5 = []
    for q in sorted(groups):
        g = groups[q]
        if B[g[-1]]["m"] != 570 + 5 * q + 4:
            continue
        f5.append({"q": q, "k": g[-1], "o": B[g[0]]["o"], "h": max(B[i]["h"] for i in g),
                   "l": min(B[i]["l"] for i in g), "c": B[g[-1]]["c"]})
    return f5


def make_sig(D, b128, k, side, raw):
    e = k + 1
    me = b128.entry_ok_e(D, e)
    if me is None:
        return None
    P = D["B"][e]["o"]
    S = b128.stop_from(side, P, raw, FLOOR, cap=CAP)
    return {"k": k, "e": e, "side": side, "P": P, "stop": S}


def ext_signals(D, f5, br, b128, trig, longs):
    out = []
    hi = lo = None
    for s in range(len(f5) - 1):
        x, y = f5[s], f5[s + 1]
        hi = x["h"] if hi is None else max(hi, x["h"])
        lo = x["l"] if lo is None else min(lo, x["l"])
        if y["q"] != x["q"] + 1 or x["q"] not in br["B"] or y["q"] not in br["B"]:
            continue
        mid = (hi + lo) / 2.0
        bx, by = br["B"][x["q"]], br["B"][y["q"]]
        for side in (1, -1):
            if longs and side < 0:
                continue
            if trig == "Z":
                z = br["z"].get(x["q"])
                if z is None:
                    continue
                ext = z <= -Z_LIM + 1e-12 if side > 0 else z >= Z_LIM - 1e-12
            else:
                ext = bx <= -EXT_N if side > 0 else bx >= EXT_N
            if not ext:
                continue
            if trig == "FLAT":
                med = br["med"].get(x["q"])
                if med is None or not abs(br["CB"][x["q"]]) < med:
                    continue
            if side > 0:
                ok = x["c"] < mid and by >= 0 and y["c"] > x["h"]
                raw = min(x["l"], y["l"]) - PAD
            else:
                ok = x["c"] > mid and by <= 0 and y["c"] < x["l"]
                raw = max(x["h"], y["h"]) + PAD
            if not ok:
                continue
            sg = make_sig(D, b128, y["k"], side, raw)
            if sg is not None:
                out.append(sg)
    return out


def div_signals(D, f5, br, b128):
    out = []
    for side in (1, -1):
        ext_i = None  # index of the bar holding the running extreme (latest on a tie)
        armed = False
        for t in range(len(f5)):
            x = f5[t]
            if ext_i is not None:
                ev = f5[ext_i]["l"] if side > 0 else f5[ext_i]["h"]
                new = x["l"] < ev if side > 0 else x["h"] > ev
            else:
                new = False
            if ext_i is not None and new:
                qa, qs = f5[ext_i]["q"], x["q"]
                if qa in br["CB"] and qs in br["CB"]:
                    armed = br["CB"][qs] > br["CB"][qa] if side > 0 else br["CB"][qs] < br["CB"][qa]
                else:
                    armed = False
                ext_i = t
                continue
            if ext_i is None:
                ext_i = t
                continue
            if (x["l"] == f5[ext_i]["l"] and side > 0) or (x["h"] == f5[ext_i]["h"] and side < 0):
                ext_i = t
            if not armed or t < 1 or f5[t - 1]["q"] != x["q"] - 1:
                continue
            pv = f5[t - 1]
            hit = x["c"] > pv["h"] if side > 0 else x["c"] < pv["l"]
            if not hit:
                continue
            armed = False
            dayx = min(y["l"] for y in f5[:t + 1]) if side > 0 else max(y["h"] for y in f5[:t + 1])
            sg = make_sig(D, b128, x["k"], side, dayx - PAD if side > 0 else dayx + PAD)
            if sg is not None:
                out.append(sg)
    return sorted(out, key=lambda s: s["k"])


def events(D, BR, b128):
    br = BR.get(D["d"])
    f5 = five(D)
    D["s134"] = {}
    for v in VARIANTS:
        name, trig, longs = v
        if br is None:
            sg = []
        elif trig == "DIV":
            sg = div_signals(D, f5, br, b128)
        else:
            sg = ext_signals(D, f5, br, b128, trig, longs)
        sg = sorted(sg, key=lambda s: (s["k"], s["side"]))
        D["s134"][name] = sg
        D["ev"][card(v)["src"]] = [(s["k"], s["side"], s["stop"]) for s in sg]


# ---------------------------------------------------------------- engine harness

def engine():
    import run_batch133 as b133
    return b133


def prepare(b133, BR, lo=None, hi=None):
    b131 = b133.b131
    b128 = b131.b128
    days = b133.b88.load()
    trend = b133.b95.Trend(days)
    lines = b133.b105.Lines(days)
    v2 = b133.b106.V2([(d, days[d]) for d in sorted(days)])
    DAYS, _cj = b133.b107.build_days(days)
    if lo is not None:
        DAYS = [D for D in DAYS if lo <= D["d"] <= hi]
    for D in DAYS:
        b133.b109.jb_events(D)
    b133.b116.prep_chop(days, DAYS, trend)
    for D in DAYS:
        events(D, BR, b128)
    G = b133.b107.Gates(lines, trend, v2)
    gate = b133.b115.live_gate(G)
    jb1 = [c for c in b133.b109.JB if c["cid"] == b133.JB1]
    ten = b133.b119.no_limit([c for c in b133.b107.CARDS if c.get("desk", True)])
    ngate = b133.b116.make_gate(gate, trend, block="XONLY", scope="jb")
    cg = b133.b120.chopline_gate(ngate)
    return DAYS, ten + jb1, ngate, cg


def fmt3(ms):
    parts = []
    for h, lab in ((0, "+15m"), (1, "+30m"), (2, "+60m")):
        a = [m[h] for m in ms if m[h] is not None]
        parts.append("%s %+.3f (%4.1f%%)" % (lab, sum(a) / len(a), 100.0 * sum(1 for x in a if x > 0) / len(a))
                     if a else "%s n/a" % lab)
    return " | ".join(parts)


def screen(b133, name, items):
    """items [(date, side, (m15, m30, m60))]."""
    print("   %-12s n %5d | %s" % (name, len(items), fmt3([x[2] for x in items])))
    for s, nm in ((1, "longs"), (-1, "shorts")):
        sub = [x[2] for x in items if x[1] == s]
        if sub:
            print("   %-12s   %-6s n %5d | %s" % ("", nm, len(sub), fmt3(sub)))
    okp = True
    for p, lab in zip(b133.PERIODS, ("dev", "check", "hold")):
        sub = [x[2] for x in items if b133.b105.in_p(x[0], p)]
        a = [m[1] for m in sub if m[1] is not None]
        okp = okp and bool(a) and sum(a) / len(a) > 0
        print("   %-12s   %-6s n %5d | %s" % ("", lab, len(sub), fmt3(sub) if sub else "no signals"))
    a30 = [x[2][1] for x in items if x[2][1] is not None]
    share = 100.0 * sum(1 for x in a30 if x > 0) / len(a30) if a30 else 0.0
    print("   %-12s   %s (>= 53%% right way at +30m and +30m mean > 0 in all three periods; information only)" % (
        "", "screen PASS" if (okp and share >= 53.0) else "screen fail"))


# ---------------------------------------------------------------- smoke

def smoke():
    b133 = engine()
    b128 = b133.b131.b128
    BR, raw, feeds = build_breadth()
    DAYS, _base, _ng, _cg = prepare(b133, BR, dt.date(2016, 4, 1), dt.date(2016, 9, 30))
    print("SMOKE (code check, counts only, 2016-04..2016-09, %d days; breadth days %d)" % (len(DAYS), len(BR)))
    for sym in SYMBOLS:
        print("   %-6s feed %-4s bars %d" % (sym, feeds[sym], len(raw[sym]["d"])))
    ung = lambda *a: True
    for v in VARIANTS:
        sg = [s for D in DAYS for s in D["s134"][v[0]]]
        c = card(v)
        rows, log = [], []
        for D in DAYS:
            lg = []
            rows += b133.b131.sim([c], ung, [D], MODE, lg)
            log += [(D, x) for x in lg]
        per_day = {}
        for r in rows:
            per_day[r[0]] = per_day.get(r[0], 0) + 1
        outside = sum(1 for D, x in log if not (630 <= D["B"][x["e"]]["m"] < 930))
        print("   %-12s signals %4d (longs %d, shorts %d) | alone: trades %d, max a day %d, exits %s | shorts"
              " traded %d | entries outside 10:30..15:29 %d" % (
                  v[0], len(sg), sum(1 for s in sg if s["side"] > 0), sum(1 for s in sg if s["side"] < 0),
                  len(rows), max(per_day.values()) if per_day else 0, b133.b119.exits(rows),
                  sum(1 for _D, x in log if x["side"] < 0), outside))
    del b128


# ---------------------------------------------------------------- main

def main():
    b133 = engine()
    b131, b128 = b133.b131, b133.b131.b128
    b108, b108d, b112, b120, b123, b105 = b133.b108, b133.b108d, b133.b112, b133.b120, b133.b123, b133.b105
    BR, raw, feeds = build_breadth()
    DAYS, base_cards, ngate, cg = prepare(b133, BR)
    print("Batch 134: breadth-exhaustion bounce on QQQ (ten-stock Nasdaq-100 breadth stand-in), new line %s, vs"
          " NEWBASE." % CID)
    print("P400, $750. Trade days %d (%s..%s). Rules committed before the run." % (
        len(DAYS), DAYS[0]["d"], DAYS[-1]["d"]))
    coverage(BR, raw, feeds, DAYS)
    print()
    sys.stdout.flush()
    vnames = [v[0] for v in VARIANTS]
    print("(1) MOVE-AFTER SCREEN (every signal; move in the trade direction from the entry open, QQQ points, % > 0)")
    moves = {}
    for nm in vnames:
        items = []
        for D in DAYS:
            for s in D["s134"][nm]:
                items.append((D["d"], s["side"], b128.move3(D, s["e"], s["side"], s["P"])))
        moves[nm] = items
        screen(b133, nm, items)
    print()
    sys.stdout.flush()
    nb = b131.sim(base_cards, ngate, DAYS, MODE)
    ref = b133.ref_row(b133.os.path.join(b133.OUT, "batch133_out.txt"), "NEWBASE")
    ok, txt = b131.same_as(ref, nb)
    print("REPRODUCTION CHECK NEWBASE vs batch 133 NEWBASE %s: %s -> %s" % (ref, txt, "same" if ok else
                                                                             "FAILED CHECK"))
    if not ok:
        print("STOP: NEWBASE does not reproduce; no variant run.")
        return
    sys.stdout.flush()
    res = {}
    for v in VARIANTS:
        res[v[0]] = b131.sim(base_cards + [card(v)], cg, DAYS, MODE)
        print("   ran %s" % v[0])
        sys.stdout.flush()
    ndd = b108d.maxdd([r[3] for r in nb])
    np_ = b112.per(nb)
    dates = [D["d"] for D in DAYS]
    hmask = np.array([b105.in_p(d, b133.PERIODS[2]) for d in dates])
    rng = np.random.default_rng(SEED)
    nbd = b108.daily(nb, dates)
    print()
    print("(2) DESK RESULTS vs NEWBASE (pass = beats NEWBASE in dev, check and hold AND maxDD <= NEWBASE's)")
    print("%-22s %6s %6s %10s %8s | %9s %9s %9s | %-5s | %5s %5s" % (
        "variant", "n", "won%", "total $", "maxDD", "dev $", "check $", "hold $", "pass", "boot", "b-hold"))
    print(b123.row("NEWBASE", nb)[2] + " base  |")
    passing, boots = [], {}
    for nm in vnames:
        rows = res[nm]
        p, ddv, head = b123.row(nm, rows)
        okv = all(p[i] > np_[i] for i in range(3)) and ddv <= ndd
        diff = b108.daily(rows, dates) - nbd
        bs = b108.boot_share(diff, rng)
        bh = b108.boot_share(diff[hmask], rng)
        boots[nm] = (bs, bh)
        if okv:
            passing.append(nm)
        print(head + " %-5s | %5.3f %5.3f%s" % ("PASS" if okv else "fail", bs, bh,
                                               "  could be luck" if okv and bs < 0.90 else ""))
    print()
    print("(3) PER VARIANT: the line's own trades and the desk difference vs NEWBASE")
    for nm in vnames:
        rows = res[nm]
        fr = [r for r in rows if r[6] == CID]
        p = b112.per(rows)
        print("   %-12s line trades %5d | won %5.1f%% | line $%+8.0f (longs $%+7.0f, shorts $%+7.0f) | exits %s" % (
            nm, len(fr), b120.won(fr), sum(r[3] for r in fr), sum(r[3] for r in fr if r[2] > 0),
            sum(r[3] for r in fr if r[2] < 0), b133.b119.exits(fr)))
        print("   %-12s line dev / check / hold $%+.0f / %+.0f / %+.0f | desk vs NEWBASE dev %+.0f check %+.0f hold"
              " %+.0f | maxDD %.0f (vs NEWBASE %+.0f)" % (
                  "", *b112.per(fr), p[0] - np_[0], p[1] - np_[1], p[2] - np_[2],
                  b108d.maxdd([r[3] for r in rows]), b108d.maxdd([r[3] for r in rows]) - ndd))
    print()
    print("(4) DEV-ONLY RANKING (2016-2021; desk dev $ vs NEWBASE, the line's dev $, dev +30m mean move)")
    rank = []
    for nm in vnames:
        rows = res[nm]
        fr = [r for r in rows if r[6] == CID]
        dv = b112.per(rows)[0] - np_[0]
        a = [m[1] for d, _s, m in moves[nm] if b105.in_p(d, b133.PERIODS[0]) and m[1] is not None]
        rank.append((dv, nm, b112.per(fr)[0], (sum(a) / len(a)) if a else float("nan"), len(a)))
    rank.sort(reverse=True)
    for i, (dv, nm, ldv, mv, n) in enumerate(rank, 1):
        print("   %d. %-12s desk dev vs NEWBASE $%+8.0f | line dev $%+8.0f | dev +30m mean %+.3f (n %d)" % (
            i, nm, dv, ldv, mv, n))
    best = rank[0][1]
    print()
    print("(5) YEAR BY YEAR for %s (best by the dev-only ranking)" % best)
    rows = res[best]
    fr = [r for r in rows if r[6] == CID]
    for y in sorted({d.year for d in dates}):
        ly = [r for r in fr if r[0].year == y]
        dy = sum(r[3] for r in rows if r[0].year == y) - sum(r[3] for r in nb if r[0].year == y)
        print("   %d  line trades %4d | won %5.1f%% | line $%+8.0f (longs $%+7.0f, shorts $%+7.0f) | desk vs NEWBASE"
              " $%+8.0f" % (y, len(ly), b120.won(ly), sum(r[3] for r in ly), sum(r[3] for r in ly if r[2] > 0),
                            sum(r[3] for r in ly if r[2] < 0), dy))
    print()
    total_n = PROGRAMME_BEFORE + len(VARIANTS)
    if passing:
        v = "passing: %s" % ", ".join("%s (boot %.3f%s)" % (
            n, boots[n][0], ", could be luck" if boots[n][0] < 0.90 else "") for n in passing)
    else:
        v = "no variant passes"
    print("(6) VERDICT (frozen rule): %s. Nothing is approved by this batch." % v)
    print("   Multiple testing: these %d variants raise the bounce programme to about %d tries. A pass among about %d"
          " tries needs a full-sample bootstrap well above 0.99 (about 0.999, 0.05 / %d) to be taken seriously; a"
          " pass below that is treated as a likely lucky winner. Breadth here is a ten-stock stand-in built from"
          " today's largest names (survivorship bias, larger in the early years)." % (
              len(VARIANTS), total_n, total_n, total_n))


if __name__ == "__main__":
    if os.environ.get("B134_DOWNLOAD"):
        download()
    elif os.environ.get("B134_SMOKE"):
        smoke()
    else:
        main()
