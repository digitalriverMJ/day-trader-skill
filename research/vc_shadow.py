"""Lag-1 vol-control close-flow SHADOW (strategy S28-1, lag 1). Jose, 9 Dec 2026: "yes start the lag 1 shadow".
SHADOW ONLY: it places no orders and changes no card or rule. Not a card, not approved.
History: batch 76 (lag 2, QQQ) D2 near miss; batch 78 (lag 1 on IWM and DIA) PARTLY: it works from 2023 on
and loses in 2016-2022, so only a forward record can settle it. This file keeps that record.

Rule (exactly as in run_batch78.py, nothing tuned):
  Exposure X(s) from SPY daily adjusted closes: for L in {21, 63}, sigma_L = standard deviation of the last L
  daily log returns through day s x sqrt(252); X_L = min(1.25, 0.10 / sigma_L); X(s) = the average of the two.
  Flow on trade day t: F(t) = X(t-1) - X(t-2), from closes through t-1 only (known before the open).
  Signal: |F(t)| at or above the 80th percentile of |F| on all earlier days (expanding, at least 250 values).
  Shadow trade (QQQ): at the open of the 15:30 minute buy if F > 0, sell short if F < 0; out at the close of
  the 15:59 minute. No stop, no target. Early-close days skipped. Costs $0.0035 a share + 1 cent each side
  (also shown at 2 cents). Sizes shown: per share, 74 shares, and 1x a $100,000 account.

  python3 vc_shadow.py signal [YYYY-MM-DD]   before 15:30 New York: the day's signal, one record
  python3 vc_shadow.py eod [YYYY-MM-DD]      after 16:05 New York: the shadow result (Yahoo 1-minute bars)
  python3 vc_shadow.py status                every record so far and the running total

SPY history: RESEARCH_DATA/yahoo/SPY.json when present (the file the backtests used), with later days added
from Yahoo's daily chart; without the file, Yahoo's full daily history. Log: trader/desk/vc_shadow.jsonl
(gitignored, numbers stay out of git).
"""
import datetime
import json
import math
import os
import sys
import zoneinfo

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(REPO, "trader-desk"))
import desk_core as core  # noqa: E402
import desk_data as dd  # noqa: E402

NY = zoneinfo.ZoneInfo("America/New_York")
LOG = os.path.join(REPO, "trader", "desk", "vc_shadow.jsonl")
ROOT = os.environ.get("RESEARCH_DATA", "")
LAG, PCT, MIN_HIST, SHARES, EQUITY = 1, 0.8, 250, 74, 100000.0
COMM, MIN_COMM = 0.0035, 0.35


def now_ny():
    return datetime.datetime.now(NY)


def records():
    if not os.path.exists(LOG):
        return []
    with open(LOG) as f:
        return [json.loads(x) for x in f if x.strip()]


def append(rec):
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    rec["logged_at"] = now_ny().strftime("%Y-%m-%d %H:%M:%S NY")
    with open(LOG, "a") as f:
        f.write(json.dumps(rec) + "\n")


def yahoo_daily(rng):
    doc = None
    last = None
    for host in ("query2", "query1"):
        try:
            # "range=max" silently returns monthly bars, so the full history asks by dates instead
            q = ("period1=0&period2=%d" % int(now_ny().timestamp())) if rng == "max" else "range=" + rng
            doc = dd._get("https://%s.finance.yahoo.com/v8/finance/chart/SPY?%s&interval=1d&events=div"
                          % (host, q), {"User-Agent": dd.UA, "Accept": "application/json"})
            break
        except core.DeskError as e:
            last = e
    if doc is None:
        raise last
    r = doc["chart"]["result"][0]
    adj = r["indicators"]["adjclose"][0]["adjclose"]
    out = {}
    for t, a in zip(r["timestamp"], adj):
        if a is not None:
            out[datetime.datetime.fromtimestamp(t, NY).date().isoformat()] = float(a)
    return out


def prev_session(day):
    d = day - datetime.timedelta(days=1)
    while core.session(d) is None:
        d -= datetime.timedelta(days=1)
    return d


def spy_returns(day):
    """Daily log returns of SPY adjusted closes for sessions before `day`, and where they came from."""
    path = os.path.join(ROOT, "yahoo", "SPY.json") if ROOT else ""
    if path and os.path.exists(path):
        raw = json.load(open(path))
        ds = sorted(raw)
        lr = {ds[i]: math.log(raw[ds[i]][4] / raw[ds[i - 1]][4]) for i in range(1, len(ds))}
        fresh = yahoo_daily("3mo")
        fd = sorted(fresh)
        diffs = []
        for i in range(1, len(fd)):
            r = math.log(fresh[fd[i]] / fresh[fd[i - 1]])
            if fd[i] in lr:
                diffs.append(abs(lr[fd[i]] - r))
            elif fd[i] > ds[-1]:
                lr[fd[i]] = r
        src = "SPY.json to %s + Yahoo daily after (overlap max return gap %.6f)" % (ds[-1], max(diffs or [0]))
    else:
        fresh = yahoo_daily("max")
        fd = sorted(fresh)
        lr = {fd[i]: math.log(fresh[fd[i]] / fresh[fd[i - 1]]) for i in range(1, len(fd))}
        src = "Yahoo daily full history (SPY.json not found)"
    iso = day.isoformat()
    return {d: v for d, v in lr.items() if d < iso}, src


def signal_for(day):
    lr, src = spy_returns(day)
    days = sorted(lr)
    need = prev_session(day).isoformat()
    if not days or days[-1] != need:
        raise core.DeskError("SPY close for %s is not in the data yet (latest %s)" % (need, days[-1] if days else "none"))
    r = [lr[d] for d in days]
    X = [None] * len(days)
    for i in range(64, len(days)):
        xs = []
        for L in (21, 63):
            w = r[i - L + 1:i + 1]
            m = sum(w) / L
            sd = math.sqrt(sum((v - m) ** 2 for v in w) / (L - 1)) * math.sqrt(252)
            xs.append(min(1.25, 0.10 / sd) if sd > 0 else 1.25)
        X[i] = sum(xs) / 2
    # trade days are the next session after each data day; F(t) = X(t-1) - X(t-2)
    hist = []
    for i in range(1, len(days)):
        if X[i] is None or X[i - 1] is None:
            continue
        hist.append(abs(X[i] - X[i - 1]))
    F = X[-1] - X[-2]
    prior = sorted(hist[:-1])
    if len(prior) < MIN_HIST:
        raise core.DeskError("fewer than %d earlier flow values" % MIN_HIST)
    thr = prior[int(PCT * (len(prior) - 1))]
    sig = abs(F) >= thr
    return {"date": day.isoformat(), "kind": "signal", "F": round(F, 6), "threshold": round(thr, 6),
            "signal": sig, "side": ("long" if F > 0 else "short") if sig else None,
            "X_prev": round(X[-1], 4), "spy_last_close": days[-1], "source": src}


def cmd_signal(day):
    sess = core.session(day)
    if sess is None:
        print("%s: market closed, no shadow" % day)
        return
    if day.isoformat() in core.NYSE_EARLY_CLOSE:
        print("%s: early close, skipped by the rule" % day)
        return
    for r in records():
        if r["date"] == day.isoformat() and r["kind"] == "signal":
            print("already logged: " + line_signal(r))
            return r
    rec = signal_for(day)
    append(rec)
    print(line_signal(rec))
    return rec


def line_signal(r):
    if r["signal"]:
        return ("%s: SIGNAL, shadow %s QQQ at the 15:30 open, out at the 15:59 close (flow %+.5f, bar %.5f). "
                "Shadow, not a trade." % (r["date"], r["side"].upper(), r["F"], r["threshold"]))
    return "%s: no signal (flow %+.5f, needs %.5f either way)" % (r["date"], r["F"], r["threshold"])


def costs(px, shares, slip):
    return 2 * max(MIN_COMM, COMM * shares) + 2 * slip * shares


def cmd_eod(day):
    recs = records()
    if any(r["date"] == day.isoformat() and r["kind"] == "eod" for r in recs):
        r = [x for x in recs if x["date"] == day.isoformat() and x["kind"] == "eod"][-1]
        print("already logged: " + line_eod(r))
        return
    sig = [r for r in recs if r["date"] == day.isoformat() and r["kind"] == "signal"]
    s = sig[-1] if sig else cmd_signal(day)
    if s is None:
        return
    if not s["signal"]:
        rec = {"date": day.isoformat(), "kind": "eod", "result": "no signal"}
        append(rec)
        print(line_eod(rec))
        return
    bars = dd.yahoo_bars("QQQ", days=5, seconds=60)
    at = {}
    for b in bars:
        t = datetime.datetime.fromtimestamp(b["t"], NY)
        if t.date() == day:
            at[t.strftime("%H:%M")] = b
    if "15:30" not in at or "15:59" not in at:
        raise core.DeskError("Yahoo has no 15:30 or 15:59 QQQ minute for %s yet" % day)
    e, x = at["15:30"]["o"], at["15:59"]["c"]
    side = 1 if s["side"] == "long" else -1
    gross = side * (x - e)
    sh1x = EQUITY / e
    rec = {"date": day.isoformat(), "kind": "eod", "result": "traded", "side": s["side"], "entry": e, "exit": x,
           "gross_per_share": round(gross, 4),
           "net_74_1c": round(gross * SHARES - costs(e, SHARES, 0.01), 2),
           "net_74_2c": round(gross * SHARES - costs(e, SHARES, 0.02), 2),
           "net_1x_pct_1c": round(100 * (gross * sh1x - costs(e, sh1x, 0.01)) / EQUITY, 4),
           "bars": "Yahoo 1-minute"}
    append(rec)
    print(line_eod(rec))


def line_eod(r):
    if r["result"] != "traded":
        return "%s: no signal, no shadow trade" % r["date"]
    return ("%s: shadow %s QQQ %.2f at 15:30 -> %.2f at 15:59: %+.2f a share; 74 shares %+.2f dollars after costs "
            "(%+.2f at 2 c); 1x account %+.3f%%. Shadow, not a trade."
            % (r["date"], r["side"], r["entry"], r["exit"], r["gross_per_share"], r["net_74_1c"], r["net_74_2c"],
               r["net_1x_pct_1c"]))


def cmd_status():
    recs = records()
    eods = [r for r in recs if r["kind"] == "eod"]
    tr = [r for r in eods if r["result"] == "traded"]
    for r in eods:
        print(line_eod(r))
    if not eods:
        print("no days recorded yet")
    w = sum(1 for r in tr if r["net_74_1c"] > 0)
    print("days recorded %d | shadow trades %d (%d won, %d lost) | 74 shares total %+.2f dollars | 1x total %+.3f%%"
          % (len(eods), len(tr), w, len(tr) - w, sum(r["net_74_1c"] for r in tr),
             sum(r["net_1x_pct_1c"] for r in tr)))


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ("signal", "eod", "status"):
        print(__doc__)
        sys.exit(2)
    day = datetime.date.fromisoformat(sys.argv[2]) if len(sys.argv) > 2 else now_ny().date()
    try:
        {"signal": lambda: cmd_signal(day), "eod": lambda: cmd_eod(day), "status": cmd_status}[sys.argv[1]]()
    except core.DeskError as e:
        print("vc shadow: " + str(e))
        sys.exit(1)


if __name__ == "__main__":
    main()
