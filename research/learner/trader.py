#!/usr/bin/env python3
"""W4 LEARNER TRADER (learner-v1, paper account PA31UCWGG): trades W4's own cards, sized by what W4 has learned.

Window 2's proven runner (research/free_shadow_live.py) is imported for every order, stop, exit and flatten. This file
only replaces WHERE signals come from (the cards' own signal(), the same function the lab tested) and HOW BIG a trade
is. Dry run by default; `run --live` sends paper orders.

WHAT MAY TRADE: the cards listed in research/learner/live.json ({"cards": ["w4-x.py", ...]}), each only if its file is
committed unchanged and the lab ledger shows: older years PASS, sealed years PASS, blind rebuild PASS.

SIZE (the learning part): for each card x market read (chop-reader-v1), belief = the average R after costs. It starts
  at the older-years backtest of that cell (the card's overall mean if the cell has under 30 trades), weighing 30
  trades, and moves with W4's own closed live trades up to YESTERDAY. At a signal one value is drawn from the belief:
  above +0.10 R risk $100, from -0.10 to +0.10 R $50, below -0.10 R $25. A card's first 20 live trades are always $25.
  The draw is seeded by date, card and minute, so anyone can recompute it. Every decision goes to decisions.jsonl.
LIMITS: $300 day loss (realised, plus the open risk and the new trade's risk) then no new entries; at most 3 open
  trades the same way; no entry after 15:30; flat 15:54; early-close days not traded; the take banks at 1R (Major).

Usage (window 4 only; keys come from the environment's network secrets, never typed):
  APCA_API_KEY_ID=placeholder APCA_API_SECRET_KEY=placeholder ALPACA_KEYS_VIA_PROXY=1 LEARNER_ACCOUNT_NUMBER=PA31UCWGG \\
      python3 research/learner/trader.py check | run [--live | --replay DATE] | status [--dry | --replay DATE]
"""
import datetime as dt
import json
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, ".."))
import lab  # noqa: E402
import free_shadow_live as fsl  # noqa: E402

LABEL = "W4 Learner v1: own cards, learned size; paper"
OTHER_ACCOUNTS = ("PA3Z6NPEH", "PA3U28DVH", "PA3I64VLC", "PA3WILC1Z", "PA38KEE0K")
PRIOR_N, PROBATION, DAY_LOSS, MAX_SAME_WAY = 30, 20, 300.0, 3
LIVE = os.path.join(HERE, "live.json")

fsl.BASE = os.path.join(fsl.ROOT, "trader", "desk", "learner_acct")
fsl.CARD, fsl.LABEL = "research/cards/learner-v1.md", LABEL
fsl.fs.LINES[:] = []                                            # none of the other windows' cards run here
fsl.signals = lambda Y, replay=True: (None, {})
_check_orig = fsl.account_check


def account_check():
    want = (os.environ.get("LEARNER_ACCOUNT_NUMBER") or "").strip()
    if want != "PA31UCWGG":
        return False, None, "LEARNER_ACCOUNT_NUMBER must be PA31UCWGG"
    os.environ["SHADOW_ACCOUNT_NUMBER"] = want
    ok, seen, why = _check_orig()
    if seen in OTHER_ACCOUNTS:
        return False, seen, "account %s belongs to another window: nothing is sent" % seen
    return ok, seen, (why.replace("shadow account", "Learner account") if ok else why)


fsl.account_check = account_check


# ------------------------------------------------------------------------------------------------- the learner
def live_history(before):
    """W4's closed live trades on days before `before`: [{card, read, r, date}], fees and all fills real."""
    out, Ls = [], []
    for name in ("ledger_history.jsonl", "ledger.json"):
        p = os.path.join(fsl.BASE, name)
        if os.path.exists(p):
            Ls += [json.loads(l) for l in open(p) if l.strip()] if name.endswith("l") else [json.load(open(p))]
    for L in Ls:
        if L.get("mode") != "live" or L["date"] >= before.isoformat():
            continue
        done = {}
        for t in L["trades"]:                              # a part exit ("...p") belongs to its trade
            if t["status"] == "closed" and t.get("risk_usd"):
                d = done.setdefault(t["id"].rstrip("p"), {"card": t["line"], "read": t["read"], "date": L["date"],
                                                          "usd": 0.0, "risk": t["risk_usd"]})
                sold = t["qty"] * (t["exit"] if t["side"] > 0 else t["entry"])
                d["usd"] += t["usd"] - lab.FEE * sold
        out += [dict(d, r=d["usd"] / d["risk"]) for d in done.values()]
    return out


def belief(prior, hist, card, read):
    """Normal belief about the mean R of one cell: backtest worth PRIOR_N trades, then live trades."""
    c = prior.get(read) or {"n": 0}
    base = c if c["n"] >= PRIOR_N else prior["ALL"]
    rs = [h["r"] for h in hist if h["card"] == card and h["read"] == read]
    n = PRIOR_N + len(rs)
    return {"mean": (PRIOR_N * base["mean"] + sum(rs)) / n, "se": max(base["sd"], 0.1) / math.sqrt(n), "live": len(rs),
            "from": "cell" if base is c else "all reads"}


def size(prior, hist, card, read, day, k):
    b = belief(prior, hist, card, read)
    draw = random.Random("%s|%s|%d" % (day, card, k)).gauss(b["mean"], b["se"])
    risk = 100.0 if draw > 0.10 else 50.0 if draw >= -0.10 else 25.0
    n = sum(h["card"] == card for h in hist)
    b.update(draw=round(draw, 4), learned=risk, card_live=n)
    if n < PROBATION:
        risk = 25.0
    b.update(risk=risk, mean=round(b["mean"], 4), se=round(b["se"], 4))
    return b


# ------------------------------------------------------------------------------------------------- cards and bars
def live_cards(strict=True):
    out = []
    names = json.load(open(LIVE))["cards"] if os.path.exists(LIVE) else []
    lab.verify()
    if names and strict and not lab.committed(LIVE):
        raise SystemExit("REFUSED: research/learner/live.json is not committed")
    for f in names:
        p = os.path.join(HERE, "cards", os.path.basename(f))
        M, s = lab.load_card(p), lab.sha(p)
        if strict and not (lab.committed(p) and lab.may_trade(s)):
            print("W4 NOT TRADED %s: it needs a commit, a sealed PASS and a blind rebuild PASS" % M.ID, flush=True)
            continue
        res = [r["res"] for r in lab.rows() if r["kind"] == "test" and r["sha"] == s]
        M.prior = res[-1]["cells"] if res else {"ALL": {"n": 0, "mean": 0.0, "sd": 1.0}}
        M.dsr = (res[-1].get("dsr") or 0.0) if res else 0.0
        out.append(M)
    return out


def previous(day):
    """The last 260 full sessions before `day` from the lab's bar files (kept fresh by `lab.py data --from YEAR`)."""
    return [d for y in (day.year - 2, day.year - 1, day.year) for d in lab.load_year(y) if d.date < day][-260:]


def as_day(bars, day, prev):
    import numpy as np
    b = [x for x in bars if not x.get("forming") and 570 <= x["m"] < 960]
    if b and b[0]["m"] > 570:                              # no trade in the first minutes: flat bars, as in the lab
        p = b[0]["o"]
        b = [{"m": m, "o": p, "h": p, "l": p, "c": p, "v": 0} for m in range(570, b[0]["m"])] + b
    if not b or [x["m"] for x in b] != list(range(570, 570 + len(b))):
        return None
    D = lab.Day()
    D.date, D.k, D.prev = day, len(b) - 1, prev
    for f in ("o", "h", "l", "c", "v"):
        setattr(D, f, np.array([x[f] for x in b], float))
    return D


_Base = fsl.Runner


class LearnerRunner(_Base):
    def __init__(self, mode, day, feed="iex"):
        _Base.__init__(self, mode, day, feed)
        self.cards = live_cards(strict=mode == "live")
        for M in self.cards:
            fsl.LINE_BY_KEY[M.ID] = (M.ID, M.ID, [M.ID], {"sym": "QQQ", "kind": "learner", "name": M.ID})
        self.prev = previous(day)
        self.hist = live_history(day)
        if not self.prev or (day - self.prev[-1].date).days > 5:
            self.say("NOTE", None, "the lab's bar files are stale or missing: run `lab.py data`; nothing trades today")
            self.cards = []
        self.off = fsl.fs.dix.is_early_close(day)
        self.say("CARDS", None, "%s | %d earlier sessions, last %s | %d live trades learned from%s" % (
            ", ".join("%s%s" % (M.ID, "" if M.dsr >= 0.95 else " (UNPROVEN)") for M in self.cards) or "none yet: no card "
            "has passed, so nothing will trade", len(self.prev), self.prev[-1].date if self.prev else "none",
            len(self.hist), " | early close: not traded today" if self.off else ""))

    def say(self, event, line, text):
        tag = {"live": "LIVE", "dry": "DRY-RUN", "replay": "REPLAY"}[self.mode]
        print("W4 %s %s %s%s | %s" % (tag, self.stamp(), event, " | " + line[1] if line else "", text), flush=True)

    def decide(self, row):
        with open(os.path.join(self.dir, "decisions.jsonl"), "a") as f:
            f.write(json.dumps(dict(row, date=self.day.isoformat(), at=self.stamp())) + "\n")

    def on_minute(self, Y, px):
        ref, m_now = px.get("QQQ"), Y["bars"][-1]["m"]
        just = set()
        for t in list(self.open_trades()):
            if t.get("hold") and m_now >= t["in_m"] + t["hold"]:
                self.close(t, "time: held %d minutes" % t["hold"], ref)
                just.add(t["line"])
        D = None if self.off or ref is None else as_day(Y["bars"], self.day, self.prev)
        if D is None:
            if not self.off:
                self.note_once("gap|%d" % m_now, "NOTE", None, "no price or a hole in the bars: no signals this minute")
            return self.save()
        for M in self.cards:
            key = "%s|%d" % (M.ID, D.k)
            if D.k not in M.MINUTES or D.k >= lab.K_LAST_ENTRY or key in self.L["acted"] or M.ID in just or any(
                    t["line"] == M.ID for t in self.open_trades()):
                continue
            self.L["acted"].append(key)
            try:
                s = M.signal(lab.cut(D, D.k, self.prev))
            except Exception as e:                        # one broken card must not stop the keeper
                self.say("CARD-ERROR", fsl.LINE_BY_KEY[M.ID], "%s: %s" % (type(e).__name__, e))
                continue
            if s:
                self.take_signal(M, s, D, ref, m_now)
        self.save()

    def take_signal(self, M, s, D, ref, m_now):
        line, side, stop = fsl.LINE_BY_KEY[M.ID], int(s["side"]), round(float(s["stop"]), 2)
        rd = lab.read(D, D.k)
        z = size(M.prior, self.hist, M.ID, rd, self.day.isoformat(), D.k)
        dist = side * (ref - stop)
        qty = int(min(math.floor(z["risk"] / dist + 1e-9), lab.MAX_NOTIONAL // ref)) if dist >= 0.02 else 0
        opened = self.open_trades()
        at_risk = sum(t.get("risk_usd", 100.0) for t in opened)
        no = ("price already past the stop" if dist < 0.02 else
              "under one share at this stop" if qty < 1 else
              "3 trades already open this way" if sum(t["side"] == side for t in opened) >= MAX_SAME_WAY else
              "day limit: realised $%+.0f, open risk $%.0f" % (self.realised(), at_risk)
              if -self.realised() + at_risk + z["risk"] > DAY_LOSS else
              self.sanity("QQQ", side, qty, ref, stop, float(D.c[-1])))
        self.decide(dict(z, card=M.ID, k=D.k, read=rd, side=side, ref=ref, stop=stop, qty=qty, refused=no))
        if no:
            return self.say("SKIP", line, no)
        t = self.enter(line, side, qty, stop, ref, "%s | risk $%.0f, belief %+.2f R +/- %.2f, drew %+.2f" % (
            rd, z["risk"], z["mean"], z["se"], z["draw"]), "%d|%d" % (D.k, side), fsl.hm(m_now))
        if not t:
            return None
        cap = t["entry"] + side * z["risk"] / qty
        tk = s.get("take")
        t["take"] = round(cap if tk is None else (min(cap, tk) if side > 0 else max(cap, tk)), 4)
        t.update(risk_usd=z["risk"], read=rd, hold=s.get("hold"), in_m=m_now)
        self.say("PLAN", line, "bank at %.2f%s" % (t["take"], ", out after %d minutes" % t["hold"] if t["hold"] else ""))
        self.save()
        return t


fsl.Runner = LearnerRunner


def all_lines():
    """Every card file, so `status` can show its trades."""
    folder = os.path.join(HERE, "cards")
    for f in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        if f.endswith(".py"):
            i = lab.load_card(os.path.join(HERE, "cards", f)).ID
            fsl.fs.LINES.append((i, i, [i], {"sym": "QQQ", "kind": "learner", "name": i}))


if __name__ == "__main__":
    all_lines()
    sys.argv[0] = "learner trader.py"
    sys.exit(fsl.main())
