#!/usr/bin/env python3
"""The learning loop: every evening, score what the desk predicted against what happened.
Approved by Jose on 3 Dec 2026. Shadow only: it reads the journals and writes its own files;
it never changes a card, a rule, a flag or an order. (Design borrowed, as an idea, from the
jory97/day-trader-agent fork: log a forecast BEFORE the outcome, score it after, keep a record.)

What it scores:
1. Each card's shadow results against its BACKTEST (learn_baselines.json):
   - is the live average per trade drifting below the backtest's? (z-score, after 20 trades)
   - is the win rate drifting? (binomial z-score)
   - the same on the last 20 trades only, to catch a recent slide
   Cards with no baseline are compared with zero (break-even after costs).
2. Conditions that keep losing (an idea from the MyDadTheFixItMan fork): any card + market mood or
   card + hour with 20+ shadow trades in the last 60 trading days averaging -0.3R or worse.
   Suggestion only: Jose and Major decide; nothing is blocked here.
3. The Time Machine's odds (trader/timemachine.json): `desk.py learn forecast` logs the odds BEFORE
   the trade's entry time. Logged later = "late", kept but never counted. After the close the robot
   checks what happened (target first, stop first, or neither) and keeps the Brier score (0 = perfect,
   lower is better) and a calibration table (said 40% -> happened how often?), plus the same score for
   a know-nothing forecast, so we can see whether the odds beat a guess.

Files (all under trader/desk/learn/, never in git):
  forecasts.jsonl   forecast and forecast_score records (append-only)
  record.json       the latest running record per card and for the forecasts
Reports: trader/desk/reports/learn-DATE.md
"""

import datetime
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import desk_core as core  # noqa: E402
import desk_journal as journal  # noqa: E402
import desk_score as score  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
BASELINES = os.path.join(HERE, "learn_baselines.json")
LEARN_DIR = os.path.join("trader", "desk", "learn")
FORECASTS = os.path.join(LEARN_DIR, "forecasts.jsonl")
RECORD = os.path.join(LEARN_DIR, "record.json")
REPORTS = os.path.join("trader", "desk", "reports")
TM_FILE = os.path.join("trader", "timemachine.json")

MIN_TRADES = 20          # no drift verdict before this many shadow trades
Z_FLAG = -2.0            # flag when the live result is this many standard errors below the backtest
BAD_BUCKET_R = -0.3      # a condition averaging this or worse ...
BAD_BUCKET_N = 20        # ... over at least this many trades ...
BUCKET_DAYS = 60         # ... in the last 60 trading days


# ---------------------------------------------------------------- small maths

def mean_sd(xs):
    n = len(xs)
    if n == 0:
        return 0.0, 0.0
    m = sum(xs) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1)) if n > 1 else 0.0
    return m, sd


def z_mean(xs, base_mean, base_sd):
    """How many standard errors the live mean sits from the backtest mean (sd from the backtest)."""
    if len(xs) < 2 or not base_sd:
        return None
    return (sum(xs) / len(xs) - base_mean) / (base_sd / math.sqrt(len(xs)))


def z_win(wins, n, base_p):
    if n < 1 or base_p is None or base_p <= 0 or base_p >= 1:
        return None
    return (wins / float(n) - base_p) / math.sqrt(base_p * (1 - base_p) / n)


# ---------------------------------------------------------------- reading what the desk did

def load_baselines(path=BASELINES):
    doc = core.read_json(path, {}) or {}
    return doc.get("cards", {})


def stock_trades(path=journal.JOURNAL, source="live"):
    """[(date, card, r, regime, hour)] from the stock desk's scored shadow picks."""
    picks = {p["id"]: p for p in journal.records(path, "pick")}
    out = []
    for o in journal.records(path, "outcome"):
        p = picks.get(o["id"])
        if not p or o.get("r") is None or (source and p.get("source", "live") != source):
            continue
        out.append({"date": o["date"], "card": o["card"], "x": float(o["r"]), "unit": "R",
                    "regime": p.get("regime") or "unknown", "hour": (p.get("time") or "??")[:2] + ":00"})
    return out


def index_trades(path):
    """[(date, card, ret)] from the index book's shadow journal (one row per trade)."""
    out = []
    for r in core.read_jsonl(path):
        if r.get("kind") != "index_day":
            continue
        for t in r.get("trades") or []:
            if t.get("ret") is not None:
                out.append({"date": r["date"], "card": r["card"], "x": float(t["ret"]), "unit": "ret",
                            "regime": "index", "hour": (t.get("entry_time") or "??")[:2] + ":00"})
    return out


# ---------------------------------------------------------------- 1 and 2: cards against their backtest

def card_record(rows, base):
    xs = [r["x"] for r in sorted(rows, key=lambda r: r["date"])]
    n = len(xs)
    wins = sum(1 for x in xs if x > 0)
    m, sd = mean_sd(xs)
    rec = {"trades": n, "days": len({r["date"] for r in rows}), "win_rate": round(wins / float(n), 3) if n else None,
           "avg": round(m, 5), "unit": rows[0]["unit"] if rows else None, "baseline": None,
           "z_avg": None, "z_win": None, "z_last20": None, "verdict": "too early (%d of %d trades)" % (n, MIN_TRADES)}
    if base:
        rec["baseline"] = {k: base.get(k) for k in ("avg", "sd", "win_rate", "trades", "period", "source")}
        bm, bsd, bp = base.get("avg", 0.0), base.get("sd"), base.get("win_rate")
    else:
        bm, bsd, bp = 0.0, (sd or None), None
    if n >= MIN_TRADES:
        za, zw, zl = z_mean(xs, bm, bsd), z_win(wins, n, bp), z_mean(xs[-20:], bm, bsd)
        rec.update({"z_avg": round(za, 2) if za is not None else None,
                    "z_win": round(zw, 2) if zw is not None else None,
                    "z_last20": round(zl, 2) if zl is not None else None})
        worst = min(z for z in (za, zw, zl) if z is not None) if any(z is not None for z in (za, zw, zl)) else None
        against = "its backtest" if base else "break-even"
        if worst is not None and worst <= Z_FLAG:
            rec["verdict"] = "DRIFT: running below %s (z %.1f). Jose and Major review; the card is not changed." % (
                against, worst)
        elif za is not None and za >= -Z_FLAG:
            rec["verdict"] = "running above %s (z %+.1f): luck is possible, keep watching" % (against, za)
        else:
            rec["verdict"] = "in line with %s" % against
    return rec


def bad_conditions(rows, days_window=BUCKET_DAYS):
    """Card + mood and card + hour buckets that keep losing (R units only)."""
    rs = [r for r in rows if r["unit"] == "R"]
    dates = sorted({r["date"] for r in rs})[-days_window:]
    keep = set(dates)
    rs = [r for r in rs if r["date"] in keep]
    out = []
    for field in ("regime", "hour"):
        b = {}
        for r in rs:
            b.setdefault((r["card"], r[field]), []).append(r["x"])
        for (card, val), xs in sorted(b.items()):
            if len(xs) >= BAD_BUCKET_N and sum(xs) / len(xs) <= BAD_BUCKET_R:
                out.append({"card": card, "condition": "%s = %s" % ("mood" if field == "regime" else "hour", val),
                            "trades": len(xs), "avg_r": round(sum(xs) / len(xs), 3)})
    return out


# ---------------------------------------------------------------- 3: the Time Machine's odds

def _entry_ts(plan):
    day = core.parse_date(plan["date"])
    k = plan.get("entry_bar")
    if k is not None:
        return core.ts_at(day, "09:30") + 300 * (int(k) + 1)
    t = str(plan.get("entry_time") or "").strip().upper()
    hh, mm = [int(x) for x in t.replace("AM", "").replace("PM", "").strip().split(":")]
    if t.endswith("PM") and hh != 12:
        hh += 12
    return core.ts_at(day, "%02d:%02d" % (hh, mm))


def forecast_id(plan):
    return "f-%s-%s-%s-%s" % (plan["date"], plan["symbol"], plan.get("entry_bar"), plan.get("entry"))


def log_forecast(tm_path=TM_FILE, path=FORECASTS, now=None):
    """Log the Time Machine's odds from tm_path. On time only if logged before the entry time."""
    doc = core.read_json(tm_path, None)
    if not doc or "plan" not in doc or "mc" not in doc:
        raise core.DeskError("no Time Machine result in %s: run timemachine.py run --write first" % tm_path)
    plan, mc = doc["plan"], doc["mc"]
    fid = forecast_id(plan)
    if any(r.get("id") == fid and r.get("kind") == "forecast" for r in core.read_jsonl(path)):
        return None
    now = now or core.now_ny()                      # naive New York time
    now_ts = core.ts_at(now.date(), now.strftime("%H:%M")) + now.second
    on_time = now_ts < _entry_ts(plan)
    rec = {"kind": "forecast", "id": fid, "date": plan["date"], "symbol": plan["symbol"],
           "side": plan.get("side", "buy"), "entry": plan["entry"], "stop": plan["stop"], "target": plan["target"],
           "entry_bar": plan.get("entry_bar"), "entry_time": plan.get("entry_time"), "until": mc.get("until") or "16:00",
           "p_target": mc["p_target"], "p_stop": mc["p_stop"], "p_neither": mc["p_neither"],
           "logged_at": journal.stamp(now), "on_time": on_time}
    core.append_jsonl(path, rec)
    return rec


def outcome_of(fc, day_bars):
    """target / stop / neither, the Time Machine's own definition, from the bars after the entry bar."""
    side = 1 if str(fc.get("side", "buy")).lower() in ("buy", "long") else -1
    e, s, t = float(fc["entry"]), float(fc["stop"]), float(fc["target"])
    pick = {"entry": side * e, "stop": side * s, "target": side * t, "signal_ts": _entry_ts(fc),
            "time_exit": fc.get("until") or "16:00"}
    flipped = [{"t": b["t"], "o": side * b["o"], "c": side * b["c"],
                "h": side * (b["h"] if side > 0 else b["l"]), "l": side * (b["l"] if side > 0 else b["h"])}
               for b in day_bars]
    res = score.simulate(pick, flipped, {"slippage_cents": 0, "commission_per_share": 0})
    if res["result"] in ("no_data", "bad_plan"):
        return None
    return {"target": "target", "stop": "stop"}.get(res["result"], "neither")


def brier(p, outcome):
    o = {"target": 0.0, "stop": 0.0, "neither": 0.0}
    o[outcome] = 1.0
    return sum((p[k] - o[k]) ** 2 for k in o)


def score_forecasts(day, bars_by_symbol, path=FORECASTS, now=None):
    iso = day.isoformat()
    recs = core.read_jsonl(path)
    done = {r["id"] for r in recs if r.get("kind") == "forecast_score"}
    out = []
    for fc in recs:
        if fc.get("kind") != "forecast" or fc["date"] != iso or fc["id"] in done:
            continue
        oc = outcome_of(fc, bars_by_symbol.get(fc["symbol"]) or [])
        if oc is None:
            continue
        p = {"target": fc["p_target"], "stop": fc["p_stop"], "neither": fc["p_neither"]}
        rec = {"kind": "forecast_score", "id": fc["id"], "date": iso, "symbol": fc["symbol"], "outcome": oc,
               "brier": round(brier(p, oc), 4), "on_time": fc["on_time"], "at": journal.stamp(now)}
        core.append_jsonl(path, rec)
        out.append(rec)
    return out


def forecast_record(path=FORECASTS):
    recs = core.read_jsonl(path)
    fcs = {r["id"]: r for r in recs if r.get("kind") == "forecast"}
    sc = [r for r in recs if r.get("kind") == "forecast_score"]
    good = [r for r in sc if r.get("on_time")]
    late = len(sc) - len(good)
    out = {"scored": len(good), "late_not_counted": late, "brier": None, "brier_guess": None, "calibration": []}
    if not good:
        return out
    freq = {k: sum(1 for r in good if r["outcome"] == k) / float(len(good)) for k in ("target", "stop", "neither")}
    out["brier"] = round(sum(r["brier"] for r in good) / len(good), 4)
    # the know-nothing forecast: always say the overall frequencies (uses hindsight, so it is a generous bar)
    out["brier_guess"] = round(sum(brier(freq, r["outcome"]) for r in good) / len(good), 4)
    buckets = {}
    for r in good:
        p = fcs[r["id"]]["p_target"]
        b = min(4, int(p * 5))
        buckets.setdefault(b, []).append((p, r["outcome"] == "target"))
    for b in sorted(buckets):
        v = buckets[b]
        out["calibration"].append({"said": "%d-%d%%" % (b * 20, b * 20 + 20), "n": len(v),
                                   "avg_said": round(sum(x[0] for x in v) / len(v), 3),
                                   "happened": round(sum(1 for x in v if x[1]) / float(len(v)), 3)})
    return out


# ---------------------------------------------------------------- the evening run

def run(day, stock_journal=journal.JOURNAL, index_journal=None, baselines_path=BASELINES,
        forecasts_path=FORECASTS, bars_by_symbol=None, record_path=RECORD, now=None):
    base = load_baselines(baselines_path)
    rows = stock_trades(stock_journal) + (index_trades(index_journal) if index_journal else [])
    rows = [r for r in rows if r["date"] <= day.isoformat()]
    cards = {}
    for r in rows:
        cards.setdefault(r["card"], []).append(r)
    for cid in base:
        cards.setdefault(cid, [])
    rec = {"date": day.isoformat(), "cards": {cid: card_record(rs, base.get(cid)) for cid, rs in sorted(cards.items())},
           "bad_conditions": bad_conditions(rows)}
    rec["forecast_scores_today"] = score_forecasts(day, bars_by_symbol or {}, forecasts_path, now)
    rec["forecasts"] = forecast_record(forecasts_path)
    core.write_json(record_path, rec)
    return rec


def report(rec):
    day = rec["date"]
    L = ["# Learning loop, %s" % day, "",
         "Shadow only. This report scores; it changes no card, rule or flag. Jose and Major decide.", "",
         "## Cards against their backtest", "",
         "| Card | Trades | Days | Win | Avg | Backtest avg | z avg | z win | z last 20 | Verdict |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for cid, c in rec["cards"].items():
        unit = c.get("unit") or ""
        fmt = (lambda v: "%+.3f%%" % (100 * v)) if unit == "ret" else (lambda v: "%+.3fR" % v)
        b = c.get("baseline") or {}
        if not unit and b:
            fmt = (lambda v: "%+.3f%%" % (100 * v)) if b.get("unit") == "ret" else fmt
        L.append("| %s | %d | %d | %s | %s | %s | %s | %s | %s | %s |" % (
            cid, c["trades"], c["days"], "%.0f%%" % (100 * c["win_rate"]) if c["win_rate"] is not None else "-",
            fmt(c["avg"]) if c["trades"] else "-", fmt(b["avg"]) if b.get("avg") is not None else "break-even",
            c["z_avg"] if c["z_avg"] is not None else "-", c["z_win"] if c["z_win"] is not None else "-",
            c["z_last20"] if c["z_last20"] is not None else "-", c["verdict"]))
    L += ["", "z = how far the live result sits from the backtest, in standard errors. Below %.0f flags DRIFT." % Z_FLAG, ""]
    L += ["## Conditions that keep losing (last %d trading days, %d+ trades, %.1fR or worse)" % (
        BUCKET_DAYS, BAD_BUCKET_N, BAD_BUCKET_R), ""]
    if rec["bad_conditions"]:
        for b in rec["bad_conditions"]:
            L.append("- %s, %s: %d trades, average %+.2fR (suggestion only)" % (b["card"], b["condition"], b["trades"], b["avg_r"]))
    else:
        L.append("- none")
    f = rec["forecasts"]
    L += ["", "## The Time Machine's odds", ""]
    if f["scored"]:
        L.append("- %d forecasts scored (%d logged late, not counted). Brier %.3f vs %.3f for a know-nothing guess "
                 "(lower is better)." % (f["scored"], f["late_not_counted"], f["brier"], f["brier_guess"]))
        L += ["", "| Said target first | Forecasts | Average said | Happened |", "|---|---|---|---|"]
        for c in f["calibration"]:
            L.append("| %s | %d | %.0f%% | %.0f%% |" % (c["said"], c["n"], 100 * c["avg_said"], 100 * c["happened"]))
    else:
        L.append("- no forecasts scored yet (%d late). Log one with `desk.py learn forecast` before the entry." % f["late_not_counted"])
    for s in rec.get("forecast_scores_today") or []:
        L.append("- today %s: %s (Brier %.3f%s)" % (s["symbol"], s["outcome"], s["brier"], "" if s["on_time"] else ", LATE"))
    text = "\n".join(L) + "\n"
    path = os.path.join(REPORTS, "learn-%s.md" % day)
    os.makedirs(REPORTS, exist_ok=True)
    with open(path, "w") as fh:
        fh.write(text)
    return path, text


def json_dumps(x):
    return json.dumps(x, indent=2, sort_keys=True, default=str)


def today():
    return datetime.date.today()
