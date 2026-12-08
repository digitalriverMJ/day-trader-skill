"""Strategy batch 59: crypto-weekend signals for QQQ (scout run 17, S17-2 and S17-3). Research only.
Asked by Jose, 8 Dec 2026 (backtests only), under his standing instruction to keep testing.
RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN OF THIS BATCH. Two ideas, two gated lines.

Sources (Reported, snippets only): S17-2 Mourey, Shahrour and Soiman, Finance Research Letters 2025
(weekend Bitcoin moves carry into Monday stocks); S17-3 arXiv 2610.35702, 2026 (weekend crypto
volatility and Monday equity moves). The rules are our Judgment.

Data: Bitcoin BTC/USD hourly bars from Alpaca (crypto data API), 2021-01-01 to 2026-12-02 (Alpaca's
history starts there, so this batch covers about 6 years, not 10); QQQ and SPY 1-minute SIP bars.
Test days: from 2021-01-04. "Gap session" = a session whose previous session is 3 or more calendar
days earlier (Mondays, and the day after a long weekend). Early-close days: no trade.
BTC price at a New York time T = the close of the hourly bar that ends at T (if missing, the closest
earlier hourly close within 3 hours; else no trade). Weekend = previous session 16:00 to 09:00 today.

CW  (S17-2) On a gap session, w = BTC(09:00 today) / BTC(16:00 previous session) - 1. If w < 0, sell
    QQQ short at the open of the 09:31 minute, cover at the close of the 15:54 minute. 1x, no stop.
    Controls: CWall = short on every gap session; CWx = short only when w > 0 (flipped).
    Information: only w in the bottom third (cut-off from 2021-2022 weekends).
CV  (S17-3) Card 2 (index_engine conventions, 1x) on gap sessions only when v = the standard
    deviation of the weekend's hourly BTC log returns is above the median v of the previous 52 gap
    sessions (at least 20 needed). Controls: CVlow = the same on gap sessions with v at or below that
    median; plain = Card 2 on every gap session.
Costs $0.0035 a share + 1 cent each side (also 2 cents).
Gates, written before the run (full period = 2021-01-04 to 2026-12-02):
 G1  t >= 3 over the full period at 1 cent (daily account returns, every day counted).
 G2  2023-2026 positive with t >= 2.
 G3  beats its control on total return and t (CW vs CWall; CV vs CVlow, and t above plain); positive
     at 2 cents.
 G4  the SPY travel line positive at 1 cent.
 G6  positive at 2x commission + 2 cents; break-even slippage reported.
 G5  (only if the others pass) the shuffle test, on a weekend or overnight.
Decision rules: D1 passing: PROPOSED to Jose. D2 positive at 1 cent but missing a gate: near miss.
D3 not positive, or not above its control: failed, kept with its cause.
Judgment notes written now: about 300 gap sessions, half of them signalled, so G1 is a high bar; the
paper reports the effect mostly after 2024 for S17-3, which leaves few weekends.
"""
import datetime
import json
import math
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as cm  # noqa: E402
import cost_stress as cs  # noqa: E402
import index_engine as ie  # noqa: E402
import run_batch47 as b47  # noqa: E402
import run_batch48 as b48  # noqa: E402

START = datetime.date(2021, 1, 4)


def btc_closes():
    rows = json.load(open(os.path.join(ie.ROOT, "crypto", "BTCUSD-1h.json")))
    out = {}
    for t, _o, _h, _l, c in rows:
        ts = int(datetime.datetime.strptime(t[:19], "%Y-%m-%dT%H:%M:%S").replace(
            tzinfo=datetime.timezone.utc).timestamp())
        out[ts + 3600] = c          # keyed by the time the hour ENDS
    return out


def btc_at(bc, ts):
    for k in range(4):
        v = bc.get(ts - 3600 * k)
        if v is not None:
            return v
    return None


def weekend(bc, prev_d, d):
    a, b = cm.ts_at(prev_d, "16:00"), cm.ts_at(d, "09:00")
    pa, pb = btc_at(bc, a), btc_at(bc, b)
    if pa is None or pb is None:
        return None
    path = [bc[t] for t in range(a, b + 1, 3600) if t in bc]
    lr = [math.log(path[i] / path[i - 1]) for i in range(1, len(path))]
    return pb / pa - 1, (statistics.pstdev(lr) if len(lr) > 5 else None)


def gap_info(days, bc):
    info = {}
    for i in range(1, len(days)):
        d, pd = days[i][0], days[i - 1][0]
        if d < START or (d - pd).days < 3 or d in cm.EARLY:
            continue
        w = weekend(bc, pd, d)
        if w:
            info[d] = w
    return info


def cw(days, info, want):
    res = {}
    for d, bars in days:
        if d not in info:
            continue
        w = info[d][0]
        if not want(w):
            continue
        e = [b for b in bars if b[0] == cm.ts_at(d, "09:31")]
        x = [b for b in bars if b[0] == cm.ts_at(d, "15:54")]
        if e and x:
            res[d] = [(e[0][1], x[0][4], -1.0)]
    return res


def vol_split(info):
    hi, lo, hist = set(), set(), []
    for d in sorted(info):
        v = info[d][1]
        if v is None:
            continue
        if len(hist) >= 20:
            med = statistics.median(hist[-52:])
            (hi if v > med else lo).add(d)
        hist.append(v)
    return hi, lo


def main():
    bc = btc_closes()
    L, R = {}, {}
    for sym in ("QQQ", "SPY"):
        days, prev = ie.load(sym)
        days = [(d, b) for d, b in days if d >= START - datetime.timedelta(days=40)]
        alld = [d for d, _ in days if d >= START]
        info = gap_info(days, bc)
        hi, lo = vol_split(info)
        c2 = b48.card2_flow(days, prev, {}, None)
        print("\n==== %s 1-minute, %s to %s, %d days; %d gap sessions with BTC data; %d high-vol, %d low-vol"
              % (sym, alld[0], alld[-1], len(alld), len(info), len(hi), len(lo)))
        r_cw = cw(days, info, lambda w: w < 0)
        r_cv = {d: v for d, v in c2.items() if d in hi}
        L["CW", sym] = b47.show_1x("CW short after a down BTC weekend", r_cw, alld)
        L["CV", sym] = b47.show_1x("CV Card 2 on high BTC-vol weekends", r_cv, alld)
        if sym == "QQQ":
            R["CW"], R["CV"] = r_cw, r_cv
            L["CWall"] = b47.show_1x("  control CWall: short every gap session", cw(days, info, lambda w: True), alld)
            L["CWx"] = b47.show_1x("  control CWx: short after an up BTC weekend", cw(days, info, lambda w: w > 0), alld)
            early = sorted(v[0] for d, v in info.items() if d.year <= 2022)
            cut = early[len(early) // 3]
            b47.show_1x("  info CW bottom third only (cut-off %.2f%%)" % (100 * cut), cw(days, info, lambda w: w <= cut), alld)
            L["CVlow"] = b47.show_1x("  control CVlow: Card 2, low BTC-vol weekends", {d: v for d, v in c2.items() if d in lo}, alld)
            L["CVplain"] = b47.show_1x("  plain: Card 2 on every gap session", {d: v for d, v in c2.items() if d in info}, alld)
    print("\n==== G6 cost stress (QQQ)")
    g6w = cs.g6("CW", R["CW"])
    g6v = cs.g6("CV", R["CV"])
    print("\n==== gates")
    b48.verdict("CW", L["CW", "QQQ"], L["CWall"], L["CW", "SPY"][0.01][0]["total_pct"] > 0, g6w)
    b48.verdict("CV", L["CV", "QQQ"], L["CVlow"], L["CV", "SPY"][0.01][0]["total_pct"] > 0, g6v, plain=L["CVplain"])


if __name__ == "__main__":
    main()
