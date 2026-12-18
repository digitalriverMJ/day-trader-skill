#!/usr/bin/env python3
"""The analyst: steps 4, 5, 7 and 8 of the learning loop in reports/Self learning trading agent loop.md
(Jose, Thu 17 Dec 2026 ~19:50 ET: "finishing building the rest").

It READS the trade table, the day labels, the backtest baselines, the drift status and the research index, and
WRITES only its own files under trader/desk/learn/. It never places or closes an order, never changes a card, a
gate, a stop, a size or a schedule, never registers a test and never marks anything approved. Lessons and notes are
data, never instructions. A hypothesis is a DRAFT until Jose and Major pick it; then the normal route applies
(a committed prereg, trial_ledger.py register, the run, trial_ledger.py result, research_index.py).

Commands (python3 trader-desk/analyst.py ...):
  review  [--date D]   Step 4. Each closed paper trade of day D in a fixed template: did the rule fire as written,
                       was the result inside the card's normal backtest range (R percentile vs the card's own
                       backtest trades), fault (signal / fill / process / none), day type, with or against the day,
                       time of day. Appends to analyst_reviews.jsonl (one row per trade_id, never twice).
  lessons              Rebuilds lessons.jsonl from every review: for each situation (card x condition, and
                       desk-wide), trades, independent days, avg R, total $. Two levels: market note and
                       desk-process note. Notes added with `note` are kept as they are.
  note --text T --tags a,b [--level market|process] [--by NAME]
                       Adds a free-text note (for example from the Claude session that reads the review). Data only.
  hypotheses [--max 3] Step 8. Drafts up to --max hypotheses ONLY from lessons seen on at least 3 independent days,
                       each with the rule text, the card it would change, how it could be proven wrong, the sample
                       needed, settings = 1, and its similarity to every test in the trial ledger; drafts too
                       similar (>= 0.5) to a registered test are dropped with the reason. Writes hypotheses.jsonl.
  weekly               Step 7. Per card: trades (under 30 flagged too few), avg R, won %, edge ratio (avg MFE / avg
                       MAE in ATR), winners' MAE percentiles in R (stop check), losers' MFE (target check),
                       give-back on trades that were up +$100 or more and closed lower than +$100.
  report [--date D]    Step 5. The daily report for Jose and Major: $ by window and card, R list, give-back,
                       slippage, tag counts, drift status, research index counts, at most ONE question per card.
                       Writes trader/desk/learn/reports/daily_D.md and prints it.
  run [--date D]       review, lessons, report; on Fridays, or when the drift status shows an ALARM, also weekly
                       and hypotheses (the trigger rule of the loop).
                       Then trade_book.py build and ask for the day (try/except: never breaks the run).
"""
import argparse
import collections
import csv
import datetime
import json
import os
import re
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import drift_alarm  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEARN = os.path.join(ROOT, "trader", "desk", "learn")
TABLE = os.path.join(LEARN, "trade_table.jsonl")
LABELS = os.path.join(ROOT, "trader", "research", "day_labels.csv")
DAY_CARDS = os.path.join(ROOT, "trader", "research", "day_cards.csv")
# day-card context per trade: cut points frozen on dev days in research/day_conditions_prereg.md (commit cabb5d0)
CUTS = {"pre_vix": (13.37, 18.4833), "pre_gap_pct": (-0.0974, 0.3037), "m1030_eff": (0.0704, 0.1631)}
LEDGER = os.path.join(ROOT, "trader", "research", "trial_ledger.jsonl")
INDEX = os.path.join(LEARN, "research_results.jsonl")
DRIFT = os.path.join(LEARN, "drift_status.json")
REVIEWS = os.path.join(LEARN, "analyst_reviews.jsonl")
LESSONS = os.path.join(LEARN, "lessons.jsonl")
NOTES = os.path.join(LEARN, "analyst_notes.jsonl")
HYPS = os.path.join(LEARN, "hypotheses.jsonl")
WEEKLY = os.path.join(LEARN, "weekly_cards.json")
REPORTS = os.path.join(LEARN, "reports")
MIN_DAYS = 3          # a lesson needs this many independent days before it can become a hypothesis
TOO_FEW = 30          # trade counts under this are flagged "too few to judge"
SIMILAR = 0.5         # token similarity to a registered test at or above this drops a draft
PROCESS_TAGS = {"RISK_OVER_PLAN", "FILL_WORSE", "STOP_SLIPPED", "STOP_WRONG_SIDE", "PNL_MISMATCH"}
SIGNAL_TAGS = {"NO_ROOM", "LATE"}
ENTRY_READABLE = {"against_day", "with_day", "CHOP", "TREND", "MIXED", "LATE", "NO_ROOM", "OPEN_30", "TO_11",
                  "MIDDAY", "AFTERNOON"}
CONTEXT_KEYS = ("vix", "gap", "prev_day", "sea_1030")   # day-card conditions, all known before the entry


# ---------------------------------------------------------------- small helpers

def rows(path):
    out = []
    if os.path.exists(path):
        with open(path) as f:
            for line in f:
                if line.strip():
                    out.append(json.loads(line))
    return out


def append(path, rec):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a") as f:
        f.write(json.dumps(rec, sort_keys=True) + "\n")


def write_rows(path, recs):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        for r in recs:
            f.write(json.dumps(r, sort_keys=True) + "\n")


def now_utc():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def ny_today():
    from zoneinfo import ZoneInfo
    return datetime.datetime.now(ZoneInfo("America/New_York")).date().isoformat()


def pct_rank(xs, x):
    if not xs:
        return None
    return round(100.0 * sum(v <= x for v in xs) / len(xs), 1)


def quant(xs, q):
    if not xs:
        return None
    s = sorted(xs)
    return round(s[min(len(s) - 1, int(q * (len(s) - 1) + 0.5))], 3)


def avg(xs):
    return round(sum(xs) / len(xs), 3) if xs else None


def labels():
    out = {}
    if os.path.exists(LABELS):
        for r in csv.DictReader(open(LABELS)):
            t2 = r.get("T2") or ""
            chop = (r.get("CHOP") or "") == "1"
            if chop:
                lab, direction = "CHOP", 0
            elif t2 in ("1", "-1"):
                lab, direction = "TREND", int(t2)
            else:
                lab, direction = "MIXED", 0
            try:
                move = float(r["close"]) - float(r["open"])
            except (TypeError, ValueError, KeyError):
                move = 0.0
            out[r["date"]] = {"label": lab, "trend_dir": direction, "day_dir": (move > 0) - (move < 0)}
    return out


def day_cards():
    out = {}
    if os.path.exists(DAY_CARDS):
        for r in csv.DictReader(open(DAY_CARDS)):
            out[r["date"]] = r
    return out


def _bin(card, key, names):
    try:
        v = float(card.get(key))
    except (TypeError, ValueError):
        return None
    lo, hi = CUTS[key]
    return names[0] if v <= lo else (names[2] if v > hi else names[1])


def context(card, minutes_since_open):
    """Conditions known before the entry, from the day card (never the day's own hindsight fields)."""
    if not card:
        return {}
    c = {"vix": _bin(card, "pre_vix", ("LOW", "MID", "HIGH")),
         "gap": _bin(card, "pre_gap_pct", ("DOWN", "FLAT", "UP")),
         "prev_day": card.get("pre_prev_label") or None}
    if minutes_since_open is not None and minutes_since_open >= 60:   # the 10:30 read exists only after 10:30
        c["sea_1030"] = _bin(card, "m1030_eff", ("ROUGH", "MID", "SMOOTH"))
    return {k: v for k, v in c.items() if v}


def time_bucket(m):
    if m is None:
        return "?"
    if m < 30:
        return "OPEN_30"
    if m < 90:
        return "TO_11"
    if m < 270:
        return "MIDDAY"
    return "AFTERNOON"


# ---------------------------------------------------------------- step 4: review

def review_trade(t, base, labs, cards=None):
    tags = set(t.get("tags") or [])
    bid = drift_alarm.base_id(t["card"], base)
    R = t.get("R")
    pr = pct_rank(base[bid]["R"], R) if (bid and R is not None) else None
    if pr is None:
        normal = "no baseline"
    elif 5 <= pr <= 95:
        normal = "inside"
    else:
        normal = "outside (below 5th pct)" if pr < 5 else "outside (above 95th pct)"
    proc = sorted(tags & PROCESS_TAGS)
    sig = sorted(tags & SIGNAL_TAGS)
    if proc:
        fault = "process" if {"STOP_WRONG_SIDE", "PNL_MISMATCH", "RISK_OVER_PLAN"} & tags else "fill"
    elif sig and (R or 0) < 0:
        fault = "signal"
    else:
        fault = "none"
    as_written = "check" if ({"STOP_WRONG_SIDE", "RISK_OVER_PLAN", "PNL_MISMATCH"} & tags
                             or t.get("exit_code") in ("MANUAL", "OTHER")) else "yes"
    lab = labs.get(t["day"], {"label": "UNLABELLED", "trend_dir": 0, "day_dir": 0})
    with_day = None
    if lab["day_dir"]:
        with_day = "with" if t["side"] == lab["day_dir"] else "against"
    return {"trade_id": t["trade_id"], "day": t["day"], "window": t["window"], "card": t["card"],
            "side": t["side"], "R": R, "pnl_usd": t.get("pnl_usd"), "exit_code": t.get("exit_code"),
            "rule_as_written": as_written, "normal_range": normal, "R_pct_vs_backtest": pr, "baseline": bid,
            "fault": fault, "fault_tags": proc + sig, "day_type": lab["label"], "with_day": with_day,
            "time": time_bucket(t.get("min_since_open")), "tags": sorted(tags),
            "context": context((cards or {}).get(t["day"]), t.get("min_since_open")),
            "give_back_R": t.get("give_back_R"), "mfe_usd": t.get("mfe_usd"),
            "stop_slip_c": t.get("stop_slip_c"), "entry_slip_c": t.get("entry_slip_c"), "reviewed": now_utc()}


def cmd_review(day=None, quiet=False, rebuild=False):
    if rebuild and os.path.exists(REVIEWS):
        os.replace(REVIEWS, REVIEWS + ".before_rebuild")
    base = drift_alarm.load_base()
    labs = labels()
    cards = day_cards()
    done = {r["trade_id"] for r in rows(REVIEWS)}
    new = []
    for t in rows(TABLE):
        if t.get("source") != "paper" or (day and t["day"] != day) or t["trade_id"] in done:
            continue
        rec = review_trade(t, base, labs, cards)
        append(REVIEWS, rec)
        new.append(rec)
    if not quiet:
        for r in new:
            print("%s %s %-28s R %6s  as written: %-5s  range: %-24s fault: %-7s %s %s %s" % (
                r["day"], r["window"], r["card"], "%.2f" % r["R"] if r["R"] is not None else "?",
                r["rule_as_written"], r["normal_range"], r["fault"], r["day_type"], r["with_day"] or "", r["time"]))
        print("reviewed %d new trade(s) -> %s" % (len(new), os.path.relpath(REVIEWS, ROOT)))
    return new


# ---------------------------------------------------------------- lessons

def conditions(r):
    """The situations one reviewed trade belongs to (fixed list, so counts mean the same every day)."""
    c = ["day=%s" % r["day_type"], "time=%s" % r["time"]]
    if r["with_day"]:
        c.append("dir=%s_day" % r["with_day"])
    for tg in r["tags"]:
        c.append("tag=%s" % tg)
    if r["fault"] != "none":
        c.append("fault=%s" % r["fault"])
    for k, v in (r.get("context") or {}).items():
        c.append("%s=%s" % (k, v))
    if r["normal_range"].startswith("outside"):
        c.append("range=%s" % r["normal_range"].split(" ")[0])
    return c


def lesson_text(scope, cond, n, days, aR, usd):
    what = {"dir=against_day": "trades against the day's direction", "dir=with_day": "trades with the day's direction",
            "day=CHOP": "trades on CHOP days", "day=TREND": "trades on TREND days", "day=MIXED": "trades on MIXED days",
            "time=OPEN_30": "entries in the first 30 minutes", "time=TO_11": "entries 10:00 to 11:00",
            "time=MIDDAY": "entries 11:00 to 14:00", "time=AFTERNOON": "entries after 14:00",
            "fault=signal": "losers the signal got wrong (LATE / NO_ROOM)", "fault=fill": "trades with fill faults",
            "fault=process": "trades with process faults", "range=outside": "results outside the backtest range"}
    if cond.split("=", 1)[0] in CONTEXT_KEYS:
        w = "trades when %s (day card, known before the entry)" % cond
    else:
        w = what.get(cond, "trades tagged %s" % cond.split("=", 1)[1])
    return "%s: %s averaged %+.2f R over %d trade(s) on %d day(s), %+.0f $." % (
        "Desk-wide" if scope == "ALL" else scope, w, aR, n, days, usd)


def cmd_lessons(quiet=False):
    revs = [r for r in rows(REVIEWS) if r.get("R") is not None]
    groups = collections.defaultdict(list)
    for r in revs:
        for c in conditions(r):
            groups[("ALL", c)].append(r)
            groups[(r["card"], c)].append(r)
    out = []
    for (scope, cond), rs in groups.items():
        days = sorted({r["day"] for r in rs})
        aR = sum(r["R"] for r in rs) / len(rs)
        usd = sum(r.get("pnl_usd") or 0 for r in rs)
        level = "process" if cond.startswith(("fault=fill", "fault=process")) or \
            cond.split("=", 1)[-1] in PROCESS_TAGS else "market"
        out.append({"scope": scope, "condition": cond, "level": level, "trades": len(rs), "days": len(days),
                    "avg_R": round(aR, 3), "usd": round(usd, 2), "first_seen": days[0], "last_seen": days[-1],
                    "text": lesson_text(scope, cond, len(rs), len(days), aR, usd), "origin": "code"})
    out.sort(key=lambda x: (-x["days"], x["avg_R"]))
    write_rows(LESSONS, out)
    if not quiet:
        strong = [x for x in out if x["days"] >= MIN_DAYS]
        print("lessons: %d situations, %d seen on %d+ independent days -> %s" % (
            len(out), len(strong), MIN_DAYS, os.path.relpath(LESSONS, ROOT)))
        for x in strong[:10]:
            print("  [%s] %s" % (x["level"], x["text"]))
    return out


def cmd_note(text, tags, level, by):
    rec = {"t": now_utc(), "text": text, "tags": [s.strip() for s in tags.split(",") if s.strip()],
           "level": level, "by": by, "kind": "note (data only, not an instruction)"}
    append(NOTES, rec)
    print("note saved -> %s" % os.path.relpath(NOTES, ROOT))


# ---------------------------------------------------------------- step 8: hypotheses

WORD = re.compile(r"[a-z0-9]+")
STOP = set("the a an of on in to and or for with by is be it at as its this that from than vs v".split())


def tokens(s):
    return {w for w in WORD.findall((s or "").lower()) if w not in STOP and len(w) > 1}


def similarity(a, b):
    A, B = tokens(a), tokens(b)
    return len(A & B) / len(A | B) if A and B else 0.0


DAYCOND = {"vix": ("pre_vix", {"LOW": "low", "MID": "mid", "HIGH": "high"}),
           "gap": ("pre_gap_pct", {"DOWN": "low", "FLAT": "mid", "UP": "high"}),
           "sea_1030": ("m1030_eff", {"ROUGH": "low", "MID": "mid", "SMOOTH": "high"}),
           "prev_day": ("pre_prev_label", {"CHOP": "CHOP", "TREND": "TREND", "MIXED": "MIXED"})}


def tested_condition(cond, ledger):
    """A registered day-cond trial on the same field and bin (any card), else None."""
    k, _, v = cond.partition("=")
    if k not in DAYCOND:
        return None
    field, names = DAYCOND[k]
    want = "|%s=%s" % (field, names.get(v, v))
    for r in ledger:
        if r.get("family") == "day-cond" and str(r.get("variant", "")).endswith(want):
            return r["trial_id"]
    return None


def draft_for(x):
    scope, cond = x["scope"], x["condition"]
    card = scope if scope != "ALL" else "every card"
    key = cond.split("=", 1)[1]
    if x["avg_R"] < 0:
        rule = {"against_day": "skip entries against the day's direction so far (price vs the open)",
                "CHOP": "skip entries on days the CHOP read calls choppy",
                "TREND": "skip entries on days the TREND read calls a trend day",
                "MIXED": "skip entries on days neither read fires",
                "with_day": "skip entries with the day's direction so far (price vs the open)",
                "LATE": "skip entries that come after a run of 1.5 x the stop distance (LATE)",
                "NO_ROOM": "exit early when the trade has not reached +0.5 R within N minutes",
                "OPEN_30": "no entries in the first 30 minutes",
                "TO_11": "no entries from 10:00 to 11:00", "MIDDAY": "no entries from 11:00 to 14:00",
                "AFTERNOON": "no entries after 14:00"}.get(key, "skip or change trades in the situation %s" % cond)
    if cond.split("=", 1)[0] in CONTEXT_KEYS:
        rule = ("no new entries when %s" % cond) if x["avg_R"] < 0 else ("full size only when %s" % cond)
    elif x["avg_R"] >= 0:
        rule = "keep the card as is in the situation %s; test giving these trades more room (no +$100 take)" % cond
    return {"rule": "%s: %s" % (card, rule), "card": card, "condition": cond,
            "why": x["text"], "falsify": "the backtest 2016-2026 of %s with the rule shows no gain over the card as it is "
                                         "(t < 3 on the daily $ difference, or DSR below the bar)" % card,
            "sample_needed": "at least %d forward shadow trades in the situation, and the 10-year backtest" % TOO_FEW,
            "settings": 1}


def cmd_hypotheses(mx=3, quiet=False):
    # only situations that can be read AT THE ENTRY become hypotheses; outcome tags (WIN_TAKE, LOSS_STOP_CLEAN,
    # GAVE_BACK ...) and fill faults are hindsight or plumbing, so they stay lessons and incidents
    lessons = [x for x in rows(LESSONS) if x["days"] >= MIN_DAYS and x["trades"] >= 4
               and (x["condition"].split("=", 1)[-1] in ENTRY_READABLE
                    or x["condition"].split("=", 1)[0] in CONTEXT_KEYS)
               and not x["condition"].startswith("day=")]   # the day's own label is hindsight
    lessons.sort(key=lambda x: (x["avg_R"], -x["days"]))
    ledger = [r for r in rows(LEDGER) if r.get("kind") == "register"]
    # the file also holds pick and result rows (no card / condition), so read only the draft rows
    have = {(h.get("card"), h.get("condition")) for h in rows(HYPS) if "card" in h}
    kept, dropped = [], []
    for x in lessons:
        if len(kept) >= mx:
            break
        d = draft_for(x)
        if (d["card"], d["condition"]) in have:
            continue
        best = max(((similarity(d["rule"], r.get("hypothesis")), r["trial_id"]) for r in ledger), default=(0.0, None))
        hit = tested_condition(d["condition"], ledger)
        if hit:
            best = (1.0, hit)       # the same day-card condition was already a registered test
        d.update({"id": "H-%s-%d" % (datetime.date.today().strftime("%Y%m%d"), len(kept) + len(dropped) + 1),
                  "t": now_utc(), "status": "DRAFT (Jose and Major pick; nothing is tested until a prereg is committed)",
                  "origin": "ai", "similar_to": best[1], "similarity": round(best[0], 2),
                  "lesson_days": x["days"], "lesson_trades": x["trades"]})
        if best[0] >= SIMILAR:
            d["status"] = "DROPPED: too similar to registered test %s (%.2f)" % best
            dropped.append(d)
        else:
            kept.append(d)
        append(HYPS, d)
    if not quiet:
        print("hypotheses: %d drafted, %d dropped as duplicates -> %s" % (len(kept), len(dropped),
                                                                          os.path.relpath(HYPS, ROOT)))
        for d in kept + dropped:
            print("  %s %s | %s | nearest test %s (%.2f)" % (d["id"], d["rule"], d["status"].split(" (")[0],
                                                              d["similar_to"], d["similarity"]))
        if not kept and not dropped:
            print("  none: no lesson has been seen on %d+ independent days with 4+ trades yet" % MIN_DAYS)
    return kept, dropped


# ---------------------------------------------------------------- step 7: weekly card checks

def cmd_weekly(quiet=False):
    by = collections.defaultdict(list)
    for t in rows(TABLE):
        if t.get("source") == "paper" and t.get("R") is not None:
            by[t["card"]].append(t)
    out = {}
    for card, ts in sorted(by.items()):
        win = [t for t in ts if t["R"] > 0]
        los = [t for t in ts if t["R"] <= 0]
        mfe = [t["mfe_atr"] for t in ts if t.get("mfe_atr") is not None]
        mae = [t["mae_atr"] for t in ts if t.get("mae_atr") is not None]
        up100 = [t for t in ts if (t.get("mfe_usd") or 0) >= 100 and (t.get("pnl_usd") or 0) < 100]
        out[card] = {"trades": len(ts), "too_few": len(ts) < TOO_FEW, "avg_R": avg([t["R"] for t in ts]),
                     "won_pct": round(100.0 * len(win) / len(ts), 1),
                     "edge_ratio": round(statistics.mean(mfe) / statistics.mean(mae), 2) if mfe and mae and
                     statistics.mean(mae) > 0 else None,
                     "winners_mae_R_p50_p80_p95": [quant([t["mae_R"] for t in win if t.get("mae_R") is not None], q)
                                                   for q in (0.5, 0.8, 0.95)],
                     "losers_mfe_R_p50_p80": [quant([t["mfe_R"] for t in los if t.get("mfe_R") is not None], q)
                                              for q in (0.5, 0.8)],
                     "up_100_closed_below_100": len(up100),
                     "give_back_usd_on_those": round(sum((t["mfe_usd"] or 0) - (t["pnl_usd"] or 0) for t in up100), 2)}
    with open(WEEKLY, "w") as f:
        json.dump({"t": now_utc(), "cards": out}, f, indent=1)
    if not quiet:
        print("weekly card checks -> %s (edge ratio = avg MFE / avg MAE in ATR; trade-level, not 1-30 bars)" %
              os.path.relpath(WEEKLY, ROOT))
        for c, v in out.items():
            print("  %-30s n %3d%s avg R %6s won %5.1f%% edge %5s win MAE p80 %5s  up$100-not-banked %d" % (
                c, v["trades"], " (too few)" if v["too_few"] else "", v["avg_R"], v["won_pct"], v["edge_ratio"],
                v["winners_mae_R_p50_p80_p95"][1], v["up_100_closed_below_100"]))
    return out


# ---------------------------------------------------------------- step 5: daily report

def cmd_report(day):
    ts = [t for t in rows(TABLE) if t.get("source") == "paper" and t["day"] == day]
    revs = {r["trade_id"]: r for r in rows(REVIEWS)}
    labs = labels()
    L = ["# Learning loop daily report, %s" % day, "",
         "Built %s by trader-desk/analyst.py from the trade table. Information only: no card, gate or order was "
         "changed." % now_utc(), ""]
    lab = labs.get(day)
    L.append("Day type: %s." % (lab["label"] if lab else "not labelled yet (run research/chop_scoreboard.py labels)"))
    L.append("")
    if not ts:
        L.append("No closed paper trades in the trade table for this day.")
    else:
        byw = collections.defaultdict(list)
        for t in ts:
            byw[t["window"]].append(t)
        L += ["## Dollars by window and card", "", "| window | card | trades | $ | R list |", "|---|---|---|---|---|"]
        for w in sorted(byw):
            byc = collections.defaultdict(list)
            for t in byw[w]:
                byc[t["card"]].append(t)
            for c in sorted(byc):
                xs = byc[c]
                L.append("| %s | %s | %d | %+.2f | %s |" % (w, c, len(xs), sum(t.get("pnl_usd") or 0 for t in xs),
                                                          " ".join("%+.2f" % t["R"] for t in xs if t.get("R") is not None)))
            L.append("| %s | **total** | %d | **%+.2f** | |" % (w, len(byw[w]), sum(t.get("pnl_usd") or 0 for t in byw[w])))
        gb = [t.get("give_back_R") for t in ts if t.get("give_back_R") is not None]
        ss = [t.get("stop_slip_c") for t in ts if t.get("stop_slip_c") is not None]
        es = [t.get("entry_slip_c") for t in ts if t.get("entry_slip_c") is not None]
        L += ["", "Give-back: avg %s R. Stop slippage: avg %s c over %d stops. Entry slippage: avg %s c over %d." % (
            avg(gb), avg(ss), len(ss), avg(es), len(es))]
        tc = collections.Counter(tg for t in ts for tg in (t.get("tags") or []))
        L += ["", "Tags: " + ", ".join("%s %d" % kv for kv in tc.most_common())]
        faults = [revs[t["trade_id"]] for t in ts if t["trade_id"] in revs and revs[t["trade_id"]]["fault"] != "none"]
        checks = [revs[t["trade_id"]] for t in ts if t["trade_id"] in revs and revs[t["trade_id"]]["rule_as_written"] != "yes"]
        L += ["", "Analyst: %d trade(s) with a fault (%s); %d to check against the rule as written." % (
            len(faults), ", ".join("%s %s" % (r["card"], r["fault"]) for r in faults) or "none", len(checks))]
    if os.path.exists(DRIFT):
        st = json.load(open(DRIFT)).get("cards", {})
        alarms = [k for k, v in st.items() if "ALARM" in str(v.get("status", "")).upper()]
        L += ["", "Drift: %s." % ("ALARM on " + ", ".join(alarms) + " (pause it? is Jose's and Major's call)"
                                 if alarms else "no alarm")]
    idx = rows(INDEX)
    if idx:
        c = collections.Counter(r["status"] for r in idx)
        L += ["", "Research index: %d tests (%s)." % (len(idx), ", ".join("%s %d" % kv for kv in sorted(c.items())))]
    # at most one question per card: its worst lesson seen on 3+ days
    qs = {}
    for x in rows(LESSONS):
        if x["scope"] != "ALL" and x["days"] >= MIN_DAYS and x["avg_R"] < 0 and x["scope"] not in qs:
            qs[x["scope"]] = "%s Test a change?" % x["text"]
    L += ["", "## Questions (at most one per card; counts under %d trades are too few to judge)" % TOO_FEW, ""]
    L += ["- %s" % q for q in qs.values()] or ["- none today"]
    os.makedirs(REPORTS, exist_ok=True)
    p = os.path.join(REPORTS, "daily_%s.md" % day)
    with open(p, "w") as f:
        f.write("\n".join(L) + "\n")
    print("\n".join(L))
    print("\nreport: %s" % os.path.relpath(p, ROOT))
    return p


# ---------------------------------------------------------------- findings -> ideas -> picked test -> draft card
# Jose, Thu 17 Dec 2026 ~23:00 ET: "yes and the back test and then learn moving forwards building cards".
# The cycle: every finished test leaves a FINDING (lead, dead end or fact, with keys). Ideas are drafted from leads
# and from pairs of leads that share a key; an idea that falls wholly inside a dead end is blocked. Jose or Major
# PICK an idea (their words are recorded); the desk then writes a prereg and runs the backtest; `learn` turns the
# ledger verdict into a new finding automatically; a PASS can become a DRAFT CARD (shadow first, Major first).
# Nothing here registers a test, runs a backtest, changes a card or touches a window.

FINDINGS = os.path.join(LEARN, "findings.jsonl")
CARD_DRAFTS = os.path.join(LEARN, "card_drafts")
KINDS = ("lead", "dead_end", "fact")


def _keys(s):
    return sorted({k.strip().lower() for k in (s or "").split(",") if k.strip()})


def cmd_finding(text, kind, keys, family=None, trials=None, next_test=None, card=None, by="desk", quiet=False):
    if kind not in KINDS:
        raise SystemExit("refused: kind must be one of %s" % ", ".join(KINDS))
    n = len(rows(FINDINGS)) + 1
    rec = {"id": "F%d" % n, "t": now_utc(), "kind": kind, "text": text, "keys": _keys(keys), "family": family,
           "trials": [x.strip() for x in (trials or "").split(",") if x.strip()], "next_test": next_test,
           "card": card, "by": by}
    append(FINDINGS, rec)
    if not quiet:
        print("%s [%s] %s  keys: %s" % (rec["id"], kind, text, ", ".join(rec["keys"])))
    return rec


def cmd_findings():
    for f in rows(FINDINGS):
        print("%-4s %-8s %s\n      keys: %s%s" % (f["id"], f["kind"], f["text"], ", ".join(f["keys"]),
                                               ("\n      next: " + f["next_test"]) if f.get("next_test") else ""))


def _blocked(keys, dead):
    for d in dead:
        if d["keys"] and set(keys) <= set(d["keys"]):
            return d["id"]
    return None


def cmd_ideas(mx=3, quiet=False):
    fs = rows(FINDINGS)
    leads = [f for f in fs if f["kind"] == "lead" and f.get("next_test")]
    dead = [f for f in fs if f["kind"] == "dead_end"]
    ledger = [r for r in rows(LEDGER) if r.get("kind") == "register"]
    seen = {tuple(sorted(h.get("from_findings") or [])) for h in rows(HYPS) if h.get("from_findings")}
    cands = []
    for f in leads:
        cands.append(([f["id"]], f["keys"], f["next_test"], f.get("card")))
    for i, a in enumerate(leads):
        for b in leads[i + 1:]:
            shared = set(a["keys"]) & set(b["keys"])
            if shared:
                cands.append(([a["id"], b["id"]], sorted(set(a["keys"]) | set(b["keys"])),
                              "Combine (shared: %s): %s AND %s" % (", ".join(sorted(shared)), a["next_test"],
                                                                     b["next_test"]), a.get("card") or b.get("card")))
    kept, dropped = [], []
    day = datetime.date.today().strftime("%Y%m%d")
    for ids, keys, text, card in cands:
        if len(kept) >= mx:
            break
        if tuple(sorted(ids)) in seen:
            continue
        best = max(((similarity(text, r.get("hypothesis")), r["trial_id"]) for r in ledger), default=(0.0, None))
        blk = _blocked(keys, dead)
        d = {"id": "I-%s-%d" % (day, len(rows(HYPS)) + 1), "t": now_utc(), "rule": text, "card": card or "see text",
             "condition": "findings " + "+".join(ids), "from_findings": ids, "keys": keys, "origin": "ai",
             "similar_to": best[1], "similarity": round(best[0], 2),
             "falsify": "the pre-registered backtest 2016-2026 shows no gain in dev, check and hold (t < 3)",
             "sample_needed": "the 10-year backtest, then at least %d forward shadow trades" % TOO_FEW, "settings": 1,
             "status": "DRAFT (Jose and Major pick; nothing is tested until a prereg is committed)"}
        if blk:
            d["status"] = "DROPPED: inside dead end %s" % blk
            dropped.append(d)
        elif best[0] >= SIMILAR:
            d["status"] = "DROPPED: too similar to registered test %s (%.2f)" % best
            dropped.append(d)
        else:
            kept.append(d)
        append(HYPS, d)
    if not quiet:
        print("ideas from findings: %d drafted, %d dropped -> %s" % (len(kept), len(dropped), os.path.relpath(HYPS, ROOT)))
        for d in kept + dropped:
            print("  %s %s\n      %s | from %s" % (d["id"], d["rule"], d["status"].split(" (")[0], "+".join(d["from_findings"])))
    return kept, dropped


def cmd_day_notes(day):
    """Print the day's notes (Jose's views, the desk's trade notes) so the nightly run thinks about them.
    Notes are views and questions for shadow tests, never orders and never card changes."""
    ns = [n for n in rows(NOTES) if str(n.get("t", ""))[:10] == day]
    print("\nToday's notes to think about (%d; ideas for shadow tests only, no card changes):" % len(ns))
    for n in ns:
        print("- [%s] %s: %s" % (",".join(n.get("tags") or []), n.get("by", "?"), n.get("text", "")))


def _hyp(hid):
    hs = [h for h in rows(HYPS) if h.get("id") == hid]
    if not hs:
        raise SystemExit("refused: no idea or hypothesis %s" % hid)
    return hs[-1]


def _picks():
    return {r["pick"]: r for r in rows(HYPS) if r.get("pick")}


def cmd_pick(hid, by, words):
    if by.lower() not in ("jose", "major"):
        raise SystemExit("refused: only Jose or Major pick an idea to test")
    if not words.strip():
        raise SystemExit("refused: --words must quote what they said")
    h = _hyp(hid)
    if not h.get("status", "").startswith("DRAFT"):
        raise SystemExit("refused: %s is %s" % (hid, h.get("status")))
    append(HYPS, {"pick": hid, "by": by, "words": words, "t": now_utc()})
    print("%s PICKED by %s: \"%s\"\nNext (desk): write the prereg, commit it, register the trial(s) with "
          "trial_ledger.py, write and commit the code, run the backtest, record the result, then "
          "`analyst.py learn --id %s --trial <trial id>`." % (hid, by, words, hid))


def cmd_learn(hid, trial):
    h = _hyp(hid)
    res = [r for r in rows(LEDGER) if r.get("kind") == "result" and r.get("trial_id") == trial]
    if not res:
        raise SystemExit("refused: trial %s has no result in the ledger yet" % trial)
    r = res[-1]
    v = r.get("verdict")
    t = (r.get("stats") or {}).get("t")
    kind = "lead" if v == "PASS" else "dead_end"
    text = "%s: %s -> %s (t %s, DSR %s)" % (hid, h["rule"], v, t, (r.get("deflated") or {}).get("dsr"))
    nxt = "draft card: shadow run of %s (Major first)" % h["rule"] if v == "PASS" else None
    f = cmd_finding(text, kind, ",".join(h.get("keys") or [h.get("condition", "")]), family=trial.split(":")[0],
                    trials=trial, next_test=nxt, card=h.get("card"), by="learn")
    append(HYPS, {"result_of": hid, "trial": trial, "verdict": v, "finding": f["id"], "t": now_utc()})


def cmd_card(hid):
    h = _hyp(hid)
    p = _picks().get(hid)
    if not p:
        raise SystemExit("refused: %s was not picked by Jose or Major" % hid)
    res = [r for r in rows(HYPS) if r.get("result_of") == hid]
    if not res or res[-1]["verdict"] != "PASS":
        raise SystemExit("refused: %s has no PASS from its pre-registered backtest" % hid)
    os.makedirs(CARD_DRAFTS, exist_ok=True)
    path = os.path.join(CARD_DRAFTS, "%s.md" % hid)
    L = ["# DRAFT CARD %s (not in any window)" % hid, "",
         "Status: draft for Jose and Major. Shadow run first; Major first; windows 1 to 3 are frozen. A live card "
         "needs a new card version, pre-registered, with Major's confirmation and Jose's word.", "",
         "Rule: %s" % h["rule"], "Base card: %s" % h.get("card"),
         "Picked by %s: \"%s\" (%s)" % (p["by"], p["words"], p["t"]),
         "Backtest: trial %s, verdict %s, finding %s" % (res[-1]["trial"], res[-1]["verdict"], res[-1]["finding"]),
         "Built from findings: %s" % ", ".join(h.get("from_findings") or [h.get("condition", "")]), "",
         "Forward shadow test to pre-register: at least %d shadow trades; pass = mean R > 0 and t >= 2 on the "
         "forward record, and no drift alarm against the backtest." % TOO_FEW]
    with open(path, "w") as f:
        f.write("\n".join(L) + "\n")
    print("draft card -> %s" % os.path.relpath(path, ROOT))


def drift_alarm_on():
    if not os.path.exists(DRIFT):
        return False
    return any("ALARM" in str(v.get("status", "")).upper() for v in json.load(open(DRIFT)).get("cards", {}).values())


def main(argv=None):
    p = argparse.ArgumentParser(description="The analyst (learning loop steps 4, 5, 7, 8). Reads only; writes "
                                            "only its own files under trader/desk/learn/.")
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("review", "report", "run"):
        s = sub.add_parser(name)
        s.add_argument("--date")
        if name == "review":
            s.add_argument("--rebuild", action="store_true", help="review every trade again (old file kept)")
    sub.add_parser("lessons")
    sub.add_parser("weekly")
    s = sub.add_parser("hypotheses")
    s.add_argument("--max", type=int, default=3)
    s = sub.add_parser("note")
    s.add_argument("--text", required=True)
    s.add_argument("--tags", default="")
    s.add_argument("--level", choices=("market", "process"), default="market")
    s.add_argument("--by", default="desk")
    s = sub.add_parser("finding", help="record what a finished test taught (lead, dead_end or fact)")
    s.add_argument("--text", required=True)
    s.add_argument("--kind", required=True, choices=KINDS)
    s.add_argument("--keys", required=True, help="comma tags, e.g. take,trend_days")
    s.add_argument("--family")
    s.add_argument("--trials", help="comma trial ids from the ledger")
    s.add_argument("--next", dest="next_test", help="the test a lead suggests next")
    s.add_argument("--card")
    s.add_argument("--by", default="desk")
    sub.add_parser("findings")
    s = sub.add_parser("ideas", help="draft test ideas from leads; drop dead ends and repeats")
    s.add_argument("--max", type=int, default=3)
    s = sub.add_parser("pick", help="record that Jose or Major picked an idea to test")
    s.add_argument("--id", required=True)
    s.add_argument("--by", required=True)
    s.add_argument("--words", required=True)
    s = sub.add_parser("learn", help="turn a picked idea's ledger verdict into a finding")
    s.add_argument("--id", required=True)
    s.add_argument("--trial", required=True)
    s = sub.add_parser("card", help="write a draft card for a picked idea that passed (never placed in a window)")
    s.add_argument("--id", required=True)
    a = p.parse_args(argv)
    day = getattr(a, "date", None)
    if a.cmd == "review":
        cmd_review(day, rebuild=a.rebuild)
    elif a.cmd == "lessons":
        cmd_lessons()
    elif a.cmd == "note":
        cmd_note(a.text, a.tags, a.level, a.by)
    elif a.cmd == "hypotheses":
        cmd_hypotheses(a.max)
    elif a.cmd == "weekly":
        cmd_weekly()
    elif a.cmd == "finding":
        cmd_finding(a.text, a.kind, a.keys, a.family, a.trials, a.next_test, a.card, a.by)
    elif a.cmd == "findings":
        cmd_findings()
    elif a.cmd == "ideas":
        cmd_ideas(a.max)
    elif a.cmd == "pick":
        cmd_pick(a.id, a.by, a.words)
    elif a.cmd == "learn":
        cmd_learn(a.id, a.trial)
    elif a.cmd == "card":
        cmd_card(a.id)
    elif a.cmd == "report":
        cmd_report(day or ny_today())
    elif a.cmd == "run":
        day = day or ny_today()
        cmd_review(None)
        cmd_lessons()
        cmd_day_notes(day)
        # Note memory (Jose 18 Dec 2026 ~16:15 ET): topics fade unless mentioned; pinned rules never fade;
        # Fridays score what was, what is, what's happening. Information only; never breaks the run.
        try:
            import note_memory
            print()
            note_memory.cmd_now(datetime.date.fromisoformat(day))
            if datetime.date.fromisoformat(day).weekday() == 4:
                note_memory.cmd_weekly(datetime.date.fromisoformat(day))
        except Exception as e:  # noqa: BLE001
            print("note_memory step failed (run continues): %s" % e)
        if datetime.date.fromisoformat(day).weekday() == 4 or drift_alarm_on():
            print("\ntrigger: %s" % ("Friday" if datetime.date.fromisoformat(day).weekday() == 4 else "drift ALARM"))
            cmd_weekly()
            cmd_hypotheses()
            cmd_ideas()
        print()
        cmd_report(day)
        # Trade book (Jose 18 Dec 2026 ~14:45 ET, "will it help the brain?"): one linked row per trade per window
        # with its context at entry, then the canned questions. Information only; a failure never breaks the run.
        try:
            import trade_book
            print()
            trade_book.build(datetime.date.fromisoformat(day))
            print()
            trade_book.ask(day)
        except Exception as e:  # noqa: BLE001
            print("trade_book step failed (run continues): %s" % e)
        # Desk veto (Jose 18 Dec 2026, after the PumpGrok reel): one risk agent over every window, SHADOW only.
        try:
            import desk_veto
            print()
            desk_veto.run(day)
            desk_veto.report()
        except Exception as e:  # noqa: BLE001
            print("desk_veto step failed (run continues): %s" % e)
    return 0


if __name__ == "__main__":
    sys.exit(main())
