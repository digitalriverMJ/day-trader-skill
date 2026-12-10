"""Batch 83: order flow from REAL trades (step 2 of batch 48's plan), QQQ, 2 years.
Jose, 10 Dec 2026 (about 23:30 NY on 9 Dec): "Go for it" (to: write and commit the rules for an order-flow
test on 1 to 2 years of QQQ trades, then run it). Research only. RULES WRITTEN AND COMMITTED BEFORE THE
FIRST RUN OF THIS BATCH. One gated line (OF-T); everything else is information. Nothing here changes a
card or a running line.

Why: batch 48 (5 Dec 2026) estimated order flow from 1-minute bars (bulk volume classification) and found
near misses only; its own note says the estimate "largely restates price". This batch uses every
consolidated trade, so the flow is measured, not inferred from the bar's move.

Data
  Sample: 2024-12-02 to 2026-12-02 (the last day in our bar files), regular sessions only. Early-close days
  are skipped. The first 20 sessions only build the thresholds (no trades).
  Trades: Alpaca data API v2 /stocks/{sym}/trades, feed sip, 09:30:00-15:59:59 New York, every page.
  Dropped before anything else: trades carrying any condition code in OFF_PRICE (the batch 81 --clean set:
  average price, derivatively priced, qualified contingent, out of sequence, extended hours, official
  open/close and similar prints that do not update the last sale; batch 81 found they carry stale prices).
  Tick rule (Lee and Ready 1991; trade-only version): each trade in time order is a BUY if its price is
  above the last different price, a SELL if below; at the same price it keeps the previous trade's side;
  the day's first trade(s) before any price change are unsigned and left out.
  Kept per minute: buy shares, sell shares, and the same for trades of 5,000 shares or more ("big").
  Bars: our QQQ / SPY 1-minute SIP bars, grouped into clock-aligned 5-minute bars (09:30-09:34, ...).
  Imbalance of a 5-minute bar: imb = (buy - sell) / (buy + sell) over its five minutes (0 if no volume).
  Thresholds: HI = the 90th percentile and LO = the 10th percentile of imb over every 5-minute bar of the
  previous 20 sessions (no look-ahead). Price-only twin: RHI / RLO = the 90th / 10th percentile of the
  5-minute bar return (close / open - 1) over the same 20 sessions.

OF-T  Order-flow continuation (the line). Signal bars: 5-minute bars starting 09:35 to 14:55 (the
      opening bar is left out: the open auction and overnight orders dominate it).
      LONG when imb >= HI AND close > open AND close >= low + 0.75 x (high - low) (range > 0).
      SHORT when imb <= LO AND close < open AND close <= high - 0.75 x (high - low).
      Entry: the open of the next 1-minute bar (the first minute after the signal bar). Stop: 1 cent beyond
      the signal bar's far end (long: its low - 0.01; short: its high + 0.01), watched every minute.
      Exit: the open of the minute 30 minutes after the entry, or the stop, or the 15:55 open, whichever
      comes first. One position at a time; after an exit the next signal may come from a bar that starts
      at or after the exit minute. Several trades a day are allowed. 1x of $100,000 a trade.
      Costs: $0.0035 a share + 1 cent each side (also 2 cents).

Controls (G3)
  plain   Price only: the same rules with imb replaced by the bar return (LONG when the return >= RHI,
          SHORT when <= RLO; same close-location, entry, stop and exit). OF-T must have the higher t:
          if order flow adds nothing beyond a strong bar, it fails here.
  random  For every OF-T trade: a random entry minute on the same day from 09:40 to 15:00, same side,
          same stop distance in %, same 30-minute hold and 15:55 cut; 20 seeds (b83-0..19), mean.
          OF-T must beat its mean total and mean t.

Gates (written now; G2 adapted to a 2-year sample)
  G1  t >= 3 over the sample at 1 cent (daily account returns, every sample day after the warm-up counted).
  G2  each year apart positive (Y1 = 2024-12-02..2025-11-30, Y2 = 2025-12-01..2026-12-02), and Y2 t >= 2.
  G3  beats random (total and t) and plain (t), positive at 2 cents.
  G4  SPY travel: the same rule on SPY trades and bars, same period, positive at 1 cent.
  G6  positive at 2x commission + 2 cents; break-even slippage reported.
  G5  shuffle only for a D1 line, never in market hours.
  D1 passing all: PROPOSED to Jose as "worth a 10-year run" (two years is too short for a card). D2 positive
  at 1 cent but missing a gate: near miss, recorded. D3 not positive or not above random: failed, kept
  with its cause.

Information only (printed, not gated)
  - the reversal: the same signals traded the OTHER way (the "absorption" reading of order flow);
  - holds of 15 and 60 minutes instead of 30;
  - imbalance alone (no close-location or bar-direction condition);
  - big trades only: imb from trades of 5,000 shares or more (bars with no big trade give no signal and
    are left out of that threshold);
  - divergence: imb >= HI but the bar closes DOWN -> short (mirror long), the footprint traders'
    "buyers absorbed" reading;
  - win rate, mean R after 1 cent costs, exits by kind, trades per day;
  - correlation of imb with the same bar's return (how much flow restates price).

Prior (Judgment): low. Academic work finds order imbalance explains the SAME interval's price change well
(Cont, Kukanov and Stoikov 2014, Reported) and predicts little after costs beyond seconds. The plain
twin is the hard gate.

Usage
  RESEARCH_DATA=<dir> python3 run_batch83.py --fetch QQQ SPY   # download and keep per-minute aggregates
  RESEARCH_DATA=<dir> python3 run_batch83.py                   # run
"""
import bisect
import concurrent.futures as cf
import datetime as dt
import json
import os
import random
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as cm  # noqa: E402
import cost_stress as cs  # noqa: E402
import index_engine as ie  # noqa: E402
import run_batch47 as b47  # noqa: E402
import run_batch64 as b64  # noqa: E402
import run_batch65 as b65  # noqa: E402
import run_batch72 as b72  # noqa: E402

START, END = dt.date(2024, 12, 2), dt.date(2026, 12, 2)
Y2 = dt.date(2025, 12, 1)
OFF_PRICE = set("W47VZUTPCGHMNQR95B")
BIG = 5000
WARM = 20
HOLD = 30
SEEDS = 20
FAR = 1e9
TDIR = os.path.join(ie.ROOT, "trades83")


# ------------------------------------------------------------------ download
def fetch_day(sym, d):
    path = os.path.join(TDIR, sym, d.isoformat() + ".json")
    if os.path.exists(path):
        return d, "cached"
    st = cm.ts_at(d, "09:30"); en = cm.ts_at(d, "16:00")
    s_iso = dt.datetime.utcfromtimestamp(st).strftime("%Y-%m-%dT%H:%M:%SZ")
    e_iso = dt.datetime.utcfromtimestamp(en - 1).strftime("%Y-%m-%dT%H:%M:%SZ")
    tok, mins, last_p, last_side, n, dropped = None, {}, None, 0, 0, 0
    trades = []
    while True:
        q = {"start": s_iso, "end": e_iso, "feed": "sip", "limit": 10000}
        if tok:
            q["page_token"] = tok
        req = urllib.request.Request("https://data.alpaca.markets/v2/stocks/%s/trades?%s" % (sym, urllib.parse.urlencode(q)),
                                     headers={"APCA-API-KEY-ID": os.environ.get("APCA_API_KEY_ID", "placeholder"),
                                              "APCA-API-SECRET-KEY": os.environ.get("APCA_API_SECRET_KEY", "placeholder")})
        for k in range(6):
            try:
                js = json.load(urllib.request.urlopen(req, timeout=60))
                break
            except (urllib.error.URLError, TimeoutError, ConnectionError) as ex:
                if k == 5:
                    raise
                time.sleep(2 ** k + (5 if getattr(ex, "code", 0) == 429 else 0))
        trades.extend(js.get("trades") or [])
        tok = js.get("next_page_token")
        if not tok:
            break
    trades.sort(key=lambda t: t["t"])
    for t in trades:
        if OFF_PRICE & set(t.get("c") or []):
            dropped += 1
            continue
        p, s = t["p"], t["s"]
        if last_p is not None and p != last_p:
            last_side = 1 if p > last_p else -1
        if last_p is None or p != last_p:
            last_p = p
        if not last_side:
            continue
        ts = dt.datetime.fromisoformat(t["t"][:19] + "+00:00").timestamp()
        m = int((ts - st) // 60)
        if not 0 <= m < 390:
            continue
        row = mins.setdefault(m, [0, 0, 0, 0])
        row[0 if last_side > 0 else 1] += s
        if s >= BIG:
            row[2 if last_side > 0 else 3] += s
        n += 1
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    json.dump({"n": n, "dropped": dropped, "raw": len(trades), "m": {str(k): v for k, v in mins.items()}}, open(tmp, "w"))
    os.replace(tmp, path)
    return d, "%d trades, %d dropped" % (len(trades), dropped)


def fetch(syms):
    for sym in syms:
        days, _p = ie.load(sym, 2024, 2026)
        want = [d for d, _b in days if START <= d <= END and d not in cm.EARLY]
        print("%s: %d days to fetch" % (sym, len(want)), flush=True)
        t0, done = time.time(), 0
        with cf.ThreadPoolExecutor(5) as ex:
            for d, msg in ex.map(lambda x: fetch_day(sym, x), want):
                done += 1
                if done % 25 == 0 or done == len(want):
                    print("  %s %s %s | %d/%d | %.0f min" % (sym, d, msg, done, len(want), (time.time() - t0) / 60), flush=True)


# ------------------------------------------------------------------ build
def pct(v, q):
    s = sorted(v)
    return s[min(len(s) - 1, max(0, int(q * (len(s) - 1) + 0.5)))]


def build(sym):
    """[(d, bars1, b5, flow5)] with flow5[k] = (imb, big_imb) for 5-minute bar k."""
    days, _p = ie.load(sym, 2024, 2026)
    out = []
    for d, bars in days:
        if not START <= d <= END or d in cm.EARLY:
            continue
        path = os.path.join(TDIR, sym, d.isoformat() + ".json")
        if not os.path.exists(path):
            continue
        m = {int(k): v for k, v in json.load(open(path))["m"].items()}
        b5 = b64.five_min(bars)
        fl = []
        for k in range(len(b5)):
            a = [m.get(5 * k + i, [0, 0, 0, 0]) for i in range(5)]
            bu, se = sum(x[0] for x in a), sum(x[1] for x in a)
            bb, bs = sum(x[2] for x in a), sum(x[3] for x in a)
            fl.append(((bu - se) / (bu + se) if bu + se else 0.0, (bb - bs) / (bb + bs) if bb + bs else None))
        out.append((d, bars, b5, fl))
    return out


def thresholds(data, key):
    """{d: (lo, hi)} from the previous WARM sessions. key(b5bar, flow) -> value."""
    th, hist = {}, []
    for d, _bars, b5, fl in data:
        if len(hist) >= WARM:
            v = [x for h in hist[-WARM:] for x in h if x is not None]
            th[d] = (pct(v, 0.10), pct(v, 0.90))
        hist.append([key(b, f) for b, f in zip(b5, fl)])
    return th


def ret5(b, _f):
    return b[4] / b[1] - 1 if b[1] else 0.0


def imb5(_b, f):
    return f[0]


def big5(_b, f):
    return f[1] if f[1] is not None else None


# ------------------------------------------------------------------ signals and trades
def side_of(b, val, lo, hi, mode):
    if val is None:
        return 0
    o, h, l, c = b[1], b[2], b[3], b[4]
    rng = h - l
    up = val >= hi
    dn = val <= lo
    if mode == "alone":
        return 1 if up else -1 if dn else 0
    if mode == "div":
        if up and c < o:
            return -1
        if dn and c > o:
            return 1
        return 0
    if rng <= 0:
        return 0
    if up and c > o and c >= l + 0.75 * rng:
        return 1
    if dn and c < o and c <= h - 0.75 * rng:
        return -1
    return 0


def run(data, th, key, mode="line", hold=HOLD, flip=False):
    res, trl = {}, []
    for d, bars, b5, fl in data:
        if d not in th:
            continue
        lo, hi = th[d]
        ts1 = [x[0] for x in bars]
        ek15 = b65.exit_index(bars, d, 1)
        t_first, t_last = cm.ts_at(d, "09:35"), cm.ts_at(d, "14:55")
        free_from = 0
        for k, (b, f) in enumerate(zip(b5, fl)):
            if b[0] < t_first or b[0] > t_last or b[0] < free_from:
                continue
            sg = side_of(b, key(b, f), lo, hi, mode)
            if not sg:
                continue
            if flip:
                sg = -sg
            e = bisect.bisect_left(ts1, b[0] + 300)
            if e >= min(len(bars), ek15):
                continue
            px = bars[e][1]
            stop = (b[3] - 0.01) if sg > 0 else (b[2] + 0.01)
            if (px - stop) * sg <= 0:
                continue
            ek = min(bisect.bisect_left(ts1, bars[e][0] + 60 * hold), ek15)
            x, how, xj = b72.manage(bars, e, sg, px, stop, sg * FAR, ek)
            res.setdefault(d, []).append((px, x, float(sg)))
            trl.append({"d": d, "e": e, "px": px, "x": x, "side": sg, "stop": stop, "how": how, "bars": bars})
            free_from = bars[xj][0] if xj < len(bars) else FAR
    return res, trl


def random_control(trl, alld, hold=HOLD):
    tots, ts = [], []
    for s in range(SEEDS):
        rng = random.Random("b83-%d" % s)
        res = {}
        for t in trl:
            d, bars = t["d"], t["bars"]
            ts1 = [x[0] for x in bars]
            a, z = bisect.bisect_left(ts1, cm.ts_at(d, "09:40")), bisect.bisect_left(ts1, cm.ts_at(d, "15:00"))
            if z <= a:
                continue
            kk = rng.randrange(a, z)
            px = bars[kk][1]
            sd = abs(t["stop"] / t["px"] - 1)
            sg = t["side"]
            stop = px * (1 - sd) if sg > 0 else px * (1 + sd)
            ek = min(bisect.bisect_left(ts1, bars[kk][0] + 60 * hold), b65.exit_index(bars, d, 1))
            res.setdefault(d, []).append((px, b72.manage(bars, kk, sg, px, stop, sg * FAR, ek)[0], float(sg)))
        f = ie.stats([ie.day_return(res.get(d, []), b47.COMM, 0.01) for d in alld], alld)
        tots.append(f.get("total_pct", 0.0)); ts.append(f.get("t", 0.0))
    mt, mtt = sum(tots) / SEEDS, sum(ts) / SEEDS
    print("  %-46s 1 c | mean of %d seeds: total %+7.1f%% t %5.2f" % ("control: random entries, same sides and stops", SEEDS, mt, mtt))
    return mt, mtt


def show(name, res, alld):
    out = {}
    for slip in (0.01, 0.02):
        per = {d: ie.day_return(v, b47.COMM, slip) for d, v in res.items()}
        f = ie.stats([per.get(d, 0.0) for d in alld], alld)
        y1 = [d for d in alld if d < Y2]; y2 = [d for d in alld if d >= Y2]
        s1 = ie.stats([per.get(d, 0.0) for d in y1], y1); s2 = ie.stats([per.get(d, 0.0) for d in y2], y2)
        out[slip] = (f, s1, s2)
        print("  %-46s %d c | trades %5d | total %+7.1f%% t %5.2f maxDD %5.1f%% | Y1 %+6.1f%% t %5.2f | Y2 %+6.1f%% t %5.2f"
              % (name, round(slip * 100), sum(len(v) for v in res.values()), f["total_pct"], f["t"], f["max_dd_pct"],
                 s1["total_pct"], s1["t"], s2["total_pct"], s2["t"]))
    return out


def rinfo(name, trl):
    rs, hows, days = [], {}, set()
    for t in trl:
        risk = abs(t["px"] - t["stop"])
        rs.append(((t["x"] - t["px"]) * t["side"] - 2 * (b47.COMM + 0.01)) / risk)
        hows[t["how"]] = hows.get(t["how"], 0) + 1
        days.add(t["d"])
    if rs:
        print("  info: %-40s win %4.1f%% | mean R after 1 c %+.3f | exits %s | trades/day on trade days %.2f"
              % (name, 100.0 * sum(r > 0 for r in rs) / len(rs), sum(rs) / len(rs),
                 ", ".join("%s %d" % kv for kv in sorted(hows.items())), len(rs) / len(days)))


def corr(data):
    xs, ys = [], []
    for _d, _bars, b5, fl in data:
        for b, f in zip(b5, fl):
            xs.append(f[0]); ys.append(ret5(b, f))
    n = len(xs); mx = sum(xs) / n; my = sum(ys) / n
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    sxx = sum((x - mx) ** 2 for x in xs); syy = sum((y - my) ** 2 for y in ys)
    return sxy / (sxx * syy) ** 0.5, n


def main():
    q = build("QQQ")
    s = build("SPY")
    print("==== QQQ trades %s to %s, %d sessions with trades (first %d build thresholds)" % (q[0][0], q[-1][0], len(q), WARM))
    th_i, th_r, th_b = thresholds(q, imb5), thresholds(q, ret5), thresholds(q, big5)
    alld = [d for d, *_x in q if d in th_i]
    r, c = corr(q)
    print("  info: correlation of imbalance with the same 5-minute bar's return: %.2f over %d bars" % (r, c))
    d0 = alld[0]
    print("  info: thresholds on %s: imbalance LO %.3f HI %.3f | return LO %.4f%% HI %.4f%%"
          % (d0, th_i[d0][0], th_i[d0][1], th_r[d0][0] * 100, th_r[d0][1] * 100))

    print("\n==== OF-T order-flow continuation (gated)")
    res, trl = run(q, th_i, imb5)
    line = show("OF-T order-flow continuation", res, alld)
    rinfo("OF-T", trl)
    pres, ptrl = run(q, th_r, ret5)
    plain = show("  plain: price-only twin (bar return)", pres, alld)
    rinfo("plain", ptrl)
    mt, mtt = random_control(trl, alld)
    sdat = s
    sth = thresholds(sdat, imb5)
    salld = [d for d, *_x in sdat if d in sth]
    sres, _st = run(sdat, sth, imb5)
    sp = show("  SPY travel: same rule", sres, salld)
    g6 = cs.g6("OF-T", res)

    f, s1, s2 = line[0.01]
    g1 = f["t"] >= 3
    g2 = s1["total_pct"] > 0 and s2["total_pct"] > 0 and s2["t"] >= 2
    g3 = f["total_pct"] > mt and f["t"] > mtt and f["t"] > plain[0.01][0]["t"] and line[0.02][0]["total_pct"] > 0
    g4 = sp[0.01][0]["total_pct"] > 0
    if g1 and g2 and g3 and g4 and g6:
        v = "D1 PASS: propose to Jose a 10-year run (G5 shuffle still to run)"
    elif f["total_pct"] <= 0 or f["total_pct"] <= mt:
        v = "D3 FAIL"
    else:
        v = "D2 near miss: recorded, not proposed"
    print("  OF-T: G1 %s | G2 %s | G3 %s | G4 %s | G6 %s -> %s"
          % tuple(["pass" if x else "FAIL" for x in (g1, g2, g3, g4, g6)] + [v]))

    print("\n==== information only")
    for nm, kw in (("reversal (same signals, other way)", {"flip": True}),
                   ("hold 15 minutes", {"hold": 15}),
                   ("hold 60 minutes", {"hold": 60}),
                   ("imbalance alone (no bar conditions)", {"mode": "alone"}),
                   ("divergence (flow up, bar down -> short)", {"mode": "div"})):
        rr, tt = run(q, th_i, imb5, **kw)
        show("info: " + nm, rr, alld)
        rinfo(nm, tt)
    rr, tt = run(q, th_b, big5)
    show("info: big trades only (>= %d shares)" % BIG, rr, alld)
    rinfo("big trades only", tt)
    rr, tt = run(q, th_r, ret5, mode="alone")
    show("info: price-only twin, return alone", rr, alld)


if __name__ == "__main__":
    if "--fetch" in sys.argv:
        fetch([a for a in sys.argv[1:] if not a.startswith("--")] or ["QQQ"])
    else:
        main()
