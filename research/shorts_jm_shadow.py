"""SHORTS JM SHADOW: the log-only shadow of card research/cards/shorts-jm-c2short-v1.json (window 4, DRAFT, Major first).

Card 2 (i2-noise-band-qqq) short side only on QQQ, as the card states: Card 2's own checks (built by
research/run_batch107.py prep_day, the index engine's functions in trader-desk/desk_index.py); a check that wants short
opens a short at the next minute's open; a check that wants long only closes the short (nothing opens long); stop at
entry + 0.40%; shares = floor(100 / (stop - entry)); take +$100 per trade; $750 daily loss limit for this card; flat at
the open of the 15:54 minute. One position at a time. Costs judged: 1 cent + $0.0035 a share a side (COST below); the
gross $ is stored too.

It places NO orders and makes no broker or account call: market-data GETs only (data.alpaca.markets, through
research/free_shadow.py fetch). It does not run the Trend Watcher, the trend gate, desk.py guard or trail_watch.py
(Jose's rule: those live only in the "QQQ with Trend Watcher" window). It changes no card, runner or scheduled task.

Engine: research/run_batch108.py sim_desk (the same family research/run_downday_shorts.py scored), one card, gate =
side is short, mode P100 (take +$100 per line), DAY_LIMIT 750, COST 0.0135.

Not covered (said, not hidden): NYSE early-close days (flat 12:54) are refused, as free_shadow.py does; replay that day
by hand. A stand-in data source (Yahoo) is not wired: data.alpaca.markets is required.

Usage (keys never printed or stored; the proxy injects the real ones):
  python3 research/shorts_jm_shadow.py now  [--feed iex|sip]           today up to the last closed minute, print only
  python3 research/shorts_jm_shadow.py eod  [--date YYYY-MM-DD] [--feed iex|sip] [--no-save]
  python3 research/shorts_jm_shadow.py status
eod appends one JSON row per day to trader/desk/shorts_jm_shadow.jsonl (outside git; a re-run replaces that day's row).
"""
import argparse
import inspect
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import free_shadow as fs  # noqa: E402  (sets the repo root as cwd and the desk imports)

b108, core, dix = fs.b108, fs.core, fs.dix
CARD_FILE = "research/cards/shorts-jm-c2short-v1.json"
CARD_ID = "shorts-jm-c2short-v1"
LABEL = "SHADOW, log only, no orders (DRAFT, Major first)"
OUT = os.path.join(fs.ROOT, "trader", "desk", "shorts_jm_shadow.jsonl")
TAKE, DAY_LIMIT, COST, STOP_PCT = 100.0, 750.0, 0.0135, 0.40
MODE = "P100"
LINE = {"cid": CARD_ID, "name": "Shorts JM C2 short", "kind": "want", "src": "c2", "stop": ("pct", STOP_PCT),
        "sym": "QQQ"}


def _engine():
    src = inspect.getsource(b108.sim_desk).replace("def sim_desk(", "def sim_short(")
    ns = dict(vars(b108))
    ns.update(COST=COST, DAY_LIMIT=DAY_LIMIT,
              MODES=dict(ns["MODES"], **{MODE: {"shared": False, "take": TAKE, "half": False}}))
    exec(compile(src, "<sim_short>", "exec"), ns)
    return ns["sim_short"]


sim = _engine()


def short_only(card, D, E, side):
    return side < 0


def check_card():
    c = core.read_json(os.path.join(fs.ROOT, CARD_FILE))
    if c.get("id") != CARD_ID or c.get("symbol") != "QQQ" or "short only" not in c.get("side", ""):
        raise SystemExit("shorts_jm_shadow: %s is not the expected card" % CARD_FILE)
    return c


def replay(day, feed, now_ts=None):
    X = fs.fetch(day, feed, now_ts)
    if "error" in X:
        return X
    if dix.is_early_close(day):
        return {"error": "early close day (flat 12:54): not replayed automatically"}
    bars = X["bars"]
    complete = bars[-1]["m"] >= 954
    if now_ts is None and bars[-1]["m"] < 958:
        return {"error": "the %s session is not complete in the data (last bar %s): use now" % (day, fs.hm(bars[-1]["m"]))}
    D = fs.build_day(X, (not complete) if now_ts is not None else False)
    checks = sorted((fs.hm(bars[k]["m"]), w) for k, w in (D["chk"].get("c2") or {}).items()) if D["chk"].get("c2") else []
    log = []
    sim([LINE], short_only, [D], MODE, log)
    trades = []
    for x in sorted(log, key=lambda x: x["e"]):
        e, j = x["e"], x["j"]
        trades.append({"time": fs.hm(bars[e]["m"]), "side": "SHORT", "qty": x["q"], "entry": round(x["P"], 4),
                       "stop": round(x["S0"], 2), "exit_time": fs.hm(bars[j]["m"]), "exit": round(x["x"], 4),
                       "why": x["why"], "usd": round(x["pnl"] + 2 * COST * x["q"], 2),
                       "usd_after_costs": round(x["pnl"], 2)})
    return {"date": day.isoformat(), "card": CARD_FILE, "label": LABEL, "feed": X["feed"], "hist_feed": X["hist_feed"],
            "notes": X["notes"], "bars": len(X["raw"]), "filled": len(bars) - len(X["raw"]),
            "first_bar": fs.hm(bars[0]["m"]), "last_bar": fs.hm(bars[-1]["m"]), "complete": complete,
            "c2_checks": checks, "trades": trades,
            "usd": round(sum(t["usd"] for t in trades), 2),
            "usd_after_costs": round(sum(t["usd_after_costs"] for t in trades), 2),
            "written": core.now_ny().isoformat(timespec="seconds")}


def show(r):
    print("SHORTS JM SHADOW %s (%s)" % (r["date"], r["label"]))
    print("  data: %s 1-min, %d bars (%d filled), %s-%s; history %s%s" % (
        r["feed"].upper(), r["bars"], r["filled"], r["first_bar"], r["last_bar"], r["hist_feed"].upper(),
        "" if r["complete"] else "; session not over"))
    for n in r["notes"]:
        print("  note: %s" % n)
    if r["c2_checks"]:
        print("  Card 2 checks: " + ", ".join("%s %s" % (t, {1: "long", -1: "short"}.get(w, "flat") if isinstance(w, int)
                                                          else w) for t, w in r["c2_checks"]))
    if not r["trades"]:
        print("  no short signal taken")
    for t in r["trades"]:
        print("  %s SHORT %d @ %.2f stop %.2f -> %s %s @ %.2f  $%+.2f (after costs $%+.2f)" % (
            t["time"], t["qty"], t["entry"], t["stop"], t["exit_time"], t["why"], t["exit"], t["usd"],
            t["usd_after_costs"]))
    print("  day: $%+.2f, after costs $%+.2f (shadow, no orders)" % (r["usd"], r["usd_after_costs"]))


def save(r):
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    rows = []
    if os.path.exists(OUT):
        with open(OUT) as f:
            rows = [ln for ln in f if ln.strip() and json.loads(ln).get("date") != r["date"]]
    rows.append(json.dumps(r) + "\n")
    with open(OUT, "w") as f:
        f.writelines(rows)


def status():
    if not os.path.exists(OUT):
        print("SHORTS JM SHADOW: no days logged yet (%s)" % OUT)
        return
    with open(OUT) as f:
        rows = [json.loads(ln) for ln in f if ln.strip()]
    tr = [t for r in rows for t in r["trades"]]
    print("SHORTS JM SHADOW: %d days, %d trades, $%+.2f after costs (shadow, no orders; rule D report at 20 days)" % (
        len(rows), len(tr), sum(t["usd_after_costs"] for t in tr)))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    n = sub.add_parser("now")
    n.add_argument("--feed", choices=["iex", "sip"], default="iex")
    e = sub.add_parser("eod")
    e.add_argument("--date")
    e.add_argument("--feed", choices=["iex", "sip"], default="iex")
    e.add_argument("--no-save", action="store_true")
    sub.add_parser("status")
    a = ap.parse_args()
    check_card()
    if a.cmd == "status":
        status()
        return 0
    day = core.parse_date(a.date) if getattr(a, "date", None) else core.now_ny().date()
    try:
        if a.cmd == "now":
            now_ts = int(time.time())
            r = replay(day, a.feed, now_ts - now_ts % 60)
        else:
            r = replay(day, a.feed)
    except core.DeskError as e:
        r = {"error": "market data refused: %s" % e}
    if "error" in r:
        print("SHORTS JM SHADOW %s: %s" % (day, r["error"]))
        return 1
    show(r)
    if a.cmd == "eod" and not a.no_save:
        save(r)
        print("Saved to trader/desk/shorts_jm_shadow.jsonl (row for %s replaced)." % r["date"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
