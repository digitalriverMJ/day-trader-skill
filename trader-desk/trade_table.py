#!/usr/bin/env python3
"""Trade table: one row per closed paper trade, from every window, in the same columns every day.

Jose, Thu 17 Dec 2026: "Build trade table" (step 1 of the learning loop in
reports/Self learning trading agent loop.md). It only READS logs and bars and writes its own files.
It never places, changes or cancels an order and never changes a card, a gate or a schedule.

Where the trades come from (whatever exists under --root, default trader/desk):
  trail_log.jsonl             window 1 (desk keeper, PA3Z6NPEH): "add" then "closed" per card
  shadow_acct/ledger*.json*   window 2 (Account 2, PA3U28DVH), research/free_shadow_live.py
  original_acct/ledger*.json* window 3 (Original Cards, PA3I64VLC), research/original_cards_live.py
  learner_acct/ledger*.json*  window 4 (AI_trading, PA31UCWGG), research/learner/trader.py
  ema_acct/ledger*.json*      window 6 (EMA cards, PA3WILC1Z), research/ema_cards_live.py
Only live trades with a real exit price are used (no simulated or assumed fills), unless --replay DIR
is given, which reads one replay folder's ledger.json and marks the rows source "replay".

Each row has (prices in $, R = result / planned risk at the signal):
  plan     signal price, fill, planned stop, planned risk $, risk $ at the actual fill
  result   exit, exit code, P&L $, R, stressed R (minus --slip $/share on each side)
  path     MAE and MFE in $, R and 1-minute ATR, minutes to each, time in trade, give-back (MFE_R - R),
           capture (R / MFE_R), exit efficiency (where the exit sat in the trade's high-low range)
  plumbing entry slippage vs the signal and stop slippage vs the stop level, in cents and R
  context  gap from the prior close, first-15-minute range width, price vs VWAP, minutes since the open
  tags     a closed list, computed by code (below)
MAE/MFE use the fill price, the full 1-minute bars between the fill minute and the exit minute, and the exit
price; the fill and exit minutes' own highs and lows are left out, so MAE/MFE can be understated, never overstated.

Tags (fixed rules, so a count means the same thing every day):
  rule outcome  WIN_TAKE (closed at the card's take, target or +$100 bank), LOSS_STOP_CLEAN (stop, R between
                -1.25 and -0.75), TIME_EXIT (flat by the close), TREND_FLIP, MANUAL, OTHER_EXIT
  execution     RISK_OVER_PLAN (risk at the fill > 1.15 x planned), FILL_WORSE (entry slippage > 0.15R),
                STOP_SLIPPED (stop exit worse than the stop by > 0.10R), STOP_WRONG_SIDE (stop not beyond entry),
                PNL_MISMATCH (the P&L from the fill prices and the P&L the window logged differ by more than $1
                or 1%: FACT_CHECK.md rule 1, work P&L out twice; neither is stated as fact until checked)
  exit quality  GAVE_BACK (MFE >= 1R and the trade kept <= 0.25R), NO_ROOM (never reached +0.5R)
  information   LATE (the move in the 30 minutes before the entry was >= 1.5 x the stop distance; batches
                117, 124 and 136 showed late entries are mostly the price of catching strong moves, so this
                is information only)
  The old CHOP tag (4+ VWAP crosses in 60 minutes) is NOT used: the desk's 15 Dec check found that read fires
  on about 96% of random-walk days.

Files (outside git): trader/desk/learn/trade_table.jsonl (append-only, one row per trade, each row carries a
hash of the row before it so a quiet edit shows up with --verify) and trader/desk/learn/trade_table.csv
(the whole table, rewritten each run, for Excel).

Usage:
  python3 trade_table.py [--date YYYY-MM-DD] [--root DIR] [--no-save] [--slip 0.02]
  python3 trade_table.py --replay trader/desk/ema_acct/replay/2026-12-16-bp200000-h60 --no-save
  python3 trade_table.py --verify
  python3 trade_table.py --import FILE   (rows another window built and sent: JSON lines; the desk keeps one
                                         table for all windows; rows already in it are skipped, the chain is
                                         recomputed here, nothing else is changed)
Bars come from Alpaca (1-minute, IEX feed, the feed paper accounts trade on); in a cloud session whose proxy
adds the keys, set ALPACA_KEYS_VIA_PROXY=1.
"""
import argparse
import csv
import datetime
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import desk_core as core  # noqa: E402
import desk_data as data  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DESK = os.path.join(ROOT, "trader", "desk")
LEARN = os.path.join(DESK, "learn")
TABLE = os.path.join(LEARN, "trade_table.jsonl")
CSV_OUT = os.path.join(LEARN, "trade_table.csv")

# folder or file -> (window, default account, what it runs). Window numbers follow Jose's Alpaca labels.
WINDOWS = {
    "trail_log": ("W1", "PA3Z6NPEH", "QQQ with trend watcher (desk keeper)"),
    "shadow_acct": ("W2", "PA3U28DVH", "Account 2, every block off"),
    "original_acct": ("W3", "PA3I64VLC", "Original Cards"),
    "learner_acct": ("W4", "PA31UCWGG", "AI_trading (its own cards)"),
    "ema_acct": ("W6", "PA3WILC1Z", "EMA cards"),
}
MIN_SAMPLE = 30          # under this many trades a card's averages are shown but marked "too few"
GENESIS = "0" * 64

COLUMNS = ["trade_id", "window", "account", "source", "day", "card", "line", "symbol", "side", "qty",
           "opened", "closed", "minutes_in", "signal_px", "entry_px", "stop_px", "exit_px", "exit_code", "exit_why",
           "planned_risk_usd", "fill_risk_usd", "pnl_usd", "logged_usd", "R", "stressed_R",
           "mae_usd", "mfe_usd", "mae_R", "mfe_R", "mae_atr", "mfe_atr", "min_to_mae", "min_to_mfe",
           "give_back_R", "capture", "exit_eff", "entry_slip_c", "entry_slip_R", "stop_slip_c", "stop_slip_R",
           "atr1m", "gap_pct", "or15_pct", "vs_vwap_pct", "min_since_open", "day_move_pct", "run_before_x",
           "tags", "bars", "chain"]


# ---------------------------------------------------------------- reading the windows' logs

def _f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def from_trail_log(path, day):
    """Window 1: pair each card's "add" with its next exit event.

    Exit events: "closed" (card, exit, why); "take profit filled" (card, fill; older logs name the cards on the
    "take profit" line just before it and give one fill for all of them); "trend flip close filled" (fill, with the
    cards on the "trend flip close" line before it). The keeper logs a +$100 take or a trend flip close with no
    "closed" event, so pairing only on "closed" dropped those trades (window 1, 17 Dec 2026: 17 takes missing)."""
    win, acct, _ = WINDOWS["trail_log"]
    opened, out = {}, []
    pending = {}
    with open(path) as f:
        for line in f:
            try:
                e = json.loads(line)
            except ValueError:
                continue
            if not str(e.get("t", "")).startswith(day.isoformat()):
                continue
            ev = e.get("event")
            exits = []
            if ev == "add":
                opened[e.get("card")] = e
                continue
            if ev in ("take profit", "trend flip close"):
                pending[(ev, e.get("symbol"))] = (list(e.get("cards") or []), e)
                continue
            if ev == "closed":
                exits = [(e.get("card"), e.get("exit"), e.get("why"))]
            elif ev in ("take profit filled", "trend flip close filled"):
                base = ev[:-len(" filled")]
                cards, head = pending.pop((base, e.get("symbol")), ([], {}))
                if e.get("card"):
                    cards = [e["card"]]
                if base == "take profit":
                    why = "take profit: this line +$%.0f" % float(head["pnl"]) if head.get("pnl") else "take profit"
                else:
                    why = "trend flip: " + str(head.get("why", ""))
                exits = [(c, e.get("fill"), why) for c in cards]
            for card, ex, why in exits:
                if card not in opened:
                    continue
                e = dict(e, card=card, exit=ex, why=why)
                a = opened.pop(card)
                if a.get("sim") or "simulated" in str(e.get("why", "")) or not _f(e.get("exit")):
                    continue
                out.append({"window": win, "account": acct, "source": "paper", "day": day.isoformat(),
                            "card": a["card"], "line": a["card"], "symbol": a.get("symbol", "QQQ"),
                            "side": int(a["side"]), "qty": int(a["qty"]), "signal_px": _f(a.get("ref")),
                            "entry_px": _f(a["entry"]), "stop_px": _f(a.get("stop")), "final_stop": None,
                            "exit_px": _f(e["exit"]), "exit_why": e.get("why"), "code": None,
                            "opened": a.get("opened") or a["t"], "closed": e["t"], "logged_usd": None})
    return out


def from_ledger(L, folder_key, source):
    win, acct, _ = WINDOWS[folder_key]
    seen = L.get("account")
    if isinstance(seen, str) and seen.startswith("PA"):
        acct = seen
    out = []
    for t in L.get("trades", []):
        if t.get("status") != "closed" or not _f(t.get("exit")) or not _f(t.get("entry")):
            continue
        if source == "paper" and "assumed" in str(t.get("why", "")):
            continue                     # a stop the runner did not see fill at Alpaca: not a real exit price
        out.append({"window": win, "account": acct, "source": source, "day": L.get("date"),
                    "card": t.get("card"), "line": t.get("name") or t.get("line"), "symbol": t.get("symbol", "QQQ"),
                    "side": int(t["side"]), "qty": int(t["qty"]), "signal_px": _f(t.get("ref")),
                    "entry_px": _f(t["entry"]), "stop_px": _f(t.get("stop0", t.get("stop"))),
                    "final_stop": _f(t.get("stop")), "exit_px": _f(t["exit"]), "exit_why": t.get("why"),
                    "code": t.get("code"), "opened": t.get("opened"), "closed": t.get("closed"),
                    "logged_usd": _f(t.get("usd"))})
    return out


def ledgers_in(folder):
    """Every ledger a live runner kept: today's ledger.json plus earlier days in ledger_history.jsonl."""
    out = []
    p = os.path.join(folder, "ledger.json")
    if os.path.exists(p):
        try:
            out.append(json.load(open(p)))
        except ValueError:
            pass
    h = os.path.join(folder, "ledger_history.jsonl")
    if os.path.exists(h):
        with open(h) as f:
            for line in f:
                try:
                    out.append(json.loads(line))
                except ValueError:
                    pass
    return out


def collect(root, day):
    trades, found = [], []
    tl = os.path.join(root, "trail_log.jsonl")
    if os.path.exists(tl):
        found.append("W1 trail_log.jsonl")
        trades += from_trail_log(tl, day)
    for key in ("shadow_acct", "original_acct", "learner_acct", "ema_acct"):
        folder = os.path.join(root, key)
        Ls = [L for L in ledgers_in(folder) if L.get("mode") == "live" and L.get("date") == day.isoformat()]
        if os.path.isdir(folder):
            found.append("%s %s (%d live ledger(s) for the day)" % (WINDOWS[key][0], key, len(Ls)))
        for L in Ls:
            trades += from_ledger(L, key, "paper")
    return trades, found


def collect_replay(folder):
    L = json.load(open(os.path.join(folder, "ledger.json")))
    key = next((k for k in ("shadow_acct", "original_acct", "learner_acct", "ema_acct") if k in os.path.abspath(folder)), "ema_acct")
    return from_ledger(L, key, "replay"), core.parse_date(L["date"])


# ---------------------------------------------------------------- measuring one trade

def ts_of(iso):
    return int(datetime.datetime.fromisoformat(iso).timestamp())


def exit_code(t):
    w = (t.get("code") or "") + " " + str(t.get("exit_why") or "")
    w = w.lower()
    for words, code in ((("take", "target", "bank", "+$"), "TAKE"), (("trend flip", "flip"), "TREND_FLIP"),
                        (("stop",), "STOP"), (("trail", "keeper", "lock"), "TRAIL"),
                        (("flat", "15:54", "15:59", "close by", "eod", "time: held"), "FLAT"),
                        (("jose", "manual", "cancel", "take them out"), "MANUAL"), (("signal",), "SIGNAL")):
        if any(x in w for x in words):
            return code
    return "OTHER"


def atr(bars, n=14):
    if len(bars) < 2:
        return None
    trs = [max(b["h"] - b["l"], abs(b["h"] - a["c"]), abs(b["l"] - a["c"])) for a, b in zip(bars, bars[1:])]
    trs = trs[-n:]
    return sum(trs) / len(trs) if trs else None


def measure(t, bars, prev_close, slip):
    side, qty, entry, ex = t["side"], t["qty"], t["entry_px"], t["exit_px"]
    signal = t["signal_px"] or entry      # window 1's keeper log has no signal price: plan from the fill
    stop = t["stop_px"]
    t0, t1 = ts_of(t["opened"]), ts_of(t["closed"])
    r = {k: t.get(k) for k in ("window", "account", "source", "day", "card", "line", "symbol", "side", "qty",
                               "opened", "closed", "logged_usd")}
    r.update(signal_px=round(t["signal_px"], 4) if t["signal_px"] else None, entry_px=round(entry, 4), stop_px=stop, exit_px=round(ex, 4),
             exit_why=t.get("exit_why"), exit_code=exit_code(t), minutes_in=round((t1 - t0) / 60.0, 1))
    r["trade_id"] = "%s|%s|%s|%s|%s" % (t["window"], t["day"], t["symbol"], t["line"], t["opened"])
    risk_ps = abs(signal - stop) if stop else None
    planned = risk_ps * qty if risk_ps else None
    fill_risk = (entry - stop) * side * qty if stop else None
    pnl = (ex - entry) * side * qty
    r.update(planned_risk_usd=round(planned, 2) if planned else None,
             fill_risk_usd=round(fill_risk, 2) if fill_risk is not None else None, pnl_usd=round(pnl, 2))

    def inR(usd):
        return round(usd / planned, 3) if planned else None

    r["R"] = inR(pnl)
    r["stressed_R"] = inR(pnl - 2 * slip * qty)
    if t["signal_px"]:
        r["entry_slip_c"] = round((entry - signal) * side * 100, 1)
        r["entry_slip_R"] = inR((entry - signal) * side * qty)
    else:
        r["entry_slip_c"] = r["entry_slip_R"] = None
    fs = t.get("final_stop") or stop
    if r["exit_code"] == "STOP" and fs:
        r["stop_slip_c"] = round((fs - ex) * side * 100, 1)
        r["stop_slip_R"] = inR((fs - ex) * side * qty)
    else:
        r["stop_slip_c"] = r["stop_slip_R"] = None

    m0, m1 = t0 - (t0 % 60), t1 - (t1 % 60)
    before = [b for b in bars if b["t"] < m0]
    # The path: the fill, the close of the fill minute, every full minute in between, then the exit. The
    # fill and exit minutes' own highs and lows are left out: they include prices from before the fill and
    # after the exit (a stopped trade would otherwise show an MAE past its stop). So MAE and MFE can only
    # be understated, never overstated.
    pts = [(t0, entry, entry)]
    pts += [(b["t"], b["c"], b["c"]) for b in bars if b["t"] == m0 and m0 < m1]
    pts += [(b["t"], b["h"], b["l"]) for b in bars if m0 < b["t"] < m1]
    pts += [(t1, ex, ex)]
    r["bars"] = sum(1 for b in bars if m0 <= b["t"] <= m1)
    a1 = atr(before[-15:]) if len(before) >= 3 else None
    r["atr1m"] = round(a1, 4) if a1 else None
    if pts:
        hi = max(p[1] for p in pts)
        lo = min(p[2] for p in pts)
        fav_px, adv_px = (hi, lo) if side == 1 else (lo, hi)
        mfe = max(0.0, (fav_px - entry) * side) * qty
        mae = max(0.0, (entry - adv_px) * side) * qty
        b_mfe = {"t": next(p[0] for p in pts if (p[1] if side == 1 else p[2]) == fav_px)}
        b_mae = {"t": next(p[0] for p in pts if (p[2] if side == 1 else p[1]) == adv_px)}
        r.update(mfe_usd=round(mfe, 2), mae_usd=round(mae, 2), mfe_R=inR(mfe), mae_R=inR(mae),
                 mfe_atr=round(mfe / qty / a1, 2) if a1 else None, mae_atr=round(mae / qty / a1, 2) if a1 else None,
                 min_to_mfe=max(0, (b_mfe["t"] - t0) // 60), min_to_mae=max(0, (b_mae["t"] - t0) // 60))
        r["give_back_R"] = round(r["mfe_R"] - r["R"], 3) if r["mfe_R"] is not None and r["R"] is not None else None
        r["capture"] = round(r["R"] / r["mfe_R"], 2) if r["mfe_R"] else None
        r["exit_eff"] = round(((ex - lo) if side == 1 else (hi - ex)) / (hi - lo), 2) if hi > lo else None

    # context at the entry
    day_open = bars[0]["o"] if bars else None
    r["gap_pct"] = round((day_open / prev_close - 1) * 100, 2) if day_open and prev_close else None
    first15 = [b for b in bars if bars and b["t"] < bars[0]["t"] + 900]
    r["or15_pct"] = (round((max(b["h"] for b in first15) - min(b["l"] for b in first15)) / day_open * 100, 2)
                     if first15 and day_open else None)
    upto = bars[:len(before)] if before else []
    vw = core.vwap_series(upto)[-1] if upto else None
    r["vs_vwap_pct"] = round((entry / vw - 1) * 100, 3) if vw else None
    r["min_since_open"] = (t0 - bars[0]["t"]) // 60 if bars else None
    r["day_move_pct"] = round((entry / day_open - 1) * 100, 2) if day_open else None
    run_win = [b for b in before if b["t"] >= t0 - 1800]
    run = 0.0
    if run_win:
        run = (entry - min(b["l"] for b in run_win)) if side == 1 else (max(b["h"] for b in run_win) - entry)
    stop_d = abs(entry - stop) if stop else None
    r["run_before_x"] = round(max(run, 0.0) / stop_d, 2) if stop_d else None

    # tags
    tags = []
    R, code = r["R"], r["exit_code"]
    if code == "TAKE" and pnl > 0:
        tags.append("WIN_TAKE")
    elif code == "STOP" and R is not None and -1.25 <= R <= -0.75:
        tags.append("LOSS_STOP_CLEAN")
    elif code == "FLAT":
        tags.append("TIME_EXIT")
    elif code in ("TREND_FLIP", "MANUAL"):
        tags.append(code)
    else:
        tags.append("OTHER_EXIT")
    if planned and fill_risk is not None and fill_risk > 1.15 * planned:
        tags.append("RISK_OVER_PLAN")
    if r["entry_slip_R"] is not None and r["entry_slip_R"] > 0.15:
        tags.append("FILL_WORSE")
    if r["stop_slip_R"] is not None and r["stop_slip_R"] > 0.10:
        tags.append("STOP_SLIPPED")
    if stop and fill_risk is not None and fill_risk <= 0:
        tags.append("STOP_WRONG_SIDE")
    if r.get("mfe_R") is not None and R is not None:
        if r["mfe_R"] >= 1.0 and R <= 0.25:
            tags.append("GAVE_BACK")
        if r["mfe_R"] < 0.5:
            tags.append("NO_ROOM")
    if r["run_before_x"] is not None and r["run_before_x"] >= 1.5:
        tags.append("LATE")
    # P&L worked out twice (FACT_CHECK.md rule 1): from the fill prices here, and as the window logged it
    lu = t.get("logged_usd")
    if lu is not None and abs(pnl - lu) > max(1.0, 0.01 * abs(pnl)):
        tags.append("PNL_MISMATCH")
    r["tags"] = tags
    return r


# ---------------------------------------------------------------- the table file

def row_hash(prev, row):
    body = json.dumps({k: v for k, v in row.items() if k != "chain"}, sort_keys=True)
    return hashlib.sha256((prev + body).encode()).hexdigest()


def read_table():
    if not os.path.exists(TABLE):
        return []
    with open(TABLE) as f:
        return [json.loads(x) for x in f if x.strip()]


def verify():
    prev, bad = GENESIS, 0
    rows = read_table()
    for i, r in enumerate(rows, 1):
        if r.get("chain") != row_hash(prev, r):
            bad += 1
            print("  row %d (%s) does not match its chain: edited or out of order" % (i, r.get("trade_id")))
        prev = r.get("chain", "")
    print("Trade table: %d rows, %s" % (len(rows), "chain intact" if not bad else "%d row(s) BROKEN" % bad))
    return 0 if not bad else 1


def append(rows):
    have = read_table()
    ids = {r["trade_id"] for r in have}
    prev = have[-1]["chain"] if have else GENESIS
    new = 0
    os.makedirs(LEARN, exist_ok=True)
    with open(TABLE, "a") as f:
        for r in rows:
            if r["trade_id"] in ids:
                continue
            r["chain"] = row_hash(prev, r)
            prev = r["chain"]
            f.write(json.dumps(r, sort_keys=True) + "\n")
            new += 1
    allrows = read_table()
    with open(CSV_OUT, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS, extrasaction="ignore")
        w.writeheader()
        for r in allrows:
            w.writerow(dict(r, tags=" ".join(r.get("tags", []))))
    return new, len(allrows)


# ---------------------------------------------------------------- printing

def avg(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def fmt(x, f="%+.2f"):
    return f % x if x is not None else "  n/a"


def show(rows, title):
    print(title)
    for r in rows:
        print("  %s %s %-22s %-4s %-5s %4d  sig %s fill %.2f stop %s exit %.2f  %+8.2f  R %s  MFE %sR MAE %sR  "
              "give-back %sR  %s" % (r["window"], r["opened"][11:16], str(r["line"])[:22], r["symbol"],
                                     "long" if r["side"] == 1 else "short", r["qty"], fmt(r["signal_px"], "%.2f"),
                                     r["entry_px"], fmt(r["stop_px"], "%.2f"), r["exit_px"], r["pnl_usd"],
                                     fmt(r["R"]), fmt(r["mfe_R"]), fmt(r["mae_R"]), fmt(r["give_back_R"]),
                                     " ".join(r["tags"])))


def scoreboard(rows, title):
    if not rows:
        return
    print(title)
    groups = {}
    for r in rows:
        groups.setdefault((r["window"], r["card"]), []).append(r)
    for (w, c), xs in sorted(groups.items()):
        n = len(xs)
        print("  %s %-28s n=%3d  P&L %+9.2f  avg R %s  won %3.0f%%  avg MFE %sR  avg give-back %sR%s" % (
            w, str(c)[:28], n, sum(x["pnl_usd"] for x in xs), fmt(avg(x["R"] for x in xs)),
            100.0 * sum(1 for x in xs if x["pnl_usd"] > 0) / n, fmt(avg(x["mfe_R"] for x in xs)),
            fmt(avg(x["give_back_R"] for x in xs)), "   (too few to judge, under %d)" % MIN_SAMPLE if n < MIN_SAMPLE else ""))
    tags = {}
    for r in rows:
        for tg in r["tags"]:
            tags.setdefault(tg, []).append(r["pnl_usd"])
    print("  tags: " + ", ".join("%s %d (%+.0f)" % (k, len(v), sum(v)) for k, v in sorted(tags.items())))


# ---------------------------------------------------------------- main

def bars_for(day, symbols):
    got = data.alpaca_bars(sorted(symbols), day, day, seconds=60, feed="iex")
    out = {s: core.regular(got.get(s) or [], day) for s in symbols}
    prev = {}
    for s in symbols:
        try:
            d = data.alpaca_daily(s, day - datetime.timedelta(days=10), day - datetime.timedelta(days=1))
            keys = sorted(d)
            prev[s] = d[keys[-1]]["c"] if keys else None
        except Exception:                                     # context only; the row still builds
            prev[s] = None
    return out, prev


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date")
    ap.add_argument("--root", default=DESK, help="the trader/desk folder (or a window's pushed copy of it)")
    ap.add_argument("--replay", help="one replay folder with a ledger.json (rows marked source=replay)")
    ap.add_argument("--slip", type=float, default=0.02, help="$/share per side for the stressed R (default 0.02)")
    ap.add_argument("--no-save", action="store_true")
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("--import", dest="imp", help="JSON-lines file of rows built by another window")
    a = ap.parse_args()
    if a.verify:
        return verify()
    if a.imp:
        rows = []
        with open(a.imp) as f:
            for line in f:
                line = line.strip()
                if line.startswith("{"):
                    r = json.loads(line)
                    r.pop("chain", None)
                    if not r.get("trade_id") or not r.get("window"):
                        raise SystemExit("refused: a row with no trade_id or window: %s" % line[:120])
                    rows.append(r)
        new, total = append(rows)
        print("Imported %d new row(s) of %d read; table now %d rows" % (new, len(rows), total))
        return verify()
    if a.replay:
        trades, day = collect_replay(a.replay)
        found = ["replay " + a.replay]
    else:
        day = core.parse_date(a.date) if a.date else core.now_ny().date()
        trades, found = collect(a.root, day)
    print("Trade table %s. Sources read: %s" % (day, "; ".join(found) or "none"))
    if not trades:
        print("No closed trades with a real exit price for this day.")
        return 0
    bars, prev = bars_for(day, {t["symbol"] for t in trades})
    rows = [measure(t, bars[t["symbol"]], prev.get(t["symbol"]), a.slip) for t in trades]
    rows.sort(key=lambda r: (r["window"], r["opened"]))
    show(rows, "Closed trades (%d):" % len(rows))
    scoreboard(rows, "By window and card, this day:")
    if a.no_save or a.replay:
        print("(not saved)")
        return 0
    new, total = append(rows)
    print("Saved %d new row(s); table now %d rows: %s and %s" % (new, total, TABLE, CSV_OUT))
    scoreboard(read_table(), "By window and card, every day in the table:")
    return 0


if __name__ == "__main__":
    sys.exit(main())
