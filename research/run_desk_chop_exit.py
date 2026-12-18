"""Desk cards choppy-day exit tests (windows 1 and 2): exit switch on an early read, a take sized to the day, a line's
first stop ends its day. Pre-registered in research/desk_chop_exit_prereg.md (commit b33936c) before this code existed;
20 trials (10 variants x W1 / W2) registered in trader-desk/trial_ledger.py (batch and family desk-chop-exit) before
the first result run.

Research only, shadow: no orders, no broker calls, no change to research/run_batch149_take.py (imported, not edited),
trader-desk/, a card file, a live runner or a scheduled task. Windows 1-3 stay frozen; a PASS is only a candidate for
a separate pre-registered shadow card that Jose and Major decide.

ENGINE: batch 149's (batch 108's sim_desk with batch 131's, batch 144's step and batch 149's account-take
  replacements), rebuilt from the same source with the same replacements plus these switches (all neutral by default):
  SW     Test 1: {"T": minute of day, "days": set of days the read fired, "on": take on before the switch}. From the
         open of the first processed minute at or after T on a fired day, every open line's take is set (+$100 from its
         own fill and shares) or removed, and new lines open with the switched state.
  TK2    Test 2: {cid: k}; a listed line's take price = fill + side x k x M20 x clip(RR(entry minute), 0.5, 2.0).
  STOPDAY Test 3: a line whose trade closed on "stop" opens no new trade that day.
  QLOG   records each trade's shares (key = the row key) for the k0 calibration (reads shares only).
W1 = batch 149's desk and gate as is. W2 = the same with a gate that allows every entry, no $750 limit, no loser limits.

Usage: RESEARCH_DATA=<data dir> nice -n 10 python3 -I research/run_desk_chop_exit.py > trader/research/desk_chop_exit_out.txt
       DCE_SMOKE=1 ... (counts only, no $; 2016-04..06 and 2025-01..02)
       DCE_SMOKE=calibrate ... (prints the k0 per line and window from dev trades' shares and M20 only, no $)

K0 below: printed by DCE_SMOKE=calibrate on the full sample (dev trades only), frozen here before the first scoring run.
AMENDMENTS: none.
"""
import datetime as dt
import inspect
import warnings
import json
import os
import sys
from collections import Counter, defaultdict

import numpy as np

warnings.filterwarnings("ignore", message="All-NaN slice")

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_batch149_take as b149  # noqa: E402

b144 = b149.b144
b108, b108d, b112, b105, b131, b133, b107, b88 = (b144.b108, b144.b108d, b144.b112, b144.b105, b144.b131,
                                                  b144.b133, b144.b107, b144.b137.b88)
PERIODS = (("dev", dt.date(2016, 4, 1), dt.date(2021, 12, 31)), ("check", dt.date(2022, 1, 1), dt.date(2023, 12, 31)),
           ("hold", dt.date(2024, 1, 1), dt.date(2026, 12, 10)))
PNAMES = ("dev", "check", "hold")
SEED = 20261218
NRAND = 200
NBOOT = 2000
BLOCK = 20
TS = (600, 630, 660)
OUT = b144.OUT
OUTDIR = os.path.join(OUT, "desk_chop_exit")
B149_OUT = os.path.join(OUT, "batch149_out.txt")
SHORT = b144.SHORT
TQQQ_CIDS = ("v-tqqq-card2-mp", "v-tqqq-o1-mp")
WINDOWS = ("W1", "W2")
T1V = [("T1-%s%d" % (f, t // 60 * 100 + t % 60), f, t) for f in ("A", "B") for t in TS]
VARIANTS = [v for v, _f, _t in T1V] + ["T2-k0", "T2-k15", "T3-take", "T3-notake"]
PRIMARY = {"T1-A1000": "TAKE", "T1-A1030": "TAKE", "T1-A1100": "TAKE", "T1-B1000": "NOTAKE", "T1-B1030": "NOTAKE",
           "T1-B1100": "NOTAKE", "T2-k0": "TAKE", "T2-k15": "TAKE", "T3-take": "TAKE", "T3-notake": "NOTAKE"}
# frozen from DCE_SMOKE=calibrate (full sample, dev trades of each window's TAKE base, shares and M20 only)
K0 = {"W1": {"i2-noise-band-qqq": 0.376882, "i2c-noise-band-qqq-control": 0.717077,
             "i46c-narrow-range-orb-qqq-reentry": 0.431686, "v-qqq-card2-mp": 1.366727, "v-qqq-jb1-bb": 0.158221,
             "v-qqq-mauricio-v1": 0.993049, "v-qqq-o1": 0.196634, "v-qqq-o1-mp": 1.4251, "v-qqq-vc-lag1": 0.482022},
      "W2": {"i2-noise-band-qqq": 0.36762, "i2c-noise-band-qqq-control": 0.711593,
             "i46c-narrow-range-orb-qqq-reentry": 0.432115, "v-qqq-card2-mp": 1.414103, "v-qqq-jb1-bb": 0.146852,
             "v-qqq-mauricio-v1": 0.987057, "v-qqq-o1": 0.191998, "v-qqq-o1-mp": 1.389564, "v-qqq-vc-lag1": 0.493657}}


# ---------------------------------------------------------------- the engine

MY_REPS = [
    ('            p = s * (x - l["P"]) * l["q"] - 2 * COST * l["q"]\n',
     '            p = s * (x - l["P"]) * l["q"] - 2 * COST * l["q"]\n'
     '            QLOG[(l["c"]["cid"], D["d"], l["e"], s)] = l["q0"]\n'),
    ('            tk = None if l["c"].get("take", M["take"]) is None else P + side * l["c"].get("take", M["take"]) / q\n',
     '            tk = None if l["c"].get("take", M["take"]) is None else P + side * l["c"].get("take", M["take"]) / q\n'
     '            if SW is not None:\n'
     '                tk = P + side * 100.0 / q if TAKE_ON(D, jj) else None\n'
     '            if TK2 is not None and l["c"]["cid"] in TK2:\n'
     '                tk = P + side * TK2[l["c"]["cid"]] * DIST(D, jj)\n'),
    ('        take_fn = None if M["take"] is None else (group_take if M["shared"] else line_take)\n',
     '        take_fn = None if M["take"] is None else (group_take if M["shared"] else line_take)\n'
     '        if SW is not None:\n'
     '            take_fn = line_take\n'),
    ('            if acctst["stop"]:\n                return\n',
     '            if acctst["stop"]:\n                return\n'
     '            if STOPDAY and l["last_why"] == "stop":\n                return\n'),
    ('            # at the open\n',
     '            if SW is not None:\n'
     '                on = TAKE_ON(D, j)\n'
     '                for l in L:\n'
     '                    if l["pos"]:\n'
     '                        if on and l["tk"] is None:\n'
     '                            l["tk"] = l["P"] + l["side"] * 100.0 / l["q"]\n'
     '                        elif not on:\n'
     '                            l["tk"] = None\n'
     '            # at the open\n'),
]


def take_on(D, jj):
    sw = NS["SW"]
    fired = D["d"] in sw["days"] and D["B"][jj]["m"] >= sw["T"]
    return sw["on"] != fired


def dist(D, jj):
    m = D["B"][jj]["m"]
    R = READS[D["d"]]
    rr = 1.0 if m < 585 else rr_at(D["d"], m)
    return R["M20"] * min(2.0, max(0.5, rr))


def _build_engine():
    src = inspect.getsource(b108.sim_desk)
    for old, new in b144.B131_REPS + b144.STEP_REPS + b149.ACCT_REPS + MY_REPS:
        assert src.count(old) == 1, old
        src = src.replace(old, new)
    src = src.replace("def sim_desk(", "def sim_dce(")
    ns = dict(vars(b108))
    ns["entry_px"] = b131.entry_px131
    ns.update(STEP=None, ACCT=None, ACCT_STOPDAY=False, DMAX={}, SW=None, TK2=None, STOPDAY=False, QLOG={},
              TAKE_ON=take_on, DIST=dist)
    ns["MODES"] = dict(ns["MODES"], P100={"shared": False, "take": 100.0, "half": False})
    exec(compile(src, "<sim_dce>", "exec"), ns)
    return ns


NS = _build_engine()
DAY_LIMIT0 = NS["DAY_LIMIT"]
STATE = {}


def window_setup(w):
    """(cards, gate, day limit) of the window."""
    S = b144.STATE
    if w == "W1":
        return S["cards"], S["gate"], DAY_LIMIT0
    cards = [{k: v for k, v in c.items() if k != "losers"} for c in S["cards"]]
    return cards, (lambda c, D, E, side: True), float("inf")


def run(w, mode, cost=1, sw=None, tk2=None, stopday=False, engine="dce"):
    cards, gate, lim = window_setup(w)
    if engine == "b149":
        ns = b149.NS
        old = ns["DAY_LIMIT"]
        ns.update(COST=b107.COST * cost, ACCT=None, ACCT_STOPDAY=False, DMAX={}, DAY_LIMIT=lim)
        rows = ns["sim_desk149"](cards, gate, STATE["DAYS"], mode)
        ns["DAY_LIMIT"] = old
        return rows
    NS.update(COST=b107.COST * cost, SW=sw, TK2=tk2, STOPDAY=stopday, DAY_LIMIT=lim, DMAX={})
    rows = NS["sim_dce"](cards, gate, STATE["DAYS"], mode)
    NS.update(SW=None, TK2=None, STOPDAY=False, DAY_LIMIT=DAY_LIMIT0)
    return rows


# ---------------------------------------------------------------- the reads (QQQ bars only, causal)

READS = {}
WMED = {}


def build_reads(DAYS):
    days = b88.load()
    sess = sorted(days)
    pos = {d: i for i, d in enumerate(sess)}
    K = 391
    Wc = {}
    Cb = {}
    rng_ = {}
    op = {}
    for d in sess:
        bars = days[d]
        hi = np.full(K, np.nan)
        lo = np.full(K, np.nan)
        cb = np.full(K, np.nan)
        h, lw, c = -np.inf, np.inf, np.nan
        bi = 0
        for k in range(K):
            m = 570 + k
            while bi < len(bars) and bars[bi]["m"] < m:
                h, lw, c = max(h, bars[bi]["h"]), min(lw, bars[bi]["l"]), bars[bi]["c"]
                bi += 1
            if bi:
                hi[k], lo[k], cb[k] = h, lw, c
        Wc[d] = hi - lo
        Cb[d] = cb
        op[d] = bars[0]["o"]
        rng_[d] = max(b["h"] for b in bars) - min(b["l"] for b in bars)
        STATE.setdefault("lo30", {})[d] = lo[30]
    for D in DAYS:
        d = D["d"]
        i = pos[d]
        p20 = sess[i - 20:i]
        p14 = sess[i - 14:i]
        p60 = sess[i - 60:i]
        M20 = float(np.median([rng_[x] for x in p20]))
        med20W = np.nanmedian(np.array([Wc[x] for x in p20]), axis=0)
        med60W = np.nanmedian(np.array([Wc[x] for x in p60]), axis=0)
        o = op[d]
        R = {"M20": M20, "W": Wc[d], "med20W": med20W, "open": o}
        x, y = 0.05 * M20, 0.20 * M20
        lo30, c30 = STATE["lo30"][d], Cb[d][30]
        hi30 = Wc[d][30] + lo30
        od = (lo30 >= o - x and c30 >= o + y) or (hi30 <= o + x and c30 <= o - y)
        R["OD"] = bool(od)
        for T in TS:
            k = T - 570
            sig = float(np.mean([abs(Cb[q][k] / op[q] - 1) for q in p14]))
            rr = Wc[d][k] / med20W[k] if med20W[k] > 0 else 1.0
            mv = abs(Cb[d][k] / o - 1)
            calm = rr <= 0.8 and mv < sig
            hot = rr >= 1.25 or mv >= sig
            R[T] = {"TREND": bool(hot or od), "CALM": bool(calm and not od), "WIDE": bool(Wc[d][k] >= med60W[k])}
        bars = D["B"]
        c, hh, ll = bars[-1]["c"], max(b["h"] for b in bars), min(b["l"] for b in bars)
        r = hh - ll
        pl = (c - ll) / r if r > 0 else 0.5
        med60 = float(np.median([rng_[q] for q in p60]))
        if r > 0 and abs(c - bars[0]["o"]) / r <= 0.30 and 0.2 <= pl <= 0.8:
            R["type"] = "CHOP"
        elif (pl >= 0.9 or pl <= 0.1) and r >= med60:
            R["type"] = "TREND"
        else:
            R["type"] = "OTHER"
        READS[d] = R


def rr_at(d, m):
    R = READS[d]
    k = m - 570
    den = R["med20W"][k]
    return R["W"][k] / den if den > 0 else 1.0


# ---------------------------------------------------------------- stats helpers

def pidx(d):
    for i, p in enumerate(PERIODS):
        if p[1] <= d <= p[2]:
            return i
    return None


def tot(rows):
    return sum(r[3] for r in rows)


def daily(rows):
    return b108.daily(rows, STATE["dates"])


def tstat(x):
    x = np.asarray(x, float)
    if len(x) < 2 or x.std(ddof=1) == 0:
        return float("nan")
    return float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x))))


def boot_t(x, rng):
    x = np.asarray(x, float)
    N = len(x)
    nb = -(-N // BLOCK)
    starts = rng.integers(0, N - BLOCK + 1, size=(NBOOT, nb))
    idx = (starts[:, :, None] + np.arange(BLOCK)[None, None, :]).reshape(NBOOT, -1)[:, :N]
    means = x[idx].mean(axis=1)
    sd = means.std(ddof=1)
    return float(x.mean() / sd) if sd > 0 else float("nan")


def pmask(i):
    return np.array([pidx(d) == i for d in STATE["dates"]])


def desc(x, mask=None):
    x = np.asarray(x, float)
    if mask is not None:
        x = x[mask]
    if not len(x):
        return "n 0"
    return "mean %+7.2f t %+5.2f pos %4.1f%% (n %d)" % (x.mean(), tstat(x), 100.0 * (x > 0).mean(), len(x))


def write_csv(name, arr):
    os.makedirs(OUTDIR, exist_ok=True)
    p = os.path.join(OUTDIR, name + ".csv")
    with open(p, "w") as f:
        f.write("date,pnl\n")
        for d, v in zip(STATE["dates"], arr):
            f.write("%s,%.6f\n" % (d.isoformat(), v))
    return p


def compose(base_d, forced_d, fired):
    m = np.array([d in fired for d in STATE["dates"]])
    return np.where(m, forced_d, base_d)


# ---------------------------------------------------------------- calibration and smoke

def calibrate(w):
    NS["QLOG"].clear()
    rows = run(w, "P100")
    q = NS["QLOG"]
    out = {}
    for c in STATE["cards"]:
        cid = c["cid"]
        if cid in TQQQ_CIDS:
            continue
        xs = [(100.0 / q[r[4]]) / READS[r[0]]["M20"] for r in rows if r[6] == cid and pidx(r[0]) == 0]
        if xs:
            out[cid] = round(float(np.median(xs)), 6)
        print("   %s %-7s dev trades %5d k0 %s" % (w, SHORT.get(cid, cid), len(xs), out.get(cid)))
    return out


def smoke(kind):
    if kind == "calibrate":
        DAYS, cards = b144.prepare()
    else:
        DAYS, cards = b144.prepare(dt.date(2016, 4, 1), dt.date(2016, 6, 30))
        DAYS2, _ = b144.prepare(dt.date(2025, 1, 2), dt.date(2025, 2, 28))
        DAYS = DAYS + DAYS2
        b144.STATE["DAYS"] = DAYS
    STATE.update(DAYS=DAYS, cards=cards, dates=[D["d"] for D in DAYS])
    build_reads(DAYS)
    print("SMOKE %s (counts only, no $): days %d" % (kind, len(DAYS)))
    for T in TS:
        print("   T %d TREND fires %d CALM fires %d WIDE %d" % (
            T, sum(READS[d][T]["TREND"] for d in STATE["dates"]), sum(READS[d][T]["CALM"] for d in STATE["dates"]),
            sum(READS[d][T]["WIDE"] for d in STATE["dates"])))
    print("   OPEN-DRIVE %d, day types %s" % (sum(READS[d]["OD"] for d in STATE["dates"]),
                                             dict(Counter(READS[d]["type"] for d in STATE["dates"]))))
    if kind == "calibrate":
        k0 = {w: calibrate(w) for w in WINDOWS}
        print("K0 = %s" % json.dumps(k0, sort_keys=True))
        return
    k0 = {w: {c["cid"]: 0.3 for c in cards if c["cid"] not in TQQQ_CIDS} for w in WINDOWS}
    for w in WINDOWS:
        for name, f, T in T1V:
            fired = {d for d in STATE["dates"] if READS[d][T]["TREND" if f == "A" else "CALM"]}
            rows = run(w, "P100" if f == "A" else "PNONE", sw={"T": T, "days": fired, "on": f == "A"})
            print("   %s %-9s trades %d exits %s" % (w, name, len(rows), dict(Counter(r[5] for r in rows))))
        for name, kk in (("T2-k0", 1.0), ("T2-k15", 1.5)):
            rows = run(w, "P100", tk2={c: kk * v for c, v in k0[w].items()})
            print("   %s %-9s trades %d exits %s" % (w, name, len(rows), dict(Counter(r[5] for r in rows))))
        for name, mode in (("T3-take", "P100"), ("T3-notake", "PNONE")):
            rows = run(w, mode, stopday=True)
            print("   %s %-9s trades %d exits %s" % (w, name, len(rows), dict(Counter(r[5] for r in rows))))
        for mode in ("P100", "PNONE"):
            print("   %s base %s trades %d" % (w, mode, len(run(w, mode))))


# ---------------------------------------------------------------- the full run

def same_rows(a, b):
    ka = sorted((r[0], r[1], r[2], round(r[3], 6), r[4], r[5]) for r in a)
    kb = sorted((r[0], r[1], r[2], round(r[3], 6), r[4], r[5]) for r in b)
    return len(ka) == len(kb) and ka == kb


def drop_after_stop(rows):
    seen = set()
    out = []
    for r in sorted(rows, key=lambda r: (r[0], r[1])):
        k = (r[6], r[0])
        if k in seen:
            continue
        out.append(r)
        if r[5] == "stop":
            seen.add(k)
    return out


def desk_line(name, rows):
    d = daily(rows)
    p = [d[pmask(i)].sum() for i in range(3)]
    won = 100.0 * sum(1 for r in rows if r[3] > 0) / (len(rows) or 1)
    return "%-11s n %6d won %5.1f%% $%+9.0f $/day %+6.2f worst day %+7.0f maxDD %7.0f | dev %+8.0f check %+8.0f hold %+8.0f" % (
        name, len(rows), won, tot(rows), d.mean(), d.min(), b108d.maxdd([r[3] for r in rows]), p[0], p[1], p[2])


def by_line(name, rows, base_rows):
    out = []
    for c in STATE["cards"]:
        cid = c["cid"]
        a = [r for r in rows if r[6] == cid]
        b = [r for r in base_rows if r[6] == cid]
        pa = [sum(r[3] for r in a if pidx(r[0]) == i) for i in range(3)]
        pb = [sum(r[3] for r in b if pidx(r[0]) == i) for i in range(3)]
        out.append("      %-7s n %5d $%+8.0f (vs base %+7.0f: dev %+6.0f check %+6.0f hold %+6.0f)" % (
            SHORT.get(cid, cid), len(a), tot(a), tot(a) - tot(b), pa[0] - pb[0], pa[1] - pb[1], pa[2] - pb[2]))
    return out


def by_type(diff, T):
    dates = STATE["dates"]
    parts = []
    for ty in ("CHOP", "TREND", "OTHER"):
        m = np.array([READS[d]["type"] == ty for d in dates])
        parts.append("%s %s" % (ty, desc(diff, m)))
    wide = np.array([READS[d][T]["WIDE"] for d in dates])
    parts.append("WIDE@%d yes %s" % (T, desc(diff, wide)))
    parts.append("no %s" % desc(diff, ~wide))
    return parts


def next_trade_info(name, rows):
    print("   %s: next trade the same day after a losing vs a winning trade (n, mean $)" % name)
    for c in STATE["cards"]:
        cid = c["cid"]
        by = defaultdict(list)
        for r in sorted((r for r in rows if r[6] == cid), key=lambda r: (r[0], r[1])):
            by[r[0]].append(r[3])
        aL, aW = [], []
        for xs in by.values():
            for a, b in zip(xs, xs[1:]):
                (aL if a < 0 else aW).append(b)
        print("      %-7s after loss n %5d mean %+7.2f | after win n %5d mean %+7.2f" % (
            SHORT.get(cid, cid), len(aL), np.mean(aL) if aL else 0.0, len(aW), np.mean(aW) if aW else 0.0))


def main():
    DAYS, cards = b144.prepare()
    dates = [D["d"] for D in DAYS]
    STATE.update(DAYS=DAYS, cards=cards, dates=dates)
    build_reads(DAYS)
    for w in WINDOWS:
        assert set(K0[w]) == {c["cid"] for c in cards if c["cid"] not in TQQQ_CIDS}, "K0 not frozen"
    print("Desk choppy-day exit tests (prereg research/desk_chop_exit_prereg.md, b33936c). Trade days %d (%s..%s). "
          "1 cent a share a side judged; 2 cents information. Seed %d." % (len(DAYS), dates[0], dates[-1], SEED))
    print("Lines: %s" % ", ".join(SHORT.get(c["cid"], c["cid"]) for c in cards))
    print("K0 (frozen in the code commit, dev trades only): %s" % json.dumps(
        {w: {SHORT.get(c, c): v for c, v in K0[w].items()} for w in WINDOWS}, sort_keys=True))
    sys.stdout.flush()

    # (0) reproduction checks
    base = {}
    for w in WINDOWS:
        for mode, bn in (("P100", "TAKE"), ("PNONE", "NOTAKE")):
            for cost in (1, 2):
                base[(w, bn, cost)] = run(w, mode, cost)
    ok_all = True
    ref149 = b149.run_job(("TP100", 1))[1][0]
    ok = same_rows(base[("W1", "TAKE", 1)], ref149)
    refrow = b133.ref_row(B149_OUT, "TP100")
    ok2, txt = b131.same_as(refrow, base[("W1", "TAKE", 1)])
    print("(0a) W1 TAKE vs batch 149 engine TP100 trade for trade: %s; vs batch 149 TP100 row %s: %s -> %s" % (
        "same" if ok else "FAILED CHECK", refrow, txt, "same" if ok2 else "FAILED CHECK"))
    ok_all &= ok and ok2
    for w, bn, mode, lab in (("W1", "NOTAKE", "PNONE", "0b"), ("W2", "TAKE", "P100", "0c"),
                             ("W2", "NOTAKE", "PNONE", "0c")):
        ok = same_rows(base[(w, bn, 1)], run(w, mode, engine="b149"))
        print("(%s) %s %s vs batch 149 engine (%s, window settings) trade for trade: %d trades -> %s" % (
            lab, w, bn, mode, len(base[(w, bn, 1)]), "same" if ok else "FAILED CHECK"))
        ok_all &= ok
    if not ok_all:
        print("FAILED CHECK. STOP: nothing else reported.")
        return
    print()

    # (1) read fire rates
    print("(1) READ FIRE RATES by period (share of trade days)")
    for T in TS:
        for key in ("TREND", "CALM", "WIDE"):
            print("   T %d %-5s %s" % (T, key, "  ".join("%s %4.1f%%" % (PNAMES[i], 100.0 * np.mean(
                [READS[d][T][key] for d in dates if pidx(d) == i])) for i in range(3))))
    print("   OPEN-DRIVE  %s" % "  ".join("%s %4.1f%%" % (PNAMES[i], 100.0 * np.mean(
        [READS[d]["OD"] for d in dates if pidx(d) == i])) for i in range(3)))
    print("   day types   %s" % "  ".join("%s %s" % (PNAMES[i], dict(Counter(READS[d]["type"] for d in dates
                                                                           if pidx(d) == i))) for i in range(3)))
    print()

    verdicts = {}
    for w in WINDOWS:
        print("=" * 30, "WINDOW", w, "=" * 30)
        bd = {bn: daily(base[(w, bn, 1)]) for bn in ("TAKE", "NOTAKE")}
        print("(2) BASES")
        for bn in ("TAKE", "NOTAKE"):
            print("   " + desk_line(bn, base[(w, bn, 1)]) + " | 2c $%+9.0f" % tot(base[(w, bn, 2)]))
            for ty in ("CHOP", "TREND", "OTHER"):
                m = np.array([READS[d]["type"] == ty for d in dates])
                print("      %s days %d $%+9.0f $/day %+7.2f" % (ty, m.sum(), bd[bn][m].sum(), bd[bn][m].mean()))
        print("   by line (vs NOTAKE for TAKE):")
        for s in by_line("TAKE", base[(w, "TAKE", 1)], base[(w, "NOTAKE", 1)]):
            print(s)
        next_trade_info("TAKE", base[(w, "TAKE", 1)])
        next_trade_info("NOTAKE", base[(w, "NOTAKE", 1)])
        print()

        results = {}
        # Test 1
        for name, f, T in T1V:
            key = "TREND" if f == "A" else "CALM"
            bn = "TAKE" if f == "A" else "NOTAKE"
            fired = {d for d in dates if READS[d][T][key]}
            allday = set(dates)
            forced = run(w, "P100" if f == "A" else "PNONE", sw={"T": T, "days": allday, "on": f == "A"})
            real = run(w, "P100" if f == "A" else "PNONE", sw={"T": T, "days": fired, "on": f == "A"})
            real2 = run(w, "P100" if f == "A" else "PNONE", 2, sw={"T": T, "days": fired, "on": f == "A"})
            fd = daily(forced)
            comp = compose(bd[bn], fd, fired)
            rd = daily(real)
            exact = bool(np.allclose(comp, rd, atol=1e-6))
            hm = pmask(2)
            rng = np.random.default_rng(SEED)
            npf = [sum(1 for d in fired if pidx(d) == i) for i in range(3)]
            hdays = [i for i, d in enumerate(dates) if pidx(d) == 2]
            gain = fd - bd[bn]
            ctrl = []
            for _ in range(NRAND):
                pick = rng.choice(hdays, size=npf[2], replace=False)
                ctrl.append(bd[bn][hm].mean() + gain[pick].sum() / hm.sum())
            p95 = float(np.percentile(ctrl, 95))
            prank = 100.0 * float(np.mean(np.array(ctrl) < rd[hm].mean()))
            results[name] = dict(rows=real, rows2=real2, d=rd, T=T, fired=npf, exact=exact, p95=p95, prank=prank,
                                 ctrl_mean=float(np.mean(ctrl)))
        # Test 2
        for name, kk in (("T2-k0", 1.0), ("T2-k15", 1.5)):
            tk2 = {c: kk * v for c, v in K0[w].items()}
            rows = run(w, "P100", tk2=tk2)
            results[name] = dict(rows=rows, rows2=run(w, "P100", 2, tk2=tk2), d=daily(rows), T=630)
        # Test 3
        for name, mode, bn in (("T3-take", "P100", "TAKE"), ("T3-notake", "PNONE", "NOTAKE")):
            rows = run(w, mode, stopday=True)
            exact = same_rows(rows, drop_after_stop(base[(w, bn, 1)]))
            results[name] = dict(rows=rows, rows2=run(w, mode, 2, stopday=True), d=daily(rows), T=630, exact=exact)

        print("(3) VARIANTS (desk; differences are daily desk $ variant minus base)")
        rngb = np.random.default_rng(SEED)
        for name in VARIANTS:
            R = results[name]
            dvt, dvn = R["d"] - bd["TAKE"], R["d"] - bd["NOTAKE"]
            pt = [dvt[pmask(i)].mean() for i in range(3)]
            pn = [dvn[pmask(i)].mean() for i in range(3)]
            tt, tn = tstat(dvt), tstat(dvn)
            fails = []
            if name.startswith("T1"):
                if not all(x > 0 for x in pt):
                    fails.append("vs TAKE not > 0 in every period")
                if not all(x > 0 for x in pn):
                    fails.append("vs NOTAKE not > 0 in every period")
                if not (tt >= 3 and tn >= 3):
                    fails.append("t < 3")
                if not R["d"][pmask(2)].mean() > R["p95"]:
                    fails.append("hold <= random p95")
            elif name.startswith("T2"):
                if not all(x > 0 for x in pt):
                    fails.append("vs TAKE not > 0 in every period")
                if not all(x > 0 for x in pn):
                    fails.append("vs NOTAKE not > 0 in every period")
                if not tt >= 3:
                    fails.append("t vs TAKE < 3")
                if b108d.maxdd([r[3] for r in R["rows"]]) > b108d.maxdd([r[3] for r in base[(w, "TAKE", 1)]]):
                    fails.append("maxDD worse than TAKE")
            else:
                own = dvt if PRIMARY[name] == "TAKE" else dvn
                po = pt if PRIMARY[name] == "TAKE" else pn
                R["bt"] = boot_t(own, rngb)
                if not all(x > 0 for x in po):
                    fails.append("vs base not > 0 in every period")
                if not R["bt"] >= 3:
                    fails.append("bootstrap t < 3")
            verdict = "FAIL" if fails else "PASS"
            verdicts["%s-%s" % (w, name)] = {"verdict": verdict, "fails": fails}
            own = dvt if PRIMARY[name] == "TAKE" else dvn
            other = dvn if PRIMARY[name] == "TAKE" else dvt
            ob = "NOTAKE" if PRIMARY[name] == "TAKE" else "TAKE"
            p1 = write_csv("%s-%s_vs_%s" % (w, name, PRIMARY[name]), own)
            write_csv("%s-%s_vs_%s" % (w, name, ob), other)
            verdicts["%s-%s" % (w, name)]["csv"] = os.path.relpath(p1, b108.REPO)
            print("-- %s %s: %s%s" % (w, name, verdict, "" if not fails else " (" + "; ".join(fails) + ")"))
            print("   " + desk_line(name, R["rows"]) + " | 2c $%+9.0f (TAKE 2c %+9.0f, NOTAKE 2c %+9.0f)" % (
                tot(R["rows2"]), tot(base[(w, "TAKE", 2)]), tot(base[(w, "NOTAKE", 2)])))
            print("   vs TAKE   per day: dev %+6.2f check %+6.2f hold %+6.2f | all %s" % (pt[0], pt[1], pt[2], desc(dvt)))
            print("   vs NOTAKE per day: dev %+6.2f check %+6.2f hold %+6.2f | all %s" % (pn[0], pn[1], pn[2],
                                                                                     desc(dvn)))
            for i in range(3):
                print("      %-5s vs TAKE %s | vs NOTAKE %s" % (PNAMES[i], desc(dvt, pmask(i)), desc(dvn, pmask(i))))
            if name.startswith("T1"):
                print("   read fired days dev/check/hold %s; composed = engine: %s; random control hold mean %+.2f, "
                      "p95 %+.2f, variant hold mean %+.2f at percentile %.1f" % (
                          R["fired"], "same" if R["exact"] else "DIFFERENT", R["ctrl_mean"], R["p95"],
                          R["d"][pmask(2)].mean(), R["prank"]))
            if name.startswith("T3"):
                print("   bootstrap t (20-session blocks, %d resamples) %.2f; equals base with later trades dropped: %s"
                      % (NBOOT, R["bt"], "yes" if R["exact"] else "no"))
            print("   own base %s by day type / width: %s" % (PRIMARY[name], " | ".join(by_type(own, R["T"]))))
            print("   other base %s by day type / width: %s" % (ob, " | ".join(by_type(other, R["T"]))))
            print("   by line (vs own base %s):" % PRIMARY[name])
            for s in by_line(name, R["rows"], base[(w, PRIMARY[name], 1)]):
                print(s)
            sys.stdout.flush()
        print()
    print("(4) VERDICTS")
    for k, v in verdicts.items():
        print("   %-14s %s%s" % (k, v["verdict"], "" if not v["fails"] else " (" + "; ".join(v["fails"]) + ")"))
    with open(os.path.join(OUTDIR, "verdicts.json"), "w") as f:
        json.dump(verdicts, f, indent=1)
    print("   Research only. Windows 1-3 stay frozen; a PASS is only a candidate for a shadow card Jose and Major decide.")


if __name__ == "__main__":
    if os.environ.get("DCE_SMOKE"):
        smoke(os.environ["DCE_SMOKE"])
    else:
        main()
