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


if __name__ == "__main__":
    unittest.main()
