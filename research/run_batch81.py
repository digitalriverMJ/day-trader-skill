"""Batch 81: the three untested ideas from Jose's "VWAP reference pack rev 2" (Jose, 10 Dec 2026 about
22:00 NY on 9 Dec: "back test where it gets right what we haven't done").
Research only. RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN OF THIS BATCH. Three ideas, three gated
lines, each judged on its own; three ideas in the tally. Nothing here changes a card or a running line.

Data: QQQ 1-minute SIP bars 2016-2026 (SPY for G4 travel), regular hours 09:30-16:00 New York.
Early-close days are skipped, and so is any day whose previous session was an early close.
1x of $100,000 per trade, flat every night. Costs $0.0035 a share + 1 cent each side (also 2 cents).

Yesterday's value area (shared by V and D; source: CBOT "Market Profile" 1996 handbook, 70% range
calculation, as summarised in the pack, Reported):
  Rows of $0.05 with edges at multiples of $0.05. Each 1-minute bar of the previous regular session
  spreads its volume over the rows its low-high range covers, in proportion to the overlap (a bar with
  high == low puts it all in its row). This is a bar approximation; the exact version needs every trade
  (see --exact below, information only).
  POC = the row with the most volume (first one on a tie). Value area: start at the POC; compare the
  volume of the next two rows above with the next two rows below and add the larger pair (above on a
  tie; one row when only one is left on a side); repeat until the value area holds >= 70% of the
  session's volume. VAH = the top edge of its highest row, VAL = the bottom edge of its lowest row.
  Open location: today's 09:30 bar open > VAH is "above", < VAL is "below", else "inside".

V  (pack 8.7) Opening-range break split by where the day opened against yesterday's value.
   Opening range = the 09:30-09:44 bars, high ORH, low ORL (wick to wick, N = 15, the QuantCrawler rule
   quoted in "Indicators, properly" entry 10). Break = the first 1-minute bar from 09:45 to 15:29 that
   closes above ORH (long) or below ORL (short); one break a day. Entry at the next bar's open. Stop =
   the other side of the range (long: ORL, short: ORH). Target 1R from the fill. Out at the 15:55 open.
   A bar touching both stop and target counts as the stop; a bar opening beyond either fills at its open.
   THE LINE: only "breaks with room": a long break on a day that opened ABOVE yesterday's VAH, a short
   break on a day that opened BELOW yesterday's VAL. Every other break is skipped.
   plain   the same breaks on every day (the unconditional opening-range break). G3 asks V to beat it on t.
   info    breaks on days that opened INSIDE value (the pack's "opening range trap"; its prediction:
           worse than V and worse than plain); breaks against the open (long on a below-value day,
           short on an above-value day).

D  (pack 3.2 and 8.6) Dalton's 80 percent rule.
   Day opens outside yesterday's value area. 30-minute periods start at 09:30, 10:00, ... Signal: the
   first time two periods in a row both CLOSE inside the value area (VAL <= the close of the period's
   last minute <= VAH); the second of them must end by 15:00. Entry at the next bar's open, toward the
   far edge: a day that opened above value goes SHORT with target VAL; one that opened below goes LONG
   with target VAH. Stop 1 cent beyond the extreme of the two inside periods on the side the day came
   from (short: their highest high + 0.01; long: their lowest low - 0.01). No trade if the entry is
   already at or beyond the target, or on the wrong side of the stop. Out at the 15:55 open. One a day.
   info    target the POC instead of the far edge; value area 60% and 80% instead of 70%; "traverse odds":
           of the signals, the share that reach the far edge by 15:55 (no stop) against the share that
           reach a price the same distance the OTHER way (the pack quotes 42-52% on futures and "barely
           better than a price the same distance the other way").

I  (pack 7.5) Initial-balance failure, the failure version only (the continuation version is a VWAP
   pullback, whose family failed in batches 63, 72, 72b, 72c and 74, and its "holding outside the
   balance" has no rule).
   IB = the 09:30-10:29 bars, high IBH, low IBL, midpoint IBM. The first 1-minute close outside the IB
   from the 10:30 bar on is the break (one a day, the first side). Failure = the first later 1-minute
   close back inside the IB, on a bar ending by 15:00. Entry at the next bar's open AGAINST the break
   (break up -> short). Stop = the extreme since the break (break up: highest high from the break bar
   to the failure bar) + 1 cent beyond. Target = IBM. No trade if the entry is already past IBM. Out at
   the 15:55 open. One a day.
   info    the continuation: enter WITH the break at the next bar's open, stop at IBM, no target, out
           15:55; the failure line split by where the day opened against yesterday's value.

Controls (each line): random entries: for every trade, a random entry minute on the same day at or after
its entry (before 15:30), same side, same stop distance and target distance in %, out 15:55; 20 seeds,
mean. G3 requires beating it.
Gates: G1 t >= 3 at 1 cent; G2 2023+ positive with t >= 2; G3 beats random (and plain, for V), positive at
2 cents; G4 SPY positive; G6 positive at 2x commission + 2 cents. G5 shuffle only for a D1 line, never in
market hours. D1 / D2 / D3 as before. Also printed (information): trades, win rate, mean R after costs.

--exact (information only, run once after the main run): on 12 days drawn with seed 81 from 2016-2026,
fetch every consolidated trade of the session from the Alpaca data API (feed sip, 09:30:00-15:59:59 New
York, all condition codes kept: Judgment), build the same $0.05-row value area from trade prices and
sizes, and print the bar approximation's error on POC, VAH and VAL in cents, and on how many of the
NEXT days the open location (above / inside / below) differs. The pack asks for both versions; a
result that only exists in one is an artefact.
--exact --clean (added AFTER the first --exact run, disclosed): the first run kept every condition code and
showed trade-level profiles several dollars off on some days. Cause, found by inspection of 2024-04-19:
large prints that do not update the last sale (average price W, derivatively priced 4, qualified
contingent 7 and V, out of sequence Z, and similar) carry stale prices. --clean drops trades with any of
the codes in OFF_PRICE before building the profile. Information only, like the first run.

Prior (Judgment): low to middling. Our opening-range breaks lost unconditionally (Card 38/45 family,
batch 46); a filter can only help if the losing breaks really sit on inside-value days. The 80% rule
has been re-counted near a coin flip on futures. The IB failure has a target close to the entry
(the midpoint), which helps the hit rate and hurts the payoff.
"""
import bisect
import json
import os
import random
import sys
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as cm  # noqa: E402
import cost_stress as cs  # noqa: E402
import index_engine as ie  # noqa: E402
import run_batch47 as b47  # noqa: E402
import run_batch48 as b48  # noqa: E402
import run_batch64 as b64  # noqa: E402
import run_batch65 as b65  # noqa: E402
import run_batch72 as b72  # noqa: E402

ROW = 0.05
SEEDS = 20
FAR = 1e9


# ------------------------------------------------------------------ value area
def rows_from_bars(bars):
    vol = {}
    for b in bars:
        h, lo, v = b[2], b[3], b[5]
        if v <= 0:
            continue
        r0, r1 = int(round(lo / ROW, 6) // 1), int(round(h / ROW, 6) // 1)
        if r1 >= round(h / ROW, 6) and r1 > r0:
            r1 -= 1                     # a high exactly on an edge belongs to the row below
        if h <= lo or r0 == r1:
            vol[r0] = vol.get(r0, 0.0) + v
            continue
        for r in range(r0, r1 + 1):
            ov = max(0.0, min(h, (r + 1) * ROW) - max(lo, r * ROW))
            if ov > 0:
                vol[r] = vol.get(r, 0.0) + v * ov / (h - lo)
    return vol


def value_area(vol, pct=0.70):
    if not vol:
        return None
    lo_r, hi_r = min(vol), max(vol)
    tot = sum(vol.values())
    poc = max(range(lo_r, hi_r + 1), key=lambda r: (vol.get(r, 0.0), -r))
    a = z = poc
    got = vol.get(poc, 0.0)
    while got < pct * tot and (a > lo_r or z < hi_r):
        up = [r for r in (z + 1, z + 2) if r <= hi_r]
        dn = [r for r in (a - 1, a - 2) if r >= lo_r]
        vu = sum(vol.get(r, 0.0) for r in up)
        vd = sum(vol.get(r, 0.0) for r in dn)
        if up and (not dn or vu >= vd):
            z = up[-1]; got += vu
        else:
            a = dn[-1]; got += vd
    return {"poc": (poc + 0.5) * ROW, "vah": (z + 1) * ROW, "val": a * ROW}


def prior_va(days, pct=0.70, rows_fn=rows_from_bars):
    out = {}
    for k in range(1, len(days)):
        d0, b0 = days[k - 1]
        d1, _b1 = days[k]
        if d0 in cm.EARLY or d1 in cm.EARLY:
            continue
        va = value_area(rows_fn(b0), pct)
        if va:
            out[d1] = va
    return out


def where(o, va):
    return "above" if o > va["vah"] else "below" if o < va["val"] else "inside"


def idx_at(bars, d, hhmm):
    return bisect.bisect_left([b[0] for b in bars], cm.ts_at(d, hhmm))


# ------------------------------------------------------------------ V: opening-range break
def orb_trade(d, bars):
    i45 = idx_at(bars, d, "09:45")
    if i45 < 10:
        return None
    H = max(b[2] for b in bars[:i45]); L = min(b[3] for b in bars[:i45])
    ek = b65.exit_index(bars, d, 1)
    t1530 = cm.ts_at(d, "15:30")
    for j in range(i45, len(bars) - 1):
        if bars[j][0] >= t1530:
            return None
        c = bars[j][4]
        side = 1 if c > H else -1 if c < L else 0
        if not side:
            continue
        e = j + 1
        px = bars[e][1]
        stop = L if side > 0 else H
        r = (px - stop) * side
        if r <= 0:
            return None
        tgt = px + side * r
        x, how, _xj = b72.manage(bars, e, side, px, stop, tgt, ek)
        return {"e": e, "px": px, "x": x, "how": how, "side": side, "stop": stop, "tgt": tgt}
    return None


def run_v(days, va, mode):
    res, tr, alld = {}, {}, []
    for d, bars in days:
        if d not in va or len(bars) < 300:
            continue
        alld.append(d)
        a = orb_trade(d, bars)
        if not a:
            continue
        loc = where(bars[0][1], va[d])
        room = (a["side"] > 0 and loc == "above") or (a["side"] < 0 and loc == "below")
        against = (a["side"] > 0 and loc == "below") or (a["side"] < 0 and loc == "above")
        keep = {"plain": True, "room": room, "inside": loc == "inside", "against": against}[mode]
        if keep:
            res[d] = [(a["px"], a["x"], float(a["side"]))]
            tr[d] = (bars, [a])
    return res, tr, alld


# ------------------------------------------------------------------ D: Dalton 80% rule
def dalton_trade(d, bars, va, target="far", nostop=False):
    loc = where(bars[0][1], va)
    if loc == "inside":
        return None
    ek = b65.exit_index(bars, d, 1)
    ts = [b[0] for b in bars]
    t15 = cm.ts_at(d, "15:00")
    starts = []
    k = 0
    while True:
        s = cm.ts_at(d, "09:30") + k * 1800
        if s >= t15:
            break
        starts.append(s); k += 1
    per = []
    for s in starts:
        i0 = bisect.bisect_left(ts, s); i1 = bisect.bisect_left(ts, s + 1800)
        if i1 - i0 < 20:
            per.append(None); continue
        seg = bars[i0:i1]
        per.append((i0, i1, seg[-1][4], max(b[2] for b in seg), min(b[3] for b in seg)))
    for p in range(1, len(per)):
        a, b = per[p - 1], per[p]
        if not a or not b:
            continue
        if not (va["val"] <= a[2] <= va["vah"] and va["val"] <= b[2] <= va["vah"]):
            continue
        e = b[1]
        if e >= len(bars) or e >= ek:
            return None
        px = bars[e][1]
        if loc == "above":
            side, stop = -1, max(a[3], b[3]) + 0.01
            tgt = va["val"] if target == "far" else va["poc"]
        else:
            side, stop = 1, min(a[4], b[4]) - 0.01
            tgt = va["vah"] if target == "far" else va["poc"]
        if (tgt - px) * side <= 0 or (px - stop) * side <= 0:
            return None
        if nostop:
            stop = -side * FAR
        x, how, xj = b72.manage(bars, e, side, px, stop, tgt, ek)
        return {"e": e, "px": px, "x": x, "how": how, "side": side, "stop": stop, "tgt": tgt, "loc": loc}
    return None


def run_d(days, va, target="far"):
    res, tr, alld = {}, {}, []
    for d, bars in days:
        if d not in va or len(bars) < 300:
            continue
        alld.append(d)
        a = dalton_trade(d, bars, va[d], target)
        if a:
            res[d] = [(a["px"], a["x"], float(a["side"]))]
            tr[d] = (bars, [a])
    return res, tr, alld


def traverse_odds(days, va):
    n = far = other = 0
    for d, bars in days:
        if d not in va or len(bars) < 300:
            continue
        a = dalton_trade(d, bars, va[d], "far", nostop=True)
        if not a:
            continue
        n += 1
        dist = abs(a["tgt"] - a["px"])
        ek = b65.exit_index(bars, d, 1)
        seg = bars[a["e"]:ek]
        if not seg:
            continue
        hi = max(b[2] for b in seg); lo = min(b[3] for b in seg)
        if a["side"] < 0:
            far += lo <= a["tgt"]; other += hi >= a["px"] + dist
        else:
            far += hi >= a["tgt"]; other += lo <= a["px"] - dist
    return n, far, other


# ------------------------------------------------------------------ I: initial-balance failure
def ib_trade(d, bars, mode="fail"):
    i0 = idx_at(bars, d, "10:30")
    if i0 < 50:
        return None
    H = max(b[2] for b in bars[:i0]); L = min(b[3] for b in bars[:i0]); M = (H + L) / 2.0
    ek = b65.exit_index(bars, d, 1)
    t15 = cm.ts_at(d, "15:00")
    brk, bside = None, 0
    for j in range(i0, len(bars) - 1):
        if bars[j][0] + 60 > t15:
            return None
        c = bars[j][4]
        if brk is None:
            bside = 1 if c > H else -1 if c < L else 0
            if not bside:
                continue
            brk = j
            if mode == "cont":
                e = j + 1; px = bars[e][1]
                if (px - M) * bside <= 0:
                    return None
                x, how, _xj = b72.manage(bars, e, bside, px, M, bside * FAR, ek)
                return {"e": e, "px": px, "x": x, "how": how, "side": bside, "stop": M, "tgt": bside * FAR}
            continue
        back = (bside > 0 and c < H) or (bside < 0 and c > L)
        if not back:
            continue
        e = j + 1; px = bars[e][1]; side = -bside
        seg = bars[brk:j + 1]
        stop = (max(b[2] for b in seg) + 0.01) if bside > 0 else (min(b[3] for b in seg) - 0.01)
        if (M - px) * side <= 0 or (px - stop) * side <= 0:
            return None
        x, how, _xj = b72.manage(bars, e, side, px, stop, M, ek)
        return {"e": e, "px": px, "x": x, "how": how, "side": side, "stop": stop, "tgt": M}
    return None


def run_i(days, mode="fail", va=None, want=None):
    res, tr, alld = {}, {}, []
    for d, bars in days:
        if d in cm.EARLY or len(bars) < 300:
            continue
        if va is not None and d not in va:
            continue
        alld.append(d)
        if want and where(bars[0][1], va[d]) != want:
            continue
        a = ib_trade(d, bars, mode)
        if a:
            res[d] = [(a["px"], a["x"], float(a["side"]))]
            tr[d] = (bars, [a])
    return res, tr, alld


# ------------------------------------------------------------------ shared
def control(tr, alld):
    tots, ts = [], []
    for s in range(SEEDS):
        rng = random.Random("b81-%d" % s)
        res = {}
        for d, (bars, tl) in tr.items():
            a = tl[0]
            ts1 = [x[0] for x in bars]
            ek = b65.exit_index(bars, d, 1)
            z = min(bisect.bisect_left(ts1, cm.ts_at(d, "15:30")), ek)
            if a["e"] >= z:
                continue
            kk = rng.randrange(a["e"], z)
            px = bars[kk][1]
            sg = a["side"]
            sd = abs(a["stop"] / a["px"] - 1)
            stop = px * (1 - sd) if sg > 0 else px * (1 + sd)
            if abs(a["tgt"]) >= FAR:
                tgt = sg * FAR
            else:
                td = abs(a["tgt"] / a["px"] - 1)
                tgt = px * (1 + td) if sg > 0 else px * (1 - td)
            res[d] = [(px, b72.manage(bars, kk, sg, px, stop, tgt, ek)[0], float(sg))]
        f = b64.qstats(res, alld)[0]
        tots.append(f.get("total_pct", 0.0)); ts.append(f.get("t", 0.0))
    mt, mtt = sum(tots) / SEEDS, sum(ts) / SEEDS
    print("  %-50s 1 c | mean of %d seeds: total %+7.1f%% t %5.2f" % ("  control: random entries at/after the entry", SEEDS, mt, mtt))
    return {0.01: ({"total_pct": mt, "t": mtt}, None, None)}


def rstats(name, tr):
    rs, wins = [], 0
    for _d, (_b, tl) in tr.items():
        a = tl[0]
        risk = abs(a["px"] - a["stop"])
        if risk <= 0 or risk >= FAR / 2:
            continue
        cost = 2 * (b47.COMM + 0.01)
        r = ((a["x"] - a["px"]) * a["side"] - cost) / risk
        rs.append(r); wins += r > 0
    if rs:
        hows = {}
        for _d, (_b, tl) in tr.items():
            hows[tl[0]["how"]] = hows.get(tl[0]["how"], 0) + 1
        print("  info: %-44s trades %4d | win rate %4.1f%% | mean R after 1 c costs %+.3f | exits %s"
              % (name, len(rs), 100.0 * wins / len(rs), sum(rs) / len(rs),
                 ", ".join("%s %d" % kv for kv in sorted(hows.items()))))


def gate(tag, name, res, tr, alld, sres, sdays, plain=None):
    line = b47.show_1x(name, res, alld)
    ctl = control(tr, alld)
    rstats(name, tr)
    sp = b47.show_1x("  SPY travel: same rule", sres, sdays)
    g6 = cs.g6(name, res)
    b48.verdict(tag, line, ctl, sp[0.01][0]["total_pct"] > 0, g6, plain=plain)


def main():
    q, _p = ie.load("QQQ")
    s, _p = ie.load("SPY")
    print("==== QQQ %s to %s" % (q[0][0], q[-1][0]))
    vq, vs = prior_va(q), prior_va(s)
    locs = {}
    for d, bars in q:
        if d in vq:
            locs[where(bars[0][1], vq[d])] = locs.get(where(bars[0][1], vq[d]), 0) + 1
    print("  info: QQQ opens vs yesterday's 70%% value area: %s" % locs)

    print("\n==== V: 15-minute opening-range break, only with room (long above value, short below)")
    vr, vt, va_ = run_v(q, vq, "room")
    pr, pt, _a = run_v(q, vq, "plain")
    plain = b47.show_1x("  plain: every opening-range break", pr, va_)
    rstats("plain", pt)
    for m in ("inside", "against"):
        r_, t_, _a = run_v(q, vq, m)
        b47.show_1x("  info: breaks on %s days" % m, r_, va_)
        rstats(m, t_)
    sr, _t, sd = run_v(s, vs, "room")
    gate("V", "V opening-range break with room", vr, vt, va_, sr, sd, plain=plain)

    print("\n==== D: Dalton 80% rule, back inside for two 30-minute periods, target the far edge")
    dr, dt, da = run_d(q, vq)
    sr, _t, sd = run_d(s, vs)
    gate("D", "D Dalton 80% rule", dr, dt, da, sr, sd)
    r_, t_, _a = run_d(q, vq, "poc")
    b47.show_1x("  info: target the POC", r_, da)
    rstats("target POC", t_)
    for pct in (0.60, 0.80):
        vv = prior_va(q, pct)
        r_, t_, a_ = run_d(q, vv)
        b47.show_1x("  info: value area %d%%" % round(pct * 100), r_, a_)
        rstats("value area %d%%" % round(pct * 100), t_)
    n, far, other = traverse_odds(q, vq)
    if n:
        print("  info: traverse odds (no stop, by 15:55): %d signals | far edge reached %.1f%% | same distance the other way %.1f%%"
              % (n, 100.0 * far / n, 100.0 * other / n))

    print("\n==== I: initial-balance failure, back inside after the first break, target the midpoint")
    ir, it, ia = run_i(q)
    sr, _t, sd = run_i(s)
    gate("I", "I initial-balance failure", ir, it, ia, sr, sd)
    r_, t_, _a = run_i(q, "cont")
    b47.show_1x("  info: continuation (with the break, stop IBM)", r_, ia)
    for w in ("above", "inside", "below"):
        r_, t_, a_ = run_i(q, "fail", vq, w)
        b47.show_1x("  info: failure on %s-value days" % w, r_, a_)
        rstats("failure, %s-value days" % w, t_)


# ------------------------------------------------------------------ --exact (information only)
OFF_PRICE = set("W47VZUTPCGHMNQR95B")


def fetch_trades(d, clean=False):
    base = "https://data.alpaca.markets/v2/stocks/QQQ/trades"
    st = cm.ts_at(d, "09:30"); en = cm.ts_at(d, "16:00")
    import datetime as dt
    s_iso = dt.datetime.utcfromtimestamp(st).strftime("%Y-%m-%dT%H:%M:%SZ")
    e_iso = dt.datetime.utcfromtimestamp(en - 1).strftime("%Y-%m-%dT%H:%M:%SZ")
    tok, vol, n = None, {}, 0
    while True:
        q = {"start": s_iso, "end": e_iso, "feed": "sip", "limit": 10000}
        if tok:
            q["page_token"] = tok
        req = urllib.request.Request(base + "?" + urllib.parse.urlencode(q), headers={
            "APCA-API-KEY-ID": os.environ.get("APCA_API_KEY_ID", "placeholder"),
            "APCA-API-SECRET-KEY": os.environ.get("APCA_API_SECRET_KEY", "placeholder")})
        js = json.load(urllib.request.urlopen(req, timeout=60))
        for t in js.get("trades") or []:
            if clean and OFF_PRICE & set(t.get("c") or []):
                continue
            r = int(round(t["p"] / ROW, 6) // 1)
            vol[r] = vol.get(r, 0.0) + t["s"]; n += 1
        tok = js.get("next_page_token")
        if not tok:
            return vol, n


def exact(clean=False):
    q, _p = ie.load("QQQ")
    days = [(d, b) for d, b in q if d not in cm.EARLY]
    nxt = {days[k][0]: days[k + 1] for k in range(len(days) - 1)}
    rng = random.Random(81)
    pick = sorted(rng.sample([d for d, _b in days[:-1]], 12))
    bars_of = dict(days)
    dp, dh, dl, diff = [], [], [], 0
    for d in pick:
        vb = value_area(rows_from_bars(bars_of[d]))
        vt, n = fetch_trades(d, clean)
        ve = value_area(vt)
        o = nxt[d][1][0][1]
        same = where(o, vb) == where(o, ve)
        diff += not same
        dp.append(abs(vb["poc"] - ve["poc"])); dh.append(abs(vb["vah"] - ve["vah"])); dl.append(abs(vb["val"] - ve["val"]))
        print("  %s trades %8d | bars POC %.2f VAH %.2f VAL %.2f | trades POC %.2f VAH %.2f VAL %.2f | next open %s / %s"
              % (d, n, vb["poc"], vb["vah"], vb["val"], ve["poc"], ve["vah"], ve["val"], where(o, vb), where(o, ve)), flush=True)
    med = lambda v: sorted(v)[len(v) // 2]
    print("  median error, cents: POC %.0f | VAH %.0f | VAL %.0f | next-day open location differs on %d of %d days"
          % (med(dp) * 100, med(dh) * 100, med(dl) * 100, diff, len(pick)))


if __name__ == "__main__":
    exact("--clean" in sys.argv) if "--exact" in sys.argv else main()
