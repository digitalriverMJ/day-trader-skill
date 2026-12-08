"""Strategy batch 70: S21-5 the Thermostat regime switch (scout run 21, slot 5). Research only.
RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN OF THIS BATCH (8 Dec 2026, after the close, scout routine).

Source (Reported, FMZ quant forum, fmz.com/bbs-topic/9891 and its dev.to repost; pages not opened): the
Choppy Market Index CMI(30) picks the mode. CMI below 20: swing mode, trades KD(9,3,3): long when K > D and
D < 30, short when K < D and D > 70. CMI 20 or more: trend mode, Bollinger breakout: long on a close above the
upper band, short below the lower band. The source's orders are stop-and-reverse (BPK / SPK). Its Bollinger
settings, stop values, bar period and any intraday rule were NOT found. Every value below that the source does
not give is Judgment, fixed now: Bollinger (20, 2) (Bollinger's own defaults); CMI on daily bars known before the
open (the day's mode); the trend-mode exit on a close back through the middle band (the helper's port); stops.
It is also an exact form of Jose's open "regime switch" item (5 Dec 2026, never tested).

Data: QQQ (SPY for travel) 1-minute SIP bars 2016-2026 rolled to 5-minute bars; daily bars for CMI. Early-close
days skipped (indicators still carried through them). Costs $0.0035 a share + 1 cent each side (also 2 cents).
1x the account per position.
CMI(30) for day t = |close(t-1) - close(t-30)| / (highest high - lowest low of days t-30..t-1) x 100.
5-minute indicators carried across sessions: RSV(9) = (C - lowest low 9) / (highest high 9 - lowest low 9) x 100
(50 if flat); K = (2K + RSV) / 3; D = (2D + K) / 3 (start 50); Bollinger mid = mean of 20 closes, bands +/- 2
population standard deviations.
Engine: decisions at a 5-minute close, filled at the next 1-minute open; one position, stop-and-reverse. New
entries only from closes at 10:00 to 15:30. Swing mode: long when (K > D and D < 30) and not long; short when
(K < D and D > 70) and not short (each reverses an open position). Trend mode: long when C > upper and not long,
short when C < lower and not short; a long also exits on a close below the middle band (short: above). Flat at
the 15:55 minute's open. Stop versions: none (source shape), or 1 x R5 beyond the entry, R5 = the mean 5-minute
bar range over the previous 14 sessions (a minute opening beyond it exits at its open; otherwise at the stop).
A stopped trade can re-enter at the next 5-minute close if its signal still holds.

Lines (version chosen on 2016-2022 only, highest t at 1 cent, at least 40 trades there):
  S21-5A Thermostat: CMI < 20 days trade the swing mode, other days the trend mode. Stop {none, 1 x R5}.
  S21-5B Jose's regime switch: CMI >= 20 days trade Card 2 exactly as the research engine runs it (1x, 1-minute,
     signals at :00 and :30); CMI < 20 days trade only the swing-mode KD fade. Stop {none, 1 x R5} (swing part).
Controls: (1) random mode: each day's mode drawn at random with the same share of swing days, 20 seeds, mean
  (the real question: does CMI choose better than chance); (2) information: each mode on every day; for B also
  plain Card 2, which B must beat on t (G3).
Information (not choosable): A with CMI(30) on the 5-minute bars themselves (the mode can change during the day).
Gates: G1 t >= 3 at 1 cent; G2 2023+ positive with t >= 2; G3 beats the random-mode control (and plain Card 2 for
  B) and positive at 2 cents; G4 SPY positive; G6 positive at 2x commission + 2 cents; G5 shuffle only for a D1
  line. D1 / D2 / D3 as before. Prior (Judgment): low; both building blocks (Bollinger breakout S24-3, and the
  oscillator fades) have failed alone on QQQ.
"""
import bisect
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as cm  # noqa: E402
import cost_stress as cs  # noqa: E402
import index_engine as ie  # noqa: E402
import run_batch47 as b47  # noqa: E402
import run_batch48 as b48  # noqa: E402
import run_batch64 as b64  # noqa: E402
import run_batch65 as b65  # noqa: E402

SEEDS = 20


def daily_cmi(daily, ir, n=30):
    if ir is None or ir < n + 1:
        return None
    w = daily[ir - n:ir]
    rng = max(r[2] for r in w) - min(r[3] for r in w)
    return abs(daily[ir - 1][4] - daily[ir - n][4]) / rng * 100 if rng > 0 else None


class Ind(object):
    """5-minute indicators carried across sessions."""

    def __init__(self):
        self.h, self.l, self.c = [], [], []
        self.K = self.D = 50.0

    def push(self, x):
        self.h.append(x[2]); self.l.append(x[3]); self.c.append(x[4])
        for a in (self.h, self.l, self.c):
            if len(a) > 40:
                a.pop(0)
        hh, ll = max(self.h[-9:]), min(self.l[-9:])
        rsv = (x[4] - ll) / (hh - ll) * 100 if hh > ll else 50.0
        self.K = (2 * self.K + rsv) / 3.0
        self.D = (2 * self.D + self.K) / 3.0
        cc = self.c[-20:]
        mid = sum(cc) / len(cc)
        sd = (sum((v - mid) ** 2 for v in cc) / len(cc)) ** 0.5
        cmi = None
        if len(self.c) >= 30:
            r = max(self.h[-30:]) - min(self.l[-30:])
            cmi = abs(self.c[-1] - self.c[-30]) / r * 100 if r > 0 else None
        return {"K": self.K, "D": self.D, "mid": mid, "up": mid + 2 * sd, "lo": mid - 2 * sd, "cmi": cmi,
                "ok": len(self.c) >= 20}


def day_sim(d, bars, b5, snap, mode_of, r5, use_stop, ek):
    """mode_of(i) -> 'swing' / 'trend'. snap[i] = indicator dict at 5-minute bar i. Returns trades list."""
    ts1 = [x[0] for x in bars]
    t10, t1530 = cm.ts_at(d, "10:00"), cm.ts_at(d, "15:30")
    pos, ent, stp, pending, trades = 0, None, None, None, []

    def close(px):
        trades.append((ent, px, float(pos)))

    for i in range(len(b5)):
        k0 = bisect.bisect_left(ts1, b5[i][0])
        k1 = bisect.bisect_left(ts1, b5[i][0] + 300)
        if k0 >= ek:
            break
        if pending is not None:
            px = bars[k0][1]
            if pos and pending != pos:
                close(px)
                pos = 0
            if pending and pending != pos:
                pos, ent = pending, px
                stp = (px - pos * r5) if (use_stop and r5) else None
            pending = None
        for k in range(k0, min(k1, ek)):
            if pos and stp is not None:
                o, h, lo = bars[k][1], bars[k][2], bars[k][3]
                if pos > 0 and (o <= stp or lo <= stp):
                    close(min(o, stp)); pos = 0
                elif pos < 0 and (o >= stp or h >= stp):
                    close(max(o, stp)); pos = 0
        if k1 >= ek:
            break
        s = snap[i]
        if not s["ok"]:
            continue
        tclose = b5[i][0] + 300
        can_enter = t10 <= tclose <= t1530
        m = mode_of(i)
        c = b5[i][4]
        want = None
        if m == "swing":
            if s["K"] > s["D"] and s["D"] < 30 and pos != 1 and can_enter:
                want = 1
            elif s["K"] < s["D"] and s["D"] > 70 and pos != -1 and can_enter:
                want = -1
        elif m == "trend":
            if c > s["up"] and pos != 1 and can_enter:
                want = 1
            elif c < s["lo"] and pos != -1 and can_enter:
                want = -1
            elif pos == 1 and c < s["mid"]:
                want = 0
            elif pos == -1 and c > s["mid"]:
                want = 0
        if want is not None:
            pending = want
    if pos and ek < len(bars):
        close(bars[ek][1])
    return trades


def prepare(sym):
    days, prev = ie.load(sym)
    daily = b47.daily_rows(sym)
    drow = {r[0]: i for i, r in enumerate(daily)}
    ind = Ind()
    rng_hist = []
    per = []
    for d, bars in days:
        b5 = b64.five_min(bars)
        snap = [ind.push(x) for x in b5]
        ok = d not in cm.EARLY and len(bars) >= 300
        r5 = sum(rng_hist[-14:]) / 14 if len(rng_hist) >= 14 else None
        if ok:
            per.append({"d": d, "bars": bars, "b5": b5, "snap": snap, "r5": r5,
                        "cmi": daily_cmi(daily, drow.get(d.isoformat())), "ek": b65.exit_index(bars, d, 1)})
        rng_hist.append(sum(x[2] - x[3] for x in b5) / len(b5))
    c2 = b48.card2_flow(days, prev, {}, None)
    return per, [d for d, _ in days], c2


def mode_results(per, use_stop):
    """For each day: trades in swing mode all day, trend mode all day, and the 5-minute-CMI version."""
    out = {}
    for p in per:
        a = lambda m: day_sim(p["d"], p["bars"], p["b5"], p["snap"], lambda i: m, p["r5"], use_stop, p["ek"])  # noqa: E731
        intr = day_sim(p["d"], p["bars"], p["b5"], p["snap"],
                       lambda i: None if p["snap"][i]["cmi"] is None else ("swing" if p["snap"][i]["cmi"] < 20 else "trend"),
                       p["r5"], use_stop, p["ek"])
        out[p["d"]] = {"swing": a("swing"), "trend": a("trend"), "intra": intr, "cmi": p["cmi"]}
    return out


def build(MR, c2, line, mode_pick):
    """line 'A' or 'B'; mode_pick(d, cmi) -> 'swing' / 'trend' / None. Returns {d: trades}."""
    res = {}
    for d, v in MR.items():
        m = mode_pick(d, v["cmi"])
        if m is None:
            continue
        if m == "swing":
            tr = v["swing"]
        else:
            tr = v["trend"] if line == "A" else c2.get(d, [])
        if tr:
            res[d] = tr
    return res


def by_cmi(d, cmi):
    return None if cmi is None else ("swing" if cmi < 20 else "trend")


def random_ctl(MR, c2, line, alld, share, tag):
    tots, ts = [], []
    for s in range(SEEDS):
        rng = random.Random("b70-%s-%d" % (tag, s))
        pick = {d: ("swing" if rng.random() < share else "trend") for d, v in MR.items() if v["cmi"] is not None}
        res = build(MR, c2, line, lambda d, cmi: pick.get(d))
        f = b64.qstats(res, alld)[0]
        tots.append(f.get("total_pct", 0.0)); ts.append(f.get("t", 0.0))
    mt, mtt = sum(tots) / SEEDS, sum(ts) / SEEDS
    print("  %-50s 1 c | mean of %d seeds: total %+7.1f%% t %5.2f" % ("  control: mode drawn at random (same share)", SEEDS, mt, mtt))
    return {0.01: ({"total_pct": mt, "t": mtt}, None, None)}


def ntr(res):
    return sum(len(v) for v in res.values())


def main():
    per, alld, c2 = prepare("QQQ")
    sper, sdays, sc2 = prepare("SPY")
    print("==== QQQ %s to %s, %d days" % (alld[0], alld[-1], len(alld)))
    MR = {st: mode_results(per, st) for st in (False, True)}
    SMR = {st: mode_results(sper, st) for st in (False, True)}
    known = [v["cmi"] for v in MR[False].values() if v["cmi"] is not None]
    share = sum(1 for x in known if x < 20) / len(known)
    print("  swing-mode days (daily CMI(30) < 20): %.1f%% of %d days with a CMI" % (share * 100, len(known)))
    out = []
    for line, title in (("A", "S21-5A Thermostat"), ("B", "S21-5B regime switch (Card 2 / KD fade)")):
        print("\n==== %s: versions, 2016-2022 only, 1 cent" % title)
        best = None
        for st in (False, True):
            res = build(MR[st], c2, line, by_cmi)
            n_a = sum(len(v) for d, v in res.items() if d.year < 2023)
            sa = b64.qstats(res, alld)[2]
            print("  stop %-6s | trades 2016-22 %5d (all %5d) | total %+7.1f%% t %5.2f"
                  % ("1xR5" if st else "none", n_a, ntr(res), sa.get("total_pct", 0.0), sa.get("t", 0.0)))
            if n_a >= 40 and sa and (best is None or sa["t"] > best[2]):
                best = (st, res, sa["t"])
        if best is None:
            print("  no version with 40+ trades in 2016-2022")
            continue
        st, res, _t = best
        name = "%s, stop %s" % (title, "1xR5" if st else "none")
        print("\n-- chosen: %s" % name)
        ln = b47.show_1x(name, res, alld)
        ctl = random_ctl(MR[st], c2, line, alld, share, line)
        b47.show_1x("  info: swing mode on every day", build(MR[st], c2, "A", lambda d, cmi: "swing" if cmi is not None else None), alld)
        if line == "A":
            b47.show_1x("  info: trend mode on every day", build(MR[st], c2, "A", lambda d, cmi: "trend" if cmi is not None else None), alld)
            intr = {d: v["intra"] for d, v in MR[st].items() if v["intra"]}
            b47.show_1x("  info: CMI on the 5-minute bars (mode can change)", intr, alld)
            plain = None
        else:
            plain = b47.show_1x("  plain Card 2 (research engine, 1x)", {d: v for d, v in c2.items() if d in MR[st]}, alld)
        sres = build(SMR[st], sc2, line, by_cmi)
        sl = b47.show_1x("  SPY travel: same rule", sres, sdays)
        g6 = cs.g6(name, res)
        out.append((name, ln, ctl, sl[0.01][0]["total_pct"] > 0, g6, plain))
    print("\n==== gates (G5 only for a D1 line)")
    for name, ln, ctl, travel, g6, plain in out:
        b48.verdict(name, ln, ctl, travel, g6, plain)


if __name__ == "__main__":
    main()
