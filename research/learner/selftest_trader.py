#!/usr/bin/env python3
"""Self-test of the Learner trader (no orders, no account calls). (1) Replays of past days give the same trades as the
lab. (2) Sizing: first 20 trades $25, then moves with evidence. (3) Wrong accounts refused. (4) An untested card and
a day-limit breach are refused. Usage: selftest_trader.py YYYY-MM-DD [...]"""
import contextlib
import datetime as dt
import io
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.chdir(os.path.join(HERE, "..", ".."))
import lab  # noqa: E402
import trader as T  # noqa: E402

TMP = tempfile.mkdtemp()
lab.OUT, lab.LEDGER, T.fsl.BASE = TMP, os.path.join(TMP, "l.jsonl"), os.path.join(TMP, "acct")
CARD = os.path.join(TMP, "coin.py")
open(CARD, "w").write('''import random
ID, WHY, MINUTES = "selftest-coin", "coin flip", range(5, 355, 5)
def signal(d):
    r = random.Random("%s|%d" % (d.date, d.k))
    s, p = r.choice((1, -1)), float(d.c[-1])
    return {"side": s, "stop": round(p - s * 0.0025 * p, 2), "take": r.choice((None, p + s * 0.001 * p)),
            "hold": r.choice((None, 20))}
''')


def main():
    M = lab.load_card(CARD)
    M.prior, M.dsr = {"ALL": {"n": 500, "mean": 0.0, "sd": 1.0}}, 0.0
    T.live_cards = lambda strict=True: [M]
    keep, T.size = T.size, lambda *a: {"risk": 100.0, "mean": 0, "se": 0, "draw": 0}
    T.DAY_LOSS = 1e9
    n = 0
    for a in sys.argv[1:]:
        day = dt.date.fromisoformat(a)
        D = [d for d in lab.load_year(day.year) if d.date == day]
        lab._G.update(card=CARD, days=D)
        want = [(t["k"], t["side"], t["q"], t["px"], t["x"]) for t in lab._run((0, 1))]
        out, box = io.StringIO(), []
        init = T.LearnerRunner.__init__

        def grab(self, *x, **y):
            init(self, *x, **y)
            box.append(self)
        T.LearnerRunner.__init__ = grab
        with contextlib.redirect_stdout(out):
            T.fsl.run_replay(day, "sip")
        T.LearnerRunner.__init__ = init
        got = [(t["in_m"] - 570, t["side"], t["qty"], t["entry"], t["exit"]) for t in box[0].L["trades"]]
        same = len(got) == len(want) and all(g[:3] == w[:3] and abs(g[3] - w[3]) < 0.01 and abs(g[4] - w[4]) < 0.01
                                             for g, w in zip(got, want))
        if not same:
            print(out.getvalue()[-3000:])
            print([x for x in zip(want, got) if x[0] != x[1]][:3], len(want), len(got))
            raise SystemExit("1 FAIL %s: replay and lab differ" % a)
        n += len(got)
    print("1 ok: %d trades on %d replayed days are the same trades as in the lab" % (n, len(sys.argv) - 1))
    T.size = keep
    pr = {"ALL": {"n": 500, "mean": 0.0, "sd": 1.0}}
    H = lambda r, k: [{"card": "x", "read": "MIXED", "r": r}] * k     # noqa: E731
    avg = lambda h: sum(T.size(pr, h, "x", "MIXED", "d%d" % i, 1)["risk"] for i in range(400)) / 400      # noqa: E731
    a, b, c, d = avg(H(1, 19)), avg([]), avg(H(0.8, 60)), avg(H(-0.8, 60))
    assert a == b == 25 and c > 95 and d < 30, (a, b, c, d)
    print("2 ok: first 20 trades $25; after good trades about $%.0f, after bad ones about $%.0f" % (c, d))
    for w in ("", "PA3Z6NPEH", "PA3U28DVH", "PA38KEE0K"):
        os.environ["LEARNER_ACCOUNT_NUMBER"] = w
        assert not T.account_check()[0]
    print("3 ok: every other account number is refused")
    assert not lab.may_trade(lab.sha(CARD)) and not lab.committed(CARD)
    R = T.LearnerRunner("dry", dt.date.fromisoformat(sys.argv[1]))
    T.DAY_LOSS = 300.0
    R.L["trades"] = [{"status": "closed", "usd": -280.0, "line": M.ID, "side": 1, "symbol": "QQQ"}]
    R.prev, D0 = [], D[0]
    R.take_signal(M, {"side": 1, "stop": D0.c[60] - 1}, lab.cut(D0, 60, []), float(D0.c[60]), 631)
    assert len(R.L["trades"]) == 1
    print("4 ok: an untested card may not trade; the $300 day limit refuses the next entry\nALL OK")


if __name__ == "__main__":
    main()
