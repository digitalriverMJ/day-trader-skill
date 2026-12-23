"""MAJOR STRATEGIES v1 (window 5, paper account PA38KEE0K): the no-trend-watcher cards plus Major's news rule.

Jose, Wed 23 Dec 2026 (desk window, with Major): "the 3 windows, which is QQQ original, QQQ trend watcher, QQQ no
watcher, are not affected by this rule. This rule will only take place or work inside the window Major strategies
... Major wants to explore when news comes in and how it affects the market, and if we can capitalize on that type
of trading with news." And: "the cards that have no trend watcher and are the evolved ones ... copy and paste those
into major strategies and run major strategies with those cards ... to make signals and to make trades based on the
news. And of course on what the cards do."
Major, same day: "get us out if you feel the market's going to collapse, or if you feel that the market is going to
explode based on news. I want you to get in right away."

WHAT IT IS: exactly window 2's runner (research/free_shadow_live.py, free-shadow-live-v1: the same lines, every
block off, $100 risk, Major's keeper, the take, flat 15:54), imported and unchanged, on its own paper account and its
own ledger (trader/desk/major_acct/), plus ONE news layer that runs after the cards each minute. Windows 1, 2, 3 and 6
and their files are not touched.

THE NEWS LAYER (pre-registered here; a change is a new version):
  Triggers, each one-sided (DOWN = market falling, UP = market rising):
    SHOCK: QQQ closed bars, |close now / close 5 bars ago - 1| >= 0.50% or |close now / close 15 bars ago - 1| >=
           0.80% (research/news_judge.py v1 numbers).
    CALL:  a strength-3 DOWN or UP call in trader/desk/learn/news_calls.jsonl (written with research/news_judge.py
           call, by this window or relayed from the desk) whose "written" time is within the last 3 minutes.
  Each trigger side fires at most once per 15 minutes.
  On a DOWN trigger: every open LONG line (QQQ and TQQQ) is closed at market ("news exit"), then a NEWS line goes
    SHORT QQQ. On an UP trigger: every open SHORT line is closed, then the NEWS line goes LONG QQQ.
  NEWS line: QQQ only, market order, stop 0.30% from the price (rounded to the cent, loss side), shares =
    floor($100 / stop distance), Major's keeper and the take as for every line, at most 3 news entries a day, no news
    entry after 15:30, flat 15:54. A news entry on the other side closes the open news trade first.
  The cards keep trading after a news exit: a line takes its next replay entry as usual (the closed trade is not
  re-entered).
SAFETY: everything in free_shadow_live (paper URL only, account re-checked before every order action, dry run by
  default, sanity checks), plus: the account must be MAJOR_ACCOUNT_NUMBER (env) and never one of the other windows'
  accounts (PA3Z6NPEH, PA3U28DVH, PA3I64VLC, PA3WILC1Z, PA31UCWGG).
Status: paper, on Jose's word; not approved; results judged only after the 7-week run like every card.

Usage (window 5 only; keys come from the environment's network secrets, never typed):
  APCA_API_KEY_ID=placeholder APCA_API_SECRET_KEY=placeholder MAJOR_ACCOUNT_NUMBER=PA38KEE0K \\
      python3 research/major_news_live.py check | run [--live | --replay DATE] | status [--dry | --replay DATE]
"""
import datetime as dt
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import free_shadow_live as fsl  # noqa: E402

CARD = "research/cards/major-news-v1.json"
LABEL = "Major strategies: no-watcher cards + news layer; paper on Jose's word; not approved"
OTHER_ACCOUNTS = ("PA3Z6NPEH", "PA3U28DVH", "PA3I64VLC", "PA3WILC1Z", "PA31UCWGG")
FAST_BARS, FAST_PCT, SLOW_BARS, SLOW_PCT = 5, 0.50, 15, 0.80
CALL_FRESH_S, QUIET_S = 180, 15 * 60
NEWS_STOP_PCT, NEWS_MAX, NEWS_LAST_MIN = 0.30, 3, 15 * 60 + 30
CALLS = os.path.join(fsl.ROOT, "trader", "desk", "learn", "news_calls.jsonl")
NEWS_LINE = ("news", "News (Major)", ["news-v1"], {"sym": "QQQ", "kind": "news", "name": "News"})

# Own account, own ledger, own labels. Set before any Runner exists.
fsl.BASE = os.path.join(fsl.ROOT, "trader", "desk", "major_acct")
fsl.CARD, fsl.LABEL = CARD, LABEL
fsl.LINE_BY_KEY[NEWS_LINE[0]] = NEWS_LINE
_check_orig = fsl.account_check


def account_check():
    want = (os.environ.get("MAJOR_ACCOUNT_NUMBER") or "").strip()
    if not want:
        return False, None, "MAJOR_ACCOUNT_NUMBER is not set"
    if want in OTHER_ACCOUNTS:
        return False, None, "MAJOR_ACCOUNT_NUMBER %s belongs to another window" % want
    os.environ["SHADOW_ACCOUNT_NUMBER"] = want
    ok, seen, why = _check_orig()
    if seen in OTHER_ACCOUNTS:
        return False, seen, "account %s belongs to another window: nothing is sent" % seen
    return ok, seen, (why.replace("shadow account", "Major strategies account") if ok else why)


fsl.account_check = account_check


def shock(bars):
    """(side, move5, move15) from the closed bars (the forming minute is left out), or None."""
    c = [b["c"] for b in bars if not b.get("forming")]
    if len(c) <= SLOW_BARS:
        return None
    f = 100.0 * (c[-1] / c[-1 - FAST_BARS] - 1)
    s = 100.0 * (c[-1] / c[-1 - SLOW_BARS] - 1)
    if abs(f) >= FAST_PCT or abs(s) >= SLOW_PCT:
        lead = f if abs(f) >= FAST_PCT else s
        return (-1 if lead < 0 else 1), f, s
    return None


def fresh_calls(day, at_ts):
    out = []
    if not os.path.exists(CALLS):
        return out
    for l in open(CALLS):
        try:
            r = json.loads(l)
        except ValueError:
            continue
        if r.get("day") != day.isoformat() or int(r.get("strength", 0)) < 3 or r.get("call") not in ("DOWN", "UP"):
            continue
        w = dt.datetime.fromisoformat(r["written"]).timestamp()
        if 0 <= at_ts - w <= CALL_FRESH_S:
            out.append(r)
    return out


_Base = fsl.Runner


class NewsRunner(_Base):
    def say(self, event, line, text):
        tag = {"live": "LIVE", "dry": "DRY-RUN", "replay": "REPLAY"}[self.mode]
        nm = (" | %s (%s)" % (line[1], line[2][0])) if line else ""
        print("W5 %s %s %s%s | %s" % (tag, self.stamp(), event, nm, text), flush=True)

    def on_minute(self, Y, px):
        _Base.on_minute(self, Y, px)
        self.news(Y, px)

    def news(self, Y, px):
        bars = Y["bars"]
        if not bars:
            return
        at_ts = bars[-1]["t"] if self.mode == "replay" else fsl.now().timestamp()
        m_now = bars[-1]["m"]
        N = self.L.setdefault("news", {"last": {}, "entries": 0, "calls_used": []})
        trig = []
        s = shock(bars)
        if s:
            trig.append((s[0], "SHOCK: QQQ %+.2f%% in 5 min, %+.2f%% in 15 min" % (s[1], s[2])))
        for c in fresh_calls(self.day, at_ts):
            k = c["written"] + "|" + c["headline"][:40]
            if k not in N["calls_used"]:
                N["calls_used"].append(k)
                trig.append((-1 if c["call"] == "DOWN" else 1, "CALL %s strength 3 at %s: %s" % (
                    c["call"], c["at"], c["headline"][:80])))
        for side, why in trig:
            last = N["last"].get(str(side))
            if last is not None and at_ts - last < QUIET_S:
                continue
            N["last"][str(side)] = at_ts
            word = "DOWN" if side < 0 else "UP"
            self.say("NEWS", NEWS_LINE, "%s trigger: %s" % (word, why))
            for t in list(self.open_trades()):
                if t["side"] == -side:
                    self.close(t, "news exit (%s): %s" % (word, why), px.get(t["symbol"]))
            self.news_entry(side, why, px, m_now, N)
        self.save()

    def news_entry(self, side, why, px, m_now, N):
        line = NEWS_LINE
        if m_now > NEWS_LAST_MIN:
            self.say("SKIP", line, "news entry after 15:30: not taken")
            return
        if N["entries"] >= NEWS_MAX:
            self.say("SKIP", line, "news entry: already %d news entries today (max %d)" % (N["entries"], NEWS_MAX))
            return
        held = [t for t in self.open_trades("QQQ") if t["line"] == "news"]
        if held and held[0]["side"] == side:
            self.say("SKIP", line, "news line already holds QQQ %s" % fsl.SIDEW[side])
            return
        for t in held:
            self.close(t, "news line turns %s" % fsl.SIDEW[side], px.get("QQQ"))
        ref = px.get("QQQ")
        if not ref:
            self.say("SKIP", line, "no QQQ price now: news entry not sent")
            return
        dist = round(ref * NEWS_STOP_PCT / 100.0, 2)
        stop = round(ref - side * dist, 2)
        qty = int(math.floor(fsl.RISK / dist + 1e-9))
        bad = self.sanity("QQQ", side, qty, ref, stop, ref)
        if bad:
            self.say("SANITY", line, "news entry not sent: %s" % bad)
            return
        hm = fsl.hm(m_now)
        t = self.enter(line, side, qty, stop, ref, "news: " + why, "news|%s|%d" % (hm, side), hm)
        if t:
            N["entries"] += 1
            self.L["noted"].append("gone|" + t["id"])   # the cards' replay never holds a news trade: no note


fsl.Runner = NewsRunner

if __name__ == "__main__":
    sys.argv[0] = "major_news_live.py"
    sys.exit(fsl.main())
