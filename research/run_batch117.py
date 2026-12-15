"""Batch 117: CAN JB-1 STOP ENTERING LATE? Entry timing with the same signal.
Jose, Tue 15 Dec 2026 about 12:10 ET: "Find out why JB1 is putting the trades on late ... By the time it puts the
trade on, the margins of win have gone. And then it starts chopping and it goes against it."
Today each JB-1 entry came after the move had already run some way in a few minutes, the stop was about as big as
the move already made, and price came back to the stop before going on. Batch 115 (faster / narrower bands) did not
help, so this batch keeps the signal and changes only WHEN and WHERE JB-1 gets in (and, in one variant, the stop).
Research only: no orders, no broker calls, nothing here changes trader-desk/, jb1_bb.py, a card or a trigger.
THESE RULES, VARIANTS, PARAMETERS, PERIODS AND THE PASS RULE WERE WRITTEN AND COMMITTED BEFORE THE FIRST RUN.

ENGINE, DESK, GATE, PERIODS: batch 115's, imported unchanged (research/run_batch115.py): batch 108's sim_desk with
the P400 exit (each line its own +$400 take; $100 risk at the line's stop; at +$200 lock +$100 then trail 0.5%;
flat 15:54), $750 daily loss limit on new entries, 1 cent a share a side; DESK = the ten lines + JB-1; gate as live
now (G.fn("LIVE") with JB-1 on F2, plus F2 checked on every line), no JB-1 daily cap; data from RESEARCH_DATA as
batch 88 loads it; dev 2016-2021, check 2022-2023, hold-out 2024-end.
THE ENGINE HERE (sim_desk117) is a copy of batch 108's sim_desk with three additions used only by the limit
variants: (a) a JB-1 limit order can be pending, and the engine visits every minute while it is; (b) on the minute
a limit order fills, the take is not checked and the best price moves only to that minute's close (the minute's
high / low may have come before the fill); the stop IS checked on that minute's low / high (the stop is assumed
hit after the fill when the minute reaches both); (c) per-trade notes for the report. For market variants it is
batch 108's sim_desk; this is checked (LIVE6 here vs batch 108's sim_desk: same trades and $, else FAILED CHECK).

JB-1 SIGNAL (unchanged, batch 109 / 115): Bollinger 20 closes, 2 population std, on the day's 1-minute bars from
09:30; signal bar i: close beyond the band with the middle band sloping the same way; no order when bar i+1 starts
at or after 15:30. Notation at the signal bar: M = middle band, B = the broken band (upper for a long, lower for a
short), C = close. "Run" = the move from the lowest low (long) / highest high (short) of the 10 bars i-9..i.
VARIANTS (entry / stop only; every stop is rounded to the cent away from the entry as live, $100 risk from the
actual fill to the stop, shares = floor(100 / risk), skipped when the risk is <= 0.02 or the stop is on the wrong
side; one JB-1 position at a time):
  LIVE6   market at the open of bar i+1 (as live). Stop M -/+ 0.10, at most 0.25% from the entry. Baseline.
  PB50    limit at (C + M) / 2. Stop M -/+ 0.10, at most 0.25% from the fill. Valid 10 bars (i+1..i+10).
  PBBAND  limit at B. Stop as PB50. Valid 10 bars.
  PBMID   limit at M + 0.10 (long) / M - 0.10 (short). Stop M -/+ 0.10 -/+ 0.15% of the fill price, at most 0.25%
          from the fill. Valid 15 bars.
  RUNCAP  as LIVE6, but the signal is skipped when the run to C is more than 0.30% of the run's starting extreme.
  TIGHT   market as LIVE6; stop = the signal bar's own low - 0.02 (long) / high + 0.02 (short), at most 0.25% from
          the entry.
  PB50RC  PB50 with RUNCAP's skip (the skip is decided at the signal bar).
LIMIT ORDER RULES (PB50, PBBAND, PBMID, PB50RC), frozen:
  The order is placed at the open of bar i+1 when JB-1 is flat (the same moment LIVE6 would enter) and the gate
  passes at that moment (Rule One and F2 read at the time LIVE6's entry would be read). While an order is pending
  or a JB-1 position is open, new JB-1 signals are ignored (the first order stands).
  Each minute from bar i+1 to the last valid bar: if the minute opens at or beyond the cancel level (the stop the
  order would have if filled at its limit), the order is cancelled ("stop first"); else it fills when the minute
  trades THROUGH the limit by at least 1 cent (long: low <= limit - 0.01; short: high >= limit + 0.01), at the
  limit, or at the open when the open is already beyond the limit. A minute starting at or after 15:30, or past the
  last valid bar, cancels it ("expired"). Limit prices are whole cents (a buy limit rounded down, a sell limit
  up). At the fill the $750 daily limit (and any line loser rule) is checked as for a market entry; the stop and
  shares come from the fill price. A smoke test on 40 recent days (crash and engine-equality only, no P&L read)
  was run before the commit.
INFORMATION ROW (not in the pass rule): NOJB = the ten lines without JB-1, same gate.
PASS RULE (frozen, batch 115's, DESK): a variant PASSES when the desk total $ beats LIVE6's in EACH of dev, check and
  hold-out AND its full-sample max drawdown is at most LIVE6's. Among passing variants, the highest hold-out total
  is named. Luck control (reported): moving block bootstrap of the day-by-day desk difference, blocks of 20 trade
  days, 1,000 draws, seed 117, vs LIVE6 and vs NOJB (full sample and hold-out); a pass with a full-sample share vs
  LIVE6 under 0.90 is flagged "could be luck".
ALSO REPORTED per variant: JB-1's own trades (count, won %, total, avg, drawdown, per period), limit fill rate
  (placed / filled / stop first / expired / skipped at the fill), average points already moved before the entry
  (run start to the entry price, points and % of price) and average risk per share.
TODAY (15 Dec 2026): not in the research data. If a Yahoo 1-minute QQQ file for today is present
  (scratchpad/b117/qqq_yahoo_1m_1d.json, or $B117_TODAY), JB-1 ALONE is replayed on it for every variant (bars that
  had closed by the file time only, missing minutes filled flat as batch 107; Rule One and the rest of the desk not
  modelled; a trade still open at the last bar is marked at its close). Live JB-1 signals today were 09:55 short,
  10:50 long, 11:07 long, 11:54 long (IEX bars; Yahoo bars can differ by a few cents).
A PASS is evidence only: jb1_bb.py stays as it is until Jose or Major decide; a change goes in as a new card version.
Usage: python3 -I research/run_batch117.py > trader/research/batch117_out.txt

AMENDMENTS: none.
"""
import bisect
import datetime as dt
import json
import math
import os
import sys
from zoneinfo import ZoneInfo

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_batch115 as b115  # noqa: E402

b112, b108, b108d, b109 = b115.b112, b115.b108, b115.b108d, b115.b109
b107, b105, b106, b95, b88 = b115.b107, b115.b105, b115.b106, b115.b95, b115.b88
PERIODS = b115.PERIODS
JB1 = b115.JB1
SEED = 117
NY = ZoneInfo("America/New_York")
COST, RISK, LOCK, TRAIL, DAY_LIMIT, ARM = b108.COST, b108.RISK, b108.LOCK, b108.TRAIL, b108.DAY_LIMIT, b108.ARM
MODES, cents_stop, entry_px = b108.MODES, b108.cents_stop, b108.entry_px
LAST_ENTRY_M = b109.LAST_ENTRY_M
BB_N, BB_K = 20, 2.0
MID_OFF = 0.10        # stop offset beyond the middle band
CAP = 0.0025          # stop at most 0.25% from the entry / fill
MIN_RISK = 0.02       # skip when the risk per share is at or under this
TICK = 0.01           # a limit fills only when a minute trades through it by this much
RUN_BARS = 10         # run measured over bars i-9..i
RUN_MAX = 0.0030      # RUNCAP: skip when the run to C is more than 0.30%
TIGHT_OFF = 0.02      # TIGHT: stop beyond the signal bar's own low / high
PCT_BEYOND = 0.0015   # PBMID: stop 0.15% of the fill price beyond M -/+ 0.10
VARIANTS = {
    "LIVE6": {"entry": "mkt", "stop": "mid", "runcap": False},
    "PB50": {"entry": "lim", "lim": "half", "stop": "mid", "win": 10, "runcap": False},
    "PBBAND": {"entry": "lim", "lim": "band", "stop": "mid", "win": 10, "runcap": False},
    "PBMID": {"entry": "lim", "lim": "mid", "stop": "midpct", "win": 15, "runcap": False},
    "RUNCAP": {"entry": "mkt", "stop": "mid", "runcap": True},
    "TIGHT": {"entry": "mkt", "stop": "tight", "runcap": False},
    "PB50RC": {"entry": "lim", "lim": "half", "stop": "mid", "win": 10, "runcap": True},
}
TESTED = [v for v in VARIANTS if v != "LIVE6"]
TODAY = dt.date(2026, 12, 15)
TODAY_FILE = os.path.join(b95.SCRATCH, "b117", "qqq_yahoo_1m_1d.json")


# ---------------------------------------------------------------- JB-1 signals and orders per variant

def raw_stop(V, side, M, P, sig_bar):
    """Stop before cents rounding, for an entry / fill at P."""
    if V["stop"] == "tight":
        x = sig_bar["l"] - TIGHT_OFF if side > 0 else sig_bar["h"] + TIGHT_OFF
    elif V["stop"] == "midpct":
        x = M - side * (MID_OFF + PCT_BEYOND * P)
    else:
        x = M - side * MID_OFF
    return max(x, P * (1 - CAP)) if side > 0 else min(x, P * (1 + CAP))


def jb_events117(D, V):
    """D['ev']['jb1'] = [(signal bar g, side, stop or None)]; D['jbo'][g + 1] = order / signal notes."""
    B = D["B"]
    k0 = next((i for i, b in enumerate(B) if b is not None and b["m"] >= 570), None)
    ev, jbo = [], {}
    if k0 is not None:
        sub = B[k0:]
        if all(b is not None for b in sub):
            c = [b["c"] for b in sub]
            for i in range(BB_N, len(sub) - 1):
                g = k0 + i
                if g + 1 >= D["F"]:
                    break
                if sub[i + 1]["m"] >= LAST_ENTRY_M:
                    break
                u, m, lo = b115.band(c, i, BB_N, BB_K)
                _, m0, _ = b115.band(c, i - 1, BB_N, BB_K)
                side = -1 if (c[i] < lo and m < m0) else (1 if (c[i] > u and m > m0) else 0)
                if not side:
                    continue
                w = sub[i - RUN_BARS + 1:i + 1]
                ext = min(x["l"] for x in w) if side > 0 else max(x["h"] for x in w)
                if V["runcap"] and side * (c[i] - ext) > RUN_MAX * ext:
                    continue
                note = {"i": g, "side": side, "M": m, "C": c[i], "ext": ext, "bar": sub[i]}
                if V["entry"] == "mkt":
                    P = sub[i + 1]["o"]
                    stop = raw_stop(V, side, m, P, sub[i])
                    if abs(P - stop) <= MIN_RISK or side * (P - stop) <= 0:
                        continue
                    ev.append((g, side, stop))
                else:
                    band_px = u if side > 0 else lo
                    L = {"half": (c[i] + m) / 2.0, "band": band_px, "mid": m + side * MID_OFF}[V["lim"]]
                    L = math.floor(L * 100 + 1e-6) / 100 if side > 0 else math.ceil(L * 100 - 1e-6) / 100
                    note.update(L=L, X=raw_stop(V, side, m, L, sub[i]), exp=g + V["win"])
                    ev.append((g, side, None))
                jbo[g + 1] = note
    D["ev"]["jb1"] = ev
    D["jbo"] = jbo


# ---------------------------------------------------------------- the engine (batch 108's sim_desk + limit orders)

def sim_desk117(cards, gate, DAYS, mode, V, log=None, info=None, fills=None, olog=None):
    """batch 108's sim_desk; with V['entry'] == 'lim' JB-1 enters by limit order. rows as batch 108."""
    M = MODES[mode]
    lim_mode = V is not None and V["entry"] == "lim"
    rows = []
    for D in DAYS:
        act = [c for c in cards if D["ev"].get(c["src"]) and (c["sym"] != "TQQQ" or D["TQ"] is not None)]
        if not act:
            continue
        n, F = D["n"], D["F"]
        evb = set()
        L = []
        for c in act:
            ent = {}
            for cc, side, istop in D["ev"][c["src"]]:
                k = cc if c["kind"] == "orb" else cc + 1
                ent.setdefault(k, (side, istop))
                evb.add(k)
            L.append({"c": c, "B": D["TQ"] if c["sym"] == "TQQQ" else D["B"], "ent": ent, "pos": 0, "last_exit": -1,
                      "last_why": None, "losers": 0, "blocked": set(), "done": False, "ntr": 0,
                      "chk": D["chk"].get(c["src"]) if c["kind"] == "want" else None,
                      "lim": lim_mode and c["src"] == "jb1", "pend": None, "fb": -1})
        evs = sorted(evb)
        realised = 0.0
        j = 0

        def close(l, jj, x, why):
            nonlocal realised
            s = l["side"]
            if why == "stop" and l["armed"] and s * (l["S"] - l["lock"]) >= -1e-9:
                why = "trail"
            p = s * (x - l["P"]) * l["q"] - 2 * COST * l["q"]
            realised += p
            tot = p + l["bank"]
            rows.append((D["d"], l["E"], s, tot, (l["c"]["cid"], D["d"], l["e"], s), why, l["c"]["cid"],
                         l["halfdone"]))
            if log is not None:
                log.append({"name": l["c"]["name"], "e": l["e"], "side": s, "P": l["P"], "S0": l["S0"], "q": l["q0"],
                            "j": jj, "x": x, "why": why, "pnl": tot, "half": l["halfinfo"]})
            if tot < 0:
                l["losers"] += 1
            l["pos"], l["last_exit"], l["last_why"] = 0, jj, why
            if why in ("flat", "close", "open (marked)"):
                l["done"] = True

        def open_(l, jj, P, S, q, side, E):
            tk = None if M["take"] is None else P + side * M["take"] / q
            l.update(pos=1, side=side, P=P, S=S, S0=S, q=q, q0=q, e=jj, E=E, best=P, armed=False, bank=0.0,
                     halfdone=False, halfinfo=None, lock=cents_stop(P + side * LOCK / q, side), tk=tk)
            l["ntr"] += 1
            if info is not None and l["c"]["src"] == "jb1":
                nt = D["jbo"].get(jj) if not l["lim"] else l["note"]
                if nt is not None:
                    info[(D["d"], jj)] = {"moved": side * (P - nt["ext"]), "movedp": side * (P - nt["ext"]) / P,
                                          "risk": abs(P - S), "i": nt["i"]}

        def group_take(jj, at_open):
            groups = {}
            for l in L:
                if l["pos"] and l["B"][jj] is not None and (not at_open or jj > l["e"]):
                    groups.setdefault((l["c"]["sym"], l["side"]), []).append(l)
            for (sym, side), xs in groups.items():
                Q = sum(l["q"] for l in xs)
                EQ = sum(l["P"] * l["q"] for l in xs)
                pstar = (EQ + side * M["take"]) / Q
                b = xs[0]["B"][jj]
                if at_open:
                    if side * (b["o"] - pstar) >= 0:
                        for l in xs:
                            close(l, jj, b["o"], "take")
                elif (side > 0 and b["h"] >= pstar) or (side < 0 and b["l"] <= pstar):
                    for l in xs:
                        close(l, jj, pstar, "take")

        def line_take(jj, at_open):
            nonlocal realised
            for l in L:
                if not l["pos"] or l["tk"] is None:
                    continue
                if not at_open and l["fb"] == jj:
                    continue          # (b) fill minute: no take
                b = l["B"][jj]
                if b is None or (at_open and jj <= l["e"]):
                    continue
                s, t = l["side"], l["tk"]
                if at_open:
                    hit, x = s * (b["o"] - t) >= 0, b["o"]
                else:
                    hit, x = (s > 0 and b["h"] >= t) or (s < 0 and b["l"] <= t), t
                if not hit:
                    continue
                if M["half"] and l["q"] // 2 >= 1:
                    h = l["q"] // 2
                    bank = s * (x - l["P"]) * h - 2 * COST * h
                    l["bank"] += bank
                    realised += bank
                    l["q"] -= h
                    l["tk"] = None
                    l["halfdone"] = True
                    l["armed"] = True
                    l["halfinfo"] = (jj, x, h, bank)
                    continue
                close(l, jj, x, "take")

        take_fn = None if M["take"] is None else (group_take if M["shared"] else line_take)

        def attempt(l, jj, side, istop):
            c = l["c"]
            if c.get("losers") and l["losers"] >= c["losers"]:
                return
            if max(0.0, -realised) + RISK > DAY_LIMIT:
                return
            D["_istop"] = istop
            px = entry_px(c, D, jj, side)
            if px is None:
                return
            Bx, P, S, q = px
            E = Bx[jj]["t"]
            if not gate(c, D, E, side):
                if c["kind"] == "orb":
                    l["blocked"].add(side)
                return
            open_(l, jj, P, S, q, side, E)

        def fstat(k):
            if fills is not None:
                fills[k] = fills.get(k, 0) + 1

        def olog_(o, jj, what, px=None):
            if olog is not None:
                olog.append({"i": o["i"], "side": o["side"], "L": o["L"], "j": jj, "what": what, "px": px})

        def limit_step(l, jj):
            """(a) place a JB-1 limit order at the signal's next bar; try to fill the pending order in minute jj."""
            c, b = l["c"], l["B"][jj]
            if l["pend"] is None:
                if jj not in l["ent"] or l["last_exit"] > jj - 1:
                    return
                o = D["jbo"][jj]
                if not gate(c, D, b["t"], o["side"]):
                    return
                l["pend"] = o
                fstat("placed")
            o = l["pend"]
            s = o["side"]
            if jj > o["exp"] or b["m"] >= LAST_ENTRY_M:
                l["pend"] = None
                fstat("expired")
                olog_(o, jj, "expired")
                return
            if s * (b["o"] - o["X"]) <= 0:
                l["pend"] = None
                fstat("stop first")
                olog_(o, jj, "stop first")
                return
            through = b["l"] <= o["L"] - TICK if s > 0 else b["h"] >= o["L"] + TICK
            if not through:
                return
            l["pend"] = None
            P = min(b["o"], o["L"]) if s > 0 else max(b["o"], o["L"])
            if (c.get("losers") and l["losers"] >= c["losers"]) or max(0.0, -realised) + RISK > DAY_LIMIT:
                fstat("skipped at fill")
                olog_(o, jj, "skipped (day limit)", P)
                return
            S = cents_stop(raw_stop(V, s, o["M"], P, o["bar"]), s)
            if abs(P - S) <= MIN_RISK or s * (P - S) <= 0:
                fstat("skipped at fill")
                olog_(o, jj, "skipped (risk)", P)
                return
            q = int(math.floor(RISK / abs(P - S) + 1e-9))
            if q < 1:
                fstat("skipped at fill")
                return
            fstat("filled")
            olog_(o, jj, "filled", P)
            l["note"] = o
            open_(l, jj, P, S, q, s, b["t"])
            l["fb"] = jj

        while j < n:
            if not any(l["pos"] or l["pend"] is not None for l in L):
                k = bisect.bisect_left(evs, j)
                if k >= len(evs):
                    break
                j = evs[k]
            # at the open
            for l in L:
                if not l["pos"]:
                    continue
                b = l["B"][j]
                if l["c"].get("flat") != "close" and j == F and not D["replay"]:
                    close(l, j, b["o"], "flat")
                    continue
                if b is None or j <= l["e"]:
                    continue
                if l["chk"] is not None and l["chk"].get(j - 1, l["side"]) != l["side"]:
                    close(l, j, b["o"], "signal")
                elif l["side"] * (b["o"] - l["S"]) <= 0:
                    close(l, j, b["o"], "stop")
            if take_fn:
                take_fn(j, True)
            if j < F or D["replay"]:
                for l in L:
                    c = l["c"]
                    if l["pos"] or l["done"] or c["kind"] == "orb" or l["B"][j] is None:
                        continue
                    if l["lim"]:
                        limit_step(l, j)
                        continue
                    if j not in l["ent"]:
                        continue
                    ok = l["last_exit"] <= j - 1 or (l["last_why"] == "signal" and l["last_exit"] == j)
                    if ok:
                        attempt(l, j, *l["ent"][j])
                for l in L:
                    c = l["c"]
                    if c["kind"] != "orb" or l["pos"] or l["done"] or j not in l["ent"]:
                        continue
                    if l["ntr"] and (not c.get("reentry") or l["last_why"] != "stop" or l["last_exit"] >= j):
                        continue
                    side = l["ent"][j][0]
                    if side in l["blocked"]:
                        continue
                    attempt(l, j, side, None)
            else:
                for l in L:
                    if l["pend"] is not None:
                        olog_(l["pend"], j, "expired")
                        l["pend"] = None
                        fstat("expired")
            # in the minute
            for l in L:
                if not l["pos"]:
                    continue
                b = l["B"][j]
                if b is None:
                    continue
                if (l["side"] > 0 and b["l"] <= l["S"]) or (l["side"] < 0 and b["h"] >= l["S"]):
                    close(l, j, l["S"], "stop")
            if take_fn:
                take_fn(j, False)
            for l in L:
                if not l["pos"]:
                    continue
                b = l["B"][j]
                if b is None:
                    continue
                s = l["side"]
                if l["fb"] == j:      # (b) fill minute: best price moves to the close only
                    l["best"] = max(l["best"], b["c"]) if s > 0 else min(l["best"], b["c"])
                else:
                    l["best"] = max(l["best"], b["h"]) if s > 0 else min(l["best"], b["l"])
                if not l["armed"] and s * (l["best"] - l["P"]) * l["q0"] >= ARM:
                    l["armed"] = True
                if l["armed"]:
                    tr = l["best"] * (1 - s * TRAIL)
                    new = cents_stop(max(l["lock"], tr) if s > 0 else min(l["lock"], tr), s)
                    if (s > 0 and new > l["S"]) or (s < 0 and new < l["S"]):
                        l["S"] = new
                if l["c"].get("flat") == "close" and j == n - 1 and not D["replay"]:
                    close(l, j, b["c"], "close")
            if j == n - 1:
                for l in L:
                    if l["pos"]:
                        close(l, j, l["B"][j]["c"], "open (marked)")
                    if l["pend"] is not None:
                        olog_(l["pend"], j, "still pending at the last bar")
                        l["pend"] = None
            j += 1
            if j > F and not D["replay"] and not any(l["pos"] for l in L):
                break
    rows.sort(key=lambda r: (r[0], r[1]))
    return rows


# ---------------------------------------------------------------- report helpers

def jb_rows(rows):
    return [r for r in rows if r[6] == JB1]


def entry_notes(rows, info):
    xs = [info[(r[4][1], r[4][2])] for r in jb_rows(rows) if (r[4][1], r[4][2]) in info]
    if not xs:
        return "no notes"
    k = len(xs)
    return "moved before entry %.3f pts (%.3f%%) | risk/share %.3f | notes %d" % (
        sum(x["moved"] for x in xs) / k, 100.0 * sum(x["movedp"] for x in xs) / k, sum(x["risk"] for x in xs) / k, k)


def win_rate(rows):
    p = [r[3] for r in rows]
    return 100.0 * sum(1 for x in p if x > 0) / (len(p) or 1)


# ---------------------------------------------------------------- today's replay

def load_today(path):
    if not os.path.exists(path):
        return None, None
    asof = os.path.getmtime(path)
    r = json.load(open(path))["chart"]["result"][0]
    q = r["indicators"]["quote"][0]
    bars = []
    for k, ts in enumerate(r["timestamp"]):
        o, h, lo, c = q["open"][k], q["high"][k], q["low"][k], q["close"][k]
        if None in (o, h, lo, c):
            continue
        t = dt.datetime.fromtimestamp(ts, NY)
        m = t.hour * 60 + t.minute
        if t.date() != TODAY or not 570 <= m < 960 or ts + 60 > asof:
            continue
        bars.append({"t": ts, "m": m, "o": o, "h": h, "l": lo, "c": c, "v": q["volume"][k] or 0})
    return b107.fill_minutes(bars), asof


def replay_today():
    path = os.environ.get("B117_TODAY") or TODAY_FILE
    tb, asof = load_today(path)
    hm = b107.hm
    print("TODAY 15 Dec 2026, JB-1 ALONE on Yahoo 1-minute QQQ (%s)" % path)
    if not tb:
        print("   no file for today; replay skipped")
        return
    print("   bars %s..%s (%d), file time %s NY; Rule One / desk not modelled; open trades marked at the last close" % (
        hm(tb[0]["m"]), hm(tb[-1]["m"]), len(tb), dt.datetime.fromtimestamp(asof, NY).strftime("%H:%M:%S")))
    F = next((k for k, b in enumerate(tb) if b["m"] >= 15 * 60 + 54), len(tb))
    jb1 = [c for c in b109.JB if c["cid"] == JB1]
    D0 = {"d": TODAY, "B": tb, "TQ": None, "F": F, "n": len(tb), "ev": {}, "chk": {}, "replay": True}
    jb_events117(D0, VARIANTS["LIVE6"])
    sig = sorted(D0["jbo"].values(), key=lambda x: x["i"])
    print("   JB-1 signal bars on these bars (before one-at-a-time): " + ", ".join(
        "%s %s" % (hm(tb[x["i"]]["m"]), "L" if x["side"] > 0 else "S") for x in sig))
    for v, V in VARIANTS.items():
        D = dict(D0, ev={})
        jb_events117(D, V)
        log, olog = [], []
        rows = sim_desk117(jb1, lambda *a: True, [D], "P400", V, log=log, olog=olog)
        print("   %-7s %d trades $%+.0f" % (v, len(rows), sum(r[3] for r in rows)))
        for o in sorted(olog, key=lambda o: (o["i"], o["j"])):
            if o["what"] == "filled":
                continue
            print("          order: signal %s %s limit %.2f -> %s %s%s" % (
                hm(tb[o["i"]]["m"]), "L" if o["side"] > 0 else "S", o["L"], hm(tb[o["j"]]["m"]), o["what"],
                "" if o["px"] is None else " @%.2f" % o["px"]))
        for x in sorted(log, key=lambda x: x["e"]):
            nt = D["jbo"].get(x["e"]) if V["entry"] == "mkt" else next(
                (o for o in D["jbo"].values() if any(z["j"] == x["e"] and z["what"] == "filled" and z["i"] == o["i"]
                                                     for z in olog)), None)
            sg = "" if nt is None else "signal %s, moved %.2f before entry, " % (
                hm(tb[nt["i"]]["m"]), x["side"] * (x["P"] - nt["ext"]))
            print("          %s%s %s %3d @%.2f stop %.2f (risk %.2f) -> %s %.2f %s $%+.0f" % (
                sg, hm(tb[x["e"]]["m"]), "L" if x["side"] > 0 else "S", x["q"], x["P"], x["S0"], abs(x["P"] - x["S0"]),
                hm(tb[x["j"]]["m"]), x["x"], x["why"], x["pnl"]))


# ---------------------------------------------------------------- main

def main():
    days = b88.load()
    trend = b95.Trend(days)
    lines = b105.Lines(days)
    v2 = b106.V2([(d, days[d]) for d in sorted(days)])
    DAYS, _cj = b107.build_days(days)
    G = b107.Gates(lines, trend, v2)
    gate = b115.live_gate(G)
    jb1 = [c for c in b109.JB if c["cid"] == JB1]
    ten = [c for c in b107.CARDS if c.get("desk", True)]
    desk = ten + jb1
    print("Batch 117: JB-1 entry timing (pullback limits, run cap, tight stop), same signal. Gate as live now, no JB-1"
          " cap, P400, $750 limit.")
    print("Trade days %d (%s..%s). Rules committed before the run." % (len(DAYS), DAYS[0]["d"], DAYS[-1]["d"]))
    sys.stdout.flush()
    res, info, fills = {}, {}, {}
    for v, V in VARIANTS.items():
        for D in DAYS:
            jb_events117(D, V)
        info[v], fills[v] = {}, {}
        res[v] = sim_desk117(desk, b112.capped_gate(gate, None), DAYS, "P400", V, info=info[v], fills=fills[v])
        if v == "LIVE6":
            ev117 = [list(D["ev"]["jb1"]) for D in DAYS]
            for D in DAYS:
                b115.jb_events(D, BB_N, BB_K)
            same_ev = all([(g, s, round(x, 9)) for g, s, x in a] == [(g, s, round(x, 9)) for g, s, x in D["ev"]["jb1"]]
                          for a, D in zip(ev117, DAYS))
            ref = b108.sim_desk(desk, b112.capped_gate(gate, None), DAYS, "P400")
            norm = lambda rs: sorted((r[0], r[1], r[2], round(r[3], 6), r[4], r[5]) for r in rs)  # noqa: E731
            a, b = norm(res[v]), norm(ref)
            nd = sum(1 for x, y in zip(a, b) if x != y) + abs(len(a) - len(b))
            print("ENGINE CHECK LIVE6 vs batch 115 (events %s; sim_desk117 vs batch 108 sim_desk: %d vs %d trades, %d"
                  " differ)%s" % ("same" if same_ev else "DIFFER", len(a), len(b), nd,
                                  "" if (nd == 0 and same_ev) else " FAILED CHECK"))
        sys.stdout.flush()
    res["NOJB"] = b108.sim_desk(ten, gate, DAYS, "P400")
    dates = [D["d"] for D in DAYS]
    hmask = np.array([b105.in_p(d, PERIODS[2]) for d in dates])
    base = res["LIVE6"]
    bd = b108.daily(base, dates)
    nd_ = b108.daily(res["NOJB"], dates)
    bp = b112.per(base)
    bdd = b108d.maxdd([r[3] for r in base])
    rng = np.random.default_rng(SEED)
    print()
    print("DESK (ten lines + JB-1), gate as live now. boot = share of 1,000 block-bootstrap draws ahead (full / hold-out)")
    print("%-7s %6s %10s %8s | %9s %9s %9s | %-5s | %11s | %11s" % (
        "var", "n", "total $", "maxDD", "dev $", "check $", "hold $", "pass", "vs LIVE6", "vs NOJB"))
    passing = []
    for v in list(VARIANTS) + ["NOJB"]:
        rows = res[v]
        p = b112.per(rows)
        dd = b108d.maxdd([r[3] for r in rows])
        head = "%-7s %6d %+10.0f %8.0f | %+9.0f %+9.0f %+9.0f" % (v, len(rows), sum(r[3] for r in rows), dd,
                                                                  p[0], p[1], p[2])
        if v == "NOJB":
            print(head + " | info  |")
            continue
        dn = b108.daily(rows, dates) - nd_
        if v == "LIVE6":
            print(head + " | base  | %11s | %5.3f %5.3f" % ("", b108.boot_share(dn, rng), b108.boot_share(dn[hmask], rng)))
            continue
        ok = all(p[i] > bp[i] for i in range(3)) and dd <= bdd
        diff = b108.daily(rows, dates) - bd
        bs, bh = b108.boot_share(diff, rng), b108.boot_share(diff[hmask], rng)
        ns, nh = b108.boot_share(dn, rng), b108.boot_share(dn[hmask], rng)
        if ok:
            passing.append(v)
        print(head + " | %-5s | %5.3f %5.3f | %5.3f %5.3f%s" % ("PASS" if ok else "fail", bs, bh, ns, nh,
                                                                 "  could be luck" if ok and bs < 0.90 else ""))
    print()
    print("JB-1's OWN TRADES (inside the desk)")
    for v in VARIANTS:
        print("   %-7s %s" % (v, b112.line_stats(jb_rows(res[v]))))
    print()
    print("JB-1 ENTRY NOTES (run start to the entry price; risk = entry to the first stop, per share)")
    for v in VARIANTS:
        print("   %-7s %s" % (v, entry_notes(res[v], info[v])))
    print()
    print("JB-1 WON % BY PERIOD")
    for v in VARIANTS:
        jr = jb_rows(res[v])
        print("   %-7s " % v + " | ".join("%s %5.1f%% (n %d)" % (pp[0], win_rate([r for r in jr if b105.in_p(r[0], pp)]),
                                                               sum(1 for r in jr if b105.in_p(r[0], pp)))
                                       for pp in PERIODS))
    print()
    print("LIMIT ORDERS (placed = gate passed at the signal's next bar while JB-1 flat)")
    for v, V in VARIANTS.items():
        if V["entry"] != "lim":
            continue
        f = fills[v]
        pl = f.get("placed", 0) or 1
        print("   %-7s placed %6d | filled %6d (%.1f%%) | stop first %5d | expired %6d | skipped at fill %4d" % (
            v, f.get("placed", 0), f.get("filled", 0), 100.0 * f.get("filled", 0) / pl, f.get("stop first", 0),
            f.get("expired", 0), f.get("skipped at fill", 0)))
    print()
    print("VERDICT (frozen rule): " + (("passing: %s; highest hold-out: %s" % (
        ", ".join(passing), max(passing, key=lambda v: b112.per(res[v])[2]))) if passing
        else "no variant passes: keep JB-1's market entry and stop as live"))
    print("Nothing here is approved; jb1_bb.py is unchanged.")
    print()
    sys.stdout.flush()
    replay_today()


if __name__ == "__main__":
    main()
