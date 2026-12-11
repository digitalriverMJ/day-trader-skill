"""Strategy batch 93: v-qqq-bb-bounce, the trend-day lower-band bounce built from Fri 11 Dec 2026 (Jose).
Research only. RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN OF THIS BATCH (card
trader-desk/variant_cards/v-qqq-bb-bounce.json). The conditions were picked after a quick look at the same
data, so every result is in sample; forward paper or shadow trading is the real test.
Usage: python3 -I run_batch93.py <folder with QQQ-1min-YYYY.json> > trader/research/batch93_out.txt
"""
import datetime
import glob
import json
import statistics as st
import sys
import zoneinfo

NY = zoneinfo.ZoneInfo("America/New_York")
SLIP = 0.01
COMM = 0.0035
SHARES = 74


def trades(folder):
    out = []
    for f in sorted(glob.glob(folder + "/QQQ-1min-20*.json")):
        days = {}
        for r in json.load(open(f)):
            t = datetime.datetime.fromtimestamp(r[0], NY)
            hm = t.hour * 60 + t.minute
            if 570 <= hm < 960:
                days.setdefault(t.date(), []).append((hm, r[1], r[2], r[3], r[4], r[5]))
        prevc = None
        for day in sorted(days):
            b = days[day]
            if len(b) < 300 or prevc is None:
                prevc = b[-1][4] if b else prevc
                continue
            t = day_trade(b, prevc)
            if t:
                out.append((day, t))
            prevc = b[-1][4]
    return out


def day_trade(b, prevc):
    pv = v = pv2 = 0.0
    closes, hi, lo, armed = [], 0.0, 1e9, None
    for i, (hm, o, h, l, c, vol) in enumerate(b):
        tp = (h + l + c) / 3
        pv += tp * vol
        v += vol
        pv2 += tp * tp * vol
        vw = pv / v if v else c
        sd = max(pv2 / v - vw * vw, 0) ** 0.5 if v else 0
        closes.append(c)
        hi, lo = max(hi, h), min(lo, l)
        if len(closes) < 21:
            continue
        w = closes[-20:]
        m = sum(w) / 20
        lob = m - 2 * st.pstdev(w)
        if armed is None:
            rng = hi - lo
            if (630 <= hm <= 870 and c > prevc and c > vw and c < lob and (hi - c) / hi >= 0.004
                    and rng > 0 and (hi - l) / rng < 0.5):
                armed = {"i": i, "low": l, "vw": vw, "sd": sd, "lows": [l]}
            continue
        a = armed
        a["low"] = min(a["low"], l)
        a["lows"].append(l)
        if i - a["i"] > 10:
            armed = None
            continue
        if not (c > o and c > lob) or i + 1 >= len(b) or b[i + 1][0] > 955:
            continue
        entry = b[i + 1][1]
        stop = a["low"] * 0.9995
        risk = entry - stop
        if risk <= 0 or m <= entry:
            armed = None
            continue
        lows = a["lows"]
        mn = min(lows)
        k = lows.index(mn)
        feats = {
            "B": c / prevc - 1 > 0.01,
            "C": a["low"] >= (a["vw"] + a["sd"]) * 0.999,
            "D": any(abs(x - mn) / mn < 0.0003 for j, x in enumerate(lows) if abs(j - k) >= 2),
        }
        res = {}
        for name, tgt in (("mid", m), ("2R", entry + 2 * risk)):
            px = None
            for (hm2, o2, h2, l2, c2, _) in b[i + 1:i + 31]:
                if hm2 >= 955:
                    px = o2
                    break
                if o2 <= stop:
                    px = o2
                    break
                if l2 <= stop:
                    px = stop
                    break
                if h2 >= tgt:
                    px = tgt
                    break
            if px is None:
                px = b[min(i + 30, len(b) - 1)][4]
            gross = (px - entry) * SHARES
            cost = 2 * SLIP * SHARES + 2 * max(COMM * SHARES, 0.35)
            res[name] = (gross - cost, (px - entry) / risk)
        return {"feats": feats, "res": res, "entry": entry}
    return None


def report(rows, label):
    if not rows:
        print("%-34s trades 0" % label)
        return
    usd = [r[0] for r in rows]
    n = len(usd)
    a = sum(usd) / n
    s = st.pstdev(usd) or 1
    w = sum(1 for x in usd if x > 0)
    print("%-34s trades %4d  win %5.1f%%  total $%+9.0f  avg $%+7.2f  t %+.2f" % (label, n, 100 * w / n, sum(usd), a, a / (s / n ** 0.5)))


def main():
    ts = trades(sys.argv[1])
    print("Batch 93 v-qqq-bb-bounce, QQQ 1-min, %d sessions with a trade, 74 shares, after 1c slippage a side and commission" % len(ts))
    sets = {
        "A": lambda f: True,
        "B": lambda f: f["B"],
        "C": lambda f: f["C"],
        "D": lambda f: f["D"],
        "E": lambda f: f["B"] and f["C"] and f["D"],
    }
    for name, keep in sets.items():
        rows = [(t["res"]["mid"][0],) for d, t in ts if keep(t["feats"])]
        report(rows, "%s target mid band, all years" % name)
        for lo_y, hi_y in ((2016, 2021), (2022, 2026)):
            report([(t["res"]["mid"][0],) for d, t in ts if keep(t["feats"]) and lo_y <= d.year <= hi_y],
                   "   %d-%d" % (lo_y, hi_y))
    report([(t["res"]["2R"][0],) for d, t in ts], "A2R target 2R, all years")


if __name__ == "__main__":
    main()
