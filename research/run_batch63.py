"""Strategy batch 63: four intraday QQQ ideas Jose asked for on 8 Dec 2026 (S21-1 to S21-4). Research only.
RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN OF THIS BATCH. Run in market hours at Jose's request
("Just back test all those strategies now"), so G5 (shuffle) is NOT run here; it stays for a night run.

Sources: S21-1 from an Instagram transcript (Trader Drysdale, "VWAP Wave System"), relayed by Instinct;
the rule is Reported and every number below is Judgment (the transcript gives none). The order flow,
delta and tape step cannot be tested (no such data) and is dropped. S21-2 and S21-4 are Jose's own
chart observations; S21-3 is a standard VWAP rejection short. All numbers are Judgment, set now.

Data: QQQ and SPY 1-minute SIP bars 2016-2026. Costs $0.0035 a share + 1 cent each side (also 2 cents).
1x the account per trade, one trade at a time, several trades a day allowed. Early-close days: none.
Common engine: a signal is read at the CLOSE of a bar; entry at the NEXT bar's open, only if that bar
starts between 10:00 and 15:30. Stop and target are checked on every later bar (and on the entry bar):
stop first if both are touched in one bar (conservative); a bar opening beyond the stop exits at its
open. Otherwise out at the close of the day's last bar. VWAP from 09:30 on (high+low+close)/3, weighted
by volume; sd = volume-weighted standard deviation of that price around VWAP.

S21-1 VWAP Wave (QQQ long and short, 1-minute bars).
  Trend state: three 1-minute closes in a row above VWAP+2sd sets "trend up" for the rest of the day
  (three below VWAP-2sd sets "trend down"; the latest one wins). Before any trend state: balance.
  Trend up: a bar whose low touches VWAP and closes above it -> long; stop 1 cent under that bar's low;
  target = the day's high so far, or 1R above the entry if that is nearer than 1R. Mirror for trend down.
  Balance: a bar whose high reaches VWAP+2sd, then the next bar closes back below VWAP+2sd -> short;
  stop 1 cent over the higher high of the two bars; target = VWAP at the signal. Mirror at VWAP-2sd.
  Info: the trend half alone and the balance half alone.
S21-2 Two big red candles, short (QQQ, 5-minute bars; 1-minute version as info).
  Big red candle: close < open, body >= 2x the mean absolute body of the previous 20 bars, volume >
  the mean volume of the previous 20 bars. Two in a row -> short; stop 1 cent over the second bar's
  high; target 2R. Control S21-2m: the mirror (buy after the same two bars; stop under the second bar's
  low; target 2R).
S21-3 VWAP rejection short (QQQ, 5-minute bars). Previous bar closed below VWAP, this bar's high
  reaches VWAP and it closes below VWAP -> short; stop 1 cent over the bar's high; target = the day's
  low so far or 2R, whichever is nearer (skip if not below the entry). Control S21-3m: the mirror long
  (VWAP reclaim from above).
S21-4 Lower-high break short (QQQ, 5-minute bars). Swing high: a bar whose high is above the two bars
  before and the two after (known 2 bars later). With the last two swing highs H1 then H2 < H1 and L the
  lowest low between them: the first bar closing below L after H2 is known -> short; stop 1 cent over
  H2; target = entry minus (H1 - L). Control S21-4m: the mirror (higher-low break long).
Gates (written now): G1 t >= 3 at 1 cent; G2 2023+ positive with t >= 2; G3 beats its control (the
mirror; for S21-1, Card 2 plain) on total and t, and positive at 2 cents; G4 same rule on SPY positive;
G6 positive at 2x commission + 2 cents. D1 all pass (G5 still owed) / D2 positive, misses a gate / D3.
Judgment notes written now: big-candle and swing rules are usually near zero after costs on QQQ; a
short-only rule fights QQQ's upward drift, so the mirror control matters.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as cm  # noqa: E402
import cost_stress as cs  # noqa: E402
import index_engine as ie  # noqa: E402
import run_batch47 as b47  # noqa: E402
import run_batch48 as b48  # noqa: E402


def vwap_sd(bars):
    out, pv, v, pv2 = [], 0.0, 0.0, 0.0
    for b in bars:
        tp = (b[2] + b[3] + b[4]) / 3.0
        pv += tp * b[5]; v += b[5]; pv2 += tp * tp * b[5]
        if v <= 0:
            out.append((b[4], 0.0)); continue
        m = pv / v
        out.append((m, max(pv2 / v - m * m, 0.0) ** 0.5))
    return out


def five(bars, vs):
    """5-minute bars [ts,o,h,l,c,v] plus VWAP/sd at each bar's last minute."""
    t0, g = bars[0][0], {}
    for b, w in zip(bars, vs):
        k = (b[0] - t0) // 300
        if k not in g:
            g[k] = [b[0], b[1], b[2], b[3], b[4], b[5], w]
        else:
            x = g[k]; x[2] = max(x[2], b[2]); x[3] = min(x[3], b[3]); x[4] = b[4]; x[5] += b[5]; x[6] = w
    rows = [g[k] for k in sorted(g)]
    return [r[:6] for r in rows], [r[6] for r in rows]


def run_day(d, bars, sig):
    """sig(i) -> None or (side, stop, target), read at bar i's close. Returns [(entry, exit, side)]."""
    lo_t, hi_t = cm.ts_at(d, "10:00"), cm.ts_at(d, "15:30")
    out, i, n = [], 0, len(bars)
    while i < n - 1:
        s = sig(i)
        e = i + 1
        if not s or not (lo_t <= bars[e][0] <= hi_t):
            i += 1; continue
        side, stop, tgt = s
        px = bars[e][1]
        if (side > 0 and (px <= stop or tgt <= px)) or (side < 0 and (px >= stop or tgt >= px)):
            i += 1; continue
        ex, j = None, e
        while j < n:
            b = bars[j]
            if side > 0:
                if b[1] <= stop: ex = b[1]
                elif b[3] <= stop: ex = stop
                elif b[2] >= tgt: ex = max(b[1], tgt)
            else:
                if b[1] >= stop: ex = b[1]
                elif b[2] >= stop: ex = stop
                elif b[3] <= tgt: ex = min(b[1], tgt)
            if ex is not None:
                break
            j += 1
        if ex is None:
            ex, j = bars[-1][4], n - 1
        out.append((px, ex, float(side)))
        i = j + 1
    return out


def s21_1(bars, part="both"):
    vs = vwap_sd(bars)
    st, up, dn, state = [], 0, 0, 0
    for b, (m, s) in zip(bars, vs):
        up = up + 1 if b[4] > m + 2 * s and s > 0 else 0
        dn = dn + 1 if b[4] < m - 2 * s and s > 0 else 0
        if up >= 3: state = 1
        if dn >= 3: state = -1
        st.append(state)
    hi = []
    lo = []
    h, l = -1e9, 1e9
    for b in bars:
        h, l = max(h, b[2]), min(l, b[3]); hi.append(h); lo.append(l)

    def sig(i):
        b, (m, s) = bars[i], vs[i]
        if s <= 0:
            return None
        if st[i] == 1 and part in ("both", "trend") and b[3] <= m < b[4]:
            stop = b[3] - 0.01; r = b[4] - stop
            return (1, stop, min(max(hi[i], b[4] + 0.01), b[4] + r) if hi[i] > b[4] else b[4] + r)
        if st[i] == -1 and part in ("both", "trend") and b[2] >= m > b[4]:
            stop = b[2] + 0.01; r = stop - b[4]
            return (-1, stop, max(min(lo[i], b[4] - 0.01), b[4] - r) if lo[i] < b[4] else b[4] - r)
        if st[i] == 0 and part in ("both", "balance") and i >= 1:
            p, (pm, ps) = bars[i - 1], vs[i - 1]
            if p[2] >= pm + 2 * ps and b[4] < m + 2 * s and ps > 0:
                return (-1, max(p[2], b[2]) + 0.01, m)
            if p[3] <= pm - 2 * ps and b[4] > m - 2 * s and ps > 0:
                return (1, min(p[3], b[3]) - 0.01, m)
        return None
    return sig


def s21_2(bars, mirror=False):
    def sig(i):
        if i < 22:
            return None
        def big(k):
            b = bars[k]
            prev = bars[k - 20:k]
            mb = sum(abs(x[4] - x[1]) for x in prev) / 20.0
            mv = sum(x[5] for x in prev) / 20.0
            return b[4] < b[1] and mb > 0 and abs(b[4] - b[1]) >= 2 * mb and b[5] > mv
        if not (big(i) and big(i - 1)):
            return None
        b = bars[i]
        if mirror:
            stop = b[3] - 0.01; r = b[4] - stop
            return (1, stop, b[4] + 2 * r)
        stop = b[2] + 0.01; r = stop - b[4]
        return (-1, stop, b[4] - 2 * r)
    return sig


def s21_3(bars, vs, mirror=False):
    lo, hi, l, h = [], [], 1e9, -1e9
    for b in bars:
        l, h = min(l, b[3]), max(h, b[2]); lo.append(l); hi.append(h)

    def sig(i):
        if i < 1:
            return None
        p, b, m, pm = bars[i - 1], bars[i], vs[i][0], vs[i - 1][0]
        if not mirror and p[4] < pm and b[2] >= m > b[4]:
            stop = b[2] + 0.01; r = stop - b[4]; tgt = max(lo[i], b[4] - 2 * r)
            return (-1, stop, tgt) if tgt < b[4] else None
        if mirror and p[4] > pm and b[3] <= m < b[4]:
            stop = b[3] - 0.01; r = b[4] - stop; tgt = min(hi[i], b[4] + 2 * r)
            return (1, stop, tgt) if tgt > b[4] else None
        return None
    return sig


def s21_4(bars, mirror=False):
    n = len(bars)
    def swing(k, hi=True):
        if k < 2 or k > n - 3:
            return False
        v = bars[k][2] if hi else bars[k][3]
        nb = [bars[j][2] if hi else bars[j][3] for j in (k - 2, k - 1, k + 1, k + 2)]
        return all(v > x for x in nb) if hi else all(v < x for x in nb)
    used = set()

    def sig(i):
        known = [k for k in range(2, i - 1) if k + 2 <= i and swing(k, not mirror)]
        if len(known) < 2:
            return None
        k1, k2 = known[-2], known[-1]
        if (k1, k2) in used:
            return None
        b = bars[i]
        if not mirror:
            h1, h2 = bars[k1][2], bars[k2][2]
            if h2 >= h1:
                return None
            L = min(x[3] for x in bars[k1:k2 + 1])
            if b[4] < L and all(x[4] >= L for x in bars[k2 + 2:i]):
                used.add((k1, k2))
                return (-1, h2 + 0.01, b[4] - (h1 - L))
        else:
            l1, l2 = bars[k1][3], bars[k2][3]
            if l2 <= l1:
                return None
            H = max(x[2] for x in bars[k1:k2 + 1])
            if b[4] > H and all(x[4] <= H for x in bars[k2 + 2:i]):
                used.add((k1, k2))
                return (1, l2 - 0.01, b[4] + (H - l1))
        return None
    return sig


def build(days):
    R = {k: {} for k in ("S1", "S1t", "S1b", "S2", "S2m", "S2x", "S3", "S3m", "S4", "S4m")}
    for d, bars in days:
        if d in cm.EARLY or len(bars) < 60:
            continue
        vs = vwap_sd(bars)
        f5, v5 = five(bars, vs)
        for key, f, bb in (("S1", s21_1(bars), bars), ("S1t", s21_1(bars, "trend"), bars),
                           ("S1b", s21_1(bars, "balance"), bars), ("S2", s21_2(f5), f5),
                           ("S2m", s21_2(f5, True), f5), ("S2x", s21_2(bars), bars),
                           ("S3", s21_3(f5, v5), f5), ("S3m", s21_3(f5, v5, True), f5),
                           ("S4", s21_4(f5), f5), ("S4m", s21_4(f5, True), f5)):
            t = run_day(d, bb, f)
            if t:
                R[key][d] = t
    return R


NAMES = {"S1": "S21-1 VWAP Wave, both halves", "S1t": "  info: trend half only", "S1b": "  info: balance half only",
         "S2": "S21-2 two big red 5-min candles, short", "S2m": "  control S21-2m: mirror long",
         "S2x": "  info: same on 1-minute candles", "S3": "S21-3 VWAP rejection short, 5-min",
         "S3m": "  control S21-3m: mirror long", "S4": "S21-4 lower-high break short, 5-min",
         "S4m": "  control S21-4m: mirror long"}


def main():
    L, RQ = {}, None
    for sym in ("QQQ", "SPY"):
        days, prev = ie.load(sym)
        alld = [d for d, _ in days]
        print("\n==== %s 1-minute, %s to %s, %d days" % (sym, alld[0], alld[-1], len(alld)))
        R = build(days)
        for k in NAMES:
            if sym == "SPY" and k not in ("S1", "S2", "S3", "S4"):
                continue
            L[k, sym] = b47.show_1x(NAMES[k], R[k], alld)
        if sym == "QQQ":
            RQ = R
            L["C2"] = b47.show_1x("  control: Card 2 plain", b48.card2_flow(days, prev, {}, None), alld)
    print("\n==== G6 cost stress (QQQ)")
    g6 = {k: cs.g6(k, RQ[k]) for k in ("S1", "S2", "S3", "S4")}
    print("\n==== gates (G5 not run: market hours)")
    for k, ctl in (("S1", "C2"), ("S2", ("S2m", "QQQ")), ("S3", ("S3m", "QQQ")), ("S4", ("S4m", "QQQ"))):
        b48.verdict(k, L[k, "QQQ"], L[ctl], L[k, "SPY"][0.01][0]["total_pct"] > 0, g6[k])


if __name__ == "__main__":
    main()
