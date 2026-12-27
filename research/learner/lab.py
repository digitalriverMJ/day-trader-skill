#!/usr/bin/env python3
"""W4 LEARNER LAB (learner-v1): the only place where a W4 idea may be tested. It enforces the scientist's rules of
research/cards/learner-v1.md in code, so the researcher cannot fool itself by accident.

A CARD is one Python file in research/learner/cards/ with:
    ID       "w4-..."            WHY  the idea in plain words and where it came from
    MINUTES  minutes after 09:30 at which it may decide (0 = the 09:30 bar just closed)
    signal(day) -> None or {"side": 1|-1, "stop": price, "take": price or None, "hold": minutes or None}
`day` holds only bars that have already closed: day.o .h .l .c .v (numpy, regular session, one per minute), day.k
(index of the last closed bar), day.date, day.prev (earlier sessions, complete). Later bars are not in the object at
all, so a card cannot peek. The live runner calls the same signal() on live bars.

THE ENGINE: one position at a time per card. A signal on closed bar k fills at the open of bar k+1. $100 at the stop:
shares = floor(100 / |fill - stop|), at most $200,000 of stock. A stop that opens beyond its price fills at that open.
A minute touching both stop and take counts as the stop. Major's bank rule: the take is never more than +$100 (1R).
Flat at the open of the 15:54 bar; no entry after 15:30. Early-close days are not traded.
COSTS, always on: 1 cent a share each side + $20.65 per $1M sold (the desk's measured Alpaca fee rate). Stress: 2
cents a share each side + the same fees.

THE SEAL: days from SEALED_FROM on are never loaded by `test`. `sealed` opens them ONCE per card, only when the card
file is committed in git unchanged and its latest `test` passed. The look is written to the ledger before it is made.
Honest limit: the desk has already studied those years for other cards, so they are sealed for W4's ideas, not
untouched by everyone. Only live paper trades are truly new.

THE LEDGER: trader/research/learner/ledger.jsonl, append-only, each line carries a hash of the line before. Every
`test` of a new card text counts as one try; the deflated Sharpe (DSR) uses that count.

BASICS first (Jose, 27 Dec 2026: "no point carry on testing idea that fail basics tests"): `basics` runs the bare card on the days before HALF only.
  B1 at least 45 trades there, B2 money left under the stress costs. A fail closes the idea in seconds: no study, no test, and the exam years stay
  unopened for it. It counts as the idea's one try; a pass followed by `test` of the same file is still one try. `test` refuses a new card without it.

GATES for `test` (the older years): G1 net > 0 after costs. G2 net > 0 under the stress. G3 at least 100 trades.
  G4 beats 95% of 200 random-timing copies (same days, sides, stop and take distances, other allowed minutes from the trade's own signal minute on, same
  costs). G5 not a copy of another window's card (rule in overlap()).
  G6 THE CLEAN HALF (Jose, 27 Dec 2026: "Add the rule if it make our learning better"), new card texts only: every new card says
  LOOKED = "none" (fixed from a source or a reason before any look at our bars), "first half" (looked at days before HALF only)
  or "all years" (the idea came from a look at all older years; honest, but its exam is no longer clean). For every new card the
  trades from HALF on must pass net, stress and the random-timing copies ON THEIR OWN, on top of G1 to G5. It can only refuse more.
  Measured on made-up markets with no edge: research/learner/worlds.py.
SEEN BY THE AI: the model that makes the ideas remembers market days up to its training end (desk check, 27 Dec 2026), the sealed
years included. Results on such days carry that label: an extra check, not proof. The label blocks nothing.
GATES for `sealed`: S1 net > 0 after costs on the sealed years. S2 net > 0 in at least 2 of 3 random cuts of all
  weeks. A blind rebuild (another agent, from the card's words only) is still needed before the first live order.
  S3 (Jose, 27 Dec 2026: "make them stricter, but not so strict that they fail automatically"): S2's cuts mix older and hidden weeks, so a card that is
  flat in the hidden years could pass. S3 asks the hidden years ALONE: chance of a real edge at least 70% (one-sided, from the trades' own mean and
  spread). S1 or S2 missed = FAIL. Only S3 missed = WATCH: no orders; `recheck`, once, when 30 trades newer than the look exist: hidden and new trades
  together at least 80% = PASS, else closed. Measured on made-up cards (desk, 27 Dec 2026): it lets about a third of flat cards through, not a half, and
  still passes most cards with a real 0.10 R edge. Cards whose look came before this rule keep their result.
DSR is printed and stored, not gated. Below 0.95 the card is labelled UNPROVEN in every report.

Commands (repo root):
  python3 research/learner/lab.py data [--from 2016 --to 2026]      download QQQ 1-minute bars (Alpaca, keys via proxy)
  python3 research/learner/lab.py basics research/learner/cards/X.py      first; then write guesses and controls, commit, and
  python3 research/learner/lab.py test   research/learner/cards/X.py
  python3 research/learner/lab.py sealed research/learner/cards/X.py
  python3 research/learner/lab.py recheck research/learner/cards/X.py     once, for a card on WATCH, after 30 fresh trades (needs new bars)
  python3 research/learner/lab.py confirm research/learner/cards/X.py --by WHO --verdict pass|fail --evidence WHERE
  python3 research/learner/lab.py ledger
"""
import argparse
import csv
import datetime as dt
import gzip
import hashlib
import importlib.util
import json
import math
import multiprocessing as mp
import os
import random
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from zoneinfo import ZoneInfo

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "trader-desk"))
NY = ZoneInfo("America/New_York")
OUT = os.path.join(ROOT, "trader", "research", "learner")
DATA = os.environ.get("LEARNER_DATA") or os.path.join(OUT, "data")
LEDGER = os.path.join(OUT, "ledger.jsonl")
EXISTING = os.path.join(HERE, "existing_entries.csv.gz")
FIRST_DAY, SEALED_FROM = dt.date(2016, 4, 1), dt.date(2024, 12, 26)
WATCHED = {"w4-new-losers"}         # Jose, 27 Dec 2026: "watch new-losers". Its look came before S3; it may trade only after a passed `recheck`
SURE, SURE2, FRESH = 0.70, 0.80, 30       # last check: chance the hidden years alone show a real edge; the same with fresh days added; fresh trades needed
BASICS_N = 45                              # basics check: trades needed before HALF (half the years, so about half of MIN_TRADES)
HALF = dt.date(2020, 7, 1)                 # new ideas may be looked at before this day only; the rest of the older years is the exam
LOOKS = ("none", "first half", "all years")
AI_KNOWS_TO = dt.date(2026, 10, 31)        # training end the model states; raise it when the model changes, never lower it
RISK, MAX_NOTIONAL = 100.0, 200000.0
COST, STRESS, FEE = 0.01, 0.02, 20.65e-6
K_LAST_ENTRY, K_FLAT = 360, 384            # fills at 15:30 at the latest; out at the open of 15:54
MIN_TRADES, N_RANDOM, MAX_OVERLAP = 100, 200, 0.30


class Day(object):
    __slots__ = ("date", "o", "h", "l", "c", "v", "k", "prev")


def early_close(d):
    """13:00 New York closes: the day after Thanksgiving, Christmas Eve, and 3 July when it is a session."""
    if d.month == 11 and d.weekday() == 4 and 23 <= d.day <= 29:
        return True
    if d.month == 12 and d.day == 24 and d.weekday() < 5:
        return True
    return d.month == 7 and d.day == 3 and d.weekday() < 4


# ------------------------------------------------------------------------------------------------- data
def download(y0, y1):
    os.makedirs(DATA, exist_ok=True)
    hd = {"APCA-API-KEY-ID": os.environ.get("APCA_API_KEY_ID") or "placeholder",
          "APCA-API-SECRET-KEY": os.environ.get("APCA_API_SECRET_KEY") or "placeholder"}
    for y in range(y0, y1 + 1):
        end = min(dt.datetime(y + 1, 1, 1), dt.datetime.now(dt.timezone.utc).replace(tzinfo=None) - dt.timedelta(minutes=20))
        ny = dt.datetime.now(NY)                                # never store a half-finished session as a full day
        if ny.hour * 60 + ny.minute < 16 * 60 + 20:
            end = min(end, dt.datetime.combine(ny.date(), dt.time(0), NY).astimezone(dt.timezone.utc).replace(tzinfo=None))
        rows, tok = [], None
        while True:
            q = {"timeframe": "1Min", "start": "%d-01-01T00:00:00Z" % y, "end": end.strftime("%Y-%m-%dT%H:%M:%SZ"),
                 "adjustment": "split", "feed": "sip", "limit": 10000}
            if tok:
                q["page_token"] = tok
            u = "https://data.alpaca.markets/v2/stocks/QQQ/bars?" + urllib.parse.urlencode(q)
            for i in range(5):
                try:
                    with urllib.request.urlopen(urllib.request.Request(u, headers=hd), timeout=60) as r:
                        d = json.load(r)
                    break
                except OSError as e:
                    if i == 4 or getattr(e, "code", 0) in (401, 403):
                        raise SystemExit("download failed: %s" % e)
                    time.sleep(2 ** i)
            for b in d.get("bars") or []:
                t = dt.datetime.fromisoformat(b["t"].replace("Z", "+00:00"))
                rows.append([int(t.timestamp()), b["o"], b["h"], b["l"], b["c"], b["v"]])
            tok = d.get("next_page_token")
            if not tok:
                break
        with open(os.path.join(DATA, "QQQ-1min-%d.json" % y), "w") as f:
            json.dump(rows, f)
        print("%d: %d bars" % (y, len(rows)), flush=True)


def load_year(y):
    p = os.path.join(DATA, "QQQ-1min-%d.json" % y)
    if not os.path.exists(p):
        return []
    a = np.array([r[:6] for r in json.load(open(p))], float)
    days, t = [], a[:, 0]
    # New York offset is constant inside a session: work it out once per UTC date
    for u in np.unique(t // 86400):
        m = t // 86400 == u
        off = dt.datetime.fromtimestamp(u * 86400 + 16 * 3600, NY).utcoffset().total_seconds()
        d = dt.datetime.fromtimestamp(u * 86400 + 16 * 3600, NY).date()
        k = ((t[m] + off) % 86400 // 60 - 570).astype(int)
        ok = (k >= 0) & (k < 390)
        if ok.sum() < 300 or early_close(d):
            continue
        x, k = a[m][ok], k[ok]
        D = Day()
        D.date, D.k, D.prev = d, 389, None
        g = np.full((5, 390), np.nan)
        g[:, k] = x[:, 1:6].T
        last = g[0, k[0]]
        for i in range(390):                       # a minute without trades is a flat bar at the last close
            if math.isnan(g[3, i]):
                g[:4, i], g[4, i] = last, 0
            last = g[3, i]
        D.o, D.h, D.l, D.c, D.v = g
        days.append(D)
    return days


def load(sealed=False):
    with mp.Pool(4) as p:
        days = [d for ys in p.map(load_year, range(2016, 2028)) for d in ys]
    if not days:
        raise SystemExit("no data in %s: run `lab.py data` first" % DATA)
    days = [d for d in days if d.date >= FIRST_DAY]        # 27 Dec 2026: found by W4; Jan-Mar 2016 was loaded by mistake
    return days if sealed else [d for d in days if d.date < SEALED_FROM]


# ------------------------------------------------------------------------------------------------- engine
def cut(D, k, prev):
    """The day as it was known when bar k closed: copies, so nothing later can be reached."""
    x = Day()
    x.date, x.k, x.prev = D.date, k, prev
    for f in ("o", "h", "l", "c", "v"):
        setattr(x, f, getattr(D, f)[:k + 1].copy())
    return x


def walk(D, k, side, stop, take, hold):
    """Fill at the open of bar k (stop and take are prices). -> (exit bar, exit price, why)."""
    end = min(K_FLAT, k + hold) if hold else K_FLAT
    h, l, o = D.h[k:end], D.l[k:end], D.o
    bad = (l <= stop) if side > 0 else (h >= stop)
    good = np.zeros(len(h), bool) if take is None else ((h >= take) if side > 0 else (l <= take))
    ib = int(bad.argmax()) if bad.any() else 9999
    ig = int(good.argmax()) if good.any() else 9999
    if ib == 9999 and ig == 9999:
        return end, float(o[end]), "flat" if end == K_FLAT else "time"
    if ib <= ig:
        j = k + ib
        px = stop if ib == 0 else (min(stop, o[j]) if side > 0 else max(stop, o[j]))
        return j, float(px), "stop"
    j = k + ig
    return j, float(max(take, o[j]) if side > 0 else min(take, o[j])), "take"


def fill(D, k, s):
    """Turn a signal decided on closed bar k-1 into a trade filled at the open of bar k, or None."""
    side, px, stop = int(s["side"]), float(D.o[k]), float(s["stop"])
    dist = side * (px - stop)
    if side not in (1, -1) or not math.isfinite(dist) or dist < 0.02:
        return None
    q = int(min(math.floor(RISK / dist + 1e-9), MAX_NOTIONAL // px))
    if q < 1:
        return None
    cap = px + side * RISK / q                                   # Major: a line banks at +$100 at most
    take = cap if s.get("take") is None else (min(cap, s["take"]) if side > 0 else max(cap, s["take"]))
    if side * (take - px) <= 0:
        return None
    return trade(D, k, side, stop, take, s.get("hold"), q)


def trade(D, k, side, stop, take, hold, q):
    px = float(D.o[k])
    j, x, why = walk(D, k, side, stop, take, hold)
    sold = q * (x if side > 0 else px)
    gross = side * (x - px) * q
    return {"date": D.date.isoformat(), "k": k, "j": j, "side": side, "q": q, "px": px, "stop": stop, "take": take,
            "hold": hold, "x": x, "why": why, "gross": gross, "net": gross - 2 * COST * q - FEE * sold,
            "net2": gross - 2 * STRESS * q - FEE * sold}


def load_card(path):
    sp = importlib.util.spec_from_file_location("w4card", path)
    M = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(M)
    for a in ("ID", "WHY", "MINUTES", "signal"):
        if not hasattr(M, a):
            raise SystemExit("card %s has no %s" % (path, a))
    return M


_G = {}


def _run(rng):
    M, days = load_card(_G["card"]), _G["days"]
    mins = sorted(k for k in set(M.MINUTES) if 0 <= k < K_LAST_ENTRY)
    out = []
    for i in range(*rng):
        D, free = days[i], -1
        prev = days[max(0, i - 260):i]
        for k in mins:
            if k + 1 < free:                                    # still in the last trade
                continue
            s = M.signal(cut(D, k, prev))
            t = fill(D, k + 1, s) if s else None
            if t:
                t["read"] = read(D, k)
                out.append(t)
                free = t["j"] + 1
    return out


def run(path, days):
    _G.update(card=path, days=days)
    n, step = len(days), max(1, len(days) // 24)
    with mp.get_context("fork").Pool(4) as p:
        return [t for r in p.map(_run, [(a, min(n, a + step)) for a in range(0, n, step)], chunksize=1) for t in r]


# ------------------------------------------------------------------------------------------------- market read
def read(D, k):
    """chop-reader-v1's label from the last :00 / :30 at or before the close of bar k (first one 10:00)."""
    at = (k + 1) // 30 * 30                                      # bars 0 .. at-1 had ended at that read
    if at < 30:
        return "PRE-10:00"
    c, first = D.c[:at], (D.c[at - 61] if at > 60 else D.o[0])
    w = c[-60:]
    path = np.abs(np.diff(np.concatenate([[first], w]))).sum()
    eff = abs(w[-1] - first) / path if path else 0.0
    vol = D.v[:at].cumsum()
    pv = ((D.h[:at] + D.l[:at] + c) / 3 * D.v[:at]).cumsum()
    sd = np.sign(c - np.where(vol > 0, pv / np.where(vol > 0, vol, 1), c))[-len(w):]
    sd = sd[sd != 0]
    x = int((np.diff(sd) != 0).sum())
    if eff <= 0.15 or x >= 6:
        return "ROUGH"
    if eff >= 0.35 and x <= 2:
        return "CURRENT up" if w[-1] > first else "CURRENT down"
    return "MIXED"


# ------------------------------------------------------------------------------------------------- judging
def random_timing(trades, days, minutes, seed=7, after=True):
    """Totals of N_RANDOM copies: each trade moved to another allowed minute of the same day, same side and distances.
    after: a copy never starts before its trade's own signal minute (Jose, 27 Dec 2026: "yes, fix the check for all new tests").
    Before, a copy of a card that waits for an event could start ahead of the event and already carry its side: too hard on
    cards that follow a move, too easy on cards that fade one. Cards with one fixed signal minute get the same copies as before."""
    by, rng = {d.date.isoformat(): d for d in days}, random.Random(seed)
    mins = [k for k in minutes if 0 <= k < K_LAST_ENTRY]
    tot = [0.0] * N_RANDOM
    for t in trades:
        D = by[t["date"]]
        ds, dk = t["px"] - t["stop"], t["take"] - t["px"]
        own = [k for k in mins if k >= t["k"] - 1] or [t["k"] - 1] if after else mins
        memo = {}
        for r in range(N_RANDOM):
            k = rng.choice(own) + 1
            if k not in memo:
                p = float(D.o[k])
                memo[k] = trade(D, k, t["side"], p - ds, p + dk, t["hold"], t["q"])["net"]
            tot[r] += memo[k]
    return sorted(tot)


def overlap(trades):
    """{other card: (share of W4 trades with that card entering the same way in the same half hour, share expected if
    the W4 trades fell on the same days, sides and half hours by chance)}. A copy = share over 30% AND at least
    1.5 times the chance share (a busy card like JB-1 is in most half hours anyway)."""
    ex, slots = {}, {}
    with gzip.open(EXISTING, "rt") as f:
        for card, date, k, side in csv.reader(f):
            ex.setdefault(card, set()).add((date, int(k) // 30, int(side)))
    out = {}
    dates = sorted({t["date"] for t in trades})
    for card, S in ex.items():
        lo, hi = min(S)[0], max(S)[0]
        T = [t for t in trades if lo <= t["date"] <= hi]
        if not T:
            continue
        got = sum((t["date"], t["k"] // 30, t["side"]) in S for t in T) / len(T)
        rng, n, hit = random.Random(3), 0, 0
        pool = [d for d in dates if lo <= d <= hi]
        for t in T:
            for _ in range(20):
                hit += (rng.choice(pool), t["k"] // 30, t["side"]) in S
                n += 1
        out[card] = (got, hit / n)
    return out


def is_copy(o):
    return o[0] > MAX_OVERLAP and o[0] >= 1.5 * o[1]


def daily(trades, days, key="net"):
    d = {x.date.isoformat(): 0.0 for x in days}
    for t in trades:
        d[t["date"]] += t[key]
    return d


def drawdown(xs):
    top = cum = dd = 0.0
    for x in xs:
        cum += x
        top = max(top, cum)
        dd = max(dd, top - cum)
    return dd


def dsr(xs, tries):
    import trial_ledger as tl
    if len(xs) < 3 or len(set(xs)) < 2:
        return None, None
    d = tl.describe(xs)
    return d["t"], tl.psr(d["sr"], tl.sr0(1.0 / (d["days"] - 1), tries), d["days"], d["skew"], d["kurt"])


def cells(trades):
    out = {}
    for t in trades:
        out.setdefault(t["read"], []).append(t["net"] / RISK)
    out["ALL"] = [t["net"] / RISK for t in trades]
    return {k: {"n": len(v), "mean": round(float(np.mean(v)), 4), "sd": round(float(np.std(v, ddof=1)), 4) if len(v) > 1
                else 1.0} for k, v in out.items()}


# ------------------------------------------------------------------------------------------------- ledger
def rows():
    return [json.loads(l) for l in open(LEDGER)] if os.path.exists(LEDGER) else []


def _h(prev, r):
    return hashlib.sha256((prev + json.dumps({k: v for k, v in r.items() if k != "hash"}, sort_keys=True)).encode()
                          ).hexdigest()[:16]


def verify():
    p = "start"
    for i, r in enumerate(rows()):
        if r["hash"] != _h(p, r):
            raise SystemExit("ledger line %d was changed: stop and tell Jose" % (i + 1))
        p = r["hash"]
    return p


def append(r):
    p = verify()
    os.makedirs(OUT, exist_ok=True)
    r = dict(r, t=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"))
    r["hash"] = _h(p, r)
    with open(LEDGER, "a") as f:
        f.write(json.dumps(r) + "\n")


def tries():
    return max(2, len({r["sha"] for r in rows() if r["kind"] == "try"}))


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()[:16]


# ------------------------------------------------------------------------------------------------- commands
def show(name, T, days, n):
    x = list(daily(T, days).values())
    t, p = dsr(x, n)
    print("%s: %d trades on %d days | net $%+.0f (stress $%+.0f) | %+.3f R a trade | worst drop $%.0f | t %s | DSR %s at "
          "%d tries" % (name, len(T), len(days), sum(x), sum(r["net2"] for r in T),
                        sum(x) / RISK / max(1, len(T)), drawdown(x), "-" if t is None else "%.2f" % t,
                        "-" if p is None else "%.3f" % p, n))
    return {"trades": len(T), "days": len(days), "net": round(sum(x), 2), "stress": round(sum(r["net2"] for r in T), 2),
            "dd": round(drawdown(x), 2), "t": t, "dsr": p, "tries": n}


def save_trades(M, kind, T):
    with open(os.path.join(OUT, "%s_%s.jsonl" % (M.ID, kind)), "w") as f:
        f.writelines(json.dumps(t) + "\n" for t in T)


def seen(days):
    """The label: how many of these days the idea-making AI may remember."""
    n = sum(d.date <= AI_KNOWS_TO for d in days)
    s = "SEEN BY THE AI: it may remember %d of these %d days, so this is an extra check, not proof" % (n, len(days)) if n else ""
    print("  " + s if s else "  not seen by the AI: all days are after its training end")
    return s


def check_card(path, M):
    if not any(r["id"] == M.ID for r in rows()):                                    # Jose, 27 Dec 2026: every chart size gets its look
        ch, sz = getattr(M, "CHART", None), set(getattr(M, "CHART_SIZES", ()))
        if not (ch == "clock rule: no chart size" or (sz >= {1, 3, 5, 15} and ch in sz)):
            raise SystemExit("refused: a new card must say CHART = 'clock rule: no chart size', or CHART_SIZES with 1, 3, 5 and 15 (studied "
                             "before July 2020, every size a counted look) and CHART = the one size frozen for this try")
    if len({k for k in M.MINUTES if 0 <= k < K_LAST_ENTRY}) < 10:                 # 27 Dec 2026: four cards allowed ONE
        raise SystemExit("refused: MINUTES has fewer than 10 entries, so the random-timing copies (G4) would all be the "
                         "same trade. Give the whole window the copies may use, from the decision minute on, normally "
                         "range(DECIDE, 360); signal() itself decides when the card trades")
    looked = getattr(M, "LOOKED", None)
    if looked not in LOOKS and (looked is not None or not any(r["sha"] == sha(path) for r in rows())):
        raise SystemExit("refused: a new card must say LOOKED = 'none', 'first half' or 'all years': which of our older days were looked at "
                         "before this rule was fixed (Jose, 27 Dec 2026)")
    return looked


def cmd_basics(path):
    """Jose, 27 Dec 2026: "no point carry on testing idea that fail basics tests ... that's a waste of time and tokens". The bare card on the
    days before HALF only: enough trades, and money left after doubled costs. A fail ends the idea with the exam years never opened."""
    M = load_card(path)
    looked = check_card(path, M)
    if any(r["kind"] in ("basics", "test") and (r["sha"] == sha(path) or r["id"] == M.ID) for r in rows()):
        raise SystemExit("refused: %s was already checked; one go an idea" % M.ID)
    append({"kind": "try", "id": M.ID, "sha": sha(path), "why": M.WHY, "looked": looked})          # counted before the result is seen
    days = [d for d in load() if d.date < HALF]
    T = run(path, days)
    r = show(M.ID + " BASICS, before %s only" % HALF, T, days, tries())
    g = {"B1 enough trades": r["trades"] >= BASICS_N, "B2 money after doubled costs": r["stress"] > 0}
    ok = all(g.values())
    append({"kind": "basics", "id": M.ID, "sha": sha(path), "pass": ok, "gates": g, "res": r})
    print("  basics: %s -> %s" % (" | ".join("%s %s" % (k, "ok" if v else "FAIL") for k, v in g.items()),
                                  "go on: write the guesses and controls, commit, then `test`" if ok else "STOP: no test, the idea is closed (kept)"))
    return ok


def cmd_test(path):
    M = load_card(path)
    looked = check_card(path, M)
    done = [r for r in rows() if r["sha"] == sha(path) and r["kind"] in ("basics", "test")]
    if not done or (done[-1]["kind"] == "basics" and not done[-1]["pass"]):
        raise SystemExit("refused: this exact card has not passed `basics` (Jose, 27 Dec 2026)")
    append({"kind": "try", "id": M.ID, "sha": sha(path), "why": M.WHY, "looked": looked})          # the same file is still one try
    days = load()
    assert max(d.date for d in days) < SEALED_FROM
    T = run(path, days)
    r = show(M.ID + " older years", T, days, tries())
    g = {"G1": r["net"] > 0, "G2": r["stress"] > 0, "G3": r["trades"] >= MIN_TRADES}
    if T:
        R = random_timing(T, days, M.MINUTES)
        r["beats_random"] = round(sum(x < r["net"] for x in R) / len(R), 3)
        O = overlap(T)
        r["overlap"] = {k: [round(v[0], 3), round(v[1], 3)] for k, v in O.items()}
        g["G4"], g["G5"] = r["beats_random"] >= 0.95, not any(is_copy(v) for v in O.values())
        print("  beats %.0f%% of random-timing copies | overlap (chance): %s" % (
            100 * r["beats_random"], ", ".join("%s %.0f%% (%.0f%%)" % (k, 100 * v[0], 100 * v[1]) for k, v in
                                               sorted(O.items()))))
        if looked in LOOKS:                                                   # "none" too: every new card was sifted on the first half by `basics`
            L = [t for t in T if t["date"] >= HALF.isoformat()]
            net = sum(t["net"] for t in L)
            C = random_timing(L, [d for d in days if d.date >= HALF], M.MINUTES) if L else [0.0]
            r["half"] = {"looked": looked, "trades": len(L), "net": round(net, 2), "stress": round(sum(t["net2"] for t in L), 2),
                         "beats_random": round(sum(x < net for x in C) / len(C), 3)}
            g["G6"] = bool(net > 0 and r["half"]["stress"] > 0 and r["half"]["beats_random"] >= 0.95)
            print("  clean half from %s: %d trades, net $%+.0f (stress $%+.0f), beats %.0f%% of its random copies%s" % (
                HALF, len(L), net, r["half"]["stress"], 100 * r["half"]["beats_random"],
                "" if looked != "all years" else " | NOT CLEAN: the idea came from a look at these years too"))
        r["cells"] = cells(T)
        for k, v in sorted(r["cells"].items()):
            print("  %-13s %5d trades  %+.3f R" % (k, v["n"], v["mean"]))
        save_trades(M, "older", T)
    r["seen"] = seen(days)
    ok = len(g) == (6 if looked in LOOKS else 5) and all(g.values())
    append({"kind": "test", "id": M.ID, "sha": sha(path), "pass": ok, "gates": g, "res": r})
    print("  gates: %s -> %s" % (" ".join("%s %s" % (k, "ok" if v else "FAIL") for k, v in g.items()),
                                 "PASS on the older years: commit it, then `sealed`" if ok else "FAIL (kept)"))
    return ok


def committed(path):
    rel = os.path.relpath(os.path.abspath(path), ROOT)
    a = subprocess.run(["git", "ls-files", "--error-unmatch", rel], cwd=ROOT, capture_output=True).returncode == 0
    b = subprocess.run(["git", "diff", "--quiet", "HEAD", "--", rel], cwd=ROOT).returncode == 0
    return a and b


def cmd_sealed(path):
    M, s = load_card(path), sha(path)
    R = rows()
    if not committed(path):
        raise SystemExit("refused: commit the card first; the sealed years only judge committed rules")
    if any(r["kind"] == "look" and (r["sha"] == s or r["id"] == M.ID) for r in R):
        raise SystemExit("refused: %s has already had its one look at the sealed years" % M.ID)
    last = [r for r in R if r["kind"] == "test" and r["sha"] == s]
    if not last or not last[-1]["pass"]:
        raise SystemExit("refused: this exact card has not passed `test`")
    append({"kind": "look", "id": M.ID, "sha": s})
    days = load(True)
    A = run(path, days)
    cutd = SEALED_FROM.isoformat()
    T, sd = [t for t in A if t["date"] >= cutd], [d for d in days if d.date >= SEALED_FROM]
    r = show(M.ID + " SEALED years", T, sd, tries())
    wk = sorted({d.date.isocalendar()[:2] for d in days})
    random.Random(11).shuffle(wk)
    part = {w: i % 3 for i, w in enumerate(wk)}
    cuts = [0.0] * 3
    for t in A:
        cuts[part[dt.date.fromisoformat(t["date"]).isocalendar()[:2]]] += t["net"]
    g = {"S1": r["net"] > 0, "S2": sum(c > 0 for c in cuts) >= 2}
    r["sure"] = round(sure(T), 3)
    g["S3"] = r["sure"] >= SURE
    r["cuts"], r["seen"] = [round(c, 2) for c in cuts], seen(sd)
    save_trades(M, "sealed", T)
    append({"kind": "sealed", "id": M.ID, "sha": s, "pass": all(g.values()), "gates": g, "res": r})
    print("  3 random cuts $%s | gates %s -> %s" % (r["cuts"], g, "PASS: now the blind rebuild" if all(g.values())
                                                    else "WATCH: no orders, one `recheck` after %d fresh trades" % FRESH if g["S1"] and g["S2"]
                                                    else "FAIL (kept, no second look)"))
    print("  chance of a real edge on the hidden years alone: %.0f%%" % (100 * r["sure"]))


def sure(T):
    """Chance (one-sided, normal) that the true edge is above zero, from these trades alone. Trades of one card fall on different days."""
    x = [t["net"] for t in T]
    if len(x) < 2:
        return 0.0
    m = sum(x) / len(x)
    sd = math.sqrt(sum((v - m) ** 2 for v in x) / (len(x) - 1))
    return 0.5 * math.erfc(-m / (sd / math.sqrt(len(x))) / math.sqrt(2)) if sd else float(m > 0)


def cmd_recheck(path):
    """Second and last chance for a card on WATCH: the hidden years plus the trades of days after its look."""
    M, s = load_card(path), sha(path)
    look = [r for r in rows() if r["kind"] == "look" and r["sha"] == s]
    last = [r for r in rows() if r["kind"] == "sealed" and r["sha"] == s]
    if not last or last[-1]["gates"].get("S3", M.ID not in WATCHED) or not (last[-1]["gates"]["S1"] and last[-1]["gates"]["S2"]):
        raise SystemExit("refused: this exact card is not on WATCH")
    if any(r["kind"] == "recheck" and r["id"] == M.ID for r in rows()):
        raise SystemExit("refused: %s has had its one recheck" % M.ID)
    days, day0 = load(True), look[0]["t"][:10]
    T = [t for t in run(path, days) if t["date"] >= SEALED_FROM.isoformat()]
    new = sum(t["date"] > day0 for t in T)
    if new < FRESH:
        raise SystemExit("not yet: %d of %d fresh trades since %s (no result shown)" % (new, FRESH, day0))
    r = show(M.ID + " RECHECK, hidden and fresh days", T, [d for d in days if d.date >= SEALED_FROM], tries())
    r["sure"], r["fresh"] = round(sure(T), 3), new
    ok = r["net"] > 0 and r["sure"] >= SURE2
    append({"kind": "recheck", "id": M.ID, "sha": s, "pass": ok, "gates": {"S1": r["net"] > 0, "S4": r["sure"] >= SURE2}, "res": r})
    print("  chance of a real edge: %.0f%% -> %s" % (100 * r["sure"], "PASS: now the blind rebuild" if ok else "closed (kept)"))


def cmd_confirm(path, by, ok, evidence):
    """The blind rebuild's verdict: written by the researcher, with who rebuilt it and where the comparison is."""
    M, s = load_card(path), sha(path)
    if not any(r["kind"] in ("sealed", "recheck") and r["sha"] == s and r["pass"] for r in rows()):
        raise SystemExit("refused: this exact card has not passed `sealed` (or its `recheck`)")
    append({"kind": "confirm", "id": M.ID, "sha": s, "pass": ok, "by": by, "evidence": evidence})


def may_trade(s):
    """A card text may trade only after: test pass, sealed pass, blind rebuild pass (and no later rebuild fail)."""
    R = [r for r in rows() if r["sha"] == s]
    c = [r for r in R if r["kind"] == "confirm"]
    if any(r.get("id") in WATCHED for r in R) and not any(r["kind"] == "recheck" and r["pass"] for r in R):
        return False
    return bool(any(r["kind"] in ("sealed", "recheck") and r["pass"] for r in R) and c and c[-1]["pass"])


def cmd_ledger():
    verify()
    for r in rows():
        x = r.get("res") or {}
        print("%s %-7s %-28s %s %s" % (r["t"][:16], r["kind"], r["id"], r["sha"][:8], "" if r["kind"] in ("try", "look") else "%s by %s: %s" % ("PASS" if r["pass"] else "FAIL", r["by"], r["evidence"])
              if r["kind"] == "confirm" else "%s | %d trades, "
              "net $%+.0f, DSR %s" % ("PASS" if r["pass"] else "FAIL", x["trades"], x["net"], x["dsr"] and round(x["dsr"], 3))))
    print("chain intact | tries so far: %d" % len({r["sha"] for r in rows() if r["kind"] == "try"}))


def main():
    a = argparse.ArgumentParser()
    a.add_argument("cmd", choices=["data", "basics", "test", "sealed", "recheck", "confirm", "ledger"])
    a.add_argument("card", nargs="?")
    a.add_argument("--from", dest="y0", type=int, default=2016)
    a.add_argument("--to", dest="y1", type=int, default=dt.date.today().year)
    a.add_argument("--by")
    a.add_argument("--verdict", choices=["pass", "fail"])
    a.add_argument("--evidence")
    x = a.parse_args()
    if x.cmd == "confirm" and not (x.by and x.verdict and x.evidence):
        a.error("confirm needs --by, --verdict and --evidence")
    if x.cmd in ("basics", "test", "sealed", "recheck", "confirm") and not x.card:
        a.error("which card?")
    {"data": lambda: download(x.y0, x.y1), "basics": lambda: cmd_basics(x.card), "test": lambda: cmd_test(x.card), "sealed": lambda: cmd_sealed(x.card), "recheck": lambda: cmd_recheck(x.card),
     "confirm": lambda: cmd_confirm(x.card, x.by, x.verdict == "pass", x.evidence), "ledger": cmd_ledger}[x.cmd]()


if __name__ == "__main__":
    main()
