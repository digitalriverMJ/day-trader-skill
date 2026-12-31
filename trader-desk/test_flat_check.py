#!/usr/bin/env python3
"""flat_check.py against a made-up Alpaca and clock. Sends nothing."""
import datetime as dt
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import flat_check as F  # noqa: E402


class Fake:
    def __init__(s, acct, start, pos=None, orders=0, slow=0.0, dead=(), day=(2026, 12, 28)):
        s.t = dt.datetime(*day, *start, tzinfo=F.NY)
        s.acct, s.pos, s.slow, s.dead, s.key, s.closes = acct, dict(pos or {}), slow, dead, acct, []
        s.orders = {"stop%d" % i: None for i in range(orders)}
        s.out, s.busy_until = [], None

    def sleep(s, x):
        s.t += dt.timedelta(seconds=x)

    def call(s, m, p):
        s.sleep(0.2)
        if s.dead and s.dead[0] <= s.t.strftime("%H:%M:%S") < s.dead[1]:
            return 503, "x"
        s.orders = {k: v for k, v in s.orders.items() if v is None or v > s.t}
        if p.startswith("/orders?"):
            return 200, [{"id": k} for k in s.orders]
        if p == "/positions":
            return 200, [{"symbol": k, "qty": str(v)} for k, v in s.pos.items()]
        if m == "DELETE" and p.startswith("/orders/"):
            k = p.split("/")[-1]
            if k in s.orders and s.orders[k] is None:
                s.orders[k] = s.t + dt.timedelta(seconds=s.slow)
            return 204, {}
        if m == "DELETE":
            if s.orders:
                return 403, "insufficient qty available"
            s.closes.append((s.t.strftime("%H:%M:%S"), p.split("/")[-1], s.pos.pop(p.split("/")[-1])))
            return 200, {"id": "c%d" % len(s.closes)}
        return 200, {"id": p.split("/")[-1], "filled_avg_price": "1"}


def run(f, argv=()):
    F.now, F.time.sleep, F.call = lambda: f.t, f.sleep, f.call
    F.say = lambda x: f.out.append((f.t.strftime("%H:%M:%S"), x))
    F.LOG = os.devnull
    F.busy = lambda a: bool(f.busy_until) and f.t.strftime("%H:%M:%S") < f.busy_until
    F.os.makedirs = lambda *a, **k: None
    F.lock.window = lambda: ("s", "W", f.acct)
    F.lock.refuse = lambda write=True: None if f.key == f.acct else "ACCOUNT LOCK: this key reaches X"
    return F.main(list(argv))


class T(unittest.TestCase):
    W2, W3 = "PA3U28DVH", "PA3I64VLC"

    def setUp(s):
        import time
        s.busy = F.busy
        s.keep = (F.now, time.sleep, F.call, F.say, F.LOG, os.makedirs, F.lock.window, F.lock.refuse)

    def tearDown(s):
        F.busy = s.busy
        import time
        F.now, time.sleep, F.call, F.say, F.LOG, os.makedirs, F.lock.window, F.lock.refuse = s.keep

    def test_flat_sends_nothing(s):
        f = Fake(s.W2, (15, 50))
        s.assertEqual((run(f), f.closes), (0, []))
        s.assertGreaterEqual(f.out[-1][0], "15:56:00")

    def test_leftover_closed_even_when_the_cancel_is_slow(s):
        f = Fake(s.W2, (15, 50), {"QQQ": 6, "TQQQ": -40}, orders=2, slow=8)
        s.assertEqual((run(f), f.pos, len(f.closes)), (0, {}, 2))

    def test_window3_is_left_alone_until_after_its_own_exit(s):
        f = Fake(s.W3, (15, 50), {"QQQ": 50}, orders=1, slow=3)
        s.assertEqual((run(f), f.pos), (0, {}))
        s.assertTrue("15:59:20" <= f.closes[0][0] <= "15:59:50", f.closes)

    def test_waits_for_the_windows_own_runner(s):
        f = Fake(s.W3, (15, 50), {"QQQ": 50})
        f.busy_until = "15:59:31"
        s.assertEqual((run(f), f.pos), (0, {}))
        s.assertGreaterEqual(f.closes[0][0], "15:59:31")

    def test_a_stuck_runner_does_not_block_it(s):
        f = Fake(s.W3, (15, 50), {"QQQ": 50})
        f.busy_until = "18:00:00"
        run(f)
        s.assertEqual(f.pos, {})
        s.assertTrue("15:59:40" <= f.closes[0][0] <= "15:59:50", f.closes)

    def test_busy_reads_real_processes(s):
        import subprocess
        s.assertFalse(s.busy(s.W3))
        p = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(20)", "original_cards_live.py", "--live"])
        try:
            import select
            select.select([], [], [], 0.5)
            s.assertTrue(s.busy(s.W3))
            s.assertFalse(s.busy(s.W2))
        finally:
            p.kill()
            p.wait()

    def test_now_is_refused_before_the_time(s):
        f = Fake(s.W3, (15, 57), {"QQQ": 50})
        s.assertEqual((run(f, ["--now"]), f.closes), (2, []))

    def test_outage_then_recovers(s):
        f = Fake(s.W2, (15, 50), {"QQQ": 6}, dead=("15:55:00", "15:58:30"))
        s.assertEqual((run(f), f.pos), (0, {}))

    def test_dead_to_the_bell_alerts_and_stops(s):
        f = Fake(s.W2, (15, 50), {"QQQ": 6}, dead=("15:55:00", "17:00:00"))
        s.assertEqual((run(f), f.closes), (3, []))
        s.assertIn("NOT FLAT", f.out[-1][1])

    def test_after_the_close_sends_nothing(s):
        f = Fake(s.W2, (16, 5), {"QQQ": 6})
        s.assertEqual((run(f), f.closes), (3, []))

    def test_wrong_key_other_window_holiday_early_close(s):
        f = Fake(s.W2, (15, 57), {"QQQ": 6})
        f.key = "X"
        s.assertEqual((run(f), f.closes), (2, []))
        s.assertEqual(run(Fake("PA3Z6NPEH", (15, 57), {"QQQ": 6})), 2)
        s.assertEqual(run(Fake(s.W2, (15, 57), {"QQQ": 6}, day=(2027, 1, 1))), 1)
        f = Fake(s.W3, (12, 50), {"QQQ": 6}, day=(2027, 11, 26))
        s.assertEqual(run(f), 0)
        s.assertTrue("12:59:20" <= f.closes[0][0] <= "12:59:50")


class Auction(Fake):
    """Window 1: real order fields, closing-auction orders, two cards standing opposite."""
    def __init__(s, pos, orders=(), start=(15, 50), **k):
        super().__init__(F.W1, start, pos, **k)
        s.rows = {o["id"]: dict(o) for o in orders}
        s.self_close, s.last, s.owns = [], s.t, dict(pos)

    def call(s, m, p):
        s.sleep(0.2)
        if s.dead and s.dead[0] <= s.t.strftime("%H:%M:%S") < s.dead[1]:
            return 503, "x"
        for at, sym in [x for x in s.self_close if s.t.strftime("%H:%M:%S") >= x[0]]:
            s.self_close.remove((at, sym))                 # window 1 closes this one by itself, at market, whatever is left
            s.rows = {k: o for k, o in s.rows.items() if o["symbol"] != sym}
            s.last = s.t
            s.pos[sym] -= s.owns.get(sym, 0)
        if p.startswith("/orders?status=all"):
            return 200, [dict(updated_at=s.last.astimezone(dt.timezone.utc).isoformat())]
        if p.startswith("/orders?"):
            return 200, list(s.rows.values())
        if p == "/positions":
            return 200, [{"symbol": k, "qty": str(v)} for k, v in s.pos.items() if v]
        if m == "DELETE" and p.startswith("/orders/"):
            s.rows.pop(p.split("/")[-1], None)
            return 204, {}
        if m == "DELETE":
            sym, _, q = p.split("/")[-1].partition("?qty=")
            q = float(q or abs(s.pos[sym]))
            blocked = sum(float(o["qty"]) for o in s.rows.values() if o["symbol"] == sym)
            if q > abs(s.pos[sym]) - blocked:
                return 403, "insufficient qty available"
            s.pos[sym] -= q if s.pos[sym] > 0 else -q
            s.closes.append((s.t.strftime("%H:%M:%S"), sym, q))
            return 200, {"id": "c%d" % len(s.closes)}
        return 200, {"id": p.split("/")[-1], "filled_avg_price": "1"}


def order(i, side, qty, tif="day", sym="QQQ"):
    return dict(id=i, side=side, qty=str(qty), filled_qty="0", time_in_force=tif, symbol=sym)


def run1(f, name="W1 QQQ TREND WATCHER"):
    was = F.lock.window
    try:
        run_window = lambda: ("s", name, f.acct)
        real = F.main
        def main(argv):
            F.lock.window = run_window
            return real(argv)
        F.main = main
        return run(f)
    finally:
        F.main, F.lock.window = real, was


class Window1(unittest.TestCase):
    setUp, tearDown = T.setUp, T.tearDown

    def test_window1_flat_sends_nothing(s):
        f = Auction({})
        s.assertEqual((run1(f), f.closes), (0, []))
        s.assertGreaterEqual(f.out[-1][0], "15:57:30")

    def test_window1_closes_one_with_its_stop(s):
        f = Auction({"QQQ": 90}, [order("a", "sell", 90)])
        s.assertEqual((run1(f), f.pos["QQQ"], f.rows), (0, 0, {}))
        s.assertTrue("15:57:30" <= f.closes[0][0] <= "15:58:30", f.closes)

    def test_window1_short_and_second_symbol(s):
        f = Auction({"QQQ": -40, "TQQQ": 12}, [order("a", "buy", 40), order("b", "sell", 12, sym="TQQQ")])
        s.assertEqual((run1(f), f.pos), (0, {"QQQ": 0, "TQQQ": 0}))

    def test_window1_leaves_the_auction_order(s):
        f = Auction({"QQQ": 30}, [order("m", "sell", 30, "cls")])
        s.assertEqual((run1(f), f.closes, list(f.rows)), (0, [], ["m"]))
        s.assertIn("AFTER 16:00", f.out[-1][1])

    def test_window1_closes_only_what_the_auction_does_not_cover(s):
        for sign, side in ((1, "sell"), (-1, "buy")):
            f = Auction({"QQQ": 100 * sign}, [order("m", side, 30, "cls"), order("a", side, 70)])
            s.assertEqual((run1(f), f.pos["QQQ"], list(f.rows), [c[2] for c in f.closes]), (0, 30 * sign, ["m"], [70]))

    def test_window1_auction_order_that_would_open_is_cancelled(s):
        for pos, o in (({}, order("m", "sell", 30, "cls")), ({"QQQ": 20}, order("m", "sell", 30, "cls")), ({"QQQ": 20}, order("m", "buy", 5, "cls"))):
            f = Auction(pos, [o])
            s.assertEqual((run1(f), sum(f.pos.values()), f.rows), (0, 0, {}))

    def test_window1_outage(s):
        f = Auction({"QQQ": 9}, [order("a", "sell", 9)], dead=("15:55:00", "15:59:20"))
        s.assertEqual((run1(f), f.pos["QQQ"]), (0, 0))
        f = Auction({"QQQ": 9}, dead=("15:55:00", "17:00:00"))
        s.assertEqual((run1(f), f.closes), (3, []))

    def test_window1_waits_when_started_in_the_morning(s):
        f = Auction({"QQQ": 9}, start=(9, 10))
        s.assertEqual(run1(f), 0)
        s.assertGreaterEqual(f.closes[0][0], "15:57:30")

    def test_window1_awake_and_slow_is_never_closed_twice(s):
        for one, two in (("15:57:10", "15:57:50"), ("15:57:29", "15:58:20"), ("15:56:50", "15:57:35")):
            f = Auction({"QQQ": 90, "TQQQ": -20}, [order("a", "sell", 90), order("b", "buy", 20, sym="TQQQ")])
            f.self_close = [(one, "QQQ"), (two, "TQQQ")]
            s.assertEqual((run1(f), f.pos, f.closes), (0, {"QQQ": 0, "TQQQ": 0}, []))

    def test_window1_falls_asleep_half_way(s):
        f = Auction({"QQQ": 90, "TQQQ": -20}, [order("a", "sell", 90), order("b", "buy", 20, sym="TQQQ")])
        f.self_close = [("15:57:25", "QQQ")]
        s.assertEqual((run1(f), f.pos, len(f.closes)), (0, {"QQQ": 0, "TQQQ": 0}, 1))
        s.assertTrue("15:58:20" <= f.closes[0][0] <= "15:58:40", f.closes)

    def test_window1_restless_orders_do_not_block_it(s):
        f = Auction({"QQQ": 90}, [order("a", "sell", 90)])
        real = f.call
        def call(m, p):
            f.last = f.t
            return real(m, p)
        f.call = call
        s.assertEqual((run1(f), f.pos["QQQ"]), (0, 0))
        s.assertTrue("15:59:00" <= f.closes[0][0] <= "15:59:10", f.closes)

    def test_a_desk_on_the_same_account_is_refused(s):
        f = Auction({"QQQ": 9}, start=(15, 58))
        s.assertEqual((run1(f, "Desk"), f.closes), (2, []))


if __name__ == "__main__":
    unittest.main()
