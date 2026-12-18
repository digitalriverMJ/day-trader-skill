"""Event days (Jose, Fri 18 Dec 2026: can news and scheduled announcements tell us how the day will behave?).
Pre-registered in research/event_days_prereg.md (commit 2dfc8a5) before this code existed; 18 trials (E1 x 4, E2 x 10,
E3 x 4) registered in trader-desk/trial_ledger.py (batch and family event-days, origin human, window DESK) before the
first result run.

Research only, shadow: no orders, no broker or Alpaca calls, no change to a card, trader-desk/ (news_desk.py
included), research/run_sea_gauge.py, research/run_desk_chop_exit.py or research/run_ema_chop_exit.py (all imported,
not edited), a live runner or a scheduled task. Windows 1-3 stay frozen; a PASS is only a candidate for a shadow card
Jose and Major decide (Major first).

EVENT DATES (prereg, fixed): sessions = trader/research/day_labels.csv dates.
  FOMC  federalreserve.gov calendar pages via research/fomc_dates.py (scheduled statement days); the session on or after.
  CPI   ALFRED vintage dates of CPIAUCSL (08:30 ET); the session on or after.
  NFP   ALFRED vintage dates of PAYEMS (08:30 ET); the session on or after.
  EARN  data.sec.gov submissions, form 8-K with item 2.02, acceptance time in New York time, for AAPL MSFT NVDA AMZN
        GOOGL META TSLA: before 09:30 on a session = that day; at or after the session's close = the next session;
        in session = that day; not a session = the session on or after.
  ANY   union of the four (E2).
E1: P(TREND | event) - P(TREND | other) > 0 in dev, check, hold and within-period permutation p < 0.01 (10,000).
E2: ONLY / SKIP ANY-event days on W1 TAKE, W1 NOTAKE, W2 TAKE, W2 NOTAKE (1c) and EMA OWN (2c), composed from the
    base daily $ (days independent; checked on the desk); random-day control, same days per period.
E3: FOMC days, no new entries 13:58..14:05, run_sea_gauge's block switch; random 8-minute window control.
Pass bar (E2, E3): the sea gauge's four conditions.

Usage (RESEARCH_DATA defaults to the desk scratchpad nas folder, as the imported engines do):
  python3 -I research/run_event_days.py fetch > trader/research/event_days_fetch.txt     dates + counts only
  EV_SMOKE=desk python3 -I research/run_event_days.py desk                               counts only, no $
  python3 -I research/run_event_days.py e1 > trader/research/event_days_e1.txt
  nice -n 10 python3 -I research/run_event_days.py desk > trader/research/event_days_desk.txt
  nice -n 10 python3 -I research/run_event_days.py ema > trader/research/event_days_ema.txt
  python3 -I research/run_event_days.py summary > trader/research/event_days_summary.txt
  python3 -I research/run_event_days.py ledger     (records the 18 results in the trial ledger)
AMENDMENTS: none.
"""
import bisect
import csv
import datetime as dt
import json
import multiprocessing as mp
import os
import re
import sys
import time
import urllib.request
import zoneinfo
from collections import Counter, defaultdict

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(REPO, "trader-desk"))

PREREG = "2dfc8a5"
SEED = 20261218
NPERM = 10000
NCTRL = 200
NBOOT = 2000
BLOCK = 20
PER = (("dev", dt.date(2016, 4, 1), dt.date(2021, 12, 31)), ("check", dt.date(2022, 1, 1), dt.date(2023, 12, 31)),
       ("hold", dt.date(2024, 1, 1), dt.date(2026, 12, 10)))
PN = ("dev", "check", "hold")
F0, F1 = dt.date(2016, 4, 1), dt.date(2026, 12, 17)
TYPES = ("CHOP", "TREND", "OTHER")
EV4 = ("FOMC", "CPI", "NFP", "EARN")
EVDIR = os.path.join(REPO, "trader", "research", "event_days")
RAW = os.path.join(EVDIR, "raw")
LABELS = os.path.join(REPO, "trader", "research", "day_labels.csv")
PROCS = int(os.environ.get("EV_PROCS", "4"))
NY = zoneinfo.ZoneInfo("America/New_York")
CIKS = {"AAPL": 320193, "MSFT": 789019, "NVDA": 1045810, "AMZN": 1018724, "GOOGL": 1652044, "META": 1326801,
        "TSLA": 1318605}
BL0, BL1 = 13 * 60 + 58, 14 * 60 + 5      # E3 blackout minutes, inclusive (8 minutes)
G0, G1 = 600, 950                          # the block switch acts on 10:00..15:50
DESK_BASES = (("W1", "P100", "W1TAKE"), ("W1", "PNONE", "W1NOTAKE"), ("W2", "P100", "W2TAKE"),
              ("W2", "PNONE", "W2NOTAKE"))


# ---------------------------------------------------------------- calendar

def sessions():
    return [dt.date.fromisoformat(r["date"]) for r in csv.DictReader(open(LABELS))]


def on_or_after(S, d):
    i = bisect.bisect_left(S, d)
    return S[i] if i < len(S) else None


def next_after(S, d):
    i = bisect.bisect_right(S, d)
    return S[i] if i < len(S) else None


def labels():
    lab = {}
    for r in csv.DictReader(open(LABELS)):
        d = dt.date.fromisoformat(r["date"])
        lab[d] = "CHOP" if r["CHOP"] == "1" else ("TREND" if r["T1"] in ("1", "-1") else "OTHER")
    return lab


def pidx(d):
    for i, (_n, a, b) in enumerate(PER):
        if a <= d <= b:
            return i
    return -1


# ---------------------------------------------------------------- fetch (dates only)

SRC = []


def http(url, raw_name, headers):
    p = os.path.join(RAW, raw_name)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    for attempt in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=90) as r:
                b = r.read()
            open(p, "wb").write(b)
            SRC.append({"url": url, "saved": os.path.relpath(p, REPO), "bytes": len(b),
                        "fetched_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")})
            time.sleep(0.2)
            return b
        except Exception as e:  # noqa: BLE001
            if getattr(e, "code", None) == 404:
                return None
            time.sleep(2 + 3 * attempt)
    raise RuntimeError("failed: " + url)


def fetch_fomc(S):
    import fomc_dates as fd
    fd.ROOT = RAW
    for f in ["fomccalendars.htm"] + ["fomchistorical%d.htm" % y for y in range(2016, 2021)]:
        p = os.path.join(RAW, "fed", f)
        if os.path.exists(p):
            os.remove(p)
    fd.main(["--since", "2016", "--out", "fomc_statement_days.json"])
    for f in ["fomccalendars.htm"] + ["fomchistorical%d.htm" % y for y in range(2016, 2021)]:
        SRC.append({"url": "https://www.federalreserve.gov/monetarypolicy/" + f,
                    "saved": os.path.relpath(os.path.join(RAW, "fed", f), REPO),
                    "fetched_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                    "via": "research/fomc_dates.py (read only)"})
    out = []
    for x in json.load(open(os.path.join(RAW, "fomc_statement_days.json"))):
        d = dt.date.fromisoformat(x)
        if F0 <= d <= F1:
            out.append({"release": x, "time_et": "14:00", "event_day": on_or_after(S, d).isoformat()})
    return out


def fetch_alfred(seid, S):
    url = "https://alfred.stlouisfed.org/series/downloaddata?seid=" + seid
    b = http(url, "alfred_%s_downloaddata.html" % seid, {"User-Agent": "Mozilla/5.0 (research script)",
                                                          "Accept": "text/html"}).decode("utf-8", "replace")
    m = re.search(r'<select id="form_selected_vintage_dates".*?</select>', b, re.S)
    vds = sorted(set(re.findall(r'<option value="(\d{4}-\d\d-\d\d)"', m.group(0))))
    out = []
    for x in vds:
        d = dt.date.fromisoformat(x)
        if F0 <= d <= F1:
            out.append({"release": x, "time_et": "08:30", "event_day": on_or_after(S, d).isoformat()})
    return out, len(vds)


def sec_rows(block):
    out = []
    for form, fd_, acc, items, an in zip(block["form"], block["filingDate"], block["acceptanceDateTime"],
                                         block["items"], block["accessionNumber"]):
        if form == "8-K" and "2.02" in [x.strip() for x in (items or "").split(",")]:
            out.append((acc, fd_, an, items))
    return out


def fetch_sec(S):
    import desk_index as dix
    ua = os.environ.get("SEC_USER_AGENT", "").strip() or "research-script event-days study"
    H = {"User-Agent": ua, "Accept-Encoding": "identity"}
    out = []
    for sym, cik in CIKS.items():
        sub = json.loads(http("https://data.sec.gov/submissions/CIK%010d.json" % cik, "sec/%s_CIK%010d.json" % (
            sym, cik), H))
        rows = sec_rows(sub["filings"]["recent"])
        for f in sub["filings"].get("files", []):
            if f.get("filingTo", "9999") < "2016-03-01":
                continue
            more = json.loads(http("https://data.sec.gov/submissions/" + f["name"], "sec/%s_%s" % (sym, f["name"]), H))
            rows += sec_rows(more)
        seen = set()
        sset = set(S)
        for acc, fdate, an, items in sorted(rows):
            if an in seen:
                continue
            seen.add(an)
            t = dt.datetime.strptime(acc[:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=dt.timezone.utc).astimezone(NY)
            D, hm = t.date(), t.hour * 60 + t.minute + t.second / 60.0
            if D < dt.date(2016, 3, 1) or D > F1:
                continue
            close = 13 * 60 if dix.is_early_close(D) else 16 * 60
            if D in sset and hm < 9 * 60 + 30:
                when, rd = "before_open", D
            elif D in sset and hm >= close:
                when, rd = "after_close", next_after(S, D)
            elif D in sset:
                when, rd = "in_session", D
            else:
                when, rd = "non_session_day", on_or_after(S, D)
            if rd is None or not (F0 <= rd <= F1):
                continue
            out.append({"symbol": sym, "accession": an, "acceptance_utc": acc, "ny_date": D.isoformat(),
                        "ny_time": t.strftime("%H:%M:%S"), "filing_date": fdate, "items": items, "when": when,
                        "event_day": rd.isoformat()})
    return out


def fetch():
    S = sessions()
    os.makedirs(RAW, exist_ok=True)
    print("Event days: FETCH (dates only; no label, no $). Prereg research/event_days_prereg.md (%s). Range %s..%s. "
          "Sessions from %s (%s..%s, %d)." % (PREREG, F0, F1, os.path.relpath(LABELS, REPO), S[0], S[-1], len(S)))
    fomc = fetch_fomc(S)
    cpi, ncpi = fetch_alfred("CPIAUCSL", S)
    nfp, nnfp = fetch_alfred("PAYEMS", S)
    earn = fetch_sec(S)
    for name, obj in (("fomc", fomc), ("cpi", cpi), ("nfp", nfp), ("earnings", earn)):
        json.dump(obj, open(os.path.join(EVDIR, name + ".json"), "w"), indent=1)
    flags = {k: set() for k in EV4}
    for k, obj in (("FOMC", fomc), ("CPI", cpi), ("NFP", nfp), ("EARN", earn)):
        for x in obj:
            flags[k].add(dt.date.fromisoformat(x["event_day"]))
    with open(os.path.join(EVDIR, "events.csv"), "w") as fh:
        fh.write("date,FOMC,CPI,NFP,EARN,ANY\n")
        for d in S:
            if F0 <= d <= F1:
                v = [int(d in flags[k]) for k in EV4]
                fh.write("%s,%s,%d\n" % (d.isoformat(), ",".join(map(str, v)), int(any(v))))
    json.dump({"prereg": PREREG, "sessions": os.path.relpath(LABELS, REPO),
               "sec_user_agent": "from env SEC_USER_AGENT (value not stored)" if os.environ.get("SEC_USER_AGENT")
               else "generic research string", "sources": SRC}, open(os.path.join(EVDIR, "sources.json"), "w"),
              indent=1)
    print("ALFRED vintage dates in the whole list: CPIAUCSL %d, PAYEMS %d" % (ncpi, nnfp))
    print()
    years = list(range(2016, 2027))
    print("EVENTS PER YEAR (event days, sessions; 2016 from 04-01, 2026 to 12-17)")
    print("   %-6s %s  total" % ("type", " ".join("%5d" % y for y in years)))
    for k in EV4 + ("ANY",):
        ds = set().union(*flags.values()) if k == "ANY" else flags[k]
        c = Counter(d.year for d in ds)
        print("   %-6s %s  %5d" % (k, " ".join("%5d" % c[y] for y in years), len(ds)))
    print("   releases (not de-duplicated by day): FOMC %d, CPI %d, NFP %d, EARN filings %d" % (
        len(fomc), len(cpi), len(nfp), len(earn)))
    print()
    print("EARNINGS 8-K item 2.02 FILINGS PER COMPANY PER YEAR (by reaction day)")
    for sym in CIKS:
        c = Counter(dt.date.fromisoformat(x["event_day"]).year for x in earn if x["symbol"] == sym)
        print("   %-6s %s  %5d" % (sym, " ".join("%5d" % c[y] for y in years), sum(c.values())))
    w = Counter(x["when"] for x in earn)
    print("   release timing: %s" % ", ".join("%s %d" % kv for kv in sorted(w.items())))
    for x in earn:
        if x["when"] in ("in_session", "non_session_day"):
            print("      %s %s %s %s -> %s" % (x["when"], x["symbol"], x["ny_date"], x["ny_time"], x["event_day"]))
    print()
    print("SAME-MONTH DUPLICATES (flagged, kept) and releases moved to a later session")
    for k, obj in (("CPI", cpi), ("NFP", nfp)):
        mc = Counter(x["release"][:7] for x in obj)
        dup = [m for m, n in sorted(mc.items()) if n > 1]
        print("   %s months with more than one vintage date: %s" % (k, ", ".join(
            "%s (%s)" % (m, " ".join(x["release"] for x in obj if x["release"][:7] == m)) for m in dup) or "none"))
        missing = [m for m in ("%d-%02d" % (y, mm) for y in years for mm in range(1, 13))
                   if "2016-04" <= m <= "2026-12" and m not in mc]
        print("   %s months with no vintage date: %s" % (k, ", ".join(missing) or "none"))
    for k, obj in (("FOMC", fomc), ("CPI", cpi), ("NFP", nfp)):
        mv = [x for x in obj if x["release"] != x["event_day"]]
        print("   %s releases on a non-session day, moved: %s" % (k, ", ".join(
            "%s -> %s" % (x["release"], x["event_day"]) for x in mv) or "none"))
    print()
    print("OVERLAPS (event days shared by two types)")
    for i, a in enumerate(EV4):
        for b in EV4[i + 1:]:
            print("   %s & %s: %d" % (a, b, len(flags[a] & flags[b])))
    print()
    print("Saved: %s (fomc.json, cpi.json, nfp.json, earnings.json, events.csv, sources.json, raw/)" %
          os.path.relpath(EVDIR, REPO))


def load_events():
    ev = {}
    for r in csv.DictReader(open(os.path.join(EVDIR, "events.csv"))):
        ev[dt.date.fromisoformat(r["date"])] = {k: int(r[k]) for k in EV4 + ("ANY",)}
    return ev


# ---------------------------------------------------------------- stats

def tstat(x):
    x = np.asarray(x, float)
    if len(x) < 2 or x.std(ddof=1) == 0:
        return float("nan")
    return float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x))))


def welch(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    if len(a) < 2 or len(b) < 2:
        return float("nan")
    se = np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
    return float((a.mean() - b.mean()) / se) if se > 0 else float("nan")


def pmask(dates, i):
    return np.array([PER[i][1] <= d <= PER[i][2] for d in dates])


def write_csv(name, dates, arr, col="pnl"):
    os.makedirs(EVDIR, exist_ok=True)
    p = os.path.join(EVDIR, name + ".csv")
    with open(p, "w") as fh:
        fh.write("date,%s\n" % col)
        for d, v in zip(dates, arr):
            fh.write("%s,%.6f\n" % (d.isoformat(), v))
    return os.path.relpath(p, REPO)


# ---------------------------------------------------------------- E1 (no $)

def e1():
    ev = load_events()
    lab = labels()
    dates = [d for d in sorted(lab) if PER[0][1] <= d <= PER[2][2]]
    miss = [d for d in dates if d not in ev]
    if miss:
        print("FAILED CHECK: %d sessions without an events row. STOP." % len(miss))
        return
    T = np.array([lab[d] == "TREND" for d in dates], float)
    C = np.array([lab[d] == "CHOP" for d in dates], float)
    pm = [pmask(dates, i) for i in range(3)]
    print("Event days E1 (day type, no $). Prereg research/event_days_prereg.md (%s). Sessions %d (%s..%s) from %s. "
          "Labels: CHOP if CHOP=1, TREND if T1=+-1, else OTHER. %d shuffles within each period, seed %d." % (
              PREREG, len(dates), dates[0], dates[-1], os.path.relpath(LABELS, REPO), NPERM, SEED))
    print("Base rates: %s" % " | ".join("%s P(TREND) %.3f P(CHOP) %.3f (n %d)" % (
        PN[i], T[pm[i]].mean(), C[pm[i]].mean(), pm[i].sum()) for i in range(3)))
    print()
    part = {}
    for k in EV4:
        f = np.array([ev[d][k] for d in dates], bool)
        rows = []
        for i in range(3):
            m = pm[i]
            e, n = m & f, m & ~f
            rows.append({"n_ev": int(e.sum()), "n_non": int(n.sum()), "pT_ev": float(T[e].mean()),
                         "pT_non": float(T[n].mean()), "pC_ev": float(C[e].mean()), "pC_non": float(C[n].mean())})
        S_obs = float(T[f].mean() - T[~f].mean())
        Sc_obs = float(C[f].mean() - C[~f].mean())
        rng = np.random.default_rng(SEED)
        Fp = np.empty((NPERM, len(dates)), bool)
        for i in range(3):
            idx = np.where(pm[i])[0]
            fi = f[idx]
            for r in range(NPERM):
                Fp[r, idx] = rng.permutation(fi)
        ne = Fp.sum(1)
        nn = len(dates) - ne
        Sp = (Fp @ T) / ne - ((~Fp) @ T) / nn
        Scp = (Fp @ C) / ne - ((~Fp) @ C) / nn
        p = (1 + int((Sp >= S_obs - 1e-12).sum())) / (1 + NPERM)
        pc = (1 + int((np.abs(Scp) >= abs(Sc_obs) - 1e-12).sum())) / (1 + NPERM)
        diffs = [r["pT_ev"] - r["pT_non"] for r in rows]
        fails = []
        if not all(x > 0 for x in diffs):
            fails.append("TREND diff not > 0 in every period")
        if not p < 0.01:
            fails.append("permutation p >= 0.01")
        verdict = "FAIL" if fails else "PASS"
        fb, Tb = f.mean(), T.mean()
        z = (f - fb) * (T - Tb) / (fb * (1 - fb))
        csvp = write_csv("E1-%s_score" % k, dates, z, "score")
        part["E1-" + k] = {"verdict": verdict, "fails": fails, "periods": rows, "S": S_obs, "p": p, "S_chop": Sc_obs,
                           "p_chop_two_sided": pc, "n_ev": int(f.sum()), "n": len(dates),
                           "pT_ev": float(T[f].mean()), "pT_non": float(T[~f].mean()),
                           "pC_ev": float(C[f].mean()), "pC_non": float(C[~f].mean()),
                           "perm_mean": float(Sp.mean()), "perm_p99": float(np.percentile(Sp, 99)), "csv": csvp,
                           "score_mean": float(z.mean())}
        print("-- E1-%s %s%s" % (k, verdict, "" if not fails else ": " + "; ".join(fails)))
        for i in range(3):
            r = rows[i]
            print("   %-5s n event %4d other %4d | P(TREND) event %.3f other %.3f diff %+.3f | P(CHOP) event %.3f other "
                  "%.3f diff %+.3f" % (PN[i], r["n_ev"], r["n_non"], r["pT_ev"], r["pT_non"], r["pT_ev"] - r["pT_non"],
                                       r["pC_ev"], r["pC_non"], r["pC_ev"] - r["pC_non"]))
        print("   full  n event %4d | P(TREND) %.3f vs %.3f, S %+.4f, permutation p (one-sided) %.4f (shuffled mean "
              "%+.4f, 99th pct %+.4f) | P(CHOP) %.3f vs %.3f, diff %+.4f, two-sided p %.4f" % (
                  f.sum(), T[f].mean(), T[~f].mean(), S_obs, p, Sp.mean(), np.percentile(Sp, 99), C[f].mean(),
                  C[~f].mean(), Sc_obs, pc))
        print("   ledger score series mean %+.4f (= S) -> %s" % (z.mean(), csvp))
    # EARN detail (information)
    earn = json.load(open(os.path.join(EVDIR, "earnings.json")))
    dset = set(dates)
    print()
    print("E1 EARN detail (information): P(TREND) / P(CHOP) on each company's reaction days, and by release timing")
    by = defaultdict(set)
    for x in earn:
        d = dt.date.fromisoformat(x["event_day"])
        if d in dset:
            by[x["symbol"]].add(d)
            by["when:" + x["when"]].add(d)
    for k in list(CIKS) + sorted(k for k in by if k.startswith("when:")):
        ds = by.get(k, set())
        if ds:
            print("   %-22s n %4d P(TREND) %.3f P(CHOP) %.3f" % (k, len(ds), np.mean([lab[d] == "TREND" for d in ds]),
                                                                 np.mean([lab[d] == "CHOP" for d in ds])))
    a = np.array([ev[d]["ANY"] for d in dates], bool)
    print("   ANY (pooled, E2's flag; information): n %d P(TREND) %.3f vs %.3f, P(CHOP) %.3f vs %.3f" % (
        a.sum(), T[a].mean(), T[~a].mean(), C[a].mean(), C[~a].mean()))
    os.makedirs(EVDIR, exist_ok=True)
    json.dump(part, open(os.path.join(EVDIR, "e1_part.json"), "w"), indent=1)


# ---------------------------------------------------------------- E2 (composition from base daily $)

def e2_trial(name, dates, base, flag, pm):
    """ONLY and SKIP on one base; returns {variant: judge dict}. flag = bool array on dates."""
    import run_sea_gauge as sg
    out = {}
    pidx_ = [np.where(pm[i])[0] for i in range(3)]
    kper = [int(flag[pidx_[i]].sum()) for i in range(3)]
    for V in ("ONLY", "SKIP"):
        keep = flag if V == "ONLY" else ~flag
        vd = base * keep
        rng = np.random.default_rng(SEED)
        ch, cf = [], []
        for _r in range(NCTRL):
            m = np.zeros(len(dates), bool)
            for i in range(3):
                m[rng.choice(pidx_[i], size=kper[i], replace=False)] = True
            cv = base * (m if V == "ONLY" else ~m)
            ch.append(cv[pm[2]].mean())
            cf.append(cv.mean())
        J = sg.judge(dates, vd, base, np.array(ch), np.array(cf))
        J["csv"] = write_csv("E2-%s-%s_vs_%s" % (name, V, name), dates, vd - base)
        J["total"], J["total_base"] = float(vd.sum()), float(base.sum())
        J["days_kept"] = int(keep.sum())
        J["k_per_period"] = kper
        out[V] = J
    return out


def e2_print(name, J, dates, base, flag, pm, tm, base2=None):
    import run_sea_gauge as sg
    for V in ("ONLY", "SKIP"):
        j = J[V]
        print("-- E2-%s-%s %s%s" % (name, V, j["verdict"], "" if not j["fails"] else ": " + "; ".join(j["fails"])))
        print("   variant $%+.0f (base %+.0f) on %d of %d days | diff/day dev %+.2f check %+.2f hold %+.2f | all %+.2f "
              "t %+.2f boot t %+.2f" % (j["total"], j["total_base"], j["days_kept"], len(dates), j["dev"], j["check"],
                                        j["hold"], j["all"], j["t"], j["boot_t"]))
        print("   random-day control (200, event days per period %s): hold mean/day variant %+.2f vs control mean %+.2f, "
              "p95 %+.2f -> percentile %.1f; full-sample percentile %.1f" % (
                  "/".join(map(str, j["k_per_period"])), j["hold_mean"], j["ctrl_hold_mean"], j["ctrl_p95"],
                  j["ctrl_pct_hold"], j["ctrl_pct_full"]))
        df = (base * (flag if V == "ONLY" else ~flag)) - base
        print("   by day type: %s" % " | ".join("%s %s" % (ty, sg.desc(df, tm[ty])) for ty in TYPES))
    if base2 is not None:
        print("   2c (information): base $%+.0f, ONLY $%+.0f, SKIP $%+.0f" % (base2.sum(), (base2 * flag).sum(),
                                                                        (base2 * ~flag).sum()))


def e2_info(name, dates, base, ev):
    """Mean daily $ on event vs other days, per period and per type (information)."""
    pm = [pmask(dates, i) for i in range(3)]
    print("   %s mean daily $ on event days vs other days (Welch t):" % name)
    for k in ("ANY",) + EV4:
        f = np.array([ev[d][k] for d in dates], bool)
        parts = []
        for i in range(3):
            e, n = pm[i] & f, pm[i] & ~f
            parts.append("%s %+7.2f vs %+7.2f (n %d, t %+.2f)" % (PN[i], base[e].mean(), base[n].mean(), e.sum(),
                                                                 welch(base[e], base[n])))
        print("      %-5s %s | all %+7.2f vs %+7.2f (t %+.2f)" % (k, " | ".join(parts), base[f].mean(),
                                                                 base[~f].mean(), welch(base[f], base[~f])))


# ---------------------------------------------------------------- desk part (E2 desk bases, E3)

DK = {}


def flags_for(dates, starts):
    """{date: bool[351]} with an 8-minute block from each day's start minute (missing days: no block)."""
    out = {}
    for d in dates:
        a = np.zeros(G1 - G0 + 1, bool)
        s = starts.get(d)
        if s is not None:
            a[s - G0:s - G0 + 8] = True
        out[d] = a
    return out


def e3ctrl(task):
    import run_sea_gauge as sg
    w, mode, bn, r = task
    sub = DK["fomc_days"]
    st = {D["d"]: int(DK["ctrl_starts"][bn][r][j]) for j, D in enumerate(sub)}
    rows, _ = sg.drun(w, mode, 1, flags_for([D["d"] for D in sub], st), sub)
    return task, DK["b108"].daily(rows, DK["dates"])


def desk_part(smoke=False):
    import run_sea_gauge as sg
    import run_desk_chop_exit as dce
    b144, b149, b108, b108d, b131, b133 = dce.b144, dce.b149, dce.b108, dce.b108d, dce.b131, dce.b133
    t00 = time.time()
    if smoke:
        DAYS, cards = b144.prepare(dt.date(2016, 4, 1), dt.date(2016, 6, 30))
        DAYS2, _ = b144.prepare(dt.date(2025, 1, 2), dt.date(2025, 2, 28))
        DAYS = DAYS + DAYS2
        b144.STATE["DAYS"] = DAYS
    else:
        DAYS, cards = b144.prepare()
    dates = [D["d"] for D in DAYS]
    dce.STATE.update(DAYS=DAYS, cards=cards, dates=dates)
    NS = sg.build_desk_engine(dce)
    sg.DK.update(dce=dce, NS=NS, DAYS=DAYS, dates=dates, DAY_LIMIT0=NS["DAY_LIMIT"])
    ev = load_events()
    lab = labels()
    anyf = np.array([ev[d]["ANY"] for d in dates], bool)
    fomcf = np.array([ev[d]["FOMC"] for d in dates], bool)
    tm = {ty: np.array([lab.get(d) == ty for d in dates]) for ty in TYPES}
    pm = [pmask(dates, i) for i in range(3)]
    print("Event days, desk cards (windows 1 and 2): E2 desk bases and E3. Prereg research/event_days_prereg.md (%s). "
          "Trade days %d (%s..%s); ANY-event days %d, FOMC days %d. 1 cent a share a side judged; 2 cents information. "
          "Seed %d.%s" % (PREREG, len(dates), dates[0], dates[-1], anyf.sum(), fomcf.sum(), SEED,
                          " SMOKE (counts only, no $)." if smoke else ""))
    print("   (prepare %.0f s)" % (time.time() - t00))
    sys.stdout.flush()
    blk = flags_for(dates, {d: BL0 for d, f in zip(dates, fomcf) if f})
    if smoke:
        for w, mode, bn in DESK_BASES:
            rows, _ = sg.drun(w, mode)
            rr, ref = sg.drun(w, mode, 1, blk)
            sub_e = [D for D, f in zip(DAYS, anyf) if f]
            re_, _ = sg.drun(w, mode, 1, None, sub_e)
            print("   %s: base trades %d; E3 trades %d refused %d; event-day-only run trades %d (base on those days %d)"
                  % (bn, len(rows), len(rr), sum(ref.values()), len(re_),
                     sum(1 for r in rows if ev[r[0]]["ANY"])))
        return

    # (0) reproduction
    base = {}
    for w, mode, bn in DESK_BASES:
        for cost in (1, 2):
            base[(bn, cost)] = sg.drun(w, mode, cost)[0]
    ref149 = b149.run_job(("TP100", 1))[1][0]
    ok = dce.same_rows(base[("W1TAKE", 1)], ref149)
    refrow = b133.ref_row(dce.B149_OUT, "TP100")
    ok2, txt = b131.same_as(refrow, base[("W1TAKE", 1)])
    print("(0a) W1 TAKE vs batch 149 engine TP100 trade for trade: %s; vs batch 149 TP100 row %s: %s -> %s" % (
        "same" if ok else "FAILED CHECK", refrow, txt, "same" if ok2 else "FAILED CHECK"))
    ok_all = ok and ok2
    for w, mode, bn in DESK_BASES[1:]:
        okk = dce.same_rows(base[(bn, 1)], dce.run(w, mode, engine="b149"))
        print("(0b) %s vs batch 149 engine (%s, window settings) trade for trade: %d trades -> %s" % (
            bn, mode, len(base[(bn, 1)]), "same" if okk else "FAILED CHECK"))
        ok_all = ok_all and okk
    # (0c) composition: event days alone and other days alone = the base on those days
    for w, mode, bn in DESK_BASES:
        for lbl, keep in (("event days", anyf), ("other days", ~anyf)):
            sub = [D for D, k in zip(DAYS, keep) if k]
            sd = set(D["d"] for D in sub)
            rr, _ = sg.drun(w, mode, 1, None, sub)
            okk = dce.same_rows(rr, [r for r in base[(bn, 1)] if r[0] in sd])
            print("(0c) %s run on the %s alone (%d days) = base on those days, trade for trade: %d trades -> %s" % (
                bn, lbl, len(sub), len(rr), "same" if okk else "FAILED CHECK"))
            ok_all = ok_all and okk
    # (0d) E3 neutral: no blocked minute = base
    zero = flags_for(dates, {})
    for w, mode, bn in DESK_BASES:
        rr, ref = sg.drun(w, mode, 1, zero)
        okk = dce.same_rows(rr, base[(bn, 1)]) and not ref
        print("(0d) %s with the block switch on and no blocked minute = base: %s" % (bn, "same" if okk else
                                                                                    "FAILED CHECK"))
        ok_all = ok_all and okk
    if not ok_all:
        print("FAILED CHECK. STOP: nothing else reported.")
        return
    print()
    bd = {k: b108.daily(v, dates) for k, v in base.items()}
    print("(B) BASES (1c; 2c beside)")
    for _w, _m, bn in DESK_BASES:
        rows, d = base[(bn, 1)], bd[(bn, 1)]
        print("   %-9s n %6d $%+9.0f $/day %+6.2f maxDD %7.0f | dev %+8.0f check %+8.0f hold %+8.0f | 2c $%+9.0f | %s"
              % (bn, len(rows), d.sum(), d.mean(), b108d.maxdd([r[3] for r in rows]), d[pm[0]].sum(),
                 d[pm[1]].sum(), d[pm[2]].sum(), bd[(bn, 2)].sum(),
                 " ".join("%s %+.0f" % (ty, d[tm[ty]].sum()) for ty in TYPES)))
    print()
    sys.stdout.flush()
    part = {"E2": {}, "E3": {}}

    print("(E2) TRADE ONLY ON / SKIP ANY-EVENT DAYS (diff = variant minus base, daily, every trade day; 1c judged)")
    for _w, _m, bn in DESK_BASES:
        J = e2_trial(bn, dates, bd[(bn, 1)], anyf, pm)
        e2_print(bn, J, dates, bd[(bn, 1)], anyf, pm, tm, bd[(bn, 2)])
        for V in ("ONLY", "SKIP"):
            part["E2"]["E2-%s-%s" % (bn, V)] = J[V]
    print()
    print("(E2i) INFORMATION: event-day vs other-day mean daily desk $ (1c)")
    for _w, _m, bn in DESK_BASES:
        e2_info(bn, dates, bd[(bn, 1)], ev)
    print()
    sys.stdout.flush()

    # E3
    var = {}
    for w, mode, bn in DESK_BASES:
        r1, ref = sg.drun(w, mode, 1, blk)
        r2, _ = sg.drun(w, mode, 2, blk)
        var[bn] = (r1, r2, ref)
    fdays = [D for D, f in zip(DAYS, fomcf) if f]
    DK.update(fomc_days=fdays, dates=dates, b108=b108, ctrl_starts={})
    fidx = np.where(fomcf)[0]
    for _w, _m, bn in DESK_BASES:
        rng = np.random.default_rng(SEED)
        DK["ctrl_starts"][bn] = rng.integers(G0, G1 - 8 + 2, size=(NCTRL, len(fdays)))
    tasks = [(w, mode, bn, r) for w, mode, bn in DESK_BASES for r in range(NCTRL)]
    t0 = time.time()
    ctrl = defaultdict(dict)
    with mp.get_context("fork").Pool(PROCS) as pool:
        for (w, mode, bn, r), dd in pool.imap_unordered(e3ctrl, tasks, chunksize=4):
            full = bd[(bn, 1)].copy()
            full[fidx] = dd[fidx]
            ctrl[bn][r] = full
    print("(E3) FOMC 13:58..14:05 NO NEW ENTRIES (random-window controls: %d engine runs on the %d FOMC days in %.0f s)"
          % (len(tasks), len(fdays), time.time() - t0))
    for _w, _m, bn in DESK_BASES:
        r1, r2, ref = var[bn]
        vd, v2 = b108.daily(r1, dates), b108.daily(r2, dates)
        b1 = bd[(bn, 1)]
        C = np.array([ctrl[bn][r] for r in range(NCTRL)])
        J = sg.judge(dates, vd, b1, C[:, pm[2]].mean(axis=1), C.mean(axis=1))
        df = vd - b1
        J.update(trades=len(r1), trades_base=len(base[(bn, 1)]), refused=int(sum(ref.values())),
                 total=float(vd.sum()), total_base=float(b1.sum()), total_2c=float(v2.sum()),
                 total_2c_base=float(bd[(bn, 2)].sum()), maxdd=b108d.maxdd([r[3] for r in r1]),
                 maxdd_base=b108d.maxdd([r[3] for r in base[(bn, 1)]]),
                 fomc_diff_mean=float(df[fomcf].mean()), fomc_diff_t=tstat(df[fomcf]),
                 n_changed=int((np.abs(df) > 1e-9).sum()))
        J["csv"] = write_csv("E3-%s_vs_%s" % (bn, bn), dates, df)
        part["E3"]["E3-" + bn] = J
        print("-- E3-%s %s%s" % (bn, J["verdict"], "" if not J["fails"] else ": " + "; ".join(J["fails"])))
        print("   n %d (base %d) $%+.0f (base %+.0f) maxDD %.0f (base %.0f) | 2c $%+.0f (base %+.0f) | entries refused "
              "%d; days changed %d of %d FOMC days" % (len(r1), len(base[(bn, 1)]), vd.sum(), b1.sum(), J["maxdd"],
                                                     J["maxdd_base"], v2.sum(), bd[(bn, 2)].sum(), J["refused"],
                                                     J["n_changed"], fomcf.sum()))
        print("   diff/day dev %+.3f check %+.3f hold %+.3f | all %s | boot t %+.2f | on FOMC days only: mean %+.2f t "
              "%+.2f" % (J["dev"], J["check"], J["hold"], sg.desc(df), J["boot_t"], J["fomc_diff_mean"],
                         J["fomc_diff_t"]))
        print("   random-window control (200): hold mean/day variant %+.3f vs control mean %+.3f, p95 %+.3f -> "
              "percentile %.1f; full-sample percentile %.1f" % (J["hold_mean"], J["ctrl_hold_mean"], J["ctrl_p95"],
                                                               J["ctrl_pct_hold"], J["ctrl_pct_full"]))
        sys.stdout.flush()
    json.dump(part, open(os.path.join(EVDIR, "desk_part.json"), "w"), indent=1, default=float)
    print("(done in %.0f s)" % (time.time() - t00))


# ---------------------------------------------------------------- EMA part (E2 EMA OWN)

def ema_part():
    import run_sea_gauge as sg
    import run_ema_chop_exit as ecx
    b, dix = ecx.b, ecx.dix
    t00 = time.time()
    days = b._cached_load()
    srt = sorted(days)
    dates = [d for d in srt if sg.START <= d <= sg.END and sg.full_session(days, d, dix)]
    print("Event days, EMA cards (window 6): E2 on EMA OWN. Prereg research/event_days_prereg.md (%s). Trade days %d "
          "(%s..%s); batch 148 had %d (%s). 2 cents a share a side judged (batch 148's). Seed %d." % (
              PREREG, len(dates), dates[0], dates[-1], ecx.NDAYS148, "SAME" if len(dates) == ecx.NDAYS148 else
              "DIFFERENT", SEED))
    if len(dates) != ecx.NDAYS148:
        print("FAILED CHECK: trade-day count differs from batch 148. STOP.")
        return
    S5, S15, S60 = b.new_series()
    for d in srt:
        for S in (S5, S15, S60):
            S.add(d, days[d])
    prev = {}
    for i, d in enumerate(srt):
        p = srt[i - 1] if i else None
        prev[d] = (max(x["h"] for x in days[p]), min(x["l"] for x in days[p])) if p else (None, None)
    b.G.update(days=days, dates=dates, srt=srt, S=(S5, S15, S60), prev=prev)
    ctx = mp.get_context("fork")
    chunks = [dates[i::PROCS * 4] for i in range(PROCS * 4)]
    EVd = {}
    with ctx.Pool(PROCS) as pool:
        for part_ in pool.imap_unordered(b.events_job, chunks):
            EVd.update(part_)
    b.G["EV"] = {c: {d: EVd[d][c] for d in dates} for c in ecx.CARDS}
    with ctx.Pool(PROCS) as pool:
        R = dict(pool.imap_unordered(ecx.job148, [(c, "OWN", 0.02) for c in ecx.CARDS]))
    ref = defaultdict(list)
    dset = set(str(d) for d in dates)
    for r in csv.DictReader(open(os.path.join(REPO, "trader", "research", "batch148_trades.csv"))):
        if r["date"] in dset and r["mode"] == "OWN":
            ref[r["card"]].append((r["date"], r["time"], r["direction"], r["entry"], r["exit"], r["pnl_2c"],
                                   r["reason"]))
    bad = 0
    print("(0) Reproduction vs trader/research/batch148_trades.csv (OWN, 2c):")
    for c in ecx.CARDS:
        mine = []
        for d in dates:
            for r in R[(c, "OWN", 0.02)][d]:
                mine.append((str(r[0]), ecx.hm(r[12]), "long" if r[2] > 0 else "short", "%.4f" % r[5],
                             "%.4f" % r[8], "%.2f" % r[3], r[4]))
        okk = len(mine) == len(ref[c]) and sorted(mine) == sorted(ref[c]) and abs(
            sum(float(x[5]) for x in mine) - sum(float(x[5]) for x in ref[c])) < 0.005
        bad += 0 if okk else 1
        print("   %-6s %d trades %s" % (c, len(mine), "MATCH" if okk else "MISMATCH"))
    if bad:
        print("FAILED CHECK. STOP: nothing else reported.")
        return
    ev = load_events()
    lab = labels()
    base = sum(np.array([sum(x[3] for x in R[(c, "OWN", 0.02)][d]) for d in dates]) for c in ecx.CARDS)
    anyf = np.array([ev[d]["ANY"] for d in dates], bool)
    tm = {ty: np.array([lab.get(d) == ty for d in dates]) for ty in TYPES}
    pm = [pmask(dates, i) for i in range(3)]
    print("(B) EMA OWN (8-card sum, 2c): $%+.0f $/day %+.2f maxDD %.0f | dev %+.0f check %+.0f hold %+.0f | %s; "
          "ANY-event days %d" % (base.sum(), base.mean(), b.maxdd_arr(base), base[pm[0]].sum(), base[pm[1]].sum(),
                                 base[pm[2]].sum(), " ".join("%s %+.0f" % (ty, base[tm[ty]].sum()) for ty in TYPES),
                                 anyf.sum()))
    print()
    J = e2_trial("EMAOWN", dates, base, anyf, pm)
    e2_print("EMAOWN", J, dates, base, anyf, pm, tm)
    print()
    print("(E2i) INFORMATION: event-day vs other-day mean daily $ (2c)")
    e2_info("EMAOWN", dates, base, ev)
    part = {"E2": {"E2-EMAOWN-%s" % V: J[V] for V in ("ONLY", "SKIP")}}
    json.dump(part, open(os.path.join(EVDIR, "ema_part.json"), "w"), indent=1, default=float)
    print("(done in %.0f s)" % (time.time() - t00))


# ---------------------------------------------------------------- summary and ledger

def all_trials():
    e1p = json.load(open(os.path.join(EVDIR, "e1_part.json")))
    dk = json.load(open(os.path.join(EVDIR, "desk_part.json")))
    em = json.load(open(os.path.join(EVDIR, "ema_part.json")))
    T = dict(e1p)
    T.update(dk["E2"])
    T.update(em["E2"])
    T.update(dk["E3"])
    return T


def summary():
    T = all_trials()
    led = {}
    for line in open(os.path.join(REPO, "trader", "research", "trial_ledger.jsonl")):
        r = json.loads(line)
        if r["kind"] == "result" and r["trial_id"].startswith("event-days:"):
            led[r["trial_id"]] = r
    print("EVENT DAYS SUMMARY (prereg research/event_days_prereg.md, %s). Verdicts by the pre-registered rules; DSR = "
          "the ledger's at the N of the result (blank before the ledger step)." % PREREG)
    print()
    print("E1 day type (sessions 2016-04-01..2026-12-10; P(TREND) / P(CHOP) on event days vs other days)")
    for k in EV4:
        j = T["E1-" + k]
        r = led.get("event-days:E1-" + k)
        print("   E1-%-5s %s n %3d | TREND %.3f vs %.3f (dev %+.3f check %+.3f hold %+.3f) p %.4f | CHOP %.3f vs %.3f "
              "p2 %.4f%s%s" % (k, j["verdict"], j["n_ev"], j["pT_ev"], j["pT_non"],
                               *[p["pT_ev"] - p["pT_non"] for p in j["periods"]], j["p"], j["pC_ev"], j["pC_non"],
                               j["p_chop_two_sided"], "" if not j["fails"] else " (" + "; ".join(j["fails"]) + ")",
                               "" if not r else " DSR %.3f" % r["deflated"]["dsr"]))
    print()
    print("E2 / E3 dollars (diff = variant minus base per day; desk 1c, EMA 2c)")
    print("   %-20s %-4s %8s %8s %8s %8s %6s %6s %8s %8s %8s %6s" % (
        "trial", "verd", "dev", "check", "hold", "all", "t", "bootT", "holdMean", "ctrlP95", "totDiff", "DSR"))
    for k in sorted(x for x in T if not x.startswith("E1")):
        j = T[k]
        r = led.get("event-days:" + k)
        print("   %-20s %-4s %+8.3f %+8.3f %+8.3f %+8.3f %+6.2f %+6.2f %+8.2f %+8.2f %+8.0f %6s%s" % (
            k, j["verdict"], j["dev"], j["check"], j["hold"], j["all"], j["t"], j["boot_t"], j["hold_mean"],
            j["ctrl_p95"], j["total_diff"], "" if not r else "%.3f" % r["deflated"]["dsr"],
            "" if not j["fails"] else "  (" + "; ".join(j["fails"]) + ")"))
    out = {k: {kk: vv for kk, vv in v.items() if kk not in ("periods",)} for k, v in T.items()}
    for k in out:
        if "periods" in T[k]:
            out[k]["periods"] = T[k]["periods"]
    json.dump(out, open(os.path.join(EVDIR, "verdicts.json"), "w"), indent=1, default=float)
    n_pass = sum(1 for v in T.values() if v["verdict"] == "PASS")
    print()
    print("%d of %d trials PASS. Research only. Windows 1-3 stay frozen; a PASS is only a candidate for a shadow card "
          "Jose and Major decide (Major first). Nothing is approved." % (n_pass, len(T)))


def ledger():
    import trial_ledger as tl
    T = all_trials()
    for k in ([("E1-" + x) for x in EV4] + sorted(x for x in T if x.startswith("E2")) +
              sorted(x for x in T if x.startswith("E3"))):
        j = T[k]
        p = os.path.join(REPO, j["csv"])
        dates, vals = [], []
        for r in csv.DictReader(open(p)):
            dates.append(r["date"])
            vals.append(float(r["score"] if "score" in r else r["pnl"]))
        if k.startswith("E1"):
            note = ("E1 series = per-session score (f - fbar)(T - Tbar)/(fbar(1 - fbar)), mean = P(TREND|event) - "
                    "P(TREND|other), NOT dollars; S %+.4f, permutation p %.4f" % (j["S"], j["p"]))
        elif k.startswith("E2-EMA"):
            note = "daily diff vs EMAOWN at 2c"
        else:
            note = "daily diff vs %s at 1c" % k.split("-")[1]
        note += "; " + ("fails: " + "; ".join(j["fails"]) if j["fails"] else "passes all pre-registered conditions")
        note += " (trader/research/event_days_out.txt)"
        try:
            tl.result("event-days:" + k, vals, j["verdict"], dates, note)
            print("recorded event-days:%s %s" % (k, j["verdict"]))
        except SystemExit as e:
            print("NOT recorded event-days:%s: %s" % (k, e))


if __name__ == "__main__":
    sm = os.environ.get("EV_SMOKE")
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "fetch":
        fetch()
    elif cmd == "desk" and sm == "desk":
        desk_part(smoke=True)
    elif sm:
        raise SystemExit("smoke modes: EV_SMOKE=desk ... desk")
    elif cmd == "e1":
        e1()
    elif cmd == "desk":
        desk_part()
    elif cmd == "ema":
        ema_part()
    elif cmd == "summary":
        summary()
    elif cmd == "ledger":
        ledger()
    else:
        raise SystemExit(__doc__)
