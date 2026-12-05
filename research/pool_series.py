"""Pool series for batch 40: the already-tested QQQ lines, rebuilt trade by trade.
Research only. Paper only: nothing here trades, and no new trading rule is invented.

Purpose: run_batch40.py combines existing QQQ lines (and their mirror images) into one account. This
module rebuilds each of those lines from its ORIGINAL script, trade by trade, as
    {date: [(entry_price, exit_price, signed_size), ...]}
where signed_size is the fraction of a $100,000 account (+ long, - short), i.e. exactly the tuples
ie.day_return(trades, 0.0035, slip) takes. A line enters build() only if check() reproduces its
printed full-period numbers at $0.0035 a share + 1 cent slippage each side: total within 1.0
percentage point (or 2% relative for large totals) AND t within 0.10.

Pool rule (fixed before any result was looked at):
 1. Every GATED QQQ line of run_batch1.py ... run_batch39.py: a line that the batch's docstring names in
    its gates, sensitivity checks or decision rules (failed lines included). Not in the pool: controls,
    coin flips, "information" lines, "should not work" lines, long-only or short-only splits of a gated
    line, travel lines on SPY, and anything traded on SPY, IWM, DIA or single stocks (a QQQ line whose
    signal reads SPY, IWM, DIA, VIX or stock data is in).
 2. The named QQQ "best documented" members of the near-miss inventory's families 13-22 (F1 z 2, K1, M3,
    M2L, M1 AGG, P5, P4b, Card 42 QQQ, Z3 QQQ, Pat G LONG) and its QQQ single lines (D2 gap and go, L7,
    Card 40, Card 45 long side), even where the original run printed them as information.
 3. The incumbent base lines: card2 (Card 2 noise band, 1x, long and short), card46 (Card 46 base) and
    o1 (O1, batch 23 = batch 24 R0).
 Lines flagged incumbent: card2, card46, o1 and every variant of them (batch 7 P1/P1h/P2, batch 24 R*,
 batch 29 X1/X3, batch 32 P1/T1/T2/S2/S46). If two gated lines of one batch have identical trades, the
 first is kept.

How each line is rebuilt: the original script's own functions are imported (import run_batchNN) and
called with the arguments its main() used; only the glue that sat inside a main() is re-written here
(batch 7 P1/P1h keep the filtered Card 2 trades that card2_filtered() turned into returns; batch 13 W2;
batch 29 X1/X3 drop the per-leg slippage fields, which equal the 1 cent day_return charges). Lines sized
by risk (rc.account: 1% risk, at most 4x) become (entry, exit, side x min(4, 0.01 x entry / |entry -
stop|)); check() confirms the small differences (0.35 minimum commission, the cap on the slipped entry)
do not move the printed numbers. The t is computed the way each original printed it: rq.line (used by
b1.eq_line, rq.run_risk and the batch show() helpers that call them) prints t over TRADED days only,
while batches 29, 32, 34, 35, 37, 38, 39 and the card2 / card46 base runs print ie.stats over every day.
Totals always compound over every day of the line's own period (zero on days without a trade). Daily-bar
lines (batches 26, 27, 28, 30, 37, 39: Yahoo open to close) keep their full printed period, so they carry
trades before 2016; batch 40 only reads the QQQ 1-minute days of qqq_days().

Excluded lines (id, batch, reason):
 Pool-rule exclusions among gated lines:
  E (VIX filter), batch 1; G (calendar filters), batch 2; K3 (trend filter), batch 3; T1/T2 (Card 2 check
    times, weekdays), batch 10; Z1v (VIX split), batch 16; R8 (publication split), batch 24: split-only
    outputs on Cards 2/46/O1, no full-period total or t was printed, so nothing can be matched.
  X2a/X2b (limit entries, no entry slippage) and X4 (market-on-close exit, no slippage), batch 29: a
    different cost model from $0.0035 + 1 cent each side, so not tuple account math at 1 cent.
  I (Card 46 big five), batch 2; T3 (big-five rotation), batch 10; MS13/MS100, batch 35; the stock
    information lines of batches 38 and 39; batches 8, 11, 12, 15, 20, 25, 33, 36: stocks or SPY only.
  N4, batch 7 (post-hoc information); R4, R5, R6, batch 24 (information: not in the pass conditions).
 After check() (rebuilt but not matching, or not rebuildable): none. On the first full check (5 Dec
  2026) all 131 pool lines reproduced their printed 1 cent total and t (to the printed rounding), and
  no two gated lines of one batch had identical trades. b38 MP is checked against the CURRENT
  run_batch38.py (commit 831bfa4 fixed its dividend lookup; the first run printed -38.2% t -3.85, the
  rerun -36.7% t -3.62). If a later check shows MISMATCH, build() leaves that line out; list it here.
"""
import datetime
import importlib
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import index_engine as ie  # noqa: E402
import run_qqq_more as rq  # noqa: E402

COMM = 0.0035
SLIP = 0.01
RISK, LEV = 0.01, 4.0
BIG5 = ("AAPL", "GOOGL", "MSFT", "AMZN", "META")
TEN = ("AAPL", "MSFT", "AMZN", "GOOGL", "META", "INTC", "GILD", "CMCSA", "CSCO", "AMGN")
BASE_IDS = ("card2", "card46", "o1")

_LOADED = {}          # (sym, y0, y1) -> ie.load result, shared by every imported script during build
_CTX = {}             # QQQ days, daily rows, Card 2 signals, K1 trades, shared across builders
_RECORDS = None       # every rebuilt line with its check numbers (computed once per run)
_ERRORS = []          # builders that raised: (builder, error)
_QQQ_DAYS = None
_BUILD_SECONDS = None


# ------------------------------------------------------------ data, loaded once and reused

def _cached_load(orig):
    def load(sym="QQQ", y0=2016, y1=2026):
        key = (sym, y0, y1)
        if key not in _LOADED:
            _LOADED[key] = orig(sym, y0, y1)
        return _LOADED[key]
    return load


def _evict(keep):
    for key in list(_LOADED):
        if key[0] != "QQQ" and key[0] not in keep:
            del _LOADED[key]


def _mod(name):
    return importlib.import_module(name)


def _q():
    if "q" not in _CTX:
        days, prev = ie.load("QQQ")
        _CTX["q"] = (days, prev, [d for d, _ in days])
    return _CTX["q"]


def _daily():
    if "daily" not in _CTX:
        _CTX["daily"] = json.load(open(os.path.join(ie.ROOT, "qqq", "QQQ-daily.json")))
    return _CTX["daily"]


def _c2data():
    if "c2" not in _CTX:
        days, prev, _ = _q()
        _CTX["c2"] = _mod("card2_stop_target").signals(days, prev)
    return _CTX["c2"]


def _k1():
    if "k1" not in _CTX:
        _CTX["k1"] = _mod("run_batch3").orb5(_q()[0])
    return _CTX["k1"]


def _fame():
    if "fame" not in _CTX:
        b27 = _mod("run_batch27")
        earn = json.load(open(os.path.join(ie.ROOT, "sec", "earnings_ndx.json")))
        _CTX["fame"] = (earn, b27.fame_weights(sorted(earn)))
    return _CTX["fame"]


def qqq_days():
    """Sorted QQQ trading days (datetime.date) of the 1-minute data, 2016-01-04 to the end of the data."""
    global _QQQ_DAYS
    if _QQQ_DAYS is None:
        if "q" in _CTX:
            _QQQ_DAYS = list(_CTX["q"][2])
        else:
            days, _ = ie.load("QQQ")
            _QQQ_DAYS = [d for d, _ in days]
    return list(_QQQ_DAYS)


# ------------------------------------------------------------ conversion and the check

def _conv(raw):
    """Original per-day result -> {date: [(entry, exit, signed size)]}. Risk results (side, entry, stop,
    exit, how) are sized like rc.account: risk 1% of equity, at most 4x."""
    out = {}
    for d, v in raw.items():
        if isinstance(v, tuple) and len(v) == 5 and isinstance(v[4], str):
            side, entry, stop, px, _how = v
            size = min(LEV, RISK * entry / abs(entry - stop))
            out[d] = [(float(entry), float(px), float(side) * size)]
        else:
            rows = []
            for t in v:
                if len(t) != 3:
                    raise ValueError("unexpected trade tuple %r on %s" % (t, d))
                rows.append((float(t[0]), float(t[1]), float(t[2])))
            out[d] = rows
    return out


def _measure(rec, slip=SLIP):
    per = {d: ie.day_return(v, COMM, slip) for d, v in rec["all_trades"].items()}
    days = rec["days"]
    s = ie.stats([per.get(d, 0.0) for d in days], days)
    if rec["tmode"] == "traded":
        t = rq.tstat([per[d] for d in sorted(per)])
    else:
        t = s["t"]
    return s["total_pct"], t


def _matches(tot, t, ptot, pt):
    return abs(tot - ptot) <= max(1.0, 0.02 * abs(ptot)) and abs(t - pt) <= 0.10


class _Adder(object):
    """Collects the lines of one batch builder."""

    def __init__(self, batch, script, tmode, days, incumbent=False):
        self.batch, self.script, self.tmode, self.days, self.incumbent = batch, script, tmode, days, incumbent
        self.out = []

    def __call__(self, lid, label, raw, ptot, pt, incumbent=None, days=None, tmode=None, script=None):
        tr = _conv(raw)
        self.out.append({"id": lid, "label": label, "batch": self.batch, "script": script or self.script,
                         "incumbent": self.incumbent if incumbent is None else incumbent,
                         "all_trades": tr, "days": days if days is not None else self.days,
                         "tmode": tmode or self.tmode, "printed": (ptot, pt)})


# ------------------------------------------------------------ the batches

def _bases():
    days, prev, alld = _q()
    out = []
    data = _c2data()
    a = _Adder("card2", "run_card2.py (ie.card2_all)", "all", [d for d, _b, _c, _t in data], True)
    a("card2", "Card 2 noise band base, 1x, long+short",
      {d: ie.run_positions(bars, tg, "next_open") for d, bars, _c, tg in data}, 191.4, 3.90)
    out += a.out
    rc = _mod("run_card36_46")
    a = _Adder("card46", "run_card36_46.py", "all", alld, True)
    a("card46", "Card 46 base (NR4/NR7/inside ORB, 1% risk, <=4x)", rc.card46_days(days, _daily()), 168.4, 3.25)
    out += a.out
    return out


def _b1():
    b1 = _mod("run_batch1")
    days, prev, alld = _q()
    a = _Adder("1", "run_batch1.py", "traded", alld)
    a("b1_A1", "b1 A1 first half-hour sign -> last half-hour", b1.last_part(days, prev, "A1"), -26.3, -1.57)
    a("b1_A2", "b1 A2 r1 and r12 agree -> last half-hour", b1.last_part(days, prev, "A2"), -4.8, -0.27)
    a("b1_B1", "b1 B1 hedging momentum, any move", b1.last_part(days, prev, "B", thr=0.0), -4.9, -0.18)
    a("b1_B2", "b1 B2 hedging momentum, |move| >= 1%", b1.last_part(days, prev, "B", thr=0.01), 2.5, 0.24)
    a("b1_B3", "b1 B3 hedging momentum, |move| >= 2%", b1.last_part(days, prev, "B", thr=0.02), 15.9, 1.27)
    a("b1_C", "b1 C 15:45 with the day's move (LETF)", b1.last_part(days, prev, "B", mins=15, thr=0.01), -1.7, -0.07)
    a("b1_D1", "b1 D1 gap fade to prior close", b1.gaps(days, prev, "D1"), -17.7, -0.39)
    a("b1_D2", "b1 D2 gap and go (10:00 confirm)", b1.gaps(days, prev, "D2"), 59.9, 1.65)
    return a.out


def _b2():
    b2 = _mod("run_batch2")
    days, prev, alld = _q()
    a = _Adder("2", "run_batch2.py", "traded", alld)
    a("b2_F1_1.5", "b2 F1 big-drop bounce 1.5%, turn -> close", b2.bounce(days, prev, 0.015, "close"), -7.3, -0.12)
    a("b2_F1t_1.5", "b2 F1t big-drop bounce 1.5%, -> prior close", b2.bounce(days, prev, 0.015, "target"), 0.6, 0.16)
    a("b2_F1_2.5", "b2 F1 big-drop bounce 2.5%, turn -> close", b2.bounce(days, prev, 0.025, "close"), -4.9, -0.22)
    a("b2_F1t_2.5", "b2 F1t big-drop bounce 2.5%, -> prior close", b2.bounce(days, prev, 0.025, "target"), -5.4, -0.25)
    return a.out


def _b3():
    b3 = _mod("run_batch3")
    days, prev, alld = _q()
    a = _Adder("3", "run_batch3.py", "traded", alld)
    a("b3_K1", "b3 K1 5-minute opening range, 10R target", _k1(), 297.6, 1.93)
    a("b3_K1b", "b3 K1b 5-minute opening range, no target", b3.orb5(days, target_r=0), 382.9, 2.06)
    a("b3_K2", "b3 K2 VWAP stretch fade", b3.vwap_fade(days, _daily()), -51.2, -1.67)
    return a.out


def _b4():
    b4 = _mod("run_batch4")
    days, prev, alld = _q()
    a = _Adder("4", "run_batch4.py", "traded", alld)
    a("b4_L3", "b4 L3 quiet first hour breakout, far stop", b4.quiet_first_hour(days), -20.3, -1.85)
    a("b4_L3m", "b4 L3m quiet first hour breakout, mid stop", b4.quiet_first_hour(days, mid=True), -25.1, -1.92)
    a("b4_L7", "b4 L7 strong opening drive", b4.drive(days, _daily()), 32.8, 1.65)
    a("b4_L9", "b4 L9 quiet midday breakout", b4.quiet_midday(days, _daily()), -8.0, -0.17)
    return a.out


def _b5():
    b5 = _mod("run_batch5")
    days, prev, alld = _q()
    a = _Adder("5", "run_batch5.py", "traded", alld)
    a("b5_M2L", "b5 M2L long after a -2% day", b5.reversal(days, _daily(), "M2L"), 48.0, 1.95)
    a("b5_M2S", "b5 M2S short after a +2% day", b5.reversal(days, _daily(), "M2S"), 14.1, 0.86)
    a("b5_M2b", "b5 M2b long after 3 down days", b5.reversal(days, _daily(), "M2b"), 42.1, 1.91)
    a("b5_M3", "b5 M3 big-five breadth at 10:00, all five", b5.breadth(days, 5), 87.7, 2.09)
    a("b5_M3m", "b5 M3m big-five breadth at 10:00, four of five", b5.breadth(days, 4), 101.5, 1.83)
    return a.out


def _b6():
    b6 = _mod("run_batch6")
    days, prev, alld = _q()
    k1 = _k1()
    a = _Adder("6", "run_batch6.py", "traded", alld)
    hi, _lo = b6.vol_days(days)
    a("b6_N1", "b6 N1 K1 on high-volume opens", {d: v for d, v in k1.items() if d in hi}, -20.8, -0.63)
    a("b6_N2", "b6 N2 opening range, ATR stop, no target", b6.atr_stop(days, _daily()), 706.5, 2.58)
    yes, _no = b6.agree_days(days)
    a("b6_N3", "b6 N3 K1 when the big five agree", {d: v for d, v in k1.items() if d in yes}, 374.1, 2.55)
    return a.out


def _b7_filtered(b7, data, vw_side, hold):
    """run_batch7.card2_filtered, keeping the filtered trades (t1) instead of their day returns."""
    res = {}
    for d, bars, checks, tg in data:
        out, cur = [], 0.0
        for i in range(len(bars)):
            if i in checks:
                want = checks[i]
                ts = bars[i][0]
                if want == 0:
                    cur = 0.0
                elif hold:
                    cur = want if b7.agree(vw_side, ts, 1 if want > 0 else -1) else 0.0
                elif want != cur:
                    cur = want if b7.agree(vw_side, ts, 1 if want > 0 else -1) else 0.0
            out.append(cur)
        t1 = ie.run_positions(bars, out, "next_open")
        if t1:
            res[d] = t1
    return res


def _b7():
    b7 = _mod("run_batch7")
    days, prev, alld = _q()
    data = _c2data()
    c46 = b7.card46_with_minute(days, _daily())
    days_d = dict(days)
    want = {}
    for d, bars, checks, tg in data:
        want.setdefault(d, set()).update(bars[i][0] for i in checks)
    for d, (v, k) in c46.items():
        if k:
            want.setdefault(d, set()).add(days_d[d][k - 1][0])
    vw_side, op_side = b7.stock_sides(want)
    a = _Adder("7", "run_batch7.py", "traded", alld, True)
    a("b7_P1", "b7 P1 Card 2, entries need big-five agreement", _b7_filtered(b7, data, vw_side, False), 152.5, 3.47)
    a("b7_P1h", "b7 P1h Card 2, held only while big five agree", _b7_filtered(b7, data, vw_side, True), 119.3, 3.05)
    kept = {}
    for d, (v, k) in c46.items():
        if k == 0 or b7.agree(op_side, days_d[d][k - 1][0], v[0]):
            kept[d] = v
    a("b7_P2", "b7 P2 Card 46 kept when big five agree", kept, 111.9, 3.11)
    return a.out


def _b9():
    b9 = _mod("run_batch9")
    days, prev, alld = _q()
    a = _Adder("9", "run_batch9.py", "traded", alld)
    a("b9_R1", "b9 R1 yesterday's range break", b9.prev_range(days, _daily()), -39.3, -1.14)
    return a.out


def _b10():
    b2 = _mod("run_batch2")
    days, prev, alld = _q()
    fl = b2.calendar_flags(alld)
    days_d = dict(days)
    pre = {d: [(days_d[d][0][1], days_d[d][-1][4], 1.0)] for d in alld if "day before a holiday" in fl[d]}
    a = _Adder("10", "run_batch10.py", "traded", alld)
    a("b10_T4", "b10 T4 pre-holiday long, open to close", pre, 2.3, 0.29)
    return a.out


def _b13():
    b13, b6 = _mod("run_batch13"), _mod("run_batch6")
    days, prev, alld = _q()
    s10 = b13.signs_at("10:00")
    s5 = b13.signs_at("09:35")
    a = _Adder("13", "run_batch13.py", "traded", alld)
    a("b13_W1", "b13 W1 >= 8 of 10 stocks agree at 10:00", b13.w1(days, s10, 8), 26.6, 0.88)
    a("b13_W1a", "b13 W1a all 10 stocks agree at 10:00", b13.w1(days, s10, 10), -13.6, -1.16)
    yes = set()
    for d, bars in days:
        f = b6.first5(bars, d)
        if f is None or f["sign"] == 0:
            continue
        ss = s5.get(d, [])
        if len(ss) < len(b13.TEN):
            continue
        if sum(1 for s in ss if s == f["sign"]) >= 8:
            yes.add(d)
    a("b13_W2", "b13 W2 K1 when >= 8 of 10 stocks agree", {d: v for d, v in _k1().items() if d in yes}, 18.5, 0.59)
    return a.out


def _b14():
    b14 = _mod("run_batch14")
    days, prev, alld = _q()
    a = _Adder("14", "run_batch14.py", "traded", alld)
    a("b14_X1", "b14 X1 intraday seasonality slots, 20-day", b14.run(days, 20), -26.5, -2.30)
    a("b14_X2", "b14 X2 intraday seasonality slots, 60-day", b14.run(days, 60), -25.0, -2.84)
    return a.out


def _b16():
    b16 = _mod("run_batch16")
    days, prev, alld = _q()
    a = _Adder("16", "run_batch16.py", "traded", alld)
    a("b16_Z1", "b16 Z1 against the overnight gap, 09:30-10:00", b16.first_half(days, prev, "against"), 3.0, 0.24)
    a("b16_Z2", "b16 Z2 against the gap, |gap| >= 0.5%", b16.first_half(days, prev, "against", 0.005), 13.7, 0.83)
    a("b16_Z3", "b16 Z3 against the gap, |gap| >= 1%", b16.first_half(days, prev, "against", 0.01), 24.4, 1.81)
    a("b16_Z1d", "b16 Z1d against the gap, one minute late",
      b16.first_half(days, prev, "against", late=True), -1.7, 0.03)
    return a.out


def _b17():
    b17 = _mod("run_batch17")
    days, prev, alld = _q()
    a = _Adder("17", "run_batch17.py", "traded", alld)
    a("b17_C40", "b17 Card 40 VWAP rebound after a weak day", b17.card40(days, _daily()), 20.9, 3.16)
    a("b17_C42", "b17 Card 42 third-Friday short", b17.card42(days), 36.5, 2.47)
    a("b17_C43", "b17 Card 43 lunch reversal, fade the drive", b17.card43(days, "fade"), -30.7, -2.65)
    r45 = b17.card45(days)
    a("b17_C45", "b17 Card 45 failed ORB break fade", r45, 76.6, 1.24)
    a("b17_C45L", "b17 Card 45 long side only", {d: v for d, v in r45.items() if v[0] > 0}, 72.4, 1.52)
    a("b17_C45t", "b17 Card 45t fade with a 2R target", b17.card45(days, target_r=2.0), -22.9, -0.44)
    return a.out


def _b18():
    b18 = _mod("run_batch18")
    days, prev, alld = _q()
    a = _Adder("18", "run_batch18.py", "traded", alld)
    a("b18_I1", "b18 I1 15:00-15:30 sign -> close", b18.last_half(days), -14.5, -0.84)
    a("b18_I1b", "b18 I1b same, |move| >= 0.2%", b18.last_half(days, 0.002), 15.2, 1.10)
    a("b18_I2", "b18 I2 first hour -> close", b18.first_hour(days), 63.0, 1.26)
    a("b18_I2s", "b18 I2s first hour -> close, with stop", b18.first_hour_stop(days), 102.4, 1.45)
    return a.out


def _b19():
    b19 = _mod("run_batch19")
    days, prev, alld = _q()
    a = _Adder("19", "run_batch19.py", "traded", alld)
    a("b19_P1", "b19 P1 R-Breaker, all rules", b19.rbreaker(days, prev), 6.5, 0.36)
    a("b19_P1t", "b19 P1t R-Breaker trend leg", b19.rbreaker(days, prev, "trend"), 23.5, 0.83)
    a("b19_P1r", "b19 P1r R-Breaker reversal leg", b19.rbreaker(days, prev, "rev"), -16.0, -0.91)
    a("b19_P2", "b19 P2 Oops, both sides", b19.oops(days, prev), 68.9, 1.43)
    a("b19_P3", "b19 P3 80-20", b19.eighty_twenty(days, prev), -15.4, -0.41)
    a("b19_P4f", "b19 P4f Camarilla fade H3/L3", b19.camarilla(days, prev, "fade"), 3.6, 0.27)
    a("b19_P4b", "b19 P4b Camarilla breakout H4/L4", b19.camarilla(days, prev, "break"), 92.9, 1.93)
    a("b19_P5", "b19 P5 prior last-hour extreme, open -> 11:30", b19.last_hour_extreme(days, prev), 16.7, 0.71)
    return a.out


def _b21():
    b21 = _mod("run_batch21")
    days, prev, alld = _q()
    vprev = b21.vix_prev_fn()
    a = _Adder("21", "run_batch21.py", "traded", alld)
    a("b21_T1a", "b21 T1a overnight terciles, 60-day", b21.overnight_terciles(days, prev, 60), -22.1, -0.24)
    a("b21_T1b", "b21 T1b overnight terciles, 250-day", b21.overnight_terciles(days, prev, 250), -28.2, -0.44)
    a("b21_T2", "b21 T2 hourly reversal after a down hour, k=1", b21.hourly_reversal(days, vprev, 1.0), -18.2, -1.10)
    a("b21_T2b", "b21 T2b hourly reversal after a down hour, k=2", b21.hourly_reversal(days, vprev, 2.0), -11.9, -1.41)
    a("b21_T3", "b21 T3 narrow-CPR breakout", b21.cpr(days, prev), -31.8, -1.05)
    a("b21_T4", "b21 T4 Holy Grail ADX/EMA pullback", b21.holy_grail(days), -2.7, -0.45)
    a("b21_T5", "b21 T5 fade the QQQ-vs-SPY spread", b21.spread_reversal(days, ie.load("SPY")[0]), -79.9, -4.30)
    a("b21_T6", "b21 T6 three lower hourly bars -> long", b21.three_lower(days), 1.9, 0.20)
    return a.out


def _b22():
    b22 = _mod("run_batch22")
    days, prev, alld = _q()
    sd = ie.load("SPY")[0]
    a = _Adder("22", "run_batch22.py", "traded", alld)
    a("b22_F1", "b22 F1 follow QQQ-vs-SPY divergence, z 2", b22.follow(days, sd), 220.4, 3.43)
    a("b22_F1d", "b22 F1d same, one minute late", b22.follow(days, sd, late=1), 195.2, 3.23)
    a("b22_F1-1.5", "b22 F1 divergence follow, z 1.5", b22.follow(days, sd, thr=1.5), 269.8, 3.59)
    a("b22_F1-2.5", "b22 F1 divergence follow, z 2.5", b22.follow(days, sd, thr=2.5), 159.6, 3.09)
    a("b22_F1h", "b22 F1h divergence follow, held to the close", b22.follow(days, sd, hold=True), 197.8, 2.88)
    return a.out


def _b23():
    b23 = _mod("run_batch23")
    days, prev, alld = _q()
    vix = json.load(open(os.path.join(ie.ROOT, "vix_ohlc.json")))
    a = _Adder("23", "run_batch23.py", "traded", alld)
    a("o1", "O1 noise band, stop/target (batch 23 base)", b23.orderblock(days, prev), 4039.5, 5.05, incumbent=True)
    a("b23_G1", "b23 G1 Gann Monday fade 10:00-close", b23.gann_monday(days, prev), -4.6, -0.36)
    a("b23_G1n", "b23 G1n Gann Monday fade, out at 12:00", b23.gann_monday(days, prev, exit_hm="12:00"), -8.8, -1.31)
    a("b23_G1b", "b23 G1b Gann Monday fade, entry 10:30", b23.gann_monday(days, prev, entry="10:30"), -3.0, -0.21)
    a("b23_V1", "b23 V1 early VIX gap, 09:31 entry", b23.vix_gap(days, vix), 1.5, 0.20)
    a("b23_V1o", "b23 V1o early VIX gap, 09:30 entry", b23.vix_gap(days, vix, late=False), -1.2, 0.12)
    a("b23_W1", "b23 W1 volatility-volume-gap fade to close", b23.vvg(days, prev), -28.9, -1.37)
    a("b23_W1h", "b23 W1h volatility-volume-gap fade, 60 min", b23.vvg(days, prev, hold=True), -20.9, -2.13)
    a("b23_B1", "b23 B1 15-minute 20-bar breakout, long", b23.breakout20(days), 17.7, 0.58)
    return a.out


def _b24():
    b24 = _mod("run_batch24")
    days, prev, alld = _q()
    a = _Adder("24", "run_batch24.py", "traded", alld, True)
    a("b24_R1", "b24 R1 O1 one minute late", b24.ob(days, prev, late=1), 1232.8, 3.82)
    a("b24_R2", "b24 R2 O1 stops 2 cents worse", b24.ob(days, prev, stop_slip=0.02), 2165.9, 4.27)
    a("b24_R3", "b24 R3 O1 leverage cap 2x", b24.ob(days, prev, lev=2.0), 830.4, 5.09)
    a("b24_R7s20", "b24 R7 O1 stop 0.20 sigma", b24.ob(days, prev, sk=0.20), 3260.0, 4.83)
    a("b24_R7s30", "b24 R7 O1 stop 0.30 sigma", b24.ob(days, prev, sk=0.30), 4349.8, 5.14)
    a("b24_R7t125", "b24 R7 O1 target 1.25 sigma", b24.ob(days, prev, tk=1.25), 3391.4, 4.92)
    a("b24_R7t20", "b24 R7 O1 target 2.0 sigma", b24.ob(days, prev, tk=2.0), 3025.0, 4.56)
    a("b24_R7c25", "b24 R7 O1 stop cap 0.25%", b24.ob(days, prev, cap=0.0025), 7724.4, 5.36)
    a("b24_R7c40", "b24 R7 O1 stop cap 0.40%", b24.ob(days, prev, cap=0.004), 2269.7, 4.88)
    a("b24_R9", "b24 R9 O1 late + stop slip + 2x", b24.ob(days, prev, late=1, stop_slip=0.02, lev=2.0), 250.4, 3.10)
    return a.out


def _b26():
    b26 = _mod("run_batch26")
    q = b26.yd("QQQ")
    cal = sorted(d for d in q if d <= b26.END)
    prev_of, by, mstart = b26.build(cal)
    alld = [d for d in cal if d >= b26.START]
    x = (cal, prev_of, by, mstart)
    a = _Adder("26", "run_batch26.py", "traded", alld)
    a("b26_M1", "b26 M1 month-end rebalancing, last 4 days, AGG", b26.rule(q, "SPY", "AGG", *x, 4), 77.9, 1.75)
    a("b26_M1-IEF", "b26 M1-IEF month-end rebalancing, IEF", b26.rule(q, "SPY", "IEF", *x, 4), 75.8, 1.71)
    a("b26_M1-2", "b26 M1-2 month-end rebalancing, last 2 days", b26.rule(q, "SPY", "AGG", *x, 2), 45.7, 1.68)
    a("b26_M1-6", "b26 M1-6 month-end rebalancing, last 6 days", b26.rule(q, "SPY", "AGG", *x, 6), 39.7, 0.97)
    a("b26_M1-thr", "b26 M1-thr month-end rebalancing, |D| > 2%",
      b26.rule(q, "SPY", "AGG", *x, 4, thr=0.02), 46.1, 1.38)
    return a.out


def _b27():
    b26, b27 = _mod("run_batch26"), _mod("run_batch27")
    q = b26.yd("QQQ")
    cal_sorted = sorted(d for d in q if d <= b27.END)
    alld = [d for d in cal_sorted if d >= b27.START]
    earn, w = _fame()
    pm = b27.announcers(earn, set(cal_sorted), "PM")
    e1 = b27.cluster_days(pm, w, cal_sorted, b27.SEASON, 3)
    a = _Adder("27", "run_batch27.py", "traded", alld)
    a("b27_E1", "b27 E1 long on PM earnings-cluster days, top 3", b27.longs(e1, q), -0.7, 0.06)
    a("b27_E1-5", "b27 E1-5 earnings-cluster days, top 5",
      b27.longs(b27.cluster_days(pm, w, cal_sorted, b27.SEASON, 5), q), 0.1, 0.12)
    a("b27_E1-1", "b27 E1-1 earnings-cluster days, top 1",
      b27.longs(b27.cluster_days(pm, w, cal_sorted, b27.SEASON, 1), q), 9.5, 0.93)
    days, _prev, md = _q()
    mins = dict(days)
    late = {d: [(mins[d][1][1], mins[d][-1][4], 1.0)] for d in sorted(e1) if d in mins}
    a("b27_E1-0931", "b27 E1-09:31 1-minute, entry 09:31", late, -6.4, -0.46, days=md)
    return a.out


def _b28():
    b26, b28 = _mod("run_batch26"), _mod("run_batch28")
    q = b26.yd("QQQ")
    cal_sorted = sorted(d for d in q if d <= b28.END)
    alld = [d for d in cal_sorted if d >= b28.START]
    earn, w = _fame()
    g1 = b28.giant_sessions(earn, w, cal_sorted, 5, 0.02)
    a = _Adder("28", "run_batch28.py", "traded", alld)
    a("b28_G1", "b28 G1 follow a giant's earnings gap, top 5, 2%", b28.trades_on(g1, q), -25.4, -1.34)
    a("b28_G1-top3", "b28 G1-top3 giants",
      b28.trades_on(b28.giant_sessions(earn, w, cal_sorted, 3, 0.02), q), -28.8, -1.87)
    a("b28_G1-top10", "b28 G1-top10 giants",
      b28.trades_on(b28.giant_sessions(earn, w, cal_sorted, 10, 0.02), q), -0.1, 0.13)
    a("b28_G1-1pct", "b28 G1-1% threshold",
      b28.trades_on(b28.giant_sessions(earn, w, cal_sorted, 5, 0.01), q), -43.9, -2.37)
    a("b28_G1-3pct", "b28 G1-3% threshold",
      b28.trades_on(b28.giant_sessions(earn, w, cal_sorted, 5, 0.03), q), -21.1, -1.12)
    days, _prev, md = _q()
    mins = dict(days)
    late = {d: [(mins[d][1][1], mins[d][-1][4], s)] for d, s in g1.items() if mins.get(d)}
    a("b28_G1-0931", "b28 G1-09:31 1-minute, entry 09:31", late, -3.9, -0.19, days=md)
    return a.out


def _b29():
    b29 = _mod("run_batch29")
    data = _c2data()
    ddays = [d for d, _b, _c, _t in data]
    a = _Adder("29", "run_batch29.py", "all", ddays, True)
    for lid, label, mode, ptot, pt in (("b29_X1d5", "b29 X1 Card 2, entries 5 bars late", "X1", 115.0, 2.92),
                                       ("b29_X3d5", "b29 X3 Card 2, every order 5 bars late", "X3", 123.7, 3.03)):
        res = {}
        for d, bars, _checks, tg in data:
            tr, _st = b29.sim_day(bars, tg, mode=mode, d=5)
            if tr:
                res[d] = [(e, x, s) for e, x, s, _se, _sx in tr]
        a(lid, label, res, ptot, pt)
    return a.out


def _b30():
    b26, b30 = _mod("run_batch26"), _mod("run_batch30")
    q = b26.yd("QQQ")
    cal_sorted = sorted(d for d in q if d <= b30.END)
    alld = [d for d in cal_sorted if d >= b30.START]
    fomc = {datetime.date.fromisoformat(x) for x in json.load(open(os.path.join(ie.ROOT, "fomc_1999.json")))}
    cyc = b30.cycle_days(cal_sorted, fomc)
    cdays = [d for d in alld if d in cyc]
    even = {d for d in cdays if b30.week_of(cyc[d]) % 2 == 0}
    x0 = {d for d in even if b30.week_of(cyc[d]) != 0}
    a = _Adder("30", "run_batch30.py", "traded", alld)
    a("b30_F1", "b30 F1 long QQQ in even FOMC-cycle weeks", b30.longs(even, q), -33.0, 0.01)
    a("b30_F1-x0", "b30 F1-x0 even FOMC weeks 2, 4, 6 only", b30.longs(x0, q), -24.1, 0.03)
    days, _prev, md = _q()
    mins = dict(days)
    late = {d: [(mins[d][1][1], mins[d][-1][4], 1.0)] for d in sorted(even) if d in mins}
    a("b30_F1-0931", "b30 F1-09:31 1-minute, entry 09:31", late, 23.7, 0.72, days=md)
    return a.out


def _b31():
    b22 = _mod("run_batch22")
    days, prev, alld = _q()
    iwm, dia = ie.load("IWM")[0], ie.load("DIA")[0]
    a = _Adder("31", "run_batch31.py", "traded", alld)
    a("b31_G1", "b31 G1 follow QQQ-vs-IWM divergence, z 2", b22.follow(days, iwm), 110.8, 2.29)
    a("b31_G1d", "b31 G1d QQQ-vs-IWM, one minute late", b22.follow(days, iwm, late=1), 109.4, 2.27)
    a("b31_G2", "b31 G2 follow QQQ-vs-DIA divergence, z 2", b22.follow(days, dia), 148.0, 2.67)
    a("b31_G2d", "b31 G2d QQQ-vs-DIA, one minute late", b22.follow(days, dia, late=1), 124.6, 2.40)
    return a.out


def _b32():
    b32 = _mod("run_batch32")
    days, prev, alld = _q()
    data = b32.signals(days, prev)
    a = _Adder("32", "run_batch32.py", "all", alld, True)
    a("b32_P1", "b32 P1 Card 2, add to winners +0.30%", b32.run_c2(data, mode="pyr", thr=0.003)[0], 85.3, 3.30)
    a("b32_T1", "b32 T1 Card 2, Wyckoff swing trail", b32.run_c2(data, mode="swing")[0], 70.4, 2.46)
    a("b32_T2", "b32 T2 Card 2, Parabolic SAR trail", b32.run_c2(data, mode="sar")[0], 41.2, 1.80)
    a("b32_S2", "b32 S2 Card 2, time stop at the first check", b32.run_c2(data, mode="time", nth=1)[0], 114.5, 3.03)
    a("b32_S46", "b32 S46 Card 46, time stop 30 bars", b32.card46_days(days, _daily(), 30), 109.1, 2.99)
    return a.out


def _b34():
    b34 = _mod("run_batch34")
    days, prev, alld = _q()
    okd = b34.ok_days(days, _daily(), 20)
    a = _Adder("34", "run_batch34.py", "all", alld)
    a("b34_V5", "b34 V5 Wilder Volatility System, 5-minute", b34.run_v(days, 5, True, okd), 37.0, 1.12)
    a("b34_V30", "b34 V30 Wilder Volatility System, 30-minute", b34.run_v(days, 30, True, okd), 22.1, 1.13)
    a("b34_P5", "b34 P5 Wilder Parabolic + DMI, 5-minute", b34.run_p(days, 5, True, None), 60.3, 1.99)
    a("b34_P30", "b34 P30 Wilder Parabolic + DMI, 30-minute", b34.run_p(days, 30, True, None), 10.6, 0.62)
    return a.out


def _b35():
    b35 = _mod("run_batch35")
    summ = b35.one_min_table("QQQ")
    a = _Adder("35", "run_batch35.py", "all", sorted(summ))
    a("b35_MQ", "b35 MQ Monday PM reversal on Tuesday", b35.index_line(summ), 24.2, 1.26)
    return a.out


def _b37():
    b37 = _mod("run_batch37")
    q = b37.load_y("QQQ")
    qside = b37.month_sides(b37.month_signal(q))
    first = min(qside)
    qdays = [r[0] for r in q if (r[0].year, r[0].month) >= first]
    a = _Adder("37", "run_batch37.py", "all", qdays)
    a("b37_LD", "b37 LD day destroys the night, daily bars", b37.daily_trades(q, qside), -92.2, -2.64)
    return a.out


def _b38():
    b38 = _mod("run_batch38")
    days, prev, alld = _q()
    a = _Adder("38", "run_batch38.py", "all", alld)
    # printed by the CURRENT run_batch38.py (commit 831bfa4 fixed the dividend lookup; the first run
    # printed -38.2% t -3.85)
    a("b38_MP", "b38 MP prior-day midpoint, hold or fail", b38.run(days, prev), -36.7, -3.62)
    return a.out


def _b39():
    b39 = _mod("run_batch39")
    rows = b39.load_y("QQQ")
    alld = [r[0] for r in rows[1:]]
    types = {r[0]: b39.day_type(r[1], r[2], r[3], r[4]) for r in rows}
    a = _Adder("39", "run_batch39.py", "all", alld)
    a("b39_BD", "b39 BD bull/bear day persists, daily bars", b39.next_day(rows, types), -99.9, -5.95)
    return a.out


def _pat():
    po = _mod("run_pat_orb")
    days, prev, alld = _q()
    res = po.pat_days(days, _daily(), entry_mode="retest", part=0.3, use_ema=True, use_bias=True)
    a = _Adder("pat_orb", "run_pat_orb.py", "traded", alld)
    a("pat_G_long", "Pat G LONG ORB retest + EMA + daily bias", {d: v for d, v in res.items() if v[0] > 0},
      42.9, 1.85)
    return a.out


# (builder, display rank, symbols other than QQQ it loads). Run in this order so each extra symbol is
# loaded once and dropped when no later builder needs it.
_BUILDERS = [
    (_bases, 0, ()), (_b1, 1, ()), (_b2, 2, ()), (_b3, 3, ()), (_b4, 4, ()), (_b9, 9, ()), (_b10, 10, ()),
    (_b14, 14, ()), (_b16, 16, ()), (_b17, 17, ()), (_b18, 18, ()), (_b19, 19, ()), (_b23, 23, ()),
    (_b24, 24, ()), (_b26, 26, ()), (_b27, 27, ()), (_b28, 28, ()), (_b29, 29, ()), (_b30, 30, ()),
    (_b32, 32, ()), (_b34, 34, ()), (_b35, 35, ()), (_b37, 37, ()), (_b38, 38, ()), (_b39, 39, ()),
    (_pat, 40, ()),
    (_b5, 5, BIG5), (_b6, 6, BIG5), (_b7, 7, BIG5), (_b13, 13, TEN),
    (_b21, 21, ("SPY",)), (_b22, 22, ("SPY",)), (_b31, 31, ("IWM", "DIA")),
]


def _compute():
    global _RECORDS, _BUILD_SECONDS
    if _RECORDS is not None:
        return _RECORDS
    t0 = time.time()
    orig = ie.load
    ie.load = _cached_load(orig)
    recs = []
    try:
        for i, (fn, rank, _syms) in enumerate(_BUILDERS):
            try:
                out = fn()
            except Exception as exc:  # a line that cannot be rebuilt is left out and reported by check()
                _ERRORS.append((fn.__name__, "%s: %s" % (type(exc).__name__, exc)))
                out = []
            for k, r in enumerate(out):
                r["rank"] = (rank if r["id"] not in BASE_IDS else -1, k)
            recs.extend(out)
            later = set(s for _f, _r, syms in _BUILDERS[i + 1:] for s in syms)
            _evict(later)
    finally:
        ie.load = orig
    qqq_days()
    _LOADED.clear()
    _CTX.clear()
    recs.sort(key=lambda r: r["rank"])
    seen = {}
    for r in recs:
        r["total"], r["t"] = _measure(r)
        r["match"] = _matches(r["total"], r["t"], *r["printed"])
        r["trades"] = {d: v for d, v in sorted(r["all_trades"].items()) if v}
        key = (r["batch"], tuple((d, tuple(v)) for d, v in sorted(r["trades"].items())))
        r["dup_of"] = seen.get(key)
        if r["dup_of"] is None:
            seen[key] = r["id"]
    _RECORDS = recs
    _BUILD_SECONDS = time.time() - t0
    return recs


def build():
    """{line_id: {"label", "batch", "script", "incumbent", "trades"}} for every pool line whose rebuilt
    full-period numbers match the printed ones (see check()). Computed once per run."""
    recs = _compute()
    if _ERRORS:
        sys.stderr.write("pool_series: %d builder(s) failed, their lines are left out: %s\n"
                         % (len(_ERRORS), ", ".join(n for n, _e in _ERRORS)))
    return {r["id"]: {"label": r["label"], "batch": r["batch"], "script": r["script"],
                      "incumbent": r["incumbent"], "trades": r["trades"]}
            for r in recs if r["match"] and r["dup_of"] is None}


def check():
    """Print each line's printed and rebuilt full-period total and t at 1 cent, with MATCH or MISMATCH."""
    recs = _compute()
    print("pool_series check: $0.0035 a share + 1 cent each side, each line over its own printed period")
    print("  %-14s %-7s %-6s | printed %10s %6s | rebuilt %10s %6s | %-8s | %s"
          % ("id", "batch", "t on", "total", "t", "total", "t", "result", "label"))
    for r in recs:
        res = "MATCH" if r["match"] else "MISMATCH"
        if r["dup_of"]:
            res += " (duplicate of %s, left out)" % r["dup_of"]
        print("  %-14s %-7s %-6s | printed %+9.1f%% %6.2f | rebuilt %+9.1f%% %6.2f | %-8s | %s%s"
              % (r["id"], r["batch"], r["tmode"], r["printed"][0], r["printed"][1], r["total"], r["t"], res,
                 r["label"], " [incumbent]" if r["incumbent"] else ""))
    for name, err in _ERRORS:
        print("  BUILDER FAILED %s: %s" % (name, err))
    pool = build()
    print("\n%d lines checked, %d MATCH, %d in build() (%d incumbent); build time %.0f s"
          % (len(recs), sum(1 for r in recs if r["match"]), len(pool),
             sum(1 for v in pool.values() if v["incumbent"]), _BUILD_SECONDS))


if __name__ == "__main__":
    check()
