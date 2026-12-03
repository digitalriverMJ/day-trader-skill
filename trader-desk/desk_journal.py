#!/usr/bin/env python3
"""The pick journal, the end-of-day robot and the statistics.

trader/desk/journal.jsonl is append-only. Each line is one record:
  pick      a strategy's pick: date, time, card, symbol, entry/stop/target, why,
            mode (shadow or offer), market mood
  recommend who recommended a pick to play (instinct or jose), with a note
  choose    which pick Jose chose to play (1, 2 or 3 of a card's picks), and who
            recommended it
  fill      a real paper fill for a chosen pick (from the broker)
  outcome   the end-of-day score of a pick (written by the robot)
trader/desk/streaks.json holds each card's run of wins and losses.
"""

import datetime
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import desk_core as core  # noqa: E402
import desk_score as score  # noqa: E402

JOURNAL = os.path.join("trader", "desk", "journal.jsonl")
STREAKS = os.path.join("trader", "desk", "streaks.json")
REPORTS = os.path.join("trader", "desk", "reports")
WHO = ("instinct", "jose", "major")


def pick_id(p):
    raw = "%s|%s|%s|%s" % (p["date"], p["card"], p["symbol"], p["signal_ts"])
    return "p-" + hashlib.sha1(raw.encode("utf-8")).hexdigest()[:10]


def stamp(now=None):
    return (now or core.now_ny()).strftime("%Y-%m-%d %H:%M:%S")


def records(path=JOURNAL, kind=None, date=None):
    out = core.read_jsonl(path)
    if kind:
        out = [r for r in out if r.get("kind") == kind]
    if date:
        out = [r for r in out if r.get("date") == date]
    return out


def log_picks(picks, day, path=JOURNAL, now=None, source="live"):
    """Append new picks. A pick already logged (same card, symbol, signal bar) is skipped."""
    have = {r["id"] for r in records(path, "pick")}
    new = []
    for p in picks:
        rec = dict(p)
        rec.update({"kind": "pick", "date": day.isoformat(), "logged_at": stamp(now), "source": source})
        rec["id"] = pick_id(rec)
        if rec["id"] in have:
            continue
        have.add(rec["id"])
        core.append_jsonl(path, rec)
        new.append(rec)
    return new


def _find_pick(path, pid):
    for r in records(path, "pick"):
        if r["id"] == pid:
            return r
    raise core.DeskError("no pick %s in %s" % (pid, path))


def recommend(pid, by, note="", path=JOURNAL, now=None):
    if by not in WHO:
        raise core.DeskError("recommended by one of: %s" % ", ".join(WHO))
    p = _find_pick(path, pid)
    rec = {"kind": "recommend", "id": pid, "date": p["date"], "by": by, "note": note, "at": stamp(now)}
    core.append_jsonl(path, rec)
    return rec


def choose(pid, by="jose", recommended_by=None, note="", path=JOURNAL, now=None):
    """Jose chooses a pick to play. recommended_by defaults to the latest recommend record."""
    p = _find_pick(path, pid)
    if recommended_by is None:
        recs = [r for r in records(path, "recommend") if r["id"] == pid]
        recommended_by = recs[-1]["by"] if recs else by
    if recommended_by not in WHO:
        raise core.DeskError("recommended_by one of: %s" % ", ".join(WHO))
    same_card = [r for r in records(path, "pick", p["date"]) if r["card"] == p["card"]]
    same_card.sort(key=lambda r: (r["signal_ts"], -r["score"]))
    rank = [r["id"] for r in same_card].index(pid) + 1
    rec = {"kind": "choose", "id": pid, "date": p["date"], "card": p["card"], "symbol": p["symbol"],
           "rank_in_card": rank, "chosen_by": by, "recommended_by": recommended_by,
           "note": note, "at": stamp(now)}
    core.append_jsonl(path, rec)
    return rec


def fill(pid, side, qty, price, path=JOURNAL, now=None):
    p = _find_pick(path, pid)
    rec = {"kind": "fill", "id": pid, "date": p["date"], "symbol": p["symbol"], "side": side,
           "qty": float(qty), "price": float(price), "at": stamp(now)}
    if side == "buy":
        rec["slippage_per_share"] = round(float(price) - float(p["entry"]), 4)
    core.append_jsonl(path, rec)
    return rec


# ---------------------------------------------------------------- end of day

def score_day(day, bars_by_symbol, costs, path=JOURNAL, risk_usd=None, now=None):
    """Score every pick of the day that has no outcome yet. Returns the new outcomes."""
    iso = day.isoformat()
    done = {r["id"] for r in records(path, "outcome", iso)}
    out = []
    for p in records(path, "pick", iso):
        if p["id"] in done:
            continue
        res = score.simulate(p, bars_by_symbol.get(p["symbol"]) or [], costs, risk_usd)
        if res["result"] == "no_data":
            continue
        rec = {"kind": "outcome", "id": p["id"], "date": iso, "card": p["card"], "symbol": p["symbol"],
               "at": stamp(now)}
        rec.update(res)
        core.append_jsonl(path, rec)
        out.append(rec)
    return out


def update_streaks(day, outcomes, flag_after=3, path=STREAKS):
    """Each card's run, pick by pick in time order. A win resets the losing run.
    A card is flagged when its losing run reaches flag_after."""
    st = core.read_json(path, {}) or {}
    flagged = []
    for o in sorted(outcomes, key=lambda r: (r.get("exit_time") or "", r["id"])):
        s = st.setdefault(o["card"], {"losses_in_a_row": 0, "wins_in_a_row": 0, "trades": 0,
                                      "flagged": False, "flagged_on": None, "history": []})
        s["trades"] += 1
        s["history"] = (s["history"] + ["W" if o["win"] else "L"])[-20:]
        if o["win"]:
            s["wins_in_a_row"] += 1
            s["losses_in_a_row"] = 0
        else:
            s["losses_in_a_row"] += 1
            s["wins_in_a_row"] = 0
            if s["losses_in_a_row"] >= flag_after and not s["flagged"]:
                s["flagged"], s["flagged_on"] = True, day.isoformat()
                flagged.append(o["card"])
    core.write_json(path, st)
    return st, flagged


def clear_flag(card, path=STREAKS):
    st = core.read_json(path, {}) or {}
    if card not in st:
        raise core.DeskError("no streak for card %s" % card)
    st[card].update({"flagged": False, "flagged_on": None, "losses_in_a_row": 0})
    core.write_json(path, st)


# ---------------------------------------------------------------- statistics

def _joined(path=JOURNAL, start=None, end=None, source=None):
    picks = {r["id"]: r for r in records(path, "pick")}
    rows = []
    for o in records(path, "outcome"):
        p = picks.get(o["id"])
        if not p or o.get("r") is None:
            continue
        if start and o["date"] < start or end and o["date"] > end:
            continue
        if source and p.get("source") != source:
            continue
        row = dict(p)
        row.update({k: o[k] for k in ("result", "r", "win", "mfe_r", "mae_r", "exit", "exit_time")})
        rows.append(row)
    return rows


def summary(rs):
    n = len(rs)
    if not n:
        return {"trades": 0}
    wins = [r for r in rs if r > 0]
    losses = [r for r in rs if r <= 0]
    eq = peak = dd = 0.0
    for r in rs:
        eq += r
        peak = max(peak, eq)
        dd = min(dd, eq - peak)
    gl = -sum(losses)
    return {"trades": n, "win_rate": round(len(wins) / float(n), 3),
            "avg_r": round(sum(rs) / n, 3), "total_r": round(sum(rs), 2),
            "profit_factor": round(sum(wins) / gl, 2) if gl > 0 else None,
            "max_drawdown_r": round(dd, 2)}


def by_card(rows):
    groups = {}
    for r in sorted(rows, key=lambda x: (x["date"], x["signal_ts"])):
        groups.setdefault(r["card"], []).append(r["r"])
    return {k: summary(v) for k, v in sorted(groups.items())}


def by_field(rows, field):
    groups = {}
    for r in rows:
        key = r.get(field)
        if isinstance(key, dict):
            key = key.get("label")
        groups.setdefault(str(key), []).append(r["r"])
    return {k: summary(v) for k, v in sorted(groups.items())}


def agreement(rows, window_minutes=30):
    """Picks of the same stock on the same day by different cards, within the window
    of each other, form a cluster (descriptive). by_agreement and pairs are TRADABLE:
    each pick is grouped by how many cards had already agreed when it fired, and
    scored at its own entry; a pair's result is the later (confirming) pick."""
    by_key = {}
    for r in rows:
        by_key.setdefault((r["date"], r["symbol"]), []).append(r)
    clusters, size_r, pairs = [], {}, {}
    for (d, sym), group in by_key.items():
        group.sort(key=lambda x: x["signal_ts"])
        cur = []
        for r in group + [None]:
            if r is not None and (not cur or r["signal_ts"] - cur[0]["signal_ts"] <= window_minutes * 60):
                cur.append(r)
                continue
            if cur:
                cards = sorted({x["card"] for x in cur})
                avg = sum(x["r"] for x in cur) / len(cur)
                clusters.append({"date": d, "symbol": sym, "cards": cards, "size": len(cards),
                                 "first": cur[0]["time"], "avg_r": round(avg, 3)})
            cur = [r] if r is not None else []
        # TRADABLE agreement: each pick counts only the cards that had ALREADY picked this
        # stock within the window when it fired, and is scored at its OWN entry. Scoring a
        # cluster at its first pick would use a confirmation that only arrives later.
        for k, r in enumerate(group):
            before = [x for x in group[:k] if r["signal_ts"] - x["signal_ts"] <= window_minutes * 60
                      and x["card"] != r["card"]]
            n = len({x["card"] for x in before}) + 1
            size_r.setdefault(n, []).append(r["r"])
            for c in sorted({x["card"] for x in before}):
                pairs.setdefault(tuple(sorted((c, r["card"]))), []).append(r["r"])
    picks_per_card = {}
    for r in rows:
        picks_per_card[r["card"]] = picks_per_card.get(r["card"], 0) + 1
    pair_rows = []
    for (a, b), rs in sorted(pairs.items()):
        union = picks_per_card[a] + picks_per_card[b] - len(rs)
        s = summary(rs)
        s.update({"cards": [a, b], "together": len(rs), "overlap": round(len(rs) / float(union or 1), 3)})
        pair_rows.append(s)
    pair_rows.sort(key=lambda x: (-x["together"], x["cards"]))
    return {"clusters": clusters,
            "by_agreement": {str(k): summary(v) for k, v in sorted(size_r.items())},
            "pairs": pair_rows}


def edge_estimate(s, prior_trades=20):
    """Average R shrunk toward zero: a small sample cannot claim much.
    avg_r * n / (n + prior_trades). 20 trades at +0.5R reads as +0.25R."""
    if not s.get("trades"):
        return 0.0
    return round(s["avg_r"] * s["trades"] / float(s["trades"] + prior_trades), 3)


def stats(path=JOURNAL, start=None, end=None, window_minutes=30, source=None, split=None):
    rows = _joined(path, start, end, source)
    out = {"all": summary([r["r"] for r in sorted(rows, key=lambda x: (x["date"], x["signal_ts"]))]),
           "by_card": by_card(rows), "by_mood": by_field(rows, "regime"), "by_family": by_field(rows, "family"),
           "by_time": by_field([dict(r, hour=r["time"][:2] + ":00") for r in rows], "hour"),
           "agreement": agreement(rows, window_minutes)}
    for k, s in out["by_card"].items():
        s["edge_estimate_r"] = edge_estimate(s)
        s["trading_days"] = len({r["date"] for r in rows if r["card"] == k})
        s["graduation"] = graduation(s)
    if split:
        a = [r for r in rows if r["date"] < split]
        b = [r for r in rows if r["date"] >= split]
        out["in_sample"] = by_card(a)
        out["out_of_sample"] = by_card(b)
    return out


def graduation(s, min_days=60, min_trades=100):
    """The shadow-test bar Jose approved on 3 Dec 2026: 60+ trading days, 100+ trades,
    positive after costs. Meeting it only means Jose may decide; nothing is approved here."""
    need = []
    if s.get("trading_days", 0) < min_days:
        need.append("%d more trading days" % (min_days - s.get("trading_days", 0)))
    if s.get("trades", 0) < min_trades:
        need.append("%d more trades" % (min_trades - s.get("trades", 0)))
    if need:
        return "too early (%s)" % ", ".join(need)
    if s.get("total_r", 0) <= 0:
        return "not positive after costs"
    return "meets the graduation bar: Jose decides"


# ---------------------------------------------------------------- the daily report

def day_report(day, path=JOURNAL, streaks_path=STREAKS, flagged=None, window_minutes=30):
    iso = day.isoformat()
    picks = records(path, "pick", iso)
    outs = {o["id"]: o for o in records(path, "outcome", iso)}
    chosen = {c["id"]: c for c in records(path, "choose", iso)}
    fills = records(path, "fill", iso)
    st = core.read_json(streaks_path, {}) or {}
    L = ["# Desk report %s" % iso, ""]
    L.append("%d picks from %d cards. %d chosen to play. Shadow picks were never placed; they are scored "
             "as if taken at the signal bar's close, with costs." % (len(picks), len({p['card'] for p in picks}),
                                                                      len(chosen)))
    L.append("")
    if flagged:
        L.append("## FLAGGED for Jose and Major")
        for c in flagged:
            s = st.get(c, {})
            L.append("- %s: %d losses in a row (last %s)" % (c, s.get("losses_in_a_row", 0),
                                                              "".join(s.get("history", [])[-10:])))
        L.append("")
    L.append("## Picks")
    L.append("")
    L.append("| time | card | symbol | mode | entry | stop | target | result | R | chosen | why |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|")
    for p in sorted(picks, key=lambda x: (x["signal_ts"], x["card"])):
        o = outs.get(p["id"], {})
        c = chosen.get(p["id"])
        L.append("| %s | %s | %s | %s | %.2f | %.2f | %s | %s | %s | %s | %s |" % (
            p["time"], p["card"], p["symbol"], p["mode"], p["entry"], p["stop"],
            "%.2f" % p["target"] if p.get("target") is not None else "close",
            o.get("result", "open"), "%+.2f" % o["r"] if o.get("r") is not None else "",
            ("%s (rec. %s)" % (c["chosen_by"], c["recommended_by"])) if c else "",
            p.get("why", "").replace("|", "/")))
    if fills:
        L.append("")
        L.append("## Real paper fills")
        for f in fills:
            L.append("- %s %s %g %s at %.2f%s" % (f["at"], f["side"], f["qty"], f["symbol"], f["price"],
                                                 (", slippage %+.2f a share" % f["slippage_per_share"])
                                                 if "slippage_per_share" in f else ""))
    rows = [dict(p, **{k: outs[p["id"]][k] for k in ("r", "win")}) for p in picks
            if p["id"] in outs and outs[p["id"]].get("r") is not None]
    ag = agreement(rows, window_minutes)
    multi = [c for c in ag["clusters"] if c["size"] > 1]
    L.append("")
    L.append("## Strategies that agreed today")
    if multi:
        for c in sorted(multi, key=lambda x: -x["size"]):
            L.append("- %s at %s: %s (avg %+.2fR)" % (c["symbol"], c["first"], ", ".join(c["cards"]), c["avg_r"]))
    else:
        L.append("- none")
    L.append("")
    L.append("## Streaks")
    for card, s in sorted(st.items()):
        L.append("- %s: %s%s" % (card, "".join(s.get("history", [])[-10:]) or "-",
                                 "  FLAGGED" if s.get("flagged") else ""))
    L.append("")
    L.append("Not financial advice. Paper trading. Every real order still needs Jose's YES.")
    text = "\n".join(L) + "\n"
    os.makedirs(REPORTS, exist_ok=True)
    rp = os.path.join(REPORTS, iso + ".md")
    with open(rp, "w", encoding="utf-8") as fh:
        fh.write(text)
    return rp, text


def json_dumps(x):
    return json.dumps(x, indent=2, sort_keys=False, default=str)


def today():
    return core.now_ny().date()


def iso_day(text):
    return core.parse_date(text) if text else today()


DAY = datetime.timedelta(days=1)
