"""SHORTS JM LIVE v1 + HARNESS v1 (window 4, paper account PA31UCWGG): the Card 2 short card, and a test bench that
tries fixes to the order machinery and keeps only the ones that measure better.

Jose / Major, Wed 23 Dec 2026 (desk window): "Use this harness in JM Shorts to see if we can improve those traits. We
can try out there." The traits are the order-machinery faults the desk measured on the live windows: exits refused by
Alpaca because the runner sent them before its own stop leg's cancel settled (403 40310000 "insufficient qty
available", windows 2 and 3, 22 Dec), entries filled away from the price the card saw (entry slippage), and stops that
fill past the stop price (stop slippage).

THE CARD: research/cards/shorts-jm-c2short-v1.json, unchanged: Card 2 (free_shadow's "c2" line: i2-noise-band-qqq,
  :00/:30 checks from 10:00, stop entry + 0.40%, $100 risk, take +$100, flat 15:54) SHORT SIDE ONLY. A check that
  wants long only closes the short; nothing opens long. Window 2's runner (research/free_shadow_live.py) is imported
  and does the work, with this window's own account, ledger (trader/desk/shorts_acct/) and only that one line.
  Status: DRAFT, Major first. The card says no orders before Major's word; `run` is a dry run by default.

THE HARNESS (pre-registered here; changing it is a new version). Every trade is put in arm A or arm B, alternating
  (arm = "AB"[(date ordinal + number of entries already made today) % 2]), so both arms see the same market.
    Arm A = the machinery exactly as window 2 runs it today.
    Arm B = two fixes, both only in how orders are sent, never in when or which way the card trades:
      H1 exit after the leg is gone: before a market exit, the runner cancels the trade's stop leg and then reads the
         leg every 0.5 s (up to 10 s) until Alpaca shows it canceled (or filled: then the trade is closed at that
         fill and no exit is sent). Arm A sleeps 1 s and sends.
      H2 capped entry: the entry is sent as a limit order 2 cents worse than the price the card saw (a sell short at
         ref - 0.02), with the same stop leg; if not filled within 5 s it is cancelled and sent at market (arm A:
         market at once).
  Measured per trade, from the runner's own ledger: entry slip (cents, the bad way = positive), seconds from the
  signal to the fill, stop slip on stop exits (cents past the stop, bad = positive), exit attempts refused by Alpaca.
  `harness` prints the two arms side by side. A fix is KEPT only if, after at least 20 trades in each arm, arm B is
  better on its own trait (H1: fewer refused exits and no worse stop slip; H2: lower mean entry slip and no missed
  entries) and no worse on the others. Kept fixes go to Jose and Major for the other windows; nothing is copied to
  windows 1, 2, 3 or 6 by this file.

SAFETY: everything in free_shadow_live (paper URL only, account re-checked before every order action, sanity checks),
  plus: the account must be SHORTS_ACCOUNT_NUMBER (env) and never another window's account.

Usage (window 4 only; keys come from the environment's network secrets, never typed):
  APCA_API_KEY_ID=placeholder APCA_API_SECRET_KEY=placeholder SHORTS_ACCOUNT_NUMBER=PA31UCWGG \\
      python3 research/shorts_jm_live.py check | run [--live | --replay DATE] | status [--dry | --replay DATE]
  python3 research/shorts_jm_live.py harness [--dir trader/desk/shorts_acct]
"""
import json
import os
import statistics
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

if len(sys.argv) > 1 and sys.argv[1] == "harness":
    MODE_HARNESS = True
else:
    MODE_HARNESS = False

import free_shadow_live as fsl  # noqa: E402

fs = fsl.fs
CARD = "research/cards/shorts-jm-c2short-v1.json"
LABEL = "Shorts JM C2 short + harness v1; DRAFT, Major first; not approved"
OTHER_ACCOUNTS = ("PA3Z6NPEH", "PA3U28DVH", "PA3I64VLC", "PA3WILC1Z", "PA38KEE0K")
LIMIT_CENTS, LIMIT_WAIT_S, LEG_WAIT_S = 0.02, 5, 10

fsl.BASE = os.path.join(fsl.ROOT, "trader", "desk", "shorts_acct")
fsl.CARD, fsl.LABEL = CARD, LABEL
fs.LINES[:] = [l for l in fs.LINES if l[0] == "c2"]
_check_orig = fsl.account_check


def account_check():
    want = (os.environ.get("SHORTS_ACCOUNT_NUMBER") or "").strip()
    if not want:
        return False, None, "SHORTS_ACCOUNT_NUMBER is not set"
    if want in OTHER_ACCOUNTS:
        return False, None, "SHORTS_ACCOUNT_NUMBER %s belongs to another window" % want
    os.environ["SHADOW_ACCOUNT_NUMBER"] = want
    ok, seen, why = _check_orig()
    if seen in OTHER_ACCOUNTS:
        return False, seen, "account %s belongs to another window: nothing is sent" % seen
    return ok, seen, (why.replace("shadow account", "Shorts JM account") if ok else why)


fsl.account_check = account_check
_Base = fsl.Runner


class ShortsRunner(_Base):
    arm_now = "A"

    def say(self, event, line, text):
        tag = {"live": "LIVE", "dry": "DRY-RUN", "replay": "REPLAY"}[self.mode]
        nm = (" | %s (%s)" % (line[1], line[2][0])) if line else ""
        print("W4 %s %s %s%s | %s" % (tag, self.stamp(), event, nm, text), flush=True)

    def next_arm(self):
        n = len([t for t in self.L["trades"] if not t["id"].endswith("p")])
        return "AB"[(self.day.toordinal() + n) % 2]

    def enter(self, line, side, qty, stop, ref, why, sim_key, entry_hm):
        if side > 0:
            self.say("SKIP", line, "Card 2 wants LONG at %s: short-only card, nothing opens long" % entry_hm)
            return None
        self.arm_now = self.next_arm()
        t0 = time.time()
        t = _Base.enter(self, line, side, qty, stop, ref, why, sim_key, entry_hm)
        if t:
            t["harness_arm"] = self.arm_now
            t["signal_to_fill_s"] = round(time.time() - t0, 1)
            t["entry_slip_c"] = round(100.0 * side * (ref - t["entry"]), 2) if ref else None
            t["exit_refused"] = 0
            self.say("HARNESS", line, "trade %s in arm %s (%s)" % (t["id"], t["harness_arm"], "H1+H2 on" if t["harness_arm"] == "B"
                                                                    else "today's machinery"))
            self.save()
        return t

    def submit(self, order, line, ref):
        b = self.arm_now == "B" and order.get("order_class") == "oto" and self.mode == "live" and ref
        if not b:
            return _Base.submit(self, order, line, ref)
        lim = dict(order, type="limit", limit_price="%.2f" % (ref + (LIMIT_CENTS if order["side"] == "buy"
                                                                       else -LIMIT_CENTS)))
        if not self.guard("H2 limit entry"):
            return None
        st, o = fsl.http("POST", fsl.PAPER + "/orders", lim)
        if st not in (200, 201) or not isinstance(o, dict) or not o.get("id"):
            self.say("REJECTED", line, "H2 limit entry refused: HTTP %s %s; sending at market" % (st, str(o)[:200]))
            return _Base.submit(self, order, line, ref)
        oid = o["id"]
        for _ in range(LIMIT_WAIT_S * 2):
            time.sleep(0.5)
            s2, o2 = fsl.http("GET", fsl.PAPER + "/orders/" + oid + "?nested=true")
            if isinstance(o2, dict) and o2.get("status") == "filled":
                return int(float(o2["filled_qty"])), float(o2["filled_avg_price"]), oid, o2
        if self.guard("cancel of the H2 limit %s" % oid):
            fsl.http("DELETE", fsl.PAPER + "/orders/" + oid)
        time.sleep(1)
        s2, o2 = fsl.http("GET", fsl.PAPER + "/orders/" + oid + "?nested=true")
        fq = int(float((o2 or {}).get("filled_qty") or 0)) if isinstance(o2, dict) else 0
        if fq:
            self.say("NOTE", line, "H2 limit %s filled %d of %s before the cancel; the rest is not sent" % (
                oid[:8], fq, order["qty"]))
            return fq, float(o2["filled_avg_price"]), oid, o2
        self.say("NOTE", line, "H2 limit %s not filled in %d s: sent at market" % (oid[:8], LIMIT_WAIT_S))
        return _Base.submit(self, order, line, ref)

    def cancel_leg(self, t, why):
        if t.get("harness_arm") != "B" or self.mode != "live" or not t.get("stop_order_id"):
            return _Base.cancel_leg(self, t, why)
        line = fsl.LINE_BY_KEY[t["line"]]
        if not self.guard("cancel of stop leg %s" % t["stop_order_id"]):
            return False
        leg = t["stop_order_id"]
        st, o = fsl.http("DELETE", fsl.PAPER + "/orders/" + leg)
        for _ in range(LEG_WAIT_S * 2):
            s2, o2 = fsl.http("GET", fsl.PAPER + "/orders/" + leg)
            stt = o2.get("status") if isinstance(o2, dict) else None
            if stt == "filled":
                self.close_filled(t, float(o2["filled_avg_price"]), "stop leg filled at Alpaca", o2.get("id"))
                return False
            if stt in ("canceled", "expired", "rejected"):
                t["stop_order_id"], t["stop_where"] = None, "local"
                return True
            time.sleep(0.5)
        self.say("NOTE", line, "H1: leg %s still not canceled after %d s; exit retried next pass" % (leg[:8],
                                                                                                    LEG_WAIT_S))
        return False

    def close(self, t, why, ref):
        ok = _Base.close(self, t, why, ref)
        if not ok and t["status"] == "open":
            t["exit_refused"] = t.get("exit_refused", 0) + 1
            self.save()
        return ok


fsl.Runner = ShortsRunner


def harness(base):
    rows = []
    paths = [os.path.join(base, "ledger.json")]
    hist = os.path.join(base, "ledger_history.jsonl")
    Ls = []
    for p in paths:
        if os.path.exists(p):
            Ls.append(json.load(open(p)))
    if os.path.exists(hist):
        Ls += [json.loads(l) for l in open(hist) if l.strip()]
    seen = set()
    for L in Ls:
        for t in L.get("trades", []):
            if t.get("harness_arm") and t["id"] not in seen and t["status"] == "closed":
                seen.add(t["id"])
                t["_mode"] = L.get("mode")
                rows.append(t)
    print("HARNESS v1 (%s): %d closed trades with an arm" % (base, len(rows)))
    for arm in "AB":
        g = [t for t in rows if t["harness_arm"] == arm]
        es = [t["entry_slip_c"] for t in g if t.get("entry_slip_c") is not None]
        sf = [t["signal_to_fill_s"] for t in g if t.get("signal_to_fill_s") is not None]
        ss = [100.0 * t["side"] * (t["stop"] - t["exit"]) for t in g if str(t.get("why", "")).startswith("stop")]
        rf = sum(t.get("exit_refused", 0) for t in g)
        print("  arm %s: %3d trades | entry slip %s c | signal->fill %s s | stop slip %s c over %d stops | refused "
              "exits %d | $ %+.2f" % (arm, len(g), ("%+.2f" % statistics.mean(es)) if es else "-",
                                       ("%.1f" % statistics.mean(sf)) if sf else "-",
                                       ("%+.2f" % statistics.mean(ss)) if ss else "-", len(ss), rf,
                                       sum(t.get("usd") or 0 for t in g)))
    n = min(len([t for t in rows if t["harness_arm"] == a]) for a in "AB")
    print("  verdict: " + ("too few trades (%d in the smaller arm; need 20 each)" % n if n < 20 else
                           "compare H1 and H2 by the keep rule in the file's docstring"))
    print("Dry-run and replay trades fill at the reference price by assumption, so only live trades measure slip.")


if __name__ == "__main__":
    if MODE_HARNESS:
        d = sys.argv[sys.argv.index("--dir") + 1] if "--dir" in sys.argv else fsl.BASE
        harness(d)
        sys.exit(0)
    sys.argv[0] = "shorts_jm_live.py"
    sys.exit(fsl.main())
