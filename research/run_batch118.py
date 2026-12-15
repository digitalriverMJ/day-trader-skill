"""Batch 118: JB-1 ON 30-SECOND BARS vs 1-MINUTE BARS.
Jose, Tue 15 Dec 2026: "what about 30 seconds & not 1 min". Today JB-1 came in after the move had already run in
the few minutes before the signal, and its stop (back at the middle band) was about as big as the move it missed.
Question: does JB-1 do better on 30-second bars than on 1-minute bars?
Research only: no orders, no trading API, nothing here changes trader-desk/, jb1_bb.py, trail_watch.py or a card.
THESE RULES, VARIANTS, SAMPLE RULE AND REPORT WERE WRITTEN AND COMMITTED BEFORE THE FIRST BACKTEST RUN.

DATA
  Every QQQ trade from Alpaca data API v2 /stocks/QQQ/trades, feed sip, 09:30:00-15:59:59 New York, every page
  (page_token), as batch 83. Dropped first: trades carrying any condition code in OFF_PRICE (batch 83's set) and,
  unlike batch 83, odd-lot trades (condition I): odd lots do not set the consolidated last sale, high or low, and a
  smoke test of the download on 2026-12-14 found a 6-share TRF odd lot printed about 0.5% away from the market at
  09:31:44, which would fake stop and take touches on 30-second bars (decided before any backtest run).
  From the SAME kept trades: 30-second OHLCV bars (780 a day, clock aligned 09:30:00, 09:30:30, ...) and 1-minute
  OHLCV bars (390 a day). A 30-second slot with no kept trade is filled flat at the previous close with volume 0
  (flagged empty; never used as a fill). Weekdays with no trades are holidays; early-close days are skipped
  (EARLY below, and any day whose last kept trade is before 15:55).
  Sample (scored): 2025-12-15 to 2026-12-14. Warm-up (not scored, only for the F2 5-minute EMA50):
  2025-12-01 to 2025-12-12. Days are downloaded newest first.
  Six-month fallback, decided from download speed only, before any backtest output exists: if after 60 minutes of
  downloading fewer than half the needed days are stored, the scored sample is 2026-06-15 to 2026-12-14 (run with
  --six; the EMA warm-up is then the sessions of 2026-06-01 to 2026-06-12). The header of the output says which.
  2026-12-15 (today) is shown on its own if it is downloadable when the run happens; it is never in the totals.

JB-1 RULE (research/jb1_bb.py v6, Major's rule as in trail_watch.py --mode major)
  Bollinger band of N closes, 2 population sd, from the session's own bars only (no carry from the day before).
  Signal: a bar CLOSES above the upper band with the middle band above the previous bar's middle band -> long;
  closes below the lower band with the middle band below the previous bar's -> short.
  Entry: at market right after the signal bar's close. Fill P = the next kept trade at or after the bar end, i.e.
  the open of the first non-empty 30-second bar starting at the signal bar's end (same rule for every variant).
  No entry when that bar starts at or after 15:30:00. One position at a time: the entry 30-second bar must be
  after the exit's 30-second bar. No daily cap. The $750 daily loss limit and other desk lines are not modelled.
  Stop: see the variants; long stop = max(level, P x (1 - 0.0025)), short stop = min(level, P x (1 + 0.0025)),
  rounded to the cent; no entry when the risk per share (P to stop) is 0.02 or less or on the wrong side.
  Size: shares = floor(100 / risk per share).
  Management (every variant on the same 30-second bars, the keeper checks every 15 s and the stop leg sits at the
  broker): at the open of each later 30-second bar a price at or past the stop exits there (stop), at or past the
  take exits there (take); inside the bar the stop is checked first (exit at the stop), then the take at +$200 open
  profit (exit at P +/- 200 / shares; see AMENDMENTS); then the best price updates and, once the best price is +$200 on the shares,
  the line is armed: the stop moves to the tighter of lock +$100 (P +/- 100 / shares, cents rounded toward the
  trade) and 0.5% behind the best price, only in the trade's favour, from the next bar. Flat at the open of the
  15:54:00 30-second bar.
  Costs: 1 cent a share a side slippage + $0.0035 a share a side commission, taken off each trade's $.

VARIANTS (frozen; no tuning after the first run)
  M1-20    1-minute bars, 20-bar band, 2 sd, stop level = middle band -/+ 0.10 (live JB-1, the baseline).
  S30-40   30-second bars, 40-bar band (same 20-minute window), 2 sd, stop level = middle band -/+ 0.10.
  S30-20   30-second bars, 20-bar band (10-minute window), 2 sd, stop level = middle band -/+ 0.10.
  S30-40T  as S30-40 but stop level = the signal bar's own low - 0.02 (long) / high + 0.02 (short).
  Each also with the F2 gate (suffix -F2): F2 from the 1-minute bars completed before the entry (bar end at or
  before the entry time): last = the last completed 1-minute close; VWAP = session VWAP of those bars (typical price
  (h + l + c) / 3 weighted by volume, as desk_core.vwap_series); EMA50 = EMA (alpha 2 / 51) of 5-minute closes,
  continuous over the warm-up and sample sessions (regular session only, clock aligned 5-minute bars), today's
  completed 5-minute bars included, compared with its value 6 five-minute bars earlier. F2 DOWN = last < VWAP and
  EMA50 falling; UP = last > VWAP and EMA50 rising; else NEUTRAL. A long is blocked when F2 is DOWN, a short when F2
  is UP (NEUTRAL never blocks). A blocked signal is skipped; later signals are taken as usual.

REPORT (per variant): total $, $ by calendar quarter, trades, win rate (trade $ > 0 after costs), average win and
  average loss $, max drawdown of the day-by-day $ curve, average points (and %) already moved from the 10-minute
  extreme before entry (long: P - lowest low of the twenty 30-second bars before the entry bar; short: highest high
  - P), average risk per share, average shares, trades a day, exits by kind, average best open move per share
  (MFE) and average result per share before costs. Paired day-by-day comparison vs M1-20 (every sample day, no
  trade = 0): difference in $, days ahead / behind, circular block bootstrap of the summed difference, 5-day blocks,
  10,000 draws, seed 118, share of draws above 0 = probability of beating M1-20. -F2 variants are also compared
  with M1-20-F2. No pass rule: this is information for Jose and Major; nothing is approved here.

Usage
  python3 -I research/run_batch118.py --fetch [--today]          # download (stores compact bars only)
  python3 -I research/run_batch118.py [--six] > trader/research/batch118_out.txt

AMENDMENTS
  1. 2026-12-15, before any backtest run (no output exists; only the download had started): take-profit per line
     changed from +$400 to +$200 to match the live keeper (trail_watch.py TAKE_USD, commit 0403eaa, live since
     15 Dec 2026 about 12:30 ET). The take now fires at the same +$200 that arms the lock, so the lock and the 0.5%
     trail never act; they stay in the code unchanged.
"""
import calendar
import concurrent.futures as cf
import datetime as dt
import json
import math
import os
import random
import statistics as st
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from zoneinfo import ZoneInfo

NY = ZoneInfo("America/New_York")
SYM = "QQQ"
DATA = os.environ.get("B118_DATA",
                      "/tmp/claude-0/-home-user-day-trader-skill/05541b74-e0c0-560d-8eac-ecdef0010b25/scratchpad/b118")
OFF_PRICE = set("W47VZUTPCGHMNQR95B")
ODD_LOT = "I"               # also dropped here (see DATA)
EARLY = {dt.date(2025, 11, 28), dt.date(2025, 12, 24), dt.date(2026, 11, 27), dt.date(2026, 12, 24)}
WARM_START, START, END = dt.date(2025, 12, 1), dt.date(2025, 12, 15), dt.date(2026, 12, 14)
SIX_WARM, SIX_START = dt.date(2026, 6, 1), dt.date(2026, 6, 15)
TODAY = dt.date(2026, 12, 15)
N30, N60 = 780, 390
LAST_ENTRY_SLOT = 720       # 15:30:00 as a 30-second slot
FLAT_SLOT = 744             # 15:54:00
RISK, ARM, LOCK, TAKE, TRAIL, CAP = 100.0, 200.0, 100.0, 200.0, 0.005, 0.0025
COST = 0.01 + 0.0035        # a share a side
SEED, DRAWS, BLOCK = 118, 10000, 5
VARIANTS = {               # name: (bar seconds, band bars, stop kind)
    "M1-20": (60, 20, "mid"),
    "S30-40": (30, 40, "mid"),
    "S30-20": (30, 20, "mid"),
    "S30-40T": (30, 40, "bar"),
}
LIVE_TODAY = "JB-1 live signals 2026-12-15: 09:55 short, 10:50 long, 11:07 long, 11:54 long"


# ------------------------------------------------------------------ download
def open_ts(d):
    return dt.datetime(d.year, d.month, d.day, 9, 30, tzinfo=NY).timestamp()


def parse_t(s):
    """'2026-12-14T14:30:00.000239631Z' -> (unix seconds int, nanoseconds int)."""
    s = s.rstrip("Z")
    main, _, frac = s.partition(".")
    sec = calendar.timegm(time.strptime(main, "%Y-%m-%dT%H:%M:%S"))
    return sec, int((frac + "000000000")[:9]) if frac else 0


def get(q):
    url = "https://data.alpaca.markets/v2/stocks/%s/trades?%s" % (SYM, urllib.parse.urlencode(q))
    req = urllib.request.Request(url, headers={"APCA-API-KEY-ID": "placeholder", "APCA-API-SECRET-KEY": "placeholder"})
    for k in range(8):
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as ex:
            if k == 7 or ex.code not in (429, 500, 502, 503, 504):
                raise
            time.sleep(min(60, 2 ** k) + (10 if ex.code == 429 else 0))
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError):
            if k == 7:
                raise
            time.sleep(min(60, 2 ** k))


def bars_from(trades, n, sec):
    """trades: sorted [(slot_seconds_float, p, s)] -> list of [o, h, l, c, v] or None per slot."""
    out = [None] * n
    for x, p, s in trades:
        k = int(x // sec)
        if not 0 <= k < n:
            continue
        b = out[k]
        if b is None:
            out[k] = [p, p, p, p, s]
        else:
            if p > b[1]:
                b[1] = p
            if p < b[2]:
                b[2] = p
            b[3] = p
            b[4] += s
    return out


def fetch_day(d):
    path = os.path.join(DATA, d.isoformat() + ".json")
    if os.path.exists(path):
        return d, "cached"
    t0 = open_ts(d)
    s_iso = dt.datetime.fromtimestamp(t0, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    e_iso = dt.datetime.fromtimestamp(t0 + 23400 - 1, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.999999999Z")
    tok, raw, dropped, kept, pages = None, 0, 0, [], 0
    while True:
        q = {"start": s_iso, "end": e_iso, "feed": "sip", "limit": 10000}
        if tok:
            q["page_token"] = tok
        js = get(q)
        pages += 1
        for t in js.get("trades") or []:
            raw += 1
            cc = set(t.get("c") or [])
            if OFF_PRICE & cc or ODD_LOT in cc:
                dropped += 1
                continue
            sec, ns = parse_t(t["t"])
            kept.append((sec * 1000000000 + ns, float(t["p"]), int(t["s"])))
        tok = js.get("next_page_token")
        if not tok:
            break
    kept.sort(key=lambda r: r[0])
    base = int(t0) * 1000000000
    tr = [((k - base) / 1e9, p, s) for k, p, s in kept if 0 <= k - base < 23400 * 1000000000]
    rec = {"d": d.isoformat(), "raw": raw, "dropped": dropped, "kept": len(tr), "pages": pages,
           "holiday": raw == 0, "last": tr[-1][0] if tr else None,
           "s30": bars_from(tr, N30, 30), "m1": bars_from(tr, N60, 60)}
    os.makedirs(DATA, exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(rec, f, separators=(",", ":"))
    os.replace(tmp, path)
    return d, "%d trades, %d dropped, %d pages" % (raw, dropped, pages)


def fetch(with_today):
    days = []
    d = END
    while d >= WARM_START:
        if d.weekday() < 5 and d not in EARLY:
            days.append(d)
        d -= dt.timedelta(days=1)
    if with_today:
        days.insert(0, TODAY)
    print("%d weekdays to fetch, newest first" % len(days), flush=True)
    t0, done = time.time(), 0
    with cf.ThreadPoolExecutor(4) as ex:
        futs = {ex.submit(fetch_day, x): x for x in days}
        for fu in cf.as_completed(futs):
            done += 1
            try:
                dd, msg = fu.result()
            except Exception as e:  # keep going; a rerun fills the gaps
                dd, msg = futs[fu], "FAILED %r" % (e,)
            print("  %s %s | %d/%d | %.1f min" % (dd, msg, done, len(days), (time.time() - t0) / 60), flush=True)


# ------------------------------------------------------------------ load
def fill(raw):
    """Forward-fill empty slots flat at the previous close. Returns (bars, empty flags) with dict bars."""
    first = next((b for b in raw if b is not None), None)
    prev = first[0] if first else None
    out, emp = [], []
    for b in raw:
        if b is None:
            out.append({"o": prev, "h": prev, "l": prev, "c": prev, "v": 0})
            emp.append(True)
        else:
            out.append({"o": b[0], "h": b[1], "l": b[2], "c": b[3], "v": b[4]})
            emp.append(False)
            prev = b[3]
    return out, emp


def load(first_day, last_day):
    days = []
    for name in sorted(os.listdir(DATA)):
        if not name.endswith(".json"):
            continue
        d = dt.date.fromisoformat(name[:-5])
        if not first_day <= d <= last_day or d in EARLY:
            continue
        with open(os.path.join(DATA, name)) as f:
            rec = json.load(f)
        if rec.get("holiday") or not rec.get("kept") or (rec.get("last") or 0) < 23100:
            continue
        s30, e30 = fill(rec["s30"])
        m1, _e = fill(rec["m1"])
        days.append({"d": d, "s30": s30, "e30": e30, "m1": m1, "kept": rec["kept"], "dropped": rec["dropped"]})
    return days


def five_min(m1):
    out = []
    for k in range(0, N60, 5):
        w = m1[k:k + 5]
        out.append({"c": w[-1]["c"]})
    return out


def prep_f2(days):
    """Continuous EMA50 of 5-minute closes; per day the global index of its first 5-minute bar."""
    closes = []
    for D in days:
        D["off5"] = len(closes)
        closes.extend(b["c"] for b in five_min(D["m1"]))
    ema, e = [], None
    for c in closes:
        e = c if e is None else e + 2.0 / 51 * (c - e)
        ema.append(e)
    for D in days:
        D["ema"] = ema
        pv = vol = 0.0
        vw = []
        for b in D["m1"]:
            pv += (b["h"] + b["l"] + b["c"]) / 3.0 * b["v"]
            vol += b["v"]
            vw.append(pv / vol if vol else b["c"])
        D["vwap"] = vw


def f2_at(D, slot):
    """F2 from the 1-minute bars completed at the start of 30-second slot `slot`."""
    k1 = slot // 2
    if k1 < 1:
        return "NEUTRAL"
    last, vw = D["m1"][k1 - 1]["c"], D["vwap"][k1 - 1]
    k5 = k1 // 5
    i = D["off5"] + k5 - 1
    if i < 6:
        return "NEUTRAL"
    e1, e7 = D["ema"][i], D["ema"][i - 6]
    if last < vw and e1 < e7:
        return "DOWN"
    if last > vw and e1 > e7:
        return "UP"
    return "NEUTRAL"


# ------------------------------------------------------------------ signals and trades
def band(c, i, n):
    w = c[i - n + 1:i + 1]
    m = sum(w) / float(n)
    s = st.pstdev(w)
    return m + 2 * s, m, m - 2 * s


def signals(D, sec, n):
    """[(entry 30-second slot, side, middle band, signal bar low, signal bar high)] in time order."""
    B = D["s30"] if sec == 30 else D["m1"]
    c = [b["c"] for b in B]
    per = sec // 30
    ev = []
    for i in range(n, len(B)):
        e = (i + 1) * per
        if e >= LAST_ENTRY_SLOT:
            break
        u, m, lo = band(c, i, n)
        _, m0, _ = band(c, i - 1, n)
        side = -1 if (c[i] < lo and m < m0) else (1 if (c[i] > u and m > m0) else 0)
        if side:
            ev.append((e, side, m, B[i]["l"], B[i]["h"]))
    return ev


def cents_stop(x, side):
    return math.ceil(x * 100 - 1e-6) / 100 if side > 0 else math.floor(x * 100 + 1e-6) / 100


def manage(D, e, side, P, S, q):
    """Returns (exit slot, exit price, why, best price)."""
    B = D["s30"]
    tk = P + side * TAKE / q
    lock = cents_stop(P + side * LOCK / q, side)
    best, armed = P, False
    for j in range(e, N30):
        b = B[j]
        if j == FLAT_SLOT:
            return j, b["o"], "flat", best
        if j > e:
            if side * (b["o"] - S) <= 0:
                return j, b["o"], "trail" if armed else "stop", best
            if side * (b["o"] - tk) >= 0:
                return j, b["o"], "take", best
        if (side > 0 and b["l"] <= S) or (side < 0 and b["h"] >= S):
            return j, S, "trail" if armed else "stop", best
        if (side > 0 and b["h"] >= tk) or (side < 0 and b["l"] <= tk):
            return j, tk, "take", best
        best = max(best, b["h"]) if side > 0 else min(best, b["l"])
        if not armed and side * (best - P) * q >= ARM:
            armed = True
        if armed:
            tr = best * (1 - side * TRAIL)
            new = cents_stop(max(lock, tr) if side > 0 else min(lock, tr), side)
            if side * (new - S) > 0:
                S = new
    b = B[N30 - 1]
    return N30 - 1, b["c"], "flat", best


def run_day(D, name, gate):
    sec, n, kind = VARIANTS[name]
    B, E = D["s30"], D["e30"]
    out, free = [], -1
    blocked = 0
    for e, side, m, lo, hi in signals(D, sec, n):
        if e <= free:
            continue
        j = e
        while j < LAST_ENTRY_SLOT and E[j]:
            j += 1
        if j >= LAST_ENTRY_SLOT:
            continue
        if gate:
            f2 = f2_at(D, e)
            if (side > 0 and f2 == "DOWN") or (side < 0 and f2 == "UP"):
                blocked += 1
                continue
        P = B[j]["o"]
        lvl = (m - 0.10 if side > 0 else m + 0.10) if kind == "mid" else (lo - 0.02 if side > 0 else hi + 0.02)
        S = max(lvl, P * (1 - CAP)) if side > 0 else min(lvl, P * (1 + CAP))
        S = round(S + 1e-9, 2)
        risk = side * (P - S)
        if risk <= 0.02:
            continue
        q = int(math.floor(RISK / risk + 1e-9))
        if q < 1:
            continue
        w = B[max(0, j - 20):j]
        if not w:
            moved = 0.0
        elif side > 0:
            moved = P - min(b["l"] for b in w)
        else:
            moved = max(b["h"] for b in w) - P
        x_slot, x, why, best = manage(D, j, side, P, S, q)
        pnl = side * (x - P) * q - 2 * COST * q
        out.append({"d": D["d"], "e": j, "side": side, "P": P, "S": S, "q": q, "risk": risk, "x": x, "xs": x_slot,
                    "why": why, "pnl": pnl, "moved": moved, "movedp": moved / P, "mfe": side * (best - P),
                    "pps": side * (x - P)})
        free = x_slot
    return out, blocked


def run_all(days, name, gate):
    tr, blocked = [], 0
    for D in days:
        t, b = run_day(D, name, gate)
        tr.extend(t)
        blocked += b
    return tr, blocked


# ------------------------------------------------------------------ report
def daily(tr, dates):
    per = {d: 0.0 for d in dates}
    for t in tr:
        if t["d"] in per:
            per[t["d"]] += t["pnl"]
    return [per[d] for d in dates]


def max_dd(v):
    peak = cum = dd = 0.0
    for x in v:
        cum += x
        peak = max(peak, cum)
        dd = max(dd, peak - cum)
    return dd


def quarter(d):
    return "%dQ%d" % (d.year, (d.month - 1) // 3 + 1)


def boot(diff, rng):
    n = len(diff)
    if n < BLOCK:
        return float("nan")
    ext = diff + diff[:BLOCK]
    nb = int(math.ceil(n / float(BLOCK)))
    win = 0
    for _ in range(DRAWS):
        s = 0.0
        left = n
        for _b in range(nb):
            a = rng.randrange(n)
            k = min(BLOCK, left)
            s += sum(ext[a:a + k])
            left -= k
        win += s > 0
    return win / float(DRAWS)


def hhmmss(slot):
    s = 9 * 3600 + 30 * 60 + 30 * slot
    return "%02d:%02d:%02d" % (s // 3600, s // 60 % 60, s % 60)


def summary(name, tr, dates, blocked):
    v = daily(tr, dates)
    wins = [t["pnl"] for t in tr if t["pnl"] > 0]
    loss = [t["pnl"] for t in tr if t["pnl"] <= 0]
    n = len(tr)
    mean = lambda xs: sum(xs) / len(xs) if xs else float("nan")
    hows = {}
    for t in tr:
        hows[t["why"]] = hows.get(t["why"], 0) + 1
    qs = {}
    for d, x in zip(dates, v):
        qs[quarter(d)] = qs.get(quarter(d), 0.0) + x
    print("\n---- %s" % name)
    print("  total $ %+.0f | trades %d | win %.1f%% | avg win $ %+.1f | avg loss $ %+.1f | max DD $ %.0f | trades/day %.2f"
          % (sum(v), n, 100.0 * len(wins) / n if n else float("nan"), mean(wins), mean(loss), max_dd(v),
             n / float(len(dates))))
    print("  by quarter: " + " | ".join("%s %+.0f" % kv for kv in sorted(qs.items())))
    print("  moved from 10-min extreme before entry: avg %.3f pts (%.3f%%) | avg risk/share %.3f | avg shares %.0f"
          % (mean([t["moved"] for t in tr]), 100 * mean([t["movedp"] for t in tr]), mean([t["risk"] for t in tr]),
             mean([t["q"] for t in tr])))
    print("  avg best open move (MFE) %.3f pts | avg result %+.3f pts/share before costs | avg hold %.1f min"
          % (mean([t["mfe"] for t in tr]), mean([t["pps"] for t in tr]),
             mean([(t["xs"] - t["e"]) / 2.0 for t in tr])))
    print("  exits: " + ", ".join("%s %d" % kv for kv in sorted(hows.items()))
          + ("" if blocked is None else " | signal bars blocked by F2 while flat: %d" % blocked))
    return v


def compare(name, v, base_name, base, dates, rng):
    diff = [a - b for a, b in zip(v, base)]
    ahead = sum(1 for x in diff if x > 0)
    behind = sum(1 for x in diff if x < 0)
    p = boot(diff, rng)
    print("  %-12s vs %-10s diff $ %+7.0f | days ahead %3d behind %3d | P(beats) %.3f"
          % (name, base_name, sum(diff), ahead, behind, p))


def show_today(T):
    print("\n==== 2026-12-15 (today, not in the totals)")
    print("  " + LIVE_TODAY)
    for name in VARIANTS:
        for gate in (False, True):
            nm = name + ("-F2" if gate else "")
            tr, blocked = run_day(T, name, gate)
            tot = sum(t["pnl"] for t in tr)
            print("  %-12s trades %d, $ %+.0f%s" % (nm, len(tr), tot, ", F2 blocked %d" % blocked if gate else ""))
            for t in tr:
                print("    %s %-5s fill %.2f stop %.2f risk %.2f x %d | moved before %.2f | out %s %.2f %s | $ %+.0f"
                      % (hhmmss(t["e"]), "long" if t["side"] > 0 else "short", t["P"], t["S"], t["risk"], t["q"],
                         t["moved"], hhmmss(t["xs"]), t["x"], t["why"], t["pnl"]))


def main():
    six = "--six" in sys.argv
    warm, start = (SIX_WARM, SIX_START) if six else (WARM_START, START)
    days = load(warm, TODAY)
    prep_f2(days)
    sample = [D for D in days if start <= D["d"] <= END]
    dates = [D["d"] for D in sample]
    today = next((D for D in days if D["d"] == TODAY), None)
    print("Batch 118: JB-1 on 30-second vs 1-minute bars (QQQ, bars built from SIP trades)")
    print("sample: %s to %s, %d sessions (%s); EMA warm-up sessions before it: %d"
          % (dates[0], dates[-1], len(dates), "SIX-MONTH FALLBACK" if six else "12 months",
             sum(1 for D in days if D["d"] < start)))
    print("kept trades %d, dropped by condition %d; empty 30-second slots %d of %d"
          % (sum(D["kept"] for D in sample), sum(D["dropped"] for D in sample),
             sum(sum(D["e30"]) for D in sample), N30 * len(sample)))
    wide = sum(1 for D in sample for b in D["s30"] if b["l"] > 0 and b["h"] / b["l"] - 1 > 0.003)
    print("data check: 30-second bars with a high-low range over 0.3%%: %d" % wide)
    res = {}
    for name in VARIANTS:
        for gate in (False, True):
            nm = name + ("-F2" if gate else "")
            tr, blocked = run_all(sample, name, gate)
            res[nm] = summary(nm, tr, dates, blocked if gate else None)
    print("\n==== paired day by day (circular block bootstrap, %d-day blocks, %d draws, seed %d)" % (BLOCK, DRAWS, SEED))
    rng = random.Random(SEED)
    for nm in res:
        if nm != "M1-20":
            compare(nm, res[nm], "M1-20", res["M1-20"], dates, rng)
    for name in VARIANTS:
        if name != "M1-20":
            compare(name + "-F2", res[name + "-F2"], "M1-20-F2", res["M1-20-F2"], dates, rng)
    if today is not None:
        show_today(today)
    else:
        print("\n2026-12-15 not downloaded at run time.")


if __name__ == "__main__":
    if "--fetch" in sys.argv:
        fetch("--today" in sys.argv)
    else:
        main()
