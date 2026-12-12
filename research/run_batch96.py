"""Batch 96: options walls and dealer gamma on QQQ, 2026 (card research/cards/opt-walls-v1.json, commits ed58862
and 9fddcd9, written before any options data was downloaded).

Jose, 12 Dec 2026: "Backtest it first. Backtesting now since 2026." Research only; nothing here changes a card.

Steps
  0  Data check: do expired QQQ contracts on Alpaca keep open_interest with a date before expiry?
     If not, stop (a real open interest backtest is not possible with our data).
  1  Download, per 2026 session d, the QQQ contracts expiring on d with strikes within 3% of the prior close
     (open interest dated before d), and their prior-session daily option bars (for implied volatility).
  2  OW-P / OW-C wall trades on QQQ 1-minute bars, with 20 random-level controls.
  3  PIN check (15:55 price vs the largest open interest strike, against random strikes).
  4  OW-G0: Card 2 (F1) on negative same-day gamma days vs all days (control F4 for information).
     OW-G (30-day gamma) needs open interest history per day; reported as not possible if step 0 shows
     only one open interest figure per contract.

Usage: python3 -I research/run_batch96.py [--step0]
Cache: scratchpad/ow/ (downloads). Output: trader/research/batch96_out.txt (outside git).
"""
import datetime as dt
import json
import math
import os
import random
import statistics as st
import sys
import time
import urllib.parse
import urllib.request

SCRATCH = "/tmp/claude-0/-home-user-day-trader-skill/05541b74-e0c0-560d-8eac-ecdef0010b25/scratchpad"
os.environ.setdefault("RESEARCH_DATA", os.path.join(SCRATCH, "nas"))
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(REPO, "trader-desk"))
sys.path.insert(0, HERE)

CACHE = os.path.join(SCRATCH, "ow")
TRADE = "https://paper-api.alpaca.markets/v2"
DATA = "https://data.alpaca.markets"
HDR = {"APCA-API-KEY-ID": os.environ.get("APCA_API_KEY_ID", "placeholder"),
       "APCA-API-SECRET-KEY": os.environ.get("APCA_API_SECRET_KEY", "placeholder")}
START = dt.date.fromisoformat(os.environ.get("B96_START", "2026-01-02"))
END = dt.date(2026, 12, 11)
SPLIT = dt.date(2026, 1, 1) if START < dt.date(2026, 1, 1) else None


def first(d):
    """First period: P1 (before 2026) when the sample starts earlier, else Jan-Jun."""
    return d < SPLIT if SPLIT else d.month <= 6
EQ = 100000.0
WIN = 0.03
SEEDS = 20


def get(url, tries=5):
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers=HDR)
            return json.load(urllib.request.urlopen(req, timeout=60))
        except Exception as e:  # noqa: BLE001
            if k == tries - 1:
                raise
            time.sleep(3 * (k + 1))
            last = e  # noqa: F841


def contracts(exp, lo, hi):
    """All QQQ contracts expiring on exp with strikes in [lo, hi]. Tries status inactive, then active."""
    out = []
    for status in ("inactive", "active"):
        tok = None
        while True:
            q = {"underlying_symbols": "QQQ", "expiration_date": exp.isoformat(), "status": status,
                 "strike_price_gte": "%.2f" % lo, "strike_price_lte": "%.2f" % hi, "limit": 10000}
            if tok:
                q["page_token"] = tok
            js = get(TRADE + "/options/contracts?" + urllib.parse.urlencode(q))
            out += js.get("option_contracts") or []
            tok = js.get("next_page_token")
            if not tok:
                break
        if out:
            break
    return out


def option_bars(symbols, day):
    out = {}
    for i in range(0, len(symbols), 100):
        tok = None
        while True:
            q = {"symbols": ",".join(symbols[i:i + 100]), "timeframe": "1Day", "start": day.isoformat(),
                 "end": day.isoformat(), "limit": 10000}
            if tok:
                q["page_token"] = tok
            js = get(DATA + "/v1beta1/options/bars?" + urllib.parse.urlencode(q))
            for s, bs in (js.get("bars") or {}).items():
                if bs:
                    out[s] = bs[-1]
            tok = js.get("next_page_token")
            if not tok:
                break
    return out


def sessions():
    rows = json.load(open(os.path.join(os.environ["RESEARCH_DATA"], "qqq", "QQQ-daily.json")))
    return [(dt.date.fromisoformat(r[0]), r[4]) for r in rows]


def step0():
    print("STEP 0: open interest on expired QQQ contracts (Alpaca /v2/options/contracts)")
    ok = 0
    for exp in (dt.date(2026, 1, 16), dt.date(2026, 3, 13), dt.date(2026, 6, 18), dt.date(2026, 9, 9),
                dt.date(2026, 12, 4)):
        cs = contracts(exp, 0, 100000)
        withoi = [c for c in cs if c.get("open_interest") not in (None, "", "0")]
        dates = sorted({c.get("open_interest_date") for c in withoi if c.get("open_interest_date")})
        print("  expiry %s: %d contracts, %d with open interest; open_interest_date values %s" % (
            exp, len(cs), len(withoi), dates[:5]))
        for c in withoi[:2]:
            print("    e.g. %s %s %s OI %s dated %s, close %s dated %s" % (
                c["symbol"], c["type"], c["strike_price"], c.get("open_interest"), c.get("open_interest_date"),
                c.get("close_price"), c.get("close_price_date")))
        if withoi and all(d and dt.date.fromisoformat(d) < exp for d in dates):
            ok += 1
    print("  usable expiries: %d of 5" % ok)
    return ok >= 4


def download():
    os.makedirs(CACHE, exist_ok=True)
    S = sessions()
    for i in range(1, len(S)):
        d, (pd, pc) = S[i][0], S[i - 1]
        if d < START or d > END:
            continue
        f = os.path.join(CACHE, "%s.json" % d)
        if os.path.exists(f):
            continue
        cs = contracts(d, pc * (1 - WIN), pc * (1 + WIN))
        bars = option_bars([c["symbol"] for c in cs], pd) if cs else {}
        json.dump({"prev": pd.isoformat(), "pc": pc, "contracts": cs, "bars": bars}, open(f, "w"))
        print("  %s: %d contracts, %d prior bars" % (d, len(cs), len(bars)))
        sys.stdout.flush()


def load_chain(d):
    f = os.path.join(CACHE, "%s.json" % d)
    if not os.path.exists(f):
        return None
    js = json.load(open(f))
    rows = []
    for c in js["contracts"]:
        oi, od = c.get("open_interest"), c.get("open_interest_date")
        if oi in (None, "") or not od or dt.date.fromisoformat(od) >= d:
            continue
        b = js["bars"].get(c["symbol"])
        rows.append({"k": float(c["strike_price"]), "cp": c["type"], "oi": float(oi),
                     "px": b["c"] if b else None})
    return {"prev": dt.date.fromisoformat(js["prev"]), "pc": js["pc"], "rows": rows}


# ---------------------------------------------------------------- QQQ minute bars

def minute_days():
    import run_batch88 as b88
    days = b88.load()
    return days


# ---------------------------------------------------------------- wall trades

def costs(sh, cents):
    return sh * (0.0035 * 2 + cents * 2)


def walls(chain, op):
    puts, calls = {}, {}
    for r in chain["rows"]:
        (puts if r["cp"] == "put" else calls)[r["k"]] = (puts if r["cp"] == "put" else calls).get(r["k"], 0) + r["oi"]
    pk = [k for k in puts if k <= op and puts[k] > 0]
    ck = [k for k in calls if k >= op and calls[k] > 0]
    if not pk or not ck:
        return None
    return (max(pk, key=lambda k: (puts[k], k)), max(ck, key=lambda k: (calls[k], -k)), pk, ck)


def run_wall(bars, side, pw, cw, cents=0.01):
    """bars: list of dicts with m, o, h, l, c. Returns dollars or None (no trade)."""
    tgt = (pw + cw) / 2.0
    for i, x in enumerate(bars):
        if x["m"] < 600 or x["m"] > 900 or i + 1 >= len(bars):
            continue
        if side > 0:
            sig = x["l"] <= pw * 1.0002 and x["c"] > pw
        else:
            sig = x["h"] >= cw * 0.9998 and x["c"] < cw
        if not sig:
            continue
        e = bars[i + 1]["o"]
        if (side > 0 and e >= tgt) or (side < 0 and e <= tgt):
            continue
        stop = pw * (1 - 0.0015) if side > 0 else cw * (1 + 0.0015)
        ex = None
        for y in bars[i + 1:]:
            if y["m"] >= 955:
                ex = y["o"]
                break
            if side > 0:
                if y["l"] <= stop:
                    ex = min(y["o"], stop)
                    break
                if y["h"] >= tgt:
                    ex = max(y["o"], tgt) if y["o"] > tgt else tgt
                    break
            else:
                if y["h"] >= stop:
                    ex = max(y["o"], stop)
                    break
                if y["l"] <= tgt:
                    ex = min(y["o"], tgt) if y["o"] < tgt else tgt
                    break
        if ex is None:
            ex = bars[-1]["c"]
        sh = int(EQ // e)
        return side * (ex - e) * sh - costs(sh, cents)
    return None


def tstat(xs):
    n = len(xs)
    if n < 2:
        return 0.0
    sd = st.stdev(xs)
    return (sum(xs) / n) / (sd / math.sqrt(n)) if sd else 0.0


def summ(lbl, daily, trades):
    h1 = [v for d, v in daily if first(d)]
    h2 = [v for d, v in daily if not first(d)]
    wins = sum(1 for v in trades if v > 0)
    print("  %-28s trades %4d win %5.1f%% total $%+9.0f avg/trade $%+7.2f | t(daily) %+5.2f | H1 $%+8.0f H2 $%+8.0f"
          % (lbl, len(trades), 100.0 * wins / len(trades) if trades else 0, sum(trades),
             sum(trades) / len(trades) if trades else 0, tstat([v for _, v in daily]), sum(h1), sum(h2)))
    return sum(trades), tstat([v for _, v in daily]), sum(h1), sum(h2)


# ---------------------------------------------------------------- gamma

def ncdf(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def bs(S, K, T, v, cp, r=0.04):
    d1 = (math.log(S / K) + (r + v * v / 2) * T) / (v * math.sqrt(T))
    d2 = d1 - v * math.sqrt(T)
    if cp == "call":
        return S * ncdf(d1) - K * math.exp(-r * T) * ncdf(d2)
    return K * math.exp(-r * T) * ncdf(-d2) - S * ncdf(-d1)


def iv(px, S, K, T, cp):
    intr = max(0.0, S - K) if cp == "call" else max(0.0, K - S)
    if px is None or px <= intr + 1e-4:
        return None
    lo, hi = 0.01, 5.0
    if bs(S, K, T, hi, cp) < px:
        return None
    for _ in range(80):
        mid = (lo + hi) / 2
        if bs(S, K, T, mid, cp) > px:
            hi = mid
        else:
            lo = mid
    return (lo + hi) / 2


def gamma(S, K, T, v, r=0.04):
    d1 = (math.log(S / K) + (r + v * v / 2) * T) / (v * math.sqrt(T))
    return math.exp(-d1 * d1 / 2) / math.sqrt(2 * math.pi) / (S * v * math.sqrt(T))


def same_day_gex(d, chain):
    S = chain["pc"]
    cal = (d - chain["prev"]).days
    T = 1.0 / 252 if cal <= 1 else cal / 365.0
    tot, used = 0.0, 0
    for r in chain["rows"]:
        v = iv(r["px"], S, r["k"], T, r["cp"])
        if v is None:
            continue
        g = gamma(S, r["k"], T, v)
        tot += (1 if r["cp"] == "call" else -1) * r["oi"] * g * 100 * S * S * 0.01
        used += 1
    return tot, used


# ---------------------------------------------------------------- Card 2 trades (desk route, 2026)

def card_trades(days):
    import desk_core as core  # noqa: F401
    import desk_data as ddata
    import desk_index as di
    import run_batch95 as b95
    rows = json.load(open(os.path.join(os.environ["RESEARCH_DATA"], "qqq", "QQQ-daily.json")))
    daily = ddata.with_dividends({r[0]: {"o": r[1], "h": r[2], "l": r[3], "c": r[4], "adj_c": r[6]} for r in rows})
    last = dt.date.fromisoformat(max(daily))
    dl = [d for d in sorted(days) if START - dt.timedelta(days=120) <= d <= last]
    series = di.Series(dl, lambda d: days[d], daily)
    series.others = {}
    cards = {k: b95.core.read_json(os.path.join(REPO, "trader-desk", v)) for k, v in
             (("card2", "index_cards/i2-noise-band-qqq.json"),
              ("control", "index_cards/i2c-noise-band-qqq-control.json"))}
    book = di.book_cfg({})
    T = {k: [] for k in cards}
    history = []
    for i, day in enumerate(series.days):
        bars = di.session_bars(series.minute_bars_for(day), day)
        if len(bars) < (150 if di.is_early_close(day) else 300):
            continue
        day, prev_close, div, daily_prev = series.context(i, history)
        for cid, c in cards.items():
            res = di.day_result(c, day, bars, history, prev_close, div, daily_prev, book, EQ)
            for t in res["trades"]:
                if day >= START:
                    T[cid].append((day, t["entry_t"], t["side"], t["ret"] * EQ))
        history.append(di.moves(bars))
        history = history[-30:]
    trend = b95.Trend(days)
    k2 = [r for r in T["card2"] if b95.kept(trend.get(r[0], r[1])[0], r[2])]
    kc = [r for r in T["control"] if b95.kept(trend.get(r[0], r[1])[3], r[2])]
    return k2, kc


def gate_split(lbl, rows, neg):
    def avg(xs):
        return sum(xs) / len(xs) if xs else 0.0
    allh1 = [r[3] for r in rows if first(r[0])]
    allh2 = [r[3] for r in rows if not first(r[0])]
    keep = [r for r in rows if neg.get(r[0]) is True]
    drop = [r for r in rows if neg.get(r[0]) is False]
    unk = [r for r in rows if r[0] not in neg]
    kh1 = [r[3] for r in keep if first(r[0])]
    kh2 = [r[3] for r in keep if not first(r[0])]
    print("  %s: all %d trades avg $%+.2f t %+.2f | neg-gamma kept %d avg $%+.2f t %+.2f | pos-gamma dropped %d "
          "net $%+.0f avg $%+.2f | no gamma data %d" % (
              lbl, len(rows), avg([r[3] for r in rows]), tstat([r[3] for r in rows]), len(keep),
              avg([r[3] for r in keep]), tstat([r[3] for r in keep]), len(drop), sum(r[3] for r in drop),
              avg([r[3] for r in drop]), len(unk)))
    ok = kh1 and kh2 and avg(kh1) > avg(allh1) and avg(kh2) > avg(allh2) and drop and sum(r[3] for r in drop) < 0
    print("    gate: H1 avg kept %+.2f vs all %+.2f, H2 kept %+.2f vs all %+.2f, dropped net $%+.0f -> %s" % (
        avg(kh1), avg(allh1), avg(kh2), avg(allh2), sum(r[3] for r in drop), "PASS" if ok else "FAIL"))


def main():
    if not step0():
        print("\nSTOP: Alpaca does not keep usable open interest for expired QQQ contracts. A real open interest"
              " backtest is not possible with our data (card data_check_first).")
        return
    if "--step0" in sys.argv:
        return
    print("\nSTEP 1: download (cache %s)" % CACHE)
    download()
    days = minute_days()
    chains = {}
    for d in sorted(days):
        if START <= d <= END:
            c = load_chain(d)
            if c and c["rows"]:
                chains[d] = c
    sample = sorted(chains)
    print("\nSample: %d sessions with minute bars and an expiring chain, %s..%s" % (len(sample), sample[0], sample[-1]))
    print("OW-G (30-day gamma): not possible with our data; Alpaca keeps one open interest figure per contract,"
          " dated just before its expiry, so the open interest of longer-dated contracts on each past day is unknown.")

    print("\nSTEP 2: OW-P (put-wall bounce, long) and OW-C (call-wall rejection, short); 1x $100,000; costs"
          " $0.0035/sh + slippage each side")
    res = {}
    for cents in (0.01, 0.02):
        for side, name in ((1, "OW-P"), (-1, "OW-C")):
            daily, trades, wl = [], [], []
            for d in sample:
                b = days[d]
                op = b[0]["o"]
                w = walls(chains[d], op)
                if not w:
                    daily.append((d, 0.0))
                    continue
                v = run_wall(b, side, w[0], w[1], cents)
                daily.append((d, (v or 0.0) / EQ))
                if v is not None:
                    trades.append(v)
                    wl.append((d, v))
            res[(name, cents)] = (daily, trades, wl)
            summ("%s @%.0fc" % (name, cents * 100), [(d, v * EQ) for d, v in daily], trades)
    print("\n  random-level controls (20 seeds, same rules, levels = random strikes in the window), 1 cent:")
    for side, name in ((1, "OW-P"), (-1, "OW-C")):
        tots, ts = [], []
        for s in range(SEEDS):
            rnd = random.Random("b96-%s-%d" % (name, s))
            daily, trades = [], []
            for d in sample:
                b = days[d]
                w = walls(chains[d], b[0]["o"])
                if not w:
                    daily.append(0.0)
                    continue
                v = run_wall(b, side, rnd.choice(w[2]), rnd.choice(w[3]), 0.01)
                daily.append((v or 0.0) / EQ)
                if v is not None:
                    trades.append(v)
            tots.append(sum(trades))
            ts.append(tstat(daily))
        real_daily, real_tr, _ = res[(name, 0.01)]
        rt = tstat([v for _, v in real_daily])
        h1 = sum(v for d, v in real_daily if first(d))
        h2 = sum(v for d, v in real_daily if not first(d))
        ok = rt >= 3 and h1 > 0 and h2 > 0 and sum(real_tr) > st.mean(tots) and rt > st.mean(ts)
        print("  %s random: mean total $%+.0f mean t %+.2f | real total $%+.0f t %+.2f | gate %s" % (
            name, st.mean(tots), st.mean(ts), sum(real_tr), rt, "PASS" if ok else "FAIL"))

    print("\nSTEP 3: PIN check (15:55 price vs the largest total open interest strike expiring that day)")
    real, rnd_m, diffs = [], [], []
    for d in sample:
        b = days[d]
        p = next((x["o"] for x in b if x["m"] == 955), None)
        if p is None:
            continue
        tot = {}
        for r in chains[d]["rows"]:
            tot[r["k"]] = tot.get(r["k"], 0) + r["oi"]
        ks = [k for k in tot if tot[k] > 0]
        if not ks:
            continue
        kmax = max(ks, key=lambda k: tot[k])
        dr = abs(p - kmax) / p
        rr = st.mean(abs(p - random.Random("pin-%s-%d" % (d, s)).choice(ks)) / p for s in range(SEEDS))
        real.append(dr)
        rnd_m.append(rr)
        diffs.append(rr - dr)
    print("  days %d: mean distance to max-OI strike %.3f%%, to a random strike %.3f%%, paired t %+.2f"
          " (positive = price ends closer to the big strike)" % (
              len(real), 100 * st.mean(real), 100 * st.mean(rnd_m), tstat(diffs)))
    print("  but strikes near the price are also near by chance; same check vs the strike nearest the 15:00 price:")
    near = []
    for d in sample:
        b = days[d]
        p = next((x["o"] for x in b if x["m"] == 955), None)
        p3 = next((x["o"] for x in b if x["m"] == 900), None)
        if p is None or p3 is None:
            continue
        tot = {}
        for r in chains[d]["rows"]:
            tot[r["k"]] = tot.get(r["k"], 0) + r["oi"]
        ks = [k for k in tot if tot[k] > 0]
        if not ks:
            continue
        kmax = max(ks, key=lambda k: tot[k])
        kn = min(ks, key=lambda k: abs(k - p3))
        near.append((abs(p - kn) - abs(p - kmax)) / p)
    print("  days %d: mean (distance to strike nearest 15:00 price - distance to max-OI strike) %.3f%%, t %+.2f" % (
        len(near), 100 * st.mean(near), tstat(near)))

    print("\nSTEP 4: OW-G0 same-day gamma filter")
    neg, used = {}, []
    for d in sample:
        g, n = same_day_gex(d, chains[d])
        if n >= 10:
            neg[d] = g < 0
            used.append(n)
    print("  gamma computed on %d days (median %d contracts priced); negative-gamma days %d, positive %d" % (
        len(neg), int(st.median(used)) if used else 0, sum(1 for v in neg.values() if v),
        sum(1 for v in neg.values() if not v)))
    k2, kc = card_trades(days)
    gate_split("Card 2 (F1)", k2, neg)
    gate_split("control (F4), information", kc, neg)
    for name in ("OW-P", "OW-C"):
        _, _, wl = res[(name, 0.01)]
        a = [v for d, v in wl if neg.get(d) is True]
        b = [v for d, v in wl if neg.get(d) is False]
        print("  %s by gamma (information): neg %d trades $%+.0f, pos %d trades $%+.0f" % (
            name, len(a), sum(a), len(b), sum(b)))


if __name__ == "__main__":
    main()
