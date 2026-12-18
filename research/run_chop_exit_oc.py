"""Choppy-day exit tests on the Original Cards (rules: research/chop_exit_tests_prereg.md, commit 70f0ba8).
Shadow research only: no orders, no card, runner or rule change. Window 3 stays frozen whatever the result.

Engine: research/original_cards_live.py, the live runner's own replay loop (copied from run_replay, with one hook per
minute) and its keeper. Bases v3 (no take) and v4 measure B (take scaled to today's size) come from the take study's
replays (trader/research/oc_take/part_*.jsonl, same engine, same costs, research/oc_take_study.py).

Per day this script replays 10 "fired" runs; a variant's day is the fired run on days its rule applies, else its base:
  Test 1 A-T: v4b with the take removed from minute T on (T = 10:00, 10:30, 11:00)
  Test 1 B-T: v3 with the take added from minute T on (a line already past it closes at the open of the T bar)
  Test 2 A2-k0, A2-k15: the take is a price distance DIST = k x M20 x clip(RR(D, entry minute), 0.5, 2.0)
  Test 3 A3-v4, A3-v3: after a line's first trade closed on its stop, that line opens no new trade that day
The reads (CALM, HOT, OPEN-DRIVE) are computed in `report` from the bars, with data up to the decision minute only.

Usage (APCA_API_KEY_ID=placeholder APCA_API_SECRET_KEY=placeholder in front):
  python3 research/run_chop_exit_oc.py k0            calibrate and freeze k0 on dev days (prints k0 only)
  python3 research/run_chop_exit_oc.py run W N       worker W of N -> trader/research/chop_exit/part_W.jsonl
  python3 research/run_chop_exit_oc.py report
CHOP_EXIT_SMOKE=1: 3 days per worker, counts only, no $.
"""
import datetime as dt
import io
import contextlib
import json
import math
import os
import random
import statistics as st
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import oc_take_study as ots  # noqa: E402

OUT = os.path.join(ROOT, "trader", "research", "chop_exit")
TAKE_DIR = os.path.join(ROOT, "trader", "research", "oc_take")
CACHE = ots.CACHE
COST = ots.COST
P_FULL = ots.P_FULL
TS = {"1000": 600, "1030": 630, "1100": 660}          # decision minutes (minutes after midnight)
SEED = 20261217
V3, V4 = "research/cards/original-cards-v3.json", "research/cards/original-cards-v4.json"


# ------------------------------------------------------------------ bars and reads
def all_days():
    have = json.load(open(os.path.join(CACHE, "_have.json")))
    return sorted(d for d in have if os.path.exists(os.path.join(CACHE, d + ".json")))


def load_bars(d):
    return json.load(open(os.path.join(CACHE, d + ".json")))


def minute_of(ts):
    t = dt.datetime.fromtimestamp(ts, ots_ny())
    return t.hour * 60 + t.minute


_NY = None


def ots_ny():
    global _NY
    if _NY is None:
        from zoneinfo import ZoneInfo
        _NY = ZoneInfo("America/New_York")
    return _NY


class Prof(object):
    """Per-day profile: open, full range, W(T) for each minute T (range of bars 09:30..T-1), close at clock T-1."""

    def __init__(self, bars):
        self.o = bars[0]["o"]
        self.rng = max(b["h"] for b in bars) - min(b["l"] for b in bars)
        self.W, self.C = {}, {}
        hi, lo, last = -1e9, 1e9, None
        by = {minute_of(b["t"]): b for b in bars}
        for m in range(570, 960):
            b = by.get(m)
            if b is not None:
                hi, lo, last = max(hi, b["h"]), min(lo, b["l"]), b["c"]
            self.W[m + 1] = (hi - lo) if hi > -1e9 else 0.0       # W at T = m + 1: bars up to minute m = T - 1
            self.C[m + 1] = last
        fb = [b for b in bars if minute_of(b["t"]) < 600]
        self.lo30 = min(b["l"] for b in fb) if fb else None
        self.c0959 = self.C.get(600)


def profiles():
    return {d: Prof(load_bars(d)) for d in all_days()}


class Reads(object):
    def __init__(self, P):
        self.P = P
        self.keys = sorted(P)
        self.idx = {d: i for i, d in enumerate(self.keys)}

    def prev(self, d, n):
        i = self.idx[d]
        return self.keys[max(0, i - n):i]

    def M20(self, d):
        p = self.prev(d, 20)
        return st.median(self.P[k].rng for k in p) if len(p) == 20 else None

    def RR(self, d, T):
        p = self.prev(d, 20)
        if len(p) < 20:
            return None
        med = st.median(self.P[k].W[T] for k in p)
        return self.P[d].W[T] / med if med > 0 else None

    def sigma(self, d, T):
        p = self.prev(d, 14)
        if len(p) < 14:
            return None
        return st.mean(abs(self.P[k].C[T] / self.P[k].o - 1) for k in p)

    def calm(self, d, T):
        rr, sg = self.RR(d, T), self.sigma(d, T)
        if rr is None or sg is None:
            return None
        return rr <= 0.8 and abs(self.P[d].C[T] / self.P[d].o - 1) < sg

    def hot(self, d, T):
        rr, sg = self.RR(d, T), self.sigma(d, T)
        if rr is None or sg is None:
            return None
        return rr >= 1.25 or abs(self.P[d].C[T] / self.P[d].o - 1) >= sg

    def drive_full(self, d, bars):
        m = self.M20(d)
        if m is None:
            return None
        fb = [b for b in bars if minute_of(b["t"]) < 600]
        o = bars[0]["o"]
        x, y = 0.05 * m, 0.20 * m
        c = fb[-1]["c"]
        up = min(b["l"] for b in fb) >= o - x and c >= o + y
        dn = max(b["h"] for b in fb) <= o + x and c <= o - y
        return up or dn

    def trend_read(self, d, T, drive):
        h = self.hot(d, T)
        if h is None or drive is None:
            return None
        return h or drive

    def calm_read(self, d, T, drive):
        c = self.calm(d, T)
        if c is None or drive is None:
            return None
        return c and not drive


# ------------------------------------------------------------------ k0
def take_b(op):
    q = min(74, math.floor(P_FULL / op))
    return 100.0 * q * op / P_FULL, q


def k0_calibrate():
    P = profiles()
    R = Reads(P)
    vals = []
    for d in R.keys:
        if not ("2016-04-01" <= d <= "2021-12-31"):
            continue
        m = R.M20(d)
        if not m:
            continue
        tk, q = take_b(P[d].o)
        vals.append((tk / q) / m)
    k0 = st.median(vals)
    os.makedirs(OUT, exist_ok=True)
    json.dump({"k0": k0, "dev_days": len(vals), "frozen": dt.datetime.now().isoformat(timespec="seconds")},
              open(os.path.join(OUT, "k0.json"), "w"))
    print("k0 = %.6f (median over %d dev days), frozen in %s" % (k0, len(vals), os.path.join(OUT, "k0.json")))


# ------------------------------------------------------------------ replay with hooks
def replay(oc, day, take_at=None, take_from=None, dist=None, stop_ends=False):
    """The runner's run_replay loop. take_at: TAKE before the switch; take_from: (minute, TAKE after).
    dist: callable(t) -> price distance of the take (Test 2). stop_ends: Test 3."""
    D = oc.Data()
    bars = oc.dix.session_bars(D.minute(day), day)
    if len(bars) < (150 if oc.dix.is_early_close(day) else 300):
        return None
    I = D.inputs(day, live=False)
    oc.TAKE = take_at
    orig_take_px, orig_open = oc.OCRunner.__dict__["take_px"], oc.OCRunner.__dict__["open_card"]
    if dist is not None:
        oc.TAKE = 0.0                                   # only for message text; the level comes from dist
        oc.OCRunner.take_px = staticmethod(lambda t: (t["entry"] + t["side"] * dist(t)) if t.get("qty") else None)
    if stop_ends:
        def open_card(self, key, x, ref, why, last_close):
            if any(t["line"] == key and t["status"] == "closed" and "stop" in (t.get("why") or "")
                   for t in self.L["trades"]):
                return None
            return orig_open(self, key, x, ref, why, last_close)
        oc.OCRunner.open_card = open_card
    try:
        R = oc.OCRunner("replay", day, I)
        with contextlib.redirect_stdout(io.StringIO()):
            R.clock = oc.core.ts_at(day, "09:25")
            R.set_pot(200000.0, "assumed (replay)")
            flat_ts = oc.core.ts_at(day, oc.fsl.hm(R.flat_m))
            for k, b in enumerate(bars):
                if oc.mins(b["t"]) < oc.FIRST_MIN:
                    continue
                if take_from is not None and oc.mins(b["t"]) == take_from[0]:
                    oc.TAKE = take_from[1]
                R.clock = b["t"]
                if b["t"] >= flat_ts:
                    R.flatten(bars[k - 1]["c"])
                    break
                R.keep_bar(b, at_open=True)
                R.on_minute(bars[:k] + [oc.forming(b["t"], b["o"])], b["o"], b["t"])
                R.touch46(b=b)
                R.keep_bar(b)
                R.track(b["h"])
    finally:
        oc.OCRunner.take_px, oc.OCRunner.open_card = orig_take_px, orig_open
    return ots.trades_of(R)


def run(w, n):
    import original_cards_live as oc
    smoke = os.environ.get("CHOP_EXIT_SMOKE") == "1"
    k0 = json.load(open(os.path.join(OUT, "k0.json")))["k0"]
    P = profiles()
    R = Reads(P)
    mine = [d for d in R.keys if ots.START <= d <= ots.END][w::n]
    if smoke:
        mine = mine[:3]
    path = os.path.join(OUT, "part_%d.jsonl" % w)
    done = set()
    if os.path.exists(path) and not smoke:
        done = {json.loads(x)["day"] for x in open(path)}
    f = None if smoke else open(path, "a")
    for d in mine:
        if d in done:
            continue
        day = dt.date.fromisoformat(d)
        tk, q = take_b(P[d].o)
        m20 = R.M20(d)
        row = {"day": d}
        oc.setup(V4)
        for T, m in TS.items():
            row["A-" + T] = replay(oc, day, take_at=tk, take_from=(m, None))
        oc.setup(V3)
        for T, m in TS.items():
            row["B-" + T] = replay(oc, day, take_at=None, take_from=(m, tk))
        if m20:
            for name, k in (("A2-k0", k0), ("A2-k15", 1.5 * k0)):
                def dist(t, k=k):
                    em = oc.mins(t["entry_t"]) if t.get("entry_t") else 570
                    rr = 1.0 if em < 585 else (R.RR(d, em) or 1.0)
                    return k * m20 * min(2.0, max(0.5, rr))
                oc.setup(V4)
                row[name] = replay(oc, day, dist=dist)
        else:
            row["A2-k0"] = row["A2-k15"] = None
        oc.setup(V4)
        row["A3-v4"] = replay(oc, day, take_at=tk, stop_ends=True)
        oc.setup(V3)
        row["A3-v3"] = replay(oc, day, take_at=None, stop_ends=True)
        if smoke:
            print(d, {k: (len(v) if isinstance(v, list) else v) for k, v in row.items() if k != "day"}, flush=True)
        else:
            f.write(json.dumps(row) + "\n")
            f.flush()
    print("worker", w, "done", len(mine), flush=True)


# ------------------------------------------------------------------ report
def tstat(xs):
    if len(xs) < 2:
        return float("nan")
    sd = st.stdev(xs)
    return st.mean(xs) / (sd / math.sqrt(len(xs))) if sd else float("nan")


def boot_t(xs, seed=SEED, block=20, n=2000):
    rng = random.Random(seed)
    L = len(xs)
    means = []
    for _ in range(n):
        s = []
        while len(s) < L:
            i = rng.randrange(L)
            s.extend(xs[(i + j) % L] for j in range(block))
        means.append(st.mean(s[:L]))
    se = st.stdev(means)
    return st.mean(xs) / se if se else float("nan")


def maxdd(xs):
    peak = cur = dd = 0.0
    for x in xs:
        cur += x
        peak = max(peak, cur)
        dd = max(dd, peak - cur)
    return dd


def net(tr):
    return sum(t["net"] for t in tr) if tr is not None else None


def report():
    base = {}
    for fn in sorted(os.listdir(TAKE_DIR)):
        if fn.startswith("part_"):
            for x in open(os.path.join(TAKE_DIR, fn)):
                r = json.loads(x)
                base[r["day"]] = r
    fired = {}
    for fn in sorted(os.listdir(OUT)):
        if fn.startswith("part_"):
            for x in open(os.path.join(OUT, fn)):
                r = json.loads(x)
                fired[r["day"]] = r
    days = sorted(d for d in fired if d in base and base[d]["v3"] is not None and base[d]["v4b"] is not None)
    P = profiles()
    R = Reads(P)
    lab = ots.labels()
    per = ots.period
    v3 = {d: net(base[d]["v3"]) for d in days}
    v4 = {d: net(base[d]["v4b"]) for d in days}
    k0 = json.load(open(os.path.join(OUT, "k0.json")))["k0"]
    print("CHOP-EXIT tests on the Original Cards (prereg research/chop_exit_tests_prereg.md, 70f0ba8). Shadow research.")
    print("Days: %d, %s..%s. Bases from the take study (v3; v4 = measure B). k0 = %.6f (frozen before scoring)."
          % (len(days), days[0], days[-1], k0))
    drive = {d: R.drive_full(d, load_bars(d)) for d in days}
    wide = {}
    for d in days:
        p = R.prev(d, 60)
        med = st.median(P[k].rng for k in p) if len(p) == 60 else None
        wide[d] = {T: (med is not None and P[d].W[m] >= med) for T, m in TS.items()}

    def line(name, s, b, ds):
        diff = [s[d] - b[d] for d in ds]
        return "mean %+8.2f t %+5.2f pos %4.1f%%" % (st.mean(diff) if diff else 0, tstat(diff),
                                                     100.0 * sum(x > 0 for x in diff) / len(diff) if diff else 0)

    def show(name, s, extra_split=None):
        xs = [s[d] for d in days]
        print("\n== %s: total %+.0f, $/day %+.2f, worst day %+.0f, maxDD %.0f, trades %s" % (
            name, sum(xs), st.mean(xs), min(xs), maxdd(xs), "-"))
        for pn in ("dev", "check", "hold", "all"):
            ds = [d for d in days if pn == "all" or per(d) == pn]
            print("  %-5s $/day %+8.2f | vs v4 %s | vs v3 %s" % (pn, st.mean([s[d] for d in ds]),
                                                                line(name, s, v4, ds), line(name, s, v3, ds)))
        for ty in ("CHOP", "TREND", "OTHER"):
            ds = [d for d in days if lab.get(d) == ty]
            print("  %-5s vs v4 %s | vs v3 %s" % (ty, line(name, s, v4, ds), line(name, s, v3, ds)))
        if extra_split:
            T = extra_split
            for yes in (True, False):
                ds = [d for d in days if wide[d][T] == yes]
                print("  W(D,%s) >= 60-day median range: %-3s days %4d | vs v4 %s | vs v3 %s" % (
                    T, "yes" if yes else "no", len(ds), line(name, s, v4, ds), line(name, s, v3, ds)))

    def mean_p(s, b, pn):
        ds = [d for d in days if per(d) == pn]
        return st.mean([s[d] - b[d] for d in ds])

    verdicts, series = [], {}
    # Test 1
    for form in ("A", "B"):
        for T, m in TS.items():
            name = "%s-%s" % (form, T)
            fire = {}
            for d in days:
                rd = R.trend_read(d, m, drive[d]) if form == "A" else R.calm_read(d, m, drive[d])
                fire[d] = bool(rd) and fired[d].get(name) is not None
            b = v4 if form == "A" else v3
            s = {d: (net(fired[d][name]) if fire[d] else b[d]) for d in days}
            series[name] = s
            rates = {pn: sum(fire[d] for d in days if per(d) == pn) / max(1, sum(1 for d in days if per(d) == pn))
                     for pn in ("dev", "check", "hold")}
            print("\n%s read fires: dev %.1f%% check %.1f%% hold %.1f%%" % (
                name, 100 * rates["dev"], 100 * rates["check"], 100 * rates["hold"]))
            show(name, s, extra_split=T)
            rng = random.Random(SEED)
            hold = [d for d in days if per(d) == "hold"]
            ctrl = []
            for _ in range(200):
                pick = {d for d in hold if rng.random() < rates["hold"]}
                ctrl.append(st.mean([(net(fired[d][name]) if d in pick and fired[d].get(name) is not None else b[d])
                                     for d in hold]))
            ctrl.sort()
            hm = st.mean([s[d] for d in hold])
            d4 = [s[d] - v4[d] for d in days]
            d3 = [s[d] - v3[d] for d in days]
            ok = (all(mean_p(s, v4, p) > 0 and mean_p(s, v3, p) > 0 for p in ("dev", "check", "hold"))
                  and tstat(d4) >= 3 and tstat(d3) >= 3 and hm > ctrl[189])
            print("  random-flag control (200 runs, hold): 95th pct $/day %+.2f vs variant %+.2f" % (ctrl[189], hm))
            verdicts.append("%s: %s" % (name, "PASS" if ok else "FAIL"))
    # Test 2
    for name in ("A2-k0", "A2-k15"):
        ds_ok = [d for d in days if fired[d].get(name) is not None]
        s = {d: (net(fired[d][name]) if fired[d].get(name) is not None else v4[d]) for d in days}
        series[name] = s
        show(name, s, extra_split="1030")
        d4 = [s[d] - v4[d] for d in days]
        ok = (all(mean_p(s, v4, p) > 0 and mean_p(s, v3, p) > 0 for p in ("dev", "check", "hold"))
              and tstat(d4) >= 3 and maxdd([s[d] for d in days]) <= maxdd([v4[d] for d in days]))
        verdicts.append("%s: %s (days with M20: %d)" % (name, "PASS" if ok else "FAIL", len(ds_ok)))
    # Test 3
    print("\nTest 3 information: mean next trade $ (same line, same day) after a losing vs a winning trade, base runs")
    for bn, key in (("v4", "v4b"), ("v3", "v3")):
        after = {"loss": [], "win": []}
        for d in days:
            byl = {}
            for t in base[d][key]:
                byl.setdefault(t["line"], []).append(t["net"])
            for xs in byl.values():
                for a, nx in zip(xs, xs[1:]):
                    after["loss" if a < 0 else "win"].append(nx)
        print("  %s: after a loss n %d mean %+.2f | after a win n %d mean %+.2f" % (
            bn, len(after["loss"]), st.mean(after["loss"]) if after["loss"] else 0,
            len(after["win"]), st.mean(after["win"]) if after["win"] else 0))
    for name, b in (("A3-v4", v4), ("A3-v3", v3)):
        s = {d: net(fired[d][name]) if fired[d].get(name) is not None else b[d] for d in days}
        series[name] = s
        show(name, s)
        diff = [s[d] - b[d] for d in days]
        bt = boot_t(diff)
        ok = all(mean_p(s, b, p) > 0 for p in ("dev", "check", "hold")) and bt >= 3
        print("  day-block bootstrap t (blocks 20, 2,000 resamples): %+.2f" % bt)
        verdicts.append("%s: %s" % (name, "PASS" if ok else "FAIL"))
    print("\nVERDICTS (pre-registered pass rules):")
    for v in verdicts:
        print("  " + v)
    os.makedirs(os.path.join(OUT, "series"), exist_ok=True)
    for name, s in series.items():
        b = v3 if name.startswith("B-") or name == "A3-v3" else v4
        with open(os.path.join(OUT, "series", name + ".csv"), "w") as fh:
            for d in days:
                fh.write("%s,%.2f\n" % (d, s[d] - b[d]))
    print("daily difference series (vs the stated base: A-*, A2-*, A3-v4 vs v4; B-*, A3-v3 vs v3) in %s" %
          os.path.join(OUT, "series"))


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "k0":
        k0_calibrate()
    elif cmd == "run":
        run(int(sys.argv[2]), int(sys.argv[3]))
    else:
        report()
