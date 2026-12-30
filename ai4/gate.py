"""AI4's only road to the broker. Paper only. It refuses what is over the limits; getting out is never refused.

  python3 ai4/gate.py in QQQ up STOP% TAKE% N "why, and what I see"   buys (up) or sells short (down). N is the number of my
                                         idea that it follows, or 0 for my own read of the chart
  python3 ai4/gate.py out N "why"        closes trade N
  python3 ai4/gate.py notrade "why"      what stopped me from trading today; the manager is told
  python3 ai4/gate.py status
  python3 ai4/gate.py guard              runs all day by itself: closes everything 6 minutes before the close (15:54, or 12:54 on a short day)
  python3 ai4/gate.py flat               closes everything now
  python3 ai4/gate.py daily              after the close: the broker's trades against the record
  python3 ai4/gate.py owner              (a hook runs this) the owner's typed word: "start" allows trades; "stop" forbids
                                         them and closes everything within a minute, from a phone too

An idea in use (passed its test, and the owner typed "approve N") is traded at the normal size. An idea that hasn't passed is on
trial: one share, one such idea at a time, 20 trades at most, and never when an idea in use has a signal in the same hour.
The owner's typed "approve N", "retry N" or "skip N" counts only for an idea that passed.
The size is the program's, never mine: one share until the first trade was opened and closed without a fault
of the machinery (the owner, 30 Dec 2026, 12:27: "Full size today"), then as many
as lose about $85 at the stop, so that a worse fill stays under $100. A fault puts it back to one share until the desk has fixed it.
The day's $300 count from the start of the day: the broker's value at yesterday's close (the owner, 30 Dec 2026, about 15:57, "yes" to exactly that question; until then from the best point of the day).
The stop is at least 0.30% away (TQQQ 0.90%), the take at least as far as the stop. A trade needs my own call the same way,
less than an hour old, the picture opened, and a shape or setup that I named beforehand (eyes.py name). The stop and the take are held by the broker, so they work when this window sleeps."""
import datetime as D
import fcntl
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "trader-desk")]
import account_lock  # noqa: E402
import record  # noqa: E402
import save  # noqa: E402
from calls import when  # noqa: E402
import chart  # noqa: E402
from chart import NY, SYMBOLS  # noqa: E402

PRACTICE, DAYS, MONEY = 1, 1, 85                           # trades with one share, on at least so many different days; after them, dollars lost at the stop. It was 20 and 10 (the owner, 30 Dec 2026, 12:27: "Full size today"). The 85 is our number, under the 100 a trade
FLOOR = dict(QQQ=.30, TQQQ=.90)                            # percent: closer than this, chance and costs decide the trade
WIDEST = dict(QQQ=2, TQQQ=3)                               # percent: the widest stop. On QQQ the same as in tests.py
SECOND = "free"                                            # each plan is its own trade, also beside an open one the same way, up to SAME (the owner, 30 Dec 2026, 14:39: "If it finds a new trade, it must be able to take a new trade"; how many at once is our number). "reason": only a different idea. "stop": none at all
RULES = ("set-up first", "the place before the percent", "full size after one clean close", "each plan its own trade", "close and turn round is marked", "no plan ended by a candle's tip", "three charts for a plan")      # in force at a trade; a new version with another rule changes this line
TURN = 0                                                   # minutes without a trade the other way after I closed one by hand. 0: off. 30 waits for the owner's yes
RISK, DAY, SAME, LAST, FLAT = 100, 300, 3, 30, 6           # dollars, dollars, trades one way, minutes before the close


def api(method, path, body=None):
    r = urllib.request.Request(account_lock.PAPER + path, method=method, headers={**account_lock.HDR, "Content-Type": "application/json"},
                               data=json.dumps(body).encode() if body else None)
    try:
        with urllib.request.urlopen(r, timeout=15) as f:
            return json.loads(f.read() or b"null")
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise RuntimeError("the broker refused: %s" % e.read().decode()[:300])


def now():
    return D.datetime.now(D.timezone.utc)


def minutes_left():
    """Minutes to today's close, or None when the market is shut. The broker knows the short days."""
    c = api("GET", "/clock")
    return (D.datetime.fromisoformat(c["next_close"]) - now()).total_seconds() / 60 if c["is_open"] else None


def running():
    """The trades that are not closed, by number: the record's own lines."""
    t = {r["n"]: r for r in record.read("trades") if r["what"] == "in"}
    for r in record.read("trades"):
        if r["what"] in ("out", "failed"):
            t.pop(r["trade"], None)
        elif r["what"] == "filled" and r["trade"] in t:    # what the broker really gave, not what was asked
            t[r["trade"]] = dict(t[r["trade"]], **{k: r[k] for k in ("fill", "stop", "take", "risk")})
    return t


def shares(r):
    """What a trade adds to the position: its shares, minus when it was sold short."""
    return r.get("qty", 1) * (1 if r["side"] == "up" else -1)


def others(n, sym):
    return sum(shares(r) for k, r in running().items() if r["symbol"] == sym and k != n)


def fault(n, why):
    """The machinery did not do its work on trade n. Written once; the size goes back to one share."""
    def once(rows):
        if any(r["what"] == "fault" and r["trade"] == n and r["why"] == why for r in rows):
            raise LookupError
    try:
        record.add("trades", once, what="fault", trade=n, why=why)
        print("FAULT on trade %d: %s. One share until the desk has fixed it. Tell the manager." % (n, why), flush=True)
    except LookupError:
        pass


def named(f):
    """A fault with its name. One without a name is a finding, not a blank (our partner, 30 Dec 2026)."""
    return "fault %d on trade %d: %s" % (f[0], f[1], (f[2] or "").strip() or "UNNAMED. The record doesn't say which, and that is a finding")


def faults():
    """(faults still open, [(fault, the later clean trade that cleared it)]). A fault is (its line, its trade, why)."""
    import lock
    T, repaired = record.read("trades"), lock.listed("repaired")
    out, seen = {r["trade"]: r["n"] for r in T if r["what"] == "out"}, {r["trade"] for r in T if r["what"] == "filled"}
    bad = [(r["n"], r["trade"], r["why"]) for r in T if r["what"] in ("fault", "failed")]
    bad += [(line, n, "its fill was never seen") for n, line in out.items() if n not in seen]
    bad = [x for x in bad if x[0] not in repaired]         # by its own line in the record: one repair, one fault
    clean = {r["n"] for r in T if r["what"] == "in"} & set(out) & seen - {x[1] for x in bad}
    by = {x: min((n for n in clean if n > x[0]), default=None) for x in bad}      # one later trade, opened and closed without a fault, proves that the machinery works again (our partner, 30 Dec 2026)
    return [x for x in bad if not by[x]], [(x, by[x]) for x in sorted(bad) if by[x]]


def healed():
    """Each cleared fault by its own line, so that a second one can't hide behind the first."""
    return faults()[1]


def not_ready():
    """Why the size is still one share, or None. It asks whether the machinery worked, never whether money was made."""
    T, bad = record.read("trades"), faults()[0]
    out = {r["trade"]: r["n"] for r in T if r["what"] == "out"}
    if bad:
        return "fault %d, on trade %d: %s" % min(bad)
    tiny = {r["n"] for r in T if r["what"] == "in" and r.get("tiny")}
    out = {k: v for k, v in out.items() if k not in tiny}  # a small M or W never makes a trade bigger (our partner, 30 Dec 2026)
    if len(out) < PRACTICE:
        return "%d of %d first trades are closed" % (len(out), PRACTICE)
    days = {record.day(when(r)) for r in T if r["what"] == "in" and r["n"] in out}
    if len(days) < DAYS:                                   # twenty trades can be over in two mornings (the owner, 30 Dec 2026)
        return "the practice trades are from %d of %d different days" % (len(days), DAYS)


def best_today(acct):
    """The highest the account stood today, open trades included. No limit since 30 Dec 2026, only the evening's line on what was given back. The broker keeps it minute by minute, so it outlives this window."""
    h = api("GET", "/account/portfolio/history?period=1D&timeframe=1Min") or {}
    P = [(t, float(e)) for t, e in zip(h.get("timestamp") or [], h.get("equity") or []) if e]
    P = [(t, e) for t, e in P if D.datetime.fromtimestamp(t, NY).date() == now().astimezone(NY).date()]
    if not P:                                              # not known is not the same as no gain
        raise LookupError("the broker shows no account values for today")
    if now().timestamp() - P[-1][0] > 1200:                # late, not missing: the best point known so far and the account right now
        print("the broker's account values are %d minutes late. I use the best point that is known" % ((now().timestamp() - P[-1][0]) / 60))
    return max([e for _, e in P] + [float(acct["equity"]), float(acct["last_equity"])])


def to_stop(held):
    """Dollars the open trades lose from here to their stops: at least the planned risk, more when one is ahead."""
    at = {p["symbol"]: float(p["current_price"]) for p in api("GET", "/positions") or []} if held else {}
    return sum(max(r["risk"], (at.get(r["symbol"], r["stop"]) - r["stop"]) * shares(r)) for r in held.values())


def over_day(acct, risk):
    """Why a trade with this risk does not fit in the day's money any more, or None."""
    held = running()
    try:
        start = float(acct["last_equity"])
        if start <= 0:
            raise ValueError("no value for the start of the day")
        down, open_ = start - float(acct["equity"]), to_stop(held)      # ahead: down is below zero, so a gain makes room
    except (LookupError, RuntimeError, OSError, ValueError, TypeError) as e:
        return "can't see the start of the day (%s), so no new trade now." % repr(e)[:120]
    if down + open_ + risk > DAY:
        return "the day is $%.2f below its start, the open stops could cost $%.2f and this trade $%.2f: together over the $%d limit." % (down, open_, risk, DAY)


def order(n):
    return api("GET", "/orders:by_client_order_id?client_order_id=ai4-%d&nested=true" % n)


def legs(n, o):
    """The stop and the take of trade n, also the ones that replaced the first two."""
    out = list((o or {}).get("legs") or [])
    for r in record.read("trades"):
        for i in r.get("legs") or [] if r.get("trade") == n else []:
            if i not in [x["id"] for x in out]:
                x = api("GET", "/orders/" + i)
                if x:
                    out.append(x)
    return out


def never(n, sym):
    """True only when the broker, asked five times over a minute, has no such order alive and holds no share for it."""
    for i in range(5):
        o = order(n)
        if o and (o["status"] not in ("rejected", "canceled", "expired") or float(o.get("filled_qty") or 0)):
            return False                                   # also when only a part was bought before it ended
        if i < 4:
            time.sleep(15)
    held = sum(float(p["qty"]) for p in api("GET", "/positions") if p["symbol"] == sym)
    if held != others(n, sym):
        print("trade %d: the broker does not show the order but holds the share. It stays watched. TELL THE OWNER." % n, flush=True)
        return False
    return True


def closed(n, price, oid, why):
    """One line for one closed trade, also when the guard and the window see it at the same moment."""
    def once(rows):
        if any(r["what"] in ("out", "failed") and r["trade"] == n for r in rows):
            raise LookupError
    try:
        record.add("trades", once, what="out", trade=n, price=price and float(price), order=oid, why=why)
    except LookupError:
        pass


def late_fills():
    """A trade can hit its stop before its fill was noted. That is the market, not a fault: the broker's own price is written."""
    T = record.read("trades")
    noted = {r["trade"] for r in T if r["what"] == "filled"}
    for n in {r["trade"] for r in T if r["what"] == "out"} - noted:
        t, o = next(r for r in T if r["n"] == n), order(n)
        if o and o.get("filled_avg_price"):
            fill = float(o["filled_avg_price"])
            risk = (fill - t["stop"]) * (1 if t["side"] == "up" else -1) * float(o.get("filled_qty") or t.get("qty", 1))
            record.add("trades", what="filled", trade=n, fill=fill, stop=t["stop"], take=t["take"], risk=round(risk, 2), legs=[], late=True)


def settle(quick=False):
    """Note every trade that the broker has closed at its stop or take."""
    asked = {r["trade"]: r["why"] for r in record.read("trades") if r["what"] == "leaving"}
    for n, t in running().items():
        o = order(n)
        for leg in legs(n, o):
            if leg["status"] == "filled":
                closed(n, leg["filled_avg_price"], leg["id"], asked.get(n) or ("take" if leg["type"] == "limit" else "stop"))
        if (o is None or o["status"] in ("rejected", "canceled", "expired")) and n in running() and not quick and never(n, t["symbol"]):
            record.add("trades", what="failed", trade=n, why="no fill: %s" % (o["status"] if o else "the order never arrived"))
    late_fills()


def shelf(idea, sym, no):
    """Which of the three scores this trade belongs to: "own" view, an idea on "trial", or a "tested" idea."""
    if not idea:
        return "own"
    import tests
    if tests.ending(idea):
        no("idea %d is dead. %s" % (idea, tests.ending(idea)))
    if tests.stage(idea, {}) == "in use":
        return "tested"
    trial = tests.on_trial()
    if any(n != idea for n in trial):
        no("idea %d is on trial already. One at a time: test it or drop it first." % next(n for n in trial if n != idea))
    if trial.get(idea, 0) >= tests.TRIAL:
        no("idea %d has had its %d trades on trial. Now it takes the test, or I drop it." % (idea, tests.TRIAL))
    try:
        first = tests.signals()
    except (Exception, SystemExit) as e:                   # not known is not the same as none: a trial can wait
        no("can't see whether an idea in use has a signal (%s), so no trade on trial now." % repr(e)[:120])
    if first:
        no("idea %d is in use and has a signal in this hour. It goes first." % first[0])
    return "trial"


def same_bet(held, why):
    """Is this the bet that I hold already? One idea is traded once."""
    if not held or SECOND == "free":
        return None
    if SECOND == "stop":
        return "a trade the same way is open. For now there is no second one beside it (temporary, until the owner decides). Name rule 8."
    m = re.search(r"different idea:\s*(.+)", why, re.I | re.S)
    if not m or len(m[1].split()) < 8:
        return "a trade the same way is open. The same idea is not traded twice. Is it another one? Then end the reason with \"Different idea: \" and at least 8 words on what makes it different. Else name rule 8."


def machine():
    """Which version of the programs this is, and how many new ones came in today: a trade on a machine that changed five times measures the changes, too (our partner, 30 Dec 2026)."""
    try:
        here = os.path.dirname(os.path.realpath(__file__))
        run = lambda *a: subprocess.run(["git", "-C", here, *a], capture_output=True, text=True, timeout=10, check=True).stdout.split()
        day = lambda t: D.datetime.fromtimestamp(int(t), NY).date()
        pulls = [x.split("|") for x in run("reflog", "show", "-n", "60", "--format=%h|%gd", "--date=unix", "HEAD")]
        return dict(version=run("rev-parse", "--short", "HEAD")[0], versions_today=len({h for h, t in pulls if day(t.split("{")[1].rstrip("}")) == now().astimezone(NY).date()}))
    except (OSError, ValueError, IndexError, subprocess.SubprocessError):
        return dict(version=None, versions_today=None)


def enter(sym, side, stop, take, idea, why):
    def no(x):
        raise SystemExit("REFUSED: " + x)
    if sym not in SYMBOLS or side not in ("up", "down"):
        no("QQQ or TQQQ, up or down.")
    if len(why.split()) < 8:
        no("write the reason first, at least 8 words.")
    stop, take, idea = float(stop), float(take), int(idea)
    if idea > len(record.read("ideas")) or any(r["idea"] == idea and r["kind"] == "dropped" for r in record.read("results")):
        no("there is no idea %d, or it was dropped." % idea)
    if idea and record.read("ideas")[idea - 1].get("base", "").startswith("copy "):
        no("idea %d is another window's card, kept as a yardstick. It is never traded." % idea)
    book = shelf(idea, sym, no)
    if not FLOOR[sym] <= stop <= WIDEST[sym] or not stop - 1e-9 <= take <= 10:
        no("on %s the stop must be %.2f to %d percent away, and the take at least as far as the stop, at most 10." % (sym, FLOOR[sym], WIDEST[sym]))
    word = [r["word"] for r in record.read("owner") if r["word"] in ("start", "stop")]
    if not word or word[-1] != "start":
        no("the owner has not typed start.")
    bad = account_lock.refuse()
    if bad:
        no(bad)
    import facts
    bad = facts.blocked()
    if bad:
        no("no new trades today: %s." % bad)
    left = minutes_left()
    if left is None or left <= LAST or now().astimezone(NY).strftime("%H:%M") < "09:50":
        no("new trades run from 09:50 until 30 minutes before the close.")
    import eyes
    early = eyes.too_early()
    if early:
        no(early)
    if not watched():
        no("the guard is not running and could not be started, so nothing would close this trade at 15:54. Tell my manager.")
    look = [r for r in record.read("looks") if r["symbol"] == sym]
    if not look or now() - when(look[-1]) > D.timedelta(minutes=5):
        chart.shut(sym, "look first. The last picture of %s is missing or over 5 minutes old." % sym)
    if not chart.opened(look[-1]):
        chart.shut(sym, "I have not opened the picture of look %d. The chart first, then the numbers." % look[-1]["n"])
    said = sorted(record.read("calls") + record.read("changes"), key=when)     # its latest view: the hourly call, or a change of mind after it (the owner, 30 Dec 2026)
    if not said or now() - when(said[-1]) > D.timedelta(minutes=60) or said[-1]["side"] != side:
        no("first my own call. My latest call or change must say %s and be less than an hour old." % side)
    if said[-1].get("sure") == 50:
        no("the last call says I don't know. There is nothing to trade on.")
    shape, entry = eyes.fit(sym, side, no, look[-1]["price"], stop)
    try:
        on_line = eyes.under(sym, shape)
    except Exception as e:                                 # a remark for the evening never stops a trade
        on_line = None
        print("which line it leans on could not be read (%s)" % type(e).__name__)
    words = facts.checked(why, "trade")
    settle(quick=True)                                     # no waiting between the plan and the order: the guard looks after the dead orders
    price, s = look[-1]["price"], 1 if side == "up" else -1
    small = not_ready() or book == "trial" and "idea %d is on trial" % idea
    qty = 1 if small else max(1, int(MONEY / (price * stop / 100)))
    risk = qty * price * stop / 100
    if risk > RISK:                                        # a fence for the day somebody raises MONEY, no safety check: at 85 it can't fire. The check on the real fill is in anchor()
        no("the risk is $%.2f, over $%d." % (risk, RISK))
    acct = api("GET", "/account")
    if float(acct["buying_power"]) < 1.05 * qty * price:   # read live before every order
        no("the account can't carry %d shares: it has $%.0f of buying power left. Tell the manager." % (qty, float(acct["buying_power"])))
    over = over_day(acct, risk)
    if over:
        no(over)

    def last(rows):                                        # asked again while the file is held: two orders at once
        done = {r["trade"] for r in rows if r["what"] in ("out", "failed")}
        live = [r for r in rows if r["what"] == "in" and r["n"] not in done]
        if sum(r["side"] == side for r in live) >= SAME:
            no("%d trades are already open the same way." % SAME)
        bad = same_bet(sum(r["side"] == side for r in live), why)
        if bad:
            no(bad)
        if any(r["symbol"] == sym and r["side"] != side for r in live):
            no("%s is open the other way. Close that one first." % sym)
    T = record.read("trades")                              # closed by hand and turned round within ten minutes: no fresh trade, counted apart (our partner, 30 Dec 2026)
    other = {r["n"] for r in T if r["what"] == "in" and r["symbol"] == sym and r["side"] != side}
    left_ = [r for r in T if r["what"] == "leaving" and r["trade"] in other and now() - when(r) < D.timedelta(minutes=TURN)]
    if left_:
        no("I closed trade %d by hand less than %d minutes ago. Closing and turning at once lost money in every year that was tested. I look, I name plans, and I wait." % (left_[-1]["trade"], TURN))
    turned = next((r["trade"] for r in reversed(T) if r["what"] == "leaving" and r["trade"] in other and now() - when(r) <= D.timedelta(minutes=10)), None)
    cost, times = turns()
    if turned and "this turn is worth it because" not in why.lower():
        no("this is a turn. The turns of today have cost %+.2f dollars so far, %d of them, with the one I just closed. If it is worth it all the same, I write in the reason: \"This turn is worth it because ...\"" % (cost, times + 1))
    n = record.add("trades", last, what="in", cost=cost if turned else None, healed=[[f[0], named(f), k] for f, k in healed()], **machine(), rules=RULES, aimed=any(r["shape"] == shape["n"] for r in record.read("aims")), turned=turned, symbol=sym, side=side, stop=round(price * (1 - s * stop / 100), 2),
                   practice=bool(small), tiny=bool(shape.get("tiny")), qty=qty, **{said[-1].get("kind", "call"): said[-1]["n"]}, take=round(price * (1 + s * take / 100), 2), away=[stop, take], risk=round(risk, 2), price=price, idea=idea, book=book, shape=shape["n"], entry=entry, line=on_line, why=why, look=look[-1]["n"], **words)
    try:
        api("POST", "/orders", dict(symbol=sym, qty=str(qty), side="buy" if s > 0 else "sell", type="market", time_in_force="day",
                                    client_order_id="ai4-%d" % n["n"], order_class="bracket",
                                    stop_loss=dict(stop_price="%.2f" % n["stop"]), take_profit=dict(limit_price="%.2f" % n["take"])))
    except (RuntimeError, OSError) as e:
        if never(n["n"], sym):                             # an answer that got lost is not an order that got lost
            record.add("trades", what="failed", trade=n["n"], why=str(e)[:300])
            raise SystemExit("NOT SENT: %s" % e)
    r = anchor(n["n"], stop, take)
    if not r:
        print("trade %d is already closed" % n["n"])
        return
    print("trade %d: %s %s, %d share%s, stop %.2f, take %.2f, risk about $%.2f%s" % (
        n["n"], sym, side, qty, "" if qty == 1 else "s", r["stop"], r["take"], r["risk"], " (one share: %s)" % small if small else ""))
    if on_line and on_line[1] < 3:
        print("it leans on my line %d, which is unconfirmed: %d touches. That stands in the record" % tuple(on_line))


def no_stop_left(n):
    """After a close: a stop or take that is still alive would open a trade the other way later. The guard asks again."""
    for i in range(6):                                     # the broker drops it by itself, a moment later
        alive = [x for x in legs(n, order(n)) if x["status"] not in ("filled", "canceled", "expired", "rejected", "replaced")]
        if not alive:
            return True
        time.sleep(.5)
    fault(n, "an order was left behind after the close")
    for x in alive:
        try:
            api("DELETE", "/orders/" + x["id"])
            print("trade %d: an order was still alive after the close, cancelled" % n, flush=True)
        except (RuntimeError, OSError) as e:
            print("trade %d: an order is still alive and can't be cancelled yet: %s" % (n, repr(e)[:150]), flush=True)
    return False


def anchor(n, stop, take):
    """The picture's last price is one exchange's, the fill is the whole market's. So the stop and the take are moved to
    their distance from the fill, and the real risk goes in the record. The first stop holds until the new one is there."""
    t = running().get(n)
    if not t:
        return None                                        # closed in the same second
    s, o = 1 if t["side"] == "up" else -1, order(n)
    if not o or not filled(o["id"]):
        print("trade %d: no fill seen yet. The first stop holds" % n)
        return t
    o = order(n)
    for _ in range(20):                                    # the broker shows the stop and the take a moment later: that is no fault
        if len([x for x in o.get("legs") or [] if x["type"] in ("limit", "stop")]) >= 2:
            break
        time.sleep(.5)
        o = order(n)
    else:
        print("trade %d: the broker doesn't show the stop and the take yet. The guard asks again" % n, flush=True)
        return t
    fill, now_ = float(o["filled_avg_price"]), dict(stop=t["stop"], take=t["take"])
    want, ids = dict(stop=round(fill * (1 - s * stop / 100), 2), take=round(fill * (1 + s * take / 100), 2)), []
    for x in o.get("legs") or []:
        k = "take" if x["type"] == "limit" else "stop"
        if want[k] == now_[k]:
            continue
        try:
            y = api("PATCH", "/orders/" + x["id"], {"limit_price" if k == "take" else "stop_price": "%.2f" % want[k]})
            now_[k] = want[k]
            ids.append(y["id"])
        except (RuntimeError, OSError, TypeError, KeyError) as e:
            print("trade %d: the %s stays where it was (%s)" % (n, k, repr(e)[:120]))
    record.add("trades", what="filled", trade=n, fill=fill, risk=round(s * (fill - now_["stop"]) * t.get("qty", 1), 2), legs=ids, **now_)
    if now_ != want:
        fault(n, "the stop or the take could not be moved to its place")
    t = running().get(n)
    if t and t["risk"] > RISK:                             # the real fill was worse and the stop could not follow it
        print("trade %d: at its real price it risks $%.2f, over $%d. Closing it" % (n, t["risk"], RISK), flush=True)
        leave(n, "the real risk was over $%d" % RISK)
    return running().get(n)


def filled(oid):
    for _ in range(20):
        c = api("GET", "/orders/" + oid)
        if c["status"] == "filled":
            return c
        if c["status"] in ("canceled", "expired", "rejected"):
            break
        time.sleep(.5)


def past(p, stop, up):
    """The price that closes a trade at once through its take: beyond the price, but never beyond its own stop, or the broker
    refuses it and the stop has to be cancelled first (AI4's find at its first turn round, 30 Dec 2026)."""
    q = max(p * .99, stop + .05) if up else min(p * 1.01, stop - .05)
    if (p - q) * (1 if up else -1) < .02:
        raise RuntimeError("price stands too near the stop to move the take")
    return round(q, 2)


def turns():
    """(what the turns of today brought in dollars, how many turns): the trades I closed by hand and turned round from, and one that I closed in the last ten minutes, which would be the next.
    Counted, never a lock (our partner and the consultant, 30 Dec 2026)."""
    T = [r for r in record.read("trades") if record.day(when(r)) == record.day()]
    ins, fills, outs = ({r[k]: r for r in T if r["what"] == w} for w, k in (("in", "n"), ("filled", "trade"), ("out", "trade")))
    from_ = {r["turned"] for r in ins.values() if r.get("turned")}
    new = {r["trade"] for r in T if r["what"] == "leaving" and now() - when(r) <= D.timedelta(minutes=10)}
    won = lambda i: (1 if ins[i]["side"] == "up" else -1) * (outs[i]["price"] - fills[i]["fill"]) * ins[i]["qty"]
    return round(sum(won(i) for i in from_ | new if i in ins and i in fills and i in outs and outs[i]["price"]), 2), len(from_)


def leave(n, why):
    """Close one trade. The broker keeps the stop until the trade is closed: the take is moved to where it fills at once,
    and the broker then drops the stop by itself. Only if that fails are both cancelled and the trade closed at market."""
    settle()
    t = running().get(int(n))
    if not t:
        print("trade %s is not open" % n)
        return
    n, up, o = t["n"], t["side"] == "up", order(t["n"])
    record.add("trades", what="leaving", trade=n, why=why)
    take = next((x for x in legs(n, o) if x["type"] == "limit" and x["status"] in ("new", "accepted", "held")), None)
    if o["status"] == "filled" and take:
        try:
            p = float(next(x for x in api("GET", "/positions") if x["symbol"] == t["symbol"])["current_price"])
            c = api("PATCH", "/orders/" + take["id"], dict(limit_price="%.2f" % past(p, t["stop"], up)))
            record.add("trades", what="moved", trade=n, legs=[c["id"]])
            c = filled(c["id"])
            if c:
                closed(n, c["filled_avg_price"], c["id"], why)
                print("trade %d closed at %s" % (n, c["filled_avg_price"]))
                no_stop_left(n)
                return
        except (RuntimeError, OSError, StopIteration, TypeError, KeyError) as e:
            print("trade %d: moving the take failed (%s), closing at market" % (n, repr(e)[:120]))
    done = ("filled", "canceled", "expired", "rejected", "replaced")
    for x in [o] + legs(n, o):
        if x["status"] not in done:
            try:
                api("DELETE", "/orders/" + x["id"])
            except RuntimeError:
                pass                                       # it filled or was cancelled meanwhile: settle() reads which
    for _ in range(20):
        o = order(n)
        if all(x["status"] in done for x in [o] + legs(n, o)):
            break
        time.sleep(.5)
    settle()
    if n not in running():
        print("trade %d was already closed by the broker" % n)
        return
    held = sum(float(x["qty"]) for x in api("GET", "/positions") if x["symbol"] == t["symbol"])
    rest = min(t.get("qty", 1), int((held - others(n, t["symbol"])) * (1 if up else -1)))     # a part may be gone already
    if rest <= 0:                                          # closing what is no longer there would open the other way
        closed(n, None, None, "already gone at the broker")
        fault(n, "it was gone at the broker, without a known price")
        print("trade %d: the broker no longer holds it. Price unknown, the manager must look" % n)
        return
    c = api("POST", "/orders", dict(symbol=t["symbol"], qty=str(rest), side="sell" if up else "buy", type="market",
                                    time_in_force="day", client_order_id="ai4-%d-out-%d" % (n, int(time.time()))))
    c = filled(c["id"])
    if not c:
        raise RuntimeError("trade %d: the closing order has not filled yet" % n)
    closed(n, c["filled_avg_price"], c["id"], why)
    print("trade %d closed at %s" % (n, c["filled_avg_price"]))


def flat(why="flat"):
    """Closes everything. An account that can't be read, or a broken record, does not stop it. Only a wrong account does."""
    bad = "only AI4's window closes AI4's account" if save.role() != "ai4" else account_lock.refuse(write=False)
    if bad:
        raise RuntimeError(bad)
    try:
        for n in list(running()):
            try:
                leave(n, why)
            except (RuntimeError, OSError, TypeError, KeyError) as e:
                print("trade %d: %s" % (n, repr(e)[:200]))
    except SystemExit as e:
        print("%s Closing at the broker without it." % e)
    if api("GET", "/positions"):                           # anything left on AI4's own account goes too
        api("DELETE", "/positions?cancel_orders=true")
        time.sleep(3)
    rest = api("GET", "/positions")
    try:
        for n in running() if not rest else ():
            closed(n, None, None, "closed with the whole account")
            fault(n, "it had to be closed with the whole account")
    except SystemExit:
        pass                                               # the record is broken: said above
    print("FLAT" if not rest else "NOT FLAT, TELL THE OWNER: %s" % [(p["symbol"], p["qty"]) for p in rest])
    return not rest


def hold():
    f = record.hold("guard")
    try:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return f
    except BlockingIOError:
        return None


def guarding():
    f = hold()
    if f:
        f.close()
    return f is None


def watched():
    """The guard starts itself (our partner, 30 Dec 2026: one forgotten restart and nothing closes at 15:54). Every look and every trade asks."""
    if guarding():
        return True
    if save.role() != "ai4":
        return False
    log = open(record.hold_path("guard.log"), "a")
    subprocess.Popen([sys.executable, os.path.join(HERE, "gate.py"), "guard"], stdout=log, stderr=log, stdin=subprocess.DEVNULL, start_new_session=True, cwd=os.path.dirname(HERE))
    for _ in range(20):
        time.sleep(.5)
        if guarding():
            print("the guard was off. It is on again", flush=True)
            return True
    return False


def stopped():
    w = [r["word"] for r in record.read("owner") if r["word"] in ("start", "stop")]
    return bool(w) and w[-1] == "stop"


def guard():
    f = hold()
    if not f:
        raise SystemExit("the guard is already running")
    print("guard on", flush=True)
    naked, clean = {}, set()
    while True:
        try:
            left = minutes_left()
            if left is None:
                if now().astimezone(NY).strftime("%H:%M") > "09:35":
                    if api("GET", "/positions"):
                        print("NOT FLAT AFTER THE CLOSE. TELL THE OWNER NOW.", flush=True)
                    print("market shut, guard off", flush=True)
                    return
            elif left <= FLAT:                             # first, because it needs nothing from the record
                if flat("close"):
                    return
            elif running() and stopped():
                flat("the owner typed stop")
            elif any(when(r).astimezone(NY).date() < now().astimezone(NY).date() for r in running().values()):
                flat("left open from an earlier day")
            else:
                settle()
                for r in record.read("trades")[-60:]:      # closed trades: are their stop and take really gone?
                    if r["what"] in ("leaving", "out") and r["trade"] not in clean and r["trade"] not in running() and no_stop_left(r["trade"]):
                        clean.add(r["trade"])
                for n, t in running().items():
                    if "fill" not in t and (now() - when(t)).total_seconds() > 30:
                        anchor(n, *t["away"])              # a slow fill: the stop still has to move to its place
                    o = order(n)
                    safe = not o or not (o["status"] == "filled" or float(o.get("filled_qty") or 0)) or any(      # also a part that filled
                        x["type"].startswith("stop") and x["status"] in ("new", "accepted", "filled", "partially_filled", "pending_new", "pending_replace")
                        or x["type"].startswith("stop") and x["status"] == "held" and o["status"] == "filled" for x in legs(n, o))
                    naked[n] = 0 if safe else naked.get(n, 0) + 1
                    if naked[n] >= 2:                      # twice in a row: the stop may be on its way to a new price
                        print("trade %d has no stop: closing it" % n, flush=True)
                        fault(n, "it had no stop at the broker")
                        leave(n, "no stop at the broker")
        except (Exception, SystemExit) as e:               # the guard must outlive every error
            print("guard: %s" % repr(e)[:200], flush=True)
            if "15:54" <= now().astimezone(NY).strftime("%H:%M") < "16:00":
                try:                                       # the broker's clock or the record failed: close anyway
                    flat("close")
                except (Exception, SystemExit) as e2:
                    print("guard: NOT CLOSED, trying again: %s" % repr(e2)[:200], flush=True)
        time.sleep(15)


def last_price(sym):
    r = urllib.request.Request("https://data.alpaca.markets/v2/stocks/%s/trades/latest?feed=iex" % sym, headers=account_lock.HDR)
    with urllib.request.urlopen(r, timeout=15) as f:
        return float(json.loads(f.read())["trade"]["p"])


def fills_of(today):
    out, more = [], ""
    while True:                                            # the broker gives at most 100 at a time
        page = api("GET", "/account/activities/FILL?date=%s&page_size=100%s" % (today, more)) or []
        out += page
        if len(page) < 100:
            return out
        more = "&page_token=" + page[-1]["id"]


def mismatch():
    """What the broker and the record do not agree on today. Reads only."""
    today = now().astimezone(NY).date().isoformat()
    ours = lambda rows: [r for r in rows if when(r).astimezone(NY).date().isoformat() == today]
    T = record.read("trades")
    fills = fills_of(today)
    asked = {i: api("GET", "/orders/" + i) for i in {f["order_id"] for f in fills}}
    at_broker = {f["order_id"] for f in fills}
    known, wrong = {r["order"] for r in T if r["what"] == "out"}, []
    ins = {"ai4-%d" % r["n"]: r["n"] for r in T if r["what"] == "in"}
    for i in at_broker:
        if i not in known and (asked.get(i) or {}).get("client_order_id") not in ins:
            wrong.append("the broker filled order %s, which is not in the record" % i)
    for r in ours(T):
        if r["what"] == "out" and r["order"] not in at_broker:
            wrong.append("trade %d is closed in the record, but the broker shows no fill" % r["trade"])
    for sym, qty in {p["symbol"]: float(p["qty"]) for p in api("GET", "/positions") or []}.items():
        if qty != others(None, sym):
            wrong.append("%s: the broker holds %g, the record says otherwise" % (sym, qty))
    if api("GET", "/account")["account_number"] != account_lock.window()[2]:
        wrong.append("this key reaches another account")
    return wrong


def daily():
    settle()
    today, wrong = now().astimezone(NY).date().isoformat(), mismatch()
    ours = lambda rows: [r for r in rows if when(r).astimezone(NY).date().isoformat() == today]
    T, fills = record.read("trades"), fills_of(today)
    if running() or api("GET", "/positions"):
        wrong.append("something is still open")
    if wrong and T:
        fault(max([r["n"] for r in T if r["what"] == "in"] or [0]), "broker and record did not agree at the end of the day")
    ends = [r["why"] for r in ours(T) if r["what"] == "out"]
    hand = sum(str(x).startswith("by hand") for x in ends)
    gain = sum((1 if f["side"] == "buy" else -1) * -float(f["qty"]) * float(f["price"]) for f in fills)
    n = sum(r["what"] == "in" for r in ours(T)) - sum(r["what"] == "failed" for r in ours(T))
    words = [r["word"] for r in record.read("owner") if r["word"] in ("start", "stop")]
    small = not_ready()
    print("SIZE: %s" % ("one share, because " + small if small else "about $%d at the stop" % MONEY))
    if not n and words and words[-1] == "start":           # it trades every market day (the owner, 29 Dec 2026)
        reason = [r["why"] for r in ours(record.read("notrade"))]
        wrong.append("no trade today: %s" % (reason[-1] if reason else "and no reason written"))
    import facts
    if facts.blocked():
        wrong.append(facts.blocked())
    r = record.add("daily", day=today, trades=n, dollars=round(gain, 2), calls=len(ours(record.read("calls"))), wrong=wrong,
                   at_take=ends.count("take"), at_stop=ends.count("stop"), by_hand=hand, prices="paper fills: a real order can get a worse price")
    print("%s: %d trades, %d calls" % (today, n, r["calls"]))
    print("ended at the take %d, at the stop %d, closed early by me %d, other %d" % (ends.count("take"), ends.count("stop"), hand, len(ends) - ends.count("take") - ends.count("stop") - hand))
    print("Paper fills: a real order can get a worse price. This is no live result.")
    print("Dollars today: %.2f. Whether a strategy works is read in risks won per trade and in the luck test, not in dollars." % r["dollars"])
    try:
        a = api("GET", "/account")
        print("Given back from the best point of the day: $%.2f" % max(0, best_today(a) - float(a["equity"])))
    except (LookupError, RuntimeError, OSError, ValueError, TypeError, KeyError):
        print("What was given back from the best point: not known")
    if small:
        print("PRACTICE: these trades are for learning only. They prove nothing either way.")
    print("WAKE THE MANAGER: " + "; ".join(wrong) if wrong else "broker and record agree")


def owner():
    """Runs on every message typed in this window. Only the bare word counts, never a sentence or another window's message."""
    if save.role() != "ai4":
        return
    word = str(json.load(sys.stdin).get("prompt", "")).strip().strip(".!\"'").lower()
    choice = re.fullmatch(r"(approve|retry|skip) (\d{1,4})", word)
    if choice:
        import tests
        n = int(choice[2])
        if n > len(record.read("ideas")) or n < 1 or tests.stage(n, {}) != "owner decides":
            print("NOT noted: idea %d is not waiting for the owner. Tell the owner so." % n)
            return
        record.add("owner", word=choice[1], idea=n)
        print("The owner typed %s for idea %d: noted. %s" % (choice[1], n, dict(approve="It is in use now.", retry="It goes back: a change is a new idea.", skip="It is dropped.")[choice[1]]))
        return
    if word in ("start", "stop"):
        try:
            record.add("owner", word=word)
        except SystemExit as e:
            print(e)
            if word == "stop":                             # a broken record must not stand in the way of "stop"
                flat("the owner typed stop")
            return
        print("The owner typed %s: noted. %s" % (word, "Trades may open." if word == "start" else "No new trades. The guard is closing everything now."))
        if word == "stop" and not guarding():
            flat("the owner typed stop")


def status():
    settle()
    small = not_ready()
    for n, r in running().items():
        print("trade %d open%s: %s %s, %d shares, stop %.2f, take %.2f, risk $%.2f" % (n, " (practice)" if r.get("practice") else "", r["symbol"], r["side"], r.get("qty", 1), r["stop"], r["take"], r["risk"]))
    print("next trade: %s" % ("one share, because " + small if small else "about $%d at the stop" % MONEY))
    w = [r["word"] for r in record.read("owner") if r["word"] in ("start", "stop")]
    for f, k in healed():
        print("cleared by trade %d: %s" % (k, named(f)))
    print("%d open | owner's word: %s | guard %s" % (len(running()), w[-1] if w else "none yet", "on" if guarding() else "OFF"))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["in"] and len(a) == 7 and a[5].isdigit():
        enter(*a[1:])
    elif a[:1] == ["out"] and len(a) == 3 and a[1].isdigit():
        leave(a[1], "by hand: " + a[2])
    elif a[:1] == ["notrade"] and len(a) == 2 and len(a[1].split()) >= 5:
        import facts
        record.add("notrade", why=a[1], **facts.checked(a[1], "notrade"))
    elif a in (["guard"], ["flat"], ["daily"], ["owner"], ["status"]):
        {"guard": guard, "flat": flat, "daily": daily, "owner": owner, "status": status}[a[0]]()
    else:
        sys.exit(__doc__)
