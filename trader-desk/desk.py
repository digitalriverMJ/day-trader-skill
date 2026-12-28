#!/usr/bin/env python3
"""trader-desk: the strategy desk for Project Digital River. Standard library only.

    python3 desk.py cards                                   # every rule card and its status
    python3 desk.py scan                                    # today's picks so far, all runnable cards
    python3 desk.py scan --write                            # ... and log them to the journal
    python3 desk.py picks [--date D]                        # the journal's picks for a day
    python3 desk.py recommend p-1a2b3c --by instinct --note "cleanest chart"
    python3 desk.py choose p-1a2b3c [--recommended-by instinct]
    python3 desk.py hand p-1a2b3c                           # -> trader/plan.json for trader-budget
    python3 desk.py fill p-1a2b3c --side buy --qty 8 --price 364.30
    python3 desk.py risk                                    # desk-level check of trader/orders.json
    python3 desk.py kill                                    # kill-switch tickets (never placed here)
    python3 desk.py eod [--date D]                          # the end-of-day robot
    python3 desk.py stats [--split 2025-01-01]              # results, agreement, pairs
    python3 desk.py clear-flag CARD                         # after Jose and Major review a flagged card
    python3 desk.py fetch --start 2024-01-02 --end 2024-12-31        # Alpaca history -> cache
    python3 desk.py backtest --start 2024-01-02 --end 2024-12-31 --split 2024-09-01
    python3 desk.py index cards | now | eod [--date D] | status | clear CARD [--restart]
    python3 desk.py index backtest --start 2016-01-04 --end 2026-12-02 [--fetch]   # QQQ index book
    python3 desk.py paper status | moc [--now "YYYY-MM-DD HH:MM"]   # Card 2's paper trades, MOC exit ticket
    python3 desk.py paper moc-yes i2-noise-band-qqq --yes "YES"     # record Jose's YES to the MOC ticket
    python3 desk.py paper moc-fill [--date D]               # after 16:15: fill approved MOCs at the official close
    python3 desk.py learn forecast                          # log the Time Machine's odds BEFORE the entry
    python3 desk.py learn eod [--date D]                    # the learning loop: score cards and forecasts
    python3 desk.py learn status [--json]                   # the latest running record

Nothing here places an order. Shadow picks are logged and scored only. A pick
from an APPROVED card can be handed to trader-budget -> trader-risk ->
trader-broker, where Jose's YES is still required.
"""

import argparse
import datetime
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import desk_core as core  # noqa: E402
import desk_data as data  # noqa: E402
import desk_journal as journal  # noqa: E402
import desk_risk as drisk  # noqa: E402
import desk_strategies as strat  # noqa: E402
import desk_backtest as bt  # noqa: E402
import desk_index as dix  # noqa: E402
import desk_learn as learn  # noqa: E402
import account_lock  # noqa: E402
import look_gate  # noqa: E402
import desk_guard as guard  # noqa: E402
import desk_paper as paper  # noqa: E402


def out(text):
    sys.stdout.write(text + "\n")


# ---------------------------------------------------------------- bars

def _offline_bars(folder, sym):
    for name in (sym + ".json", sym.upper() + ".json"):
        path = os.path.join(folder, name)
        if os.path.exists(path):
            doc = core.read_json(path)
            return doc if isinstance(doc, list) else data.parse_yahoo(doc)
    return []


def live_bars(symbols, cfg, offline=None):
    days = min(int(cfg.get("history_days", 20)) + 2, 59)
    got, errors = {}, []
    for s in symbols:
        try:
            got[s] = _offline_bars(offline, s) if offline else data.yahoo_bars(s, days, 300)
        except core.DeskError as e:
            errors.append("%s: %s" % (s, e))
            got[s] = []
    return got, errors


def split_days(bars, day):
    by = {}
    for d in core.days_in(bars):
        by[d] = core.regular(bars, d)
    today = by.pop(day, [])
    return today, {d: b for d, b in by.items() if d < day}


def picks_at(cfg, cards, day, now_ts, bars):
    idx_sym = cfg["index_symbol"]
    idx_today, idx_hist = split_days(bars.get(idx_sym, []), day)
    pc = idx_hist[max(idx_hist)][-1]["c"] if idx_hist else None
    ctxs = []
    for s in cfg["universe"]:
        today, hist = split_days(bars.get(s, []), day)
        if today:
            ctxs.append(strat.Ctx(s, day, today, now_ts, hist, idx_today))
    sec = core.interval_of(idx_today) if len(idx_today) > 1 else 300
    return strat.run_cards(cards, ctxs, int(cfg.get("picks_per_card", 3)),
                           lambda ts: strat.regime(idx_today, day, ts, pc, sec))


# ---------------------------------------------------------------- commands

def cmd_cards(a, cfg):
    cards = strat.load_cards(a.cards)
    out("%-24s %-16s %-20s %s" % ("card", "status", "family", "name"))
    for c in cards:
        out("%-24s %-16s %-20s %s" % (c["id"], c["status"], c.get("family", ""), c["name"]))
    n = sum(1 for c in cards if c["status"] in strat.RUNNABLE)
    out("\n%d runnable (draft = shadow only, approved = may be offered). Approve a card by setting "
        "status \"approved\", approved_by and approved_on in its file." % n)


def cmd_scan(a, cfg):
    now = core.parse_now(a.now)
    day = now.date()
    if not a.offline and core.session(day) is None:
        out("Market closed on %s: nothing to scan." % day)
        return 0
    cards = strat.load_cards(a.cards, only_runnable=True)
    bars, errors = live_bars(cfg["universe"] + [cfg["index_symbol"]], cfg, a.offline)
    now_ts = core.ts_of(core.eastern_to_utc(now))
    picks = picks_at(cfg, cards, day, now_ts, bars)
    for e in errors:
        out("data: " + e)
    if a.write:
        new = journal.log_picks(picks, day, a.journal, now)
        out("logged %d new pick(s) to %s" % (len(new), a.journal))
        picks = [p for p in journal.records(a.journal, "pick", day.isoformat())]
    if a.json:
        out(journal.json_dumps(picks))
        return 0
    out("Desk scan %s %s New York, %d cards, %d stocks. Data: %s, can lag." % (
        day, now.strftime("%H:%M"), len(cards), len(cfg["universe"]), "offline" if a.offline else "Yahoo 5-minute"))
    show_picks(picks)
    return 0


def show_picks(picks):
    if not picks:
        out("No picks yet.")
        return
    cur = None
    for p in sorted(picks, key=lambda x: (x["card"], x["signal_ts"])):
        if p["card"] != cur:
            cur = p["card"]
            out("\n%s (%s, %s)" % (p["card"], p.get("card_name", ""), p["mode"].upper()))
        tgt = "%.2f" % p["target"] if p.get("target") is not None else "close"
        mood = (p.get("regime") or {}).get("label", "")
        out("  %s %-6s entry %.2f stop %.2f target %s  %s  %s%s" % (
            p["time"], p["symbol"], p["entry"], p["stop"], tgt, mood, p.get("why", ""),
            ("  [%s]" % p["id"]) if p.get("id") else ""))


def cmd_picks(a, cfg):
    day = journal.iso_day(a.date)
    show_picks(journal.records(a.journal, "pick", day.isoformat()))


def cmd_recommend(a, cfg):
    r = journal.recommend(a.id, a.by, a.note or "", a.journal)
    out("recorded: %s recommended %s" % (r["by"], r["id"]))


def cmd_choose(a, cfg):
    r = journal.choose(a.id, a.by, a.recommended_by, a.note or "", a.journal)
    out("recorded: %s chose %s %s (pick %d of card %s), recommended by %s"
        % (r["chosen_by"], r["symbol"], r["id"], r["rank_in_card"], r["card"], r["recommended_by"]))


def cmd_hand(a, cfg):
    p = journal._find_pick(a.journal, a.id)
    cards = {c["id"]: c for c in strat.load_cards(a.cards)}
    card = cards.get(p["card"])
    if not card or card["status"] != "approved":
        raise core.DeskError("card %s is %s: only an APPROVED card's picks go to the order path. Its picks "
                             "stay in shadow mode." % (p["card"], card["status"] if card else "missing"))
    st = core.read_json(journal.STREAKS, {}) or {}
    if st.get(p["card"], {}).get("flagged"):
        raise core.DeskError("card %s is flagged: Jose and Major clear it first (clear-flag)" % p["card"])
    plan = drisk.plan_from_pick(p, cfg.get("flat_by", "15:55"))
    core.write_json(a.plan, plan)
    out("wrote %s for %s (%s). Next: trader-timemachine (optional), trader-budget, trader-risk, "
        "desk.py risk, trader-broker. Nothing is placed without Jose's YES." % (a.plan, p["symbol"], p["card"]))


def cmd_fill(a, cfg):
    r = journal.fill(a.id, a.side, a.qty, a.price, a.journal)
    out("recorded fill: %s %g %s at %.2f" % (r["side"], r["qty"], r["symbol"], r["price"]))


def cmd_risk(a, cfg):
    doc = core.read_json(a.orders, None)
    if not doc:
        raise core.DeskError("no %s: run trader-budget first" % a.orders)
    orders = doc.get("orders", [])
    plan = core.read_json(a.plan, {}) or {}
    for o in orders:
        if plan.get("desk_card") and str(o.get("symbol", "")).upper() == str(plan.get("symbol", "")).upper():
            o.setdefault("desk_card", plan["desk_card"])
    day = core.parse_now(a.now).date()
    res = drisk.check(orders, cfg, day, core.read_json(a.portfolio, None), core.read_json(a.state, None),
                      core.read_jsonl(a.journal), core.read_json(journal.STREAKS, {}))
    bad = 0
    for o, verdict, reasons in res:
        out("%s  %s %s %s" % (verdict, o.get("side", ""), o.get("qty", ""), o.get("symbol", "")))
        for r in reasons:
            out("      " + r)
        bad += verdict == "BLOCK"
    out("\nDesk check only. trader-risk still checks each order; trader-broker still needs Jose's YES.")
    return 1 if bad else 0


def cmd_kill(a, cfg):
    doc = drisk.kill_tickets(core.read_json(a.portfolio, None))
    core.write_json(drisk.KILL, doc)
    out("KILL SWITCH tickets written to %s. Nothing placed." % drisk.KILL)
    for t in doc["tickets"]:
        out("  %d. %s  (%s)" % (t["step"], t["plain"], t["tool"]))
    out(doc["note"])


def cmd_eod(a, cfg):
    day = journal.iso_day(a.date)
    picks = journal.records(a.journal, "pick", day.isoformat())
    syms = sorted({p["symbol"] for p in picks})
    bars = {}
    for s in syms:
        if a.offline:
            b = _offline_bars(a.offline, s)
        elif a.source == "alpaca":
            b = data.alpaca_bars([s], day, day, 300).get(s, [])
        else:
            b = data.yahoo_bars(s, 5, 300)
        bars[s] = core.regular(b, day)
    outs = journal.score_day(day, bars, cfg.get("costs", {}), a.journal, cfg.get("risk_usd_per_trade"))
    st, flagged = journal.update_streaks(day, outs, int(cfg.get("flag_after_losses_in_a_row", 3)), journal.STREAKS)
    path, text = journal.day_report(day, a.journal, journal.STREAKS, flagged, int(cfg.get("agreement_minutes", 30)))
    out(text)
    out("report: %s" % path)
    if flagged:
        out("\nFLAG for Jose and Major: %s" % ", ".join(flagged))
    return 0


def cmd_stats(a, cfg):
    s = journal.stats(a.journal, a.start, a.end, int(cfg.get("agreement_minutes", 30)), a.source, a.split)
    if a.json:
        out(journal.json_dumps(s))
        return 0
    al = s["all"]
    out("All picks: %s" % _line(al))
    out("\nBy card (edge = average R shrunk toward zero for small samples):")
    for k, v in s["by_card"].items():
        out("  %-24s %s  edge %+.3fR  [%s]" % (k, _line(v), v.get("edge_estimate_r", 0), v.get("graduation", "")))
    for title, key in (("By market mood", "by_mood"), ("By hour", "by_time")):
        out("\n%s:" % title)
        for k, v in s[key].items():
            out("  %-12s %s" % (k, _line(v)))
    ag = s["agreement"]
    out("\nBy how many cards agreed (same stock, same day, within %s minutes):" % cfg.get("agreement_minutes", 30))
    for k, v in ag["by_agreement"].items():
        out("  %s card(s): %s" % (k, _line(v)))
    out("\nPairs that picked together most:")
    for p in ag["pairs"][:15]:
        out("  %-40s together %3d, overlap %.0f%%, %s" % (" + ".join(p["cards"]), p["together"],
                                                            p["overlap"] * 100, _line(p)))
    if a.split:
        out("\nOut of sample (from %s), the only numbers to judge by:" % a.split)
        for k, v in s["out_of_sample"].items():
            out("  %-24s %s" % (k, _line(v)))
    out("\nA few cards will look good by luck alone. Trust out-of-sample results with many trades.")


def _line(v):
    if not v.get("trades"):
        return "no trades"
    return "%4d trades, win %.0f%%, avg %+.2fR, total %+.1fR, PF %s, max DD %.1fR" % (
        v["trades"], v["win_rate"] * 100, v["avg_r"], v["total_r"],
        "%.2f" % v["profit_factor"] if v.get("profit_factor") else "n/a", v["max_drawdown_r"])


def cmd_clear(a, cfg):
    journal.clear_flag(a.card, journal.STREAKS)
    out("cleared the flag on %s" % a.card)


def cmd_fetch(a, cfg):
    cache = data.Cache(a.cache)
    syms = cfg["universe"] + [cfg["index_symbol"]]
    n = data.ensure_history(cache, syms, core.parse_date(a.start), core.parse_date(a.end))
    out("cache up to date (%d symbol-days fetched) in %s" % (n, a.cache))


def cmd_backtest(a, cfg):
    cache = data.Cache(a.cache)
    syms = a.symbols.split(",") if a.symbols else cfg["universe"]
    start, end = core.parse_date(a.start), core.parse_date(a.end)
    if a.fetch:
        data.ensure_history(cache, syms + [cfg["index_symbol"]], start, end)
    cards = strat.load_cards(a.cards, only_runnable=True)
    days = list(data.date_range(start, end))
    path = os.path.join("trader", "desk", "backtest", (a.name or "%s_%s" % (a.start, a.end)) + ".jsonl")
    if os.path.exists(path) and not a.append:
        os.remove(path)

    def bars_for(s, d):
        return cache.day(s, d) or []

    def prog(n, total, d, k):
        if n % 20 == 0 or n == total:
            sys.stderr.write("  %d/%d days (%s), %d picks\n" % (n, total, d, k))

    picks, outs = bt.run(cards, syms, cfg["index_symbol"], bars_for, days, cfg, path, progress=prog)
    out("backtest: %d picks, %d scored, journal %s\n" % (len(picks), len(outs), path))
    a.journal, a.source, a.json = path, None, False
    a.start = a.end = None
    return cmd_stats(a, cfg)


# ---------------------------------------------------------------- the index book (QQQ, shadow only)

def _offline_minutes(offline, sym):
    path = os.path.join(offline, sym + "-index.json")
    if not os.path.exists(path):
        return {}, {}
    doc = core.read_json(path)
    by = {}
    for b in doc["minute"]:
        by.setdefault(core.ny_of_ts(b["t"]).date(), []).append(b)
    return by, doc.get("daily") or {}


def _index_series(book, start, end, cache_root, fetch=True, offline=None, others=()):
    """others: the extra symbols a mix card needs (SPY, the big five), minute bars only."""
    sym = book["symbol"]
    if offline:
        by, daily = _offline_minutes(offline, sym)
        if not by:
            raise core.DeskError("no %s-index.json in %s" % (sym, offline))
        extra = {o: _offline_minutes(offline, o)[0] for o in others}
        days = sorted(d for d in by if start <= d <= end)
        return dix.Series(days, lambda d: by.get(d, []), daily,
                          {o: (lambda d, m=m: m.get(d, [])) for o, m in extra.items()})
    cache = data.Cache(cache_root, 60)
    if fetch:
        data.ensure_history(cache, [sym] + list(others), start, end)
    daily = data.alpaca_daily(sym, start - datetime.timedelta(days=30), end)
    days = [core.parse_date(k) for k in sorted(daily) if start.isoformat() <= k <= end.isoformat()]
    return dix.Series(days, lambda d: cache.day(sym, d) or [], daily,
                      {o: (lambda d, o=o: cache.day(o, d) or []) for o in others})


def _mix_needs(cards):
    """Extra symbols and history (calendar days) the loaded mix cards need, if any."""
    if any(c["family"] == "mix" for c in cards):
        return list(dix.mixm.OTHER_SYMBOLS), 130
    return [], 40


def cmd_index(a, cfg):
    book = dix.book_cfg(cfg)
    state_path = a.state or dix.STATE
    state = core.read_json(state_path, {}) or {}
    if a.action == "cards":
        out("%-30s %-8s %-10s %-18s %s" % ("card", "status", "role", "family", "name"))
        for c in dix.load_cards(a.index_cards):
            out("%-30s %-8s %-10s %-18s %s" % (c["id"], c["status"], c.get("role", ""), c["family"], c["name"]))
        out("\nIndex book: %s only, long and short, SHADOW ONLY (never offered, never placed)." % book["symbol"])
        return 0
    if a.action == "status":
        out("Index book status (shadow). Flag at %s%% drawdown, stop at %s%%. Graduation: %s+ trading days, "
            "%s+ trades, positive after costs; then Jose decides." % (
                book["flag_drawdown_pct"], book["stop_drawdown_pct"], book["graduation"]["min_trading_days"],
                book["graduation"]["min_trades"]))
        for c in dix.load_cards(a.index_cards):
            s = state.get(c["id"])
            if not s:
                out("  %-30s not started" % c["id"])
                continue
            out("  %-30s %-8s %3d days %4d trades %+6.2f%%  drawdown %.1f%% (worst %.1f%%)  %s" % (
                c["id"], s["status"], s["days"], s["trades"], (s["equity"] / float(book["start_equity"]) - 1) * 100,
                s.get("dd_pct", 0), s["max_dd_pct"], dix.graduation(s, book)))
        return 0
    if a.action == "clear":
        if not a.card or a.card not in state:
            raise core.DeskError("no running record for %r" % a.card)
        s = state[a.card]
        if a.restart:
            core.append_jsonl(a.index_journal, {"kind": "index_restart", "card": a.card, "at": journal.stamp(),
                                                "old": {k: s[k] for k in ("equity", "days", "trades", "status")}})
            del state[a.card]
            out("%s restarted from zero (the old record stays in the journal)." % a.card)
        elif s["status"] == "flagged":
            s["status"] = "running"
            out("%s: flag cleared after review." % a.card)
        else:
            out("%s is %s: a stopped card is only restarted (--restart), never just cleared." % (a.card, s["status"]))
            return 0
        core.write_json(state_path, state)
        return 0
    cards = dix.load_cards(a.index_cards, only_running=True)
    others, lookback = _mix_needs(cards)
    if a.action == "backtest":
        if not (a.start and a.end):
            raise core.DeskError("index backtest needs --start and --end")
        start, end = core.parse_date(a.start), core.parse_date(a.end)
        # a mix warms up inside the window (F1 needs 60 sessions first), as in the research run
        series = _index_series(book, start, end, a.cache, a.fetch, a.offline, others)
        path = os.path.join(dix.BOOK_DIR, "backtest-%s_%s.jsonl" % (a.start, a.end))
        if os.path.exists(path):
            os.remove(path)
        res, st = dix.run_days(cards, series, book, path)
        out("Index book backtest %s to %s, %s 1-minute bars, costs %s cent(s) + $%s a share. Journal %s" % (
            a.start, a.end, book["symbol"], book["costs"]["slippage_cents"], book["costs"]["commission_per_share"], path))
        for c in cards:
            r, d = res[c["id"]]
            s = dix.stats(r, d)
            out("  %-30s trades %4d  total %+.1f%%  Sharpe %s  t %s  max DD %s%%  (%s)" % (
                c["id"], st.get(c["id"], {}).get("trades", 0), s.get("total_pct", 0), s.get("sharpe"), s.get("t"),
                s.get("max_dd_pct"), c.get("role", "")))
            out("      by year: %s" % s.get("by_year"))
        out("Simulated results on past data. Many variants have been tried: luck alone can reach t near 3.")
        return 0
    day = journal.iso_day(a.date)
    start = day - datetime.timedelta(days=lookback if a.action == "eod" else 40)
    if a.action == "now":
        series = _index_series(book, start, day - datetime.timedelta(days=1), a.cache, not a.offline, a.offline)
        series.days = [d for d in series.days if d < day]
        if a.offline:
            today = []
        elif a.source == "alpaca":
            today = data.alpaca_bars([book["symbol"]], day, day, 60, feed=a.feed).get(book["symbol"], [])
        else:
            today = data.yahoo_bars(book["symbol"], 1, 60)
        res, n = dix.score_one_day(cards, series, day, book, state, today_bars=today, final=False)
        out("Index book NOW (%d one-minute bars today, %s). SHADOW ONLY." % (
            n, "Alpaca %s" % a.feed.upper() if a.source == "alpaca" and not a.offline else "Yahoo, can lag"))
        for r in res:
            pos = r["open"]
            lv = ""
            if pos and pos.get("stop") is not None and pos.get("target") is not None:
                lv = " (stop %.2f, target %.2f)" % (pos["stop"], pos["target"])
            out("  %-30s %s  closed today: %d trade(s) %+.2f%%" % (
                r["card"], ("%s since %s at %.2f%s" % ("LONG" if pos["side"] > 0 else "SHORT", core.hm(pos["entry_t"]),
                                                      pos["entry"], lv)) if pos else "flat", len(r["trades"]), r["ret"] * 100))
            if r.get("info", {}).get("note"):
                out("  %-30s %s" % ("", r["info"]["note"]))
        return 0
    if a.action == "eod":
        series = _index_series(book, start, day, a.cache, not a.offline, a.offline, others)
        if day not in series.days:
            out("No %s session in the data for %s (closed day, or the data is not out yet)." % (book["symbol"], day))
            return 0
        # a card's forward test starts on its "forward_from" date (if it has one), never earlier
        cards = [c for c in cards if c.get("forward_from", "") <= day.isoformat()]
        res, n = dix.score_one_day(cards, series, day, book, state)
        if n < (150 if dix.is_early_close(day) else 300):
            out("Only %d one-minute bars for %s: the session is not complete yet. Nothing scored." % (n, day))
            return 0
        flags = []
        for r in res:
            if r["date"] in (state.get(r["card"]) or {}).get("dates", []):
                out("%s already scored for %s: skipped." % (r["card"], r["date"]))
                continue
            change = dix.apply(state, r, book)
            if change:
                r["status_change"] = change
                flags.append("%s %s" % (r["card"], change))
            core.append_jsonl(a.index_journal, r)
        core.write_json(state_path, state)
        path, text = dix.report(day, res, state, book)
        out(text)
        out("report: %s" % path)
        if flags:
            out("\nFOR JOSE AND MAJOR: " + "; ".join(flags))
        return 0
    raise core.DeskError("unknown index action %r" % a.action)


def cmd_paper(a, cfg):
    """Paper lines (Jose's YES on every order): Card 2's market-on-close exit, approved 4 Dec 2026."""
    pc = paper.paper_cfg(cfg)
    doc = paper.read(a.paper)
    now = core.parse_now(a.now)
    day = journal.iso_day(a.date) if a.date else now.date()
    early = dix.is_early_close(day)
    if a.action == "status":
        rows = [t for t in doc.get("trades", []) if t.get("date") == day.isoformat()]
        out("Paper trades %s (%s): %d" % (day, paper.SIM_SOURCE, len(rows)))
        for t in rows:
            x = t.get("exit")
            out("  %-24s %-5s %s at %s %.2f -> %s" % (
                t["card"], t["side"].upper(), t["shares"], t["sim_entry"]["time"], float(t["sim_entry"]["price"]),
                ("%s %.2f (%s) %+.2f USD" % (x["time"], float(x["price"]), x.get("reason", ""), x.get("pnl_usd", 0)))
                if x else ("open, MOC approved at %s" % t["exit_order"].get("yes_at") if t.get("exit_order") else "open")))
        return 0
    if a.action == "moc":
        if core.session(now.date()) is None:
            out("No session today (%s): no MOC ticket." % now.date())
            return 0
        lines = paper.moc_lines(doc, now, pc, dix.is_early_close(now.date()))
        out("\n".join(lines) if lines else "No open paper trade of %s today: no MOC ticket." % ", ".join(pc["moc_exit_cards"]))
        return 0
    if a.action == "moc-yes":
        t = paper.approve(doc, a.card, now, a.yes, pc, dix.is_early_close(now.date()))
        core.write_json(a.paper, doc)
        o = t["exit_order"]["order"]
        out("Recorded Jose's YES at %s: %s %s %s market-on-close for %s. SIMULATED while the connector refuses "
            "orders; filled at the official close after 16:15 (desk.py paper moc-fill)." % (
                t["exit_order"]["yes_at"], o["side"].upper(), o["qty"], o["symbol"], t["card"]))
        return 0
    if a.action == "moc-fill":
        todo = paper.pending(doc, day)
        if not todo:
            out("No approved MOC exits waiting for %s." % day)
            return 0
        if day == now.date() and not paper.is_after_close(now, early):
            out("The closing auction for %s has not happened yet: nothing filled." % day)
            return 0
        try:
            px = paper.official_close(pc["symbol"], day, a.offline)
        except core.DeskError as e:
            out("Official close for %s not available yet (%s): nothing filled; try again after 16:15." % (day, e))
            return 0
        if px is None:
            out("Official close for %s not out yet: nothing filled; try again after 16:15." % day)
            return 0
        done = paper.fill(doc, day, px, "13:00" if early else "16:00")
        core.write_json(a.paper, doc)
        for t in done:
            out("%s %s %s: MOC filled at the official close %.2f, %+.2f USD (%s)." % (
                t["card"], t["side"].upper(), t["shares"], px, t["exit"]["pnl_usd"], paper.SIM_SOURCE))
        return 0
    raise core.DeskError("unknown paper action %r" % a.action)


# ---------------------------------------------------------------- MIX-A on paper: the minute watcher

MIX_ALERTS = os.path.join("trader", "desk", "mix_alerts.json")
ACTION = {("enter", 1): "BUY", ("enter", -1): "SELL SHORT", ("exit", 1): "SELL", ("exit", -1): "BUY TO COVER"}


def _mix_today(a, sym, day):
    if a.offline:
        return [b for b in _offline_minutes(a.offline, sym)[0].get(day, [])]
    if getattr(a, "source", "yahoo") == "alpaca":
        return data.alpaca_bars([sym], day, day, 60, feed=a.feed).get(sym, [])
    return [b for b in data.yahoo_bars(sym, 1, 60) if core.ny_of_ts(b["t"]).date() == day]


def _mix_setup(a, cfg, day):
    book = dix.book_cfg(cfg)
    card = [c for c in dix.load_cards(dix.MIX_DIR) if c["id"] == a.card][0]
    series = _index_series(book, day - datetime.timedelta(days=130), day - datetime.timedelta(days=1), a.cache,
                           not a.offline, a.offline, list(dix.mixm.OTHER_SYMBOLS))
    series.days = [d for d in series.days if d < day]
    hist = dix.history_before(series, day)
    prev = [k for k in series.dkeys if k < day.isoformat()]
    prev_close = series.daily[prev[-1]]["c"] if prev else None
    daily_prev = [series.daily[k] for k in prev[-12:]]
    return book, card, series, hist, prev_close, daily_prev


def _mix_events(a, setup, day, t_now):
    book, card, series, hist, prev_close, daily_prev = setup
    bars = dix.session_bars(_mix_today(a, book["symbol"], day), day)
    others = {s: dix.session_bars(_mix_today(a, s, day), day) for s in dix.mixm.OTHER_SYMBOLS}
    md = dix.mixm.MixData(series, dix)
    ctx = md.context(day, bars, hist, prev_close, 0.0, daily_prev)
    ctx["spy"], ctx["big5"] = others.get("SPY") or None, {s: others.get(s) or None for s in dix.mixm.BIG5}
    evs = dix.mixm.open_tickets(card, ctx, dix)
    setup46 = dix.mixm.card46_setup(card, ctx, dix, t_now) if t_now >= core.ts_at(day, "09:31") else None
    if setup46:
        evs.append(setup46)
    if t_now >= core.ts_at(day, "09:31"):
        evs += dix.mixm.live_events(card, ctx, dix, t_now)
    return evs, len(dix.mixm.closed(bars, t_now))


def _mix_line(e):
    if e["kind"] == "open_to_close":
        return ("%s: %s %d QQQ market-on-open, out market-on-close (yesterday's close %.2f). The YES covers "
                "both orders." % (e["member"], "BUY" if e["side"] > 0 else "SELL SHORT", e["shares"], e["ref_price"]))
    if e["kind"] == "setup":
        return ("%s: armed (%s). Buy-stop %d QQQ at %.2f and sell-short-stop %d at %.2f, each with its stop at the "
                "other band, entries until 10:29, cancel the other side on a fill, 1R trailing stop, flat by 15:59."
                % (e["member"], ", ".join(e["why"]), e["shares"], e["upper"], e["shares"], e["lower"]))
    act = ACTION[(e["kind"], e["side"])]
    lv = ""
    if e["kind"] == "enter" and e.get("stop") is not None:
        lv = ", stop %.2f" % e["stop"] + (", target %.2f" % e["target"] if e.get("target") is not None else "")
    note = " [%s]" % e["note"] if e.get("note") else ""
    if e["kind"] == "enter":
        note = (" [the YES covers its exit: %s, and flat by 15:59]" % (
            "the bracket legs" if e["member"] in dix.mixm.BROKER_EXITS else "the rule's exit at a later minute"))
    return "%s %s: %s %d QQQ (rule price %.2f%s)%s" % (e["time"], e["member"], act, e["shares"], e["rule_price"], lv, note)


def cmd_mix(a, cfg):
    now = core.parse_now(a.now)
    day = core.parse_date(a.date) if a.date else now.date()
    setup = _mix_setup(a, cfg, day)
    alerts = core.read_json(a.alerts, {}) or {}
    seen = set(alerts.get(day.isoformat(), []))
    errors = 0
    while True:
        now = core.parse_now(a.now)
        t_now = core.ts_at(day, now.strftime("%H:%M"))
        try:
            evs, n = _mix_events(a, setup, day, t_now)
            errors = 0
        except core.DeskError as e:
            errors += 1
            out("mix: data problem (%s)%s" % (e, "; giving up" if errors >= 5 else "; trying again next minute"))
            if a.action != "watch" or errors >= 5:
                return 1
            evs, n = [], 0
        new = [e for e in evs if e["key"] not in seen]
        if a.action == "now" or new:
            out("MIX-A %s %s (%d closed 1-minute bars). Paper tickets need Jose's YES each; $750 daily loss limit "
                "across all paper lines." % (day, now.strftime("%H:%M"), n))
            for e in (evs if a.action == "now" else new):
                out("  %s%s" % ("NEW  " if e["key"] not in seen else "seen ", _mix_line(e)))
            if not evs:
                out("  nothing due")
        if new and (a.action == "watch" or a.mark):
            seen |= {e["key"] for e in new}
            alerts[day.isoformat()] = sorted(seen)
            core.write_json(a.alerts, alerts)
        if a.action == "now" or new:
            return 0
        if now.strftime("%H:%M") >= a.until or a.now:
            out("mix watch: ended at %s, nothing new." % now.strftime("%H:%M"))
            return 0
        time.sleep(max(5, 80 - now.second))


def cmd_learn(a, cfg):
    """The learning loop (shadow only): scores cards against their backtests and the Time Machine's odds."""
    if a.action == "forecast":
        rec = learn.log_forecast(a.tm, a.forecasts, core.parse_now(a.now) if a.now else None)
        if rec is None:
            out("already logged: this plan's forecast is in %s" % a.forecasts)
            return 0
        out("logged %s %s: target first %.0f%%, stop first %.0f%%, neither %.0f%%%s" % (
            rec["symbol"], rec["date"], 100 * rec["p_target"], 100 * rec["p_stop"], 100 * rec["p_neither"],
            "" if rec["on_time"] else "  -- LATE (after the entry time): kept, never counted"))
        return 0
    if a.action == "status":
        rec = core.read_json(a.record, None)
        if not rec:
            out("no record yet: run desk.py learn eod")
            return 0
        out(learn.json_dumps(rec) if a.json else learn.report(rec)[1])
        return 0
    day = journal.iso_day(a.date)
    fcs = [r for r in core.read_jsonl(a.forecasts) if r.get("kind") == "forecast" and r["date"] == day.isoformat()]
    bars = {}
    for s in sorted({r["symbol"] for r in fcs}):
        if a.offline:
            b = _offline_bars(a.offline, s)
        elif a.source == "alpaca":
            b = data.alpaca_bars([s], day, day, 300).get(s, [])
        else:
            b = data.yahoo_bars(s, 5, 300)
        bars[s] = core.regular(b, day)
    rec = learn.run(day, a.journal, a.index_journal, a.baselines, a.forecasts, bars, a.record)
    path, text = learn.report(rec)
    out(text)
    out("report: %s" % path)
    drift = [c for c, v in rec["cards"].items() if v["verdict"].startswith("DRIFT")]
    if drift:
        out("\nDRIFT for Jose and Major to review (no card was changed): %s" % ", ".join(drift))
    return 0


# ---------------------------------------------------------------- trend gate v2 (TREND_GATE.md)
# Jose's Rule Number One: a falling market gets shorts only, a rising market longs only, on every line.
# v2 (14 Dec 2026, before Tuesday 15 Dec): each line uses the trend filter that PASSED for it in Friday's
# batch 95 (research/run_batch95.py, same definitions), and Jose's OPEN READ covers the bell to 10:30.

def card_filter(card):
    """The batch 95 filter for a line. Lines where no filter passed get F1 (Jose's channel rule)."""
    c = (card or "").lower()
    if "-mp" in c:
        return "F1"                      # MP lines: nothing passed; F1 by Jose's rule
    if "jb1-bb" in c:
        return "F2"                      # JB-1 v5, 15 Dec 2026 (Jose: "Switch JB-1 to J-F2"; batch 114 J-F2 passed)
    if "control" in c or "i2c" in c or "jb" in c or "46" in c:
        return "F4"                      # control, JB: F4 passed; Card 46: F4 so it is covered from 10:00
    if "o1" in c or "lag1" in c or "vc-" in c:
        return "F2"                      # O1, lag-1: F2 passed
    return "F1"                          # Card 2 (F1 passed), v1, M retest and everything else


def _dir(cond_down, cond_up):
    return "DOWN" if cond_down else ("UP" if cond_up else "NEUTRAL")


def trend_read(sym, now_ts=None, day=None):
    """Every trend read at now_ts from bars that have CLOSED. Returns a dict; raises on missing data."""
    day = day or core.now_ny().date()
    now_ts = now_ts or int(time.time())
    today = core.regular(data.alpaca_bars([sym], day, day, seconds=60, feed="iex").get(sym) or [], day)
    m1 = core.completed(today, now_ts, 60)
    if not m1:
        raise core.DeskError("no completed 1-minute bar today")
    open_ts = core.ts_at(day, "09:30")
    mins = (now_ts - open_ts) // 60
    r = {"time": core.hm(now_ts), "last": m1[-1]["c"]}
    # OPEN READ (Jose, 14 Dec, new and NOT backtested): 10-minute bars from 09:30; the last two completed.
    m10 = core.completed(core.aggregate(m1, 600), now_ts, 600)
    if len(m10) >= 2:
        a, b = m10[-2], m10[-1]
        r["OPEN"] = _dir(b["h"] < a["h"] and b["l"] < a["l"], b["h"] > a["h"] and b["l"] > a["l"])
    else:
        r["OPEN"] = "NEUTRAL"
    # DAY read (Jose, 14 Dec, new and NOT backtested): "it hits a new market level, and from that point there,
    # we start." The day's latest extreme decides. If the day's high came after the day's low and the last two
    # completed 10-minute bars both have highs below it = DOWN (a seller's market), until a new day high.
    # Mirror: the day's low came last and the last two 10-minute lows are both above it = UP. Else NEUTRAL.
    r["DAY"] = "NEUTRAL"
    if len(m10) >= 3:
        hi_i = max(range(len(m10)), key=lambda i: (m10[i]["h"], i))
        lo_i = min(range(len(m10)), key=lambda i: (m10[i]["l"], -i))
        hi, lo = m10[hi_i]["h"], m10[lo_i]["l"]
        if hi_i > lo_i and hi_i <= len(m10) - 3 and all(x["h"] < hi for x in m10[-2:]):
            r["DAY"] = "DOWN"
        elif lo_i > hi_i and lo_i <= len(m10) - 3 and all(x["l"] > lo for x in m10[-2:]):
            r["DAY"] = "UP"
        # 14 Dec 11:51 fix: a market making NEW day lows right now (the low is in one of the last two completed
        # 10-minute bars, after the day's high) is falling, not neutral; new day highs after the low = rising.
        elif lo_i > hi_i and lo_i >= len(m10) - 2:
            r["DAY"] = "DOWN"
        elif hi_i > lo_i and hi_i >= len(m10) - 2:
            r["DAY"] = "UP"
        r["day_high"], r["day_low"] = hi, lo
    # F1: last two completed 30-minute bars; never blocks before 10:30.
    m30 = core.completed(core.aggregate(m1, 1800), now_ts, 1800)
    if mins >= 60 and len(m30) >= 2:
        a, b = m30[-2], m30[-1]
        r["F1"] = _dir(b["h"] < a["h"] and b["l"] < a["l"], b["h"] > a["h"] and b["l"] > a["l"])
    else:
        r["F1"] = "NEUTRAL"
    # history for F2 (5-minute EMA50) and F4 (yesterday's close): the last ~12 calendar days, full market feed
    cache = os.path.join(os.path.dirname(journal.JOURNAL), "cache", "trend_hist_%s_%s.json" % (sym, day.isoformat()))
    hist = core.read_json(cache, None)
    if not hist:
        hist = data.alpaca_bars([sym], day - datetime.timedelta(days=14), day - datetime.timedelta(days=1),
                                seconds=300, feed="sip").get(sym) or []
        if hist:
            core.write_json(cache, hist)
    hist = [b for d in core.days_in(hist) for b in core.regular(hist, d)]
    if not hist:
        raise core.DeskError("no history for the 5-minute average and yesterday's close")
    prev_close = hist[-1]["c"]
    r["prev_close"] = prev_close
    # F4: yesterday's close to the 09:59 close, fixed from 10:00
    pre10 = [b for b in m1 if b["t"] < open_ts + 1800]
    r["F4"] = (_dir(pre10[-1]["c"] < prev_close, pre10[-1]["c"] > prev_close)
               if mins >= 30 and pre10 else "NEUTRAL")
    # F2: close vs session VWAP AND 5-minute EMA50 against 6 bars earlier
    vw = core.vwap_series(m1)[-1]
    m5 = hist + core.completed(core.aggregate(m1, 300), now_ts, 300)
    ema, series = None, []
    for b in m5:
        ema = b["c"] if ema is None else ema + 2.0 / 51 * (b["c"] - ema)
        series.append(ema)
    r["vwap"], r["ema50"] = vw, series[-1]
    last = m1[-1]["c"]
    # G4 inputs (JB-1 v7, batch 137/138): the day's 09:30 open and the last 5-minute EMA50 step (vs the bar before)
    r["day_open"] = m1[0]["o"]
    r["ema50_step"] = (series[-1] - series[-2]) if len(series) >= 2 else 0.0
    r["F2"] = _dir(last < vw and series[-1] < series[-7], last > vw and series[-1] > series[-7])
    # CHOP read (Jose, Tue 15 Dec 2026 ~13:10 ET: "Choppy market F2 is cancelled because it does not allow for JB1
    # to be able to make a position when it sees that there's a huge move. That's a rule now."). Batch 116's
    # XONLY version: from 10:30, CHOP = 4 or more VWAP crosses in the last 60 closed 1-minute bars. A cross = a
    # bar's close on the other side of the session VWAP (at that bar) from the last counted side; the day's first
    # side is not a cross. NOT backtested as an F2 switch: batch 120 (CHOPOFF) tests it.
    vws = core.vwap_series(m1)
    crosses, side = [], None
    for b, v in zip(m1, vws):
        s = 1 if b["c"] > v else (-1 if b["c"] < v else 0)
        if s and side is not None and s != side:
            crosses.append(b["t"])
        if s:
            side = s
    win0 = m1[-1]["t"] - 59 * 60
    r["vwap_crosses_60"] = sum(1 for t in crosses if t >= win0)
    r["CHOP_OLD"] = bool(mins >= 60 and r["vwap_crosses_60"] >= 4)   # information only, see CHOP_AUTO
    # JOSE, Tue 15 Dec 2026 ~15:40 ET: "If the chop detector is faulty and is not working, then we have to take that
    # one off and create a new one that actually does work." The 4+ VWAP crosses read fires at some point on about
    # 96% of pure random-walk days (simulation) and on 82-97% of real QQQ days (batch 116), so it cannot tell a
    # choppy day from noise. It is OFF: CHOP is never set by it. Choppy days come only from CHOP_DAYS (declared by
    # Jose or Major) until a new detector passes its pre-registered test (batch 130 and after).
    r["CHOP"] = bool(CHOP_AUTO and r["CHOP_OLD"])
    return r


F2_OFF_DAYS = {"2026-12-15"}      # Jose, 15 Dec 2026 ~13:12 ET: "F2 is off for today"
# Jose, Tue 15 Dec 2026 ~13:18 ET: "If it's a choppy day, nothing is blocked. Not buying, no selling. You're just now
# trying to get the best position because it's a choppy market." On a CHOP day (listed here) or while the CHOP read
# is on, the trend gate blocks nothing on any line (DAY, OPEN, F1, F2, F4 all off). NOT backtested.
CHOP_DAYS = {"2026-12-15"}
CHOP_AUTO = False   # the automatic VWAP-crosses chop read is off (Jose, 15 Dec ~15:40: "take that one off")
JB1_G4_FROM = "2026-12-16"   # JB-1 v7 G4 gate in force from this New York date (Jose, 15 Dec ~17:00)


def trend_gate(order, price, card="", now_ts=None, day=None):
    """Rule Number One. Returns a reason to block a NEW entry, or None. Exits never come here.
    Before 10:30 Jose's open read applies to every line; the line's own tested filter applies whenever it
    can see (F1 from 10:30, F4 from 10:00, F2 from the first bar). Either one against the trade blocks it."""
    sym = str(order.get("symbol", "")).upper()
    if sym not in ("QQQ", "TQQQ") or os.environ.get("TREND_GATE", "on") == "off":
        return None
    sig = "QQQ"                          # TQQQ lines read the trend on QQQ, as batch 95 did
    try:
        r = trend_read(sig, now_ts, day)
    except Exception as e:  # fail closed for new entries
        return "trend gate: trend read failed (%s), no new entry" % e
    chop = bool(r.get("CHOP") or (day or core.now_ny().date()).isoformat() in CHOP_DAYS)
    # JOSE'S RULE, Tue 15 Dec 2026 ~15:08 ET, after JB-1's short at 14:51 was reversed by one big green candle:
    # "jb-1 does not trade anymore on choppy days". On a CHOP day (CHOP_DAYS) or while the CHOP read is on,
    # JB-1 takes NO new entry, long or short. Exits are never blocked. Close to batch 116 CBJB-XONLY (near miss,
    # did not pass); not adopted from a test, adopted on Jose's word.
    if chop and "jb1" in str(card).lower():
        return ("trend gate: choppy market (CHOP read %s, %s VWAP crosses in 60 min), JB-1 does not trade on "
                "choppy days (Jose, 15 Dec)" % ("on" if r.get("CHOP") else "off, CHOP day listed",
                                                r.get("vwap_crosses_60")))
    if chop:
        return None                      # choppy market: nothing blocked, longs and shorts (Jose, 15 Dec ~13:18)
    # JB-1 v7, G4 DAY-DIRECTION GATE. Jose, Tue 15 Dec 2026 ~17:00 ET: "Do the back test. If it passes the back
    # test, then we'll run it tomorrow." G4 passed the frozen pass rule in batch 137 (research/run_batch137.py) and
    # 5 of 7 neighbours passed in batch 138 (research/run_batch138.py); card research/cards/jb1-v7-g4.json.
    # JB-1 buys only when the last closed 1-minute price is above the day's 09:30 open AND above VWAP AND the
    # 5-minute EMA50 rose on its last step; shorts the mirror. From JB1_G4_FROM on; exits never come here.
    if "jb1-bb" in str(card).lower() and (day or core.now_ny().date()).isoformat() >= JB1_G4_FROM:
        side0 = str(order.get("side", "")).lower()
        last, op, vw, st = r["last"], r.get("day_open"), r.get("vwap"), r.get("ema50_step", 0.0)
        if op is None or vw is None:
            return "trend gate: G4 inputs missing, no new JB-1 entry"
        if side0 == "buy":
            bad = [n for n, ok in (("below the day's open %.2f" % op, last > op), ("below VWAP %.2f" % vw, last > vw),
                                   ("5-minute EMA50 not rising", st > 0)) if not ok]
        else:
            bad = [n for n, ok in (("above the day's open %.2f" % op, last < op), ("above VWAP %.2f" % vw, last < vw),
                                   ("5-minute EMA50 not falling", st < 0)) if not ok]
        if bad:
            return ("trend gate: G4 (JB-1 v7) blocks a new %s at %s (QQQ %.2f): %s"
                    % ("long" if side0 == "buy" else "short", r["time"], last, ", ".join(bad)))
    side = str(order.get("side", "")).lower()
    against = "DOWN" if side == "buy" else "UP"
    f = card_filter(card)
    names = {"DAY": "day read (lower highs under the day's high, or higher lows over the day's low)",
             "OPEN": "open read (10-minute highs and lows)", "F1": "F1 (30-minute highs and lows)",
             "F2": "F2 (VWAP + 5-minute EMA50)", "F4": "F4 (first half hour vs yesterday's close)"}
    # F4 is fixed all day from 09:59; once the day read sees a direction it rules (Rule Number One).
    checks = ([] if (f == "F4" and r.get("DAY") != "NEUTRAL") else [f]) + ["DAY"] + (["OPEN"] if (now_ts or int(time.time())) <
                    core.ts_at(day or core.now_ny().date(), "10:30") else [])
    # JOSE'S ORDER, every line, from Tue 15 Dec 2026 ~11:10 ET ("I told you we only buy when the market is going up,
    # not when it's going down"; "we agreed we would only do shorts in a down trend"): F2 (VWAP + 5-minute EMA50)
    # is always checked, so no line buys when F2 says DOWN and no line shorts when F2 says UP.
    if "F2" not in checks:
        checks.append("F2")
    # JOSE'S RULE from Tue 15 Dec 2026 ~13:10 ET: in a choppy market F2 is cancelled, on every line (CHOP read in
    # trend_read). The other reads (DAY, OPEN before 10:30, F1, F4) still apply.
    # And Jose, Tue 15 Dec 2026 ~13:12 ET: "Today, choppy market, F2 is off for today." F2 is off on every line
    # for the whole of each day listed in F2_OFF_DAYS, whatever the CHOP read says.
    if r.get("CHOP") or (day or core.now_ny().date()).isoformat() in F2_OFF_DAYS:
        checks = [k for k in checks if k != "F2"]
    for k in checks:
        if r.get(k) == against:
            return ("trend gate: %s says %s at %s (QQQ %.2f), %s, no new %s [line %s uses %s]"
                    % (names[k], r[k], r["time"], r["last"],
                       "a seller's market" if against == "DOWN" else "a buyer's market",
                       "long" if side == "buy" else "short", card or "?", f))
    return None


def cmd_trend(a, cfg):
    """Print the trend reads now (or at --at HH:MM on --date) and what each line may do."""
    day = core.parse_date(a.date) if a.date else core.now_ny().date()
    ts = core.ts_at(day, a.at) if a.at else None
    r = trend_read("QQQ", ts, day)
    out("QQQ trend read at %s (last %.2f, VWAP %.2f, yesterday %.2f):" % (r["time"], r["last"], r["vwap"], r["prev_close"]))
    for k in ("DAY", "OPEN", "F1", "F2", "F4"):
        out("  %-4s %s" % (k, r[k]))
    out("  CHOP %s (automatic chop read OFF since 15 Dec, faulty; old read would say %s, %d VWAP crosses in 60 min)"
        % ("YES" if r["CHOP"] else "no", "YES" if r.get("CHOP_OLD") else "no", r["vwap_crosses_60"]))
    if day.isoformat() in CHOP_DAYS:
        out("  CHOP DAY (Jose): the gate blocks nothing today, longs and shorts on every line")
    elif r["CHOP"]:
        out("  CHOP now: the gate blocks nothing while it lasts")
    for card in ("i2-noise-band-qqq", "i2-noise-band-qqq-control", "v-qqq-o1", "card46", "v-qqq-mauricio-v1",
                 "v-qqq-card2-mp", "v-qqq-vc-lag1", "v-qqq-m-retest", "v-qqq-jb1-bb"):
        ok = [s for s in ("buy", "sell") if not trend_gate({"symbol": "QQQ", "side": s}, None, card, ts, day)]
        out("  %-28s %-3s  may: %s" % (card, card_filter(card), " and ".join(
            {"buy": "long", "sell": "short"}[s] for s in ok) or "nothing"))
    return 0


# DAILY GOAL (Jose, Wed 16 Dec 2026 ~13:48 ET): "We need to bank minimum 200 USD a day. Otherwise, this whole thing
# finishes. That is the daily goal. So you need to be actively looking for trades." It is a goal, not a risk rule:
# it never loosens the $100 risk per trade, the $750 daily loss limit, the trend gate or the guard (Jose's
# 16 Dec lesson: the pressure to make money does not allow breaking the risk rules). Shown at every guard status.
DAILY_GOAL_USD = 200.0


def daily_goal_line():
    """Print today's banked (realised) P&L on the main paper account against the daily goal, from a live call."""
    try:
        import trail_watch as tw
        s1, acct = tw.http("GET", tw.PAPER + "/account")
        s2, pos = tw.http("GET", tw.PAPER + "/positions")
        if s1 != 200 or s2 != 200:
            out("Daily goal +$%.0f: account read failed (HTTP %s/%s)." % (DAILY_GOAL_USD, s1, s2))
            return
        day = float(acct["equity"]) - float(acct["last_equity"])
        open_pl = sum(float(p.get("unrealized_intraday_pl") or 0) for p in pos)
        banked = day - open_pl
        out("Daily goal +$%.0f banked (Jose 16 Dec): banked today %+.2f, open %+.2f, still to bank %.2f (%s ET). "
            "The goal never loosens the risk rules." % (DAILY_GOAL_USD, banked, open_pl,
                                                       max(0.0, DAILY_GOAL_USD - banked), core.now_ny().strftime("%H:%M")))
    except Exception as e:  # the goal line must never break the guard
        out("Daily goal +$%.0f: could not read the account (%s)." % (DAILY_GOAL_USD, e))


def cmd_guard(a, cfg):
    """Jose's YES bound to the exact ticket, the approval log and the HALT file (approved 5 Dec 2026)."""
    if a.action == "status":
        h = guard.halted()
        out("HALTED since %s: %s. No new entry tickets; exits and flattening still work." % (h.get("at"), h.get("reason"))
            if h else "Not halted.")
        ok, n = guard.verify_chain()
        out("Approval log: %s (%d records)." % ("intact" if ok else "BROKEN at line %d" % n, n if ok else 0))
        daily_goal_line()
        return 0 if ok else 1
    if a.action == "halt":
        h = guard.halt(a.reason)
        out("HALTED at %s: %s. No new entry tickets until Jose lifts it (desk.py guard resume --words ...)."
            % (h["at"], h["reason"]))
        return 0
    if a.action == "resume":
        out("HALT lifted on Jose's words %r." % a.words if guard.resume(a.words) else "The desk was not halted.")
        return 0
    if a.action == "verify":
        ok, n = guard.verify_chain()
        out("Approval log intact: %d records." % n if ok else "Approval log BROKEN at line %d: tell Jose." % n)
        return 0 if ok else 1
    order = json.loads(a.order)
    snap = {"price": a.price, "position": a.position, "cash": a.cash}
    if a.action == "yes":
        r = guard.record_yes(order, snap, a.yes, card=a.card or "")
        out("Recorded Jose's YES (#%d) to ticket %s... (%s). Before sending, run: desk.py guard check with the same "
            "ticket and a fresh price and position." % (r["seq"], r["ticket_sha256"][:12], "opening" if r["opening"] else "closing"))
        return 0
    ok, reasons, rec = guard.check_send(order, snap)
    if ok and rec and rec.get("opening"):
        why = trend_gate(order, a.price, (rec or {}).get("card") or a.card or "")
        if why:
            ok, reasons = False, [why]
    # LOOK GATE (card research/cards/w1-look-gate-v1.json; Jose, 28 Dec 2026: "No window can trade blind"):
    # from LOOK_GATE_FROM, an opening ticket on window 1's account also needs a fresh standing look allowing its
    # side. Exits never come here. A block is reported like a trend-gate block.
    if ok and rec and rec.get("opening") and look_gate.active():
        why = look_gate.refuse(order, (rec or {}).get("card") or a.card or "", price=a.price)
        if why:
            ok, reasons = False, [why]
    if ok and account_lock.window()[1]:              # a cloud window: its key must reach its own account
        why = account_lock.refuse()
        if why:
            out("DO NOT SEND. " + why)
            return 3
    if ok:
        out("OK to send: this exact ticket has Jose's YES (#%d at %s)." % (rec["seq"], rec["at"]))
        return 0
    if reasons and reasons[0].startswith(("trend gate", "look gate")):
        out("DO NOT SEND. " + reasons[0])
        return 3
    out("DO NOT SEND. Ask Jose again: " + "; ".join(reasons))
    return 3


def main(argv=None):
    ap = argparse.ArgumentParser(description="trader-desk: the strategy desk (shadow picks, journal, robot).")
    ap.add_argument("--config", help="desk config (default trader/desk/config.json over desk.example.json)")
    ap.add_argument("--journal", default=journal.JOURNAL)
    ap.add_argument("--cards", default=strat.CARD_DIR)
    sub = ap.add_subparsers(dest="cmd")
    sub.add_parser("cards")
    p = sub.add_parser("scan")
    p.add_argument("--now", help='"YYYY-MM-DD HH:MM" New York')
    p.add_argument("--offline", metavar="DIR", help="folder of SYMBOL.json bars (Yahoo chart JSON or a list)")
    p.add_argument("--write", action="store_true")
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("picks")
    p.add_argument("--date")
    p = sub.add_parser("recommend")
    p.add_argument("id")
    p.add_argument("--by", required=True, choices=journal.WHO)
    p.add_argument("--note")
    p = sub.add_parser("choose")
    p.add_argument("id")
    p.add_argument("--by", default="jose", choices=journal.WHO)
    p.add_argument("--recommended-by", choices=journal.WHO)
    p.add_argument("--note")
    p = sub.add_parser("hand")
    p.add_argument("id")
    p.add_argument("--plan", default=os.path.join("trader", "plan.json"))
    p = sub.add_parser("fill")
    p.add_argument("id")
    p.add_argument("--side", required=True, choices=["buy", "sell"])
    p.add_argument("--qty", required=True, type=float)
    p.add_argument("--price", required=True, type=float)
    p = sub.add_parser("risk")
    p.add_argument("--orders", default=os.path.join("trader", "orders.json"))
    p.add_argument("--plan", default=os.path.join("trader", "plan.json"))
    p.add_argument("--portfolio", default=drisk.PORTFOLIO)
    p.add_argument("--state", default=drisk.BROKER_STATE)
    p.add_argument("--now")
    p = sub.add_parser("kill")
    p.add_argument("--portfolio", default=drisk.PORTFOLIO)
    p = sub.add_parser("eod")
    p.add_argument("--date")
    p.add_argument("--offline", metavar="DIR")
    p.add_argument("--source", choices=["yahoo", "alpaca"], default="alpaca",
                   help="alpaca (full market, needs keys; default) or yahoo")
    p = sub.add_parser("stats")
    p.add_argument("--start")
    p.add_argument("--end")
    p.add_argument("--split", help="out-of-sample from this date")
    p.add_argument("--source", choices=["live", "backtest"])
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("clear-flag")
    p.add_argument("card")
    for name in ("fetch", "backtest"):
        p = sub.add_parser(name)
        p.add_argument("--start", required=True)
        p.add_argument("--end", required=True)
        p.add_argument("--cache", default=os.path.join("trader", "desk", "cache"))
        if name == "backtest":
            p.add_argument("--symbols", help="comma list (default: the universe)")
            p.add_argument("--fetch", action="store_true", help="fill the cache from Alpaca first")
            p.add_argument("--split", help="out-of-sample from this date")
            p.add_argument("--name")
            p.add_argument("--append", action="store_true")
    p = sub.add_parser("index", help="the QQQ index book (shadow only)")
    p.add_argument("action", choices=["cards", "now", "eod", "status", "clear", "backtest"])
    p.add_argument("card", nargs="?")
    p.add_argument("--restart", action="store_true")
    p.add_argument("--date")
    p.add_argument("--start")
    p.add_argument("--end")
    p.add_argument("--fetch", action="store_true")
    p.add_argument("--offline", metavar="DIR", help="folder with SYMBOL-index.json {minute, daily}")
    p.add_argument("--cache", default=os.path.join("trader", "desk", "cache"))
    p.add_argument("--state")
    p.add_argument("--index-journal", default=dix.JOURNAL)
    p.add_argument("--index-cards", default=None, help="index card folder (default: index_cards plus variant_cards)")
    p.add_argument("--source", choices=["yahoo", "alpaca"], default="alpaca",
                   help="now: today's 1-minute bars from alpaca (default, Jose 8 Dec 2026) or yahoo")
    p.add_argument("--feed", choices=["iex", "sip"], default="iex",
                   help="now: alpaca feed, iex (real time, default) or sip (only older than 15 minutes)")
    p = sub.add_parser("paper", help="paper lines: Card 2's market-on-close exit (Jose's YES on every order)")
    p.add_argument("action", choices=["status", "moc", "moc-yes", "moc-fill"])
    p.add_argument("card", nargs="?")
    p.add_argument("--yes", help="Jose's own words, quoted (moc-yes)")
    p.add_argument("--now", help='"YYYY-MM-DD HH:MM" New York (default: the clock)')
    p.add_argument("--date")
    p.add_argument("--paper", default=paper.PAPER_SIM)
    p.add_argument("--offline", metavar="DIR", help="folder with SYMBOL-index.json {minute, daily}")
    p = sub.add_parser("mix", help="MIX-A on paper: tickets due now (now) or wait for the next one (watch)")
    p.add_argument("action", choices=["now", "watch"])
    p.add_argument("--card", default="m-qqq-mix-a")
    p.add_argument("--date")
    p.add_argument("--now", help='"YYYY-MM-DD HH:MM" New York (default: the clock)')
    p.add_argument("--until", default="15:55", help="watch: stop at this New York time")
    p.add_argument("--mark", action="store_true", help="now: record the events as seen")
    p.add_argument("--alerts", default=MIX_ALERTS)
    p.add_argument("--cache", default=os.path.join("trader", "desk", "cache"))
    p.add_argument("--offline", metavar="DIR", help="folder with SYMBOL-index.json {minute, daily}")
    p.add_argument("--source", choices=["yahoo", "alpaca"], default="alpaca",
                   help="today's 1-minute bars: alpaca (default, Jose 7 Dec 2026: don't trust Yahoo) or yahoo")
    p.add_argument("--feed", choices=["iex", "sip"], default="iex",
                   help="alpaca feed: iex (real time, default) or sip (full market, only older than 15 minutes)")
    p = sub.add_parser("learn", help="the learning loop (shadow only)")
    p.add_argument("action", choices=["forecast", "eod", "status"])
    p.add_argument("--date")
    p.add_argument("--now", help='"YYYY-MM-DD HH:MM" New York (forecast: when it was logged)')
    p.add_argument("--tm", default=learn.TM_FILE)
    p.add_argument("--forecasts", default=learn.FORECASTS)
    p.add_argument("--record", default=learn.RECORD)
    p.add_argument("--baselines", default=learn.BASELINES)
    p.add_argument("--index-journal", default=dix.JOURNAL)
    p.add_argument("--offline", metavar="DIR")
    p.add_argument("--source", choices=["yahoo", "alpaca"], default="alpaca")
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("guard", help="YES bound to the exact ticket, approval log, HALT file")
    p.add_argument("action", choices=["status", "halt", "resume", "verify", "yes", "check"])
    p.add_argument("--reason", help="halt: why")
    p.add_argument("--words", help="resume: Jose's own words, quoted")
    p.add_argument("--order", help='yes/check: the ticket as JSON (Alpaca place_stock_order fields)')
    p.add_argument("--price", type=float, help="yes/check: the price now")
    p.add_argument("--position", type=float, default=0.0, help="yes/check: shares held now (short negative)")
    p.add_argument("--cash", type=float, help="yes/check: cash now")
    p.add_argument("--yes", help="yes: Jose's own words, quoted")
    p.add_argument("--card")
    p = sub.add_parser("trend", help="Rule Number One: the trend reads now and what each line may do")
    p.add_argument("--at", help="HH:MM New York (default now)")
    p.add_argument("--date", help="YYYY-MM-DD (default today)")
    a = ap.parse_args(argv)
    if not a.cmd:
        ap.print_help()
        return 2
    cfg = core.load_config(a.config)
    fn = {"cards": cmd_cards, "scan": cmd_scan, "picks": cmd_picks, "recommend": cmd_recommend,
          "choose": cmd_choose, "hand": cmd_hand, "fill": cmd_fill, "risk": cmd_risk, "kill": cmd_kill,
          "eod": cmd_eod, "stats": cmd_stats, "clear-flag": cmd_clear, "fetch": cmd_fetch,
          "backtest": cmd_backtest, "index": cmd_index, "mix": cmd_mix, "learn": cmd_learn,
          "paper": cmd_paper, "guard": cmd_guard, "trend": cmd_trend}[a.cmd]
    h = guard.halted() if a.cmd in ("index", "paper", "mix", "hand", "choose") else None
    if h:
        out("*** DESK HALTED since %s: %s. Show NO new entry tickets; exits and flattening only. ***"
            % (h.get("at"), h.get("reason")))
    try:
        return fn(a, cfg) or 0
    except core.DeskError as e:
        sys.stderr.write("trader-desk: %s\n" % e)
        return 2


if __name__ == "__main__":
    sys.exit(main())
