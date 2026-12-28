"""Chart practice (trader-desk/chart_practice.py): fills, stops, the hidden future, no network."""
import contextlib
import io
import os
import random
import sys
import tempfile
import types
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "trader-desk"))
import chart_practice as cp  # noqa: E402


def flat(p=100.0):
    return [[p, p + .1, p - .1, p, 1000] for _ in range(390)]


class Practice(unittest.TestCase):
    def setUp(self):
        self.old, cp.DIR = cp.DIR, tempfile.mkdtemp()
        self.bars = flat()

    def tearDown(self):
        cp.DIR = self.old

    def open_day(self, at=60):
        cp.seal({"date": "2018-03-01", "k": 1, "bars": self.bars})
        cp.put({"at": at, "cents": .01, "looked": at, "trade": None, "done": [], "calls": []})

    def run_(self, *a):
        o = io.StringIO()
        with contextlib.redirect_stdout(o):
            cp.main(list(a))
        return o.getvalue()

    def buy(self, *x):
        return self.run_("call", "buy", "--stop", "99", "--target", "101", "--why", "a", "--wrong", "b", *x)

    def test_fill_next_open_and_target(self):
        self.bars[61][0] = 100.05
        self.bars[63] = [100, 101.5, 100, 101, 1]
        self.open_day()
        self.buy()
        self.run_("next", "10")
        t = cp.load()["done"][0]
        self.assertAlmostEqual(t["fill"], 100.06)
        self.assertEqual((t["exit"], t["exit_bar"], t["exit_why"]), (101, 63, "target"))

    def test_both_touched_is_the_stop_and_gap_is_worse(self):
        self.bars[62] = [100, 102, 98, 100, 1]
        self.open_day()
        self.buy()
        self.run_("next", "5")
        self.assertEqual(cp.load()["done"][0]["exit_why"], "stop")
        self.assertAlmostEqual(cp.load()["done"][0]["exit"], 98.99)
        self.assertAlmostEqual(cp.fill_exit(dict(side=1, stop=99, target=None), [97, 98, 96, 97, 1], .01)[0], 96.99)
        self.assertAlmostEqual(cp.fill_exit(dict(side=-1, stop=101, target=None), [103, 104, 102, 103, 1], .01)[0], 103.01)

    def test_needs_a_look_this_minute(self):
        self.open_day()
        self.run_("call", "wait", "--why", "a", "--wrong", "b")
        self.run_("next", "1")
        with self.assertRaises(SystemExit):
            self.buy()

    def test_flat_at_1554_and_no_late_entry(self):
        self.open_day(359)
        self.buy()
        self.run_("next", "100")
        t = cp.load()["done"][0]
        self.assertEqual((t["exit_bar"], t["exit_why"]), (384, "15:54 flat"))
        self.open_day(360)
        with self.assertRaises(SystemExit):
            self.buy()

    def test_stop_only_closer_and_own_exit(self):
        self.open_day()
        self.buy()
        self.run_("next", "1")
        for bad in ("98", "100.5"):
            with self.assertRaises(SystemExit):
                self.run_("stop", bad)
        self.run_("stop", "99.5")
        with self.assertRaises(SystemExit):
            self.run_("finish")
        self.run_("exit", "--why", "x")
        self.run_("next", "1")
        self.assertEqual(cp.load()["done"][0]["exit_why"], "own exit")
        self.assertIn("2018-03-01", self.run_("finish"))
        self.assertIn("too few", self.run_("score"))
        self.assertFalse(os.path.exists(cp.path("sealed.bin")))

    def test_other_side_mirrors(self):
        for i in range(70, 390):
            self.bars[i] = [102, 102.1, 101.9, 102, 1]
        self.open_day()
        self.buy()
        self.run_("next", "50")
        self.run_("finish")
        t = cp.log_rows()[0]["trades"][0]
        self.assertGreater(t["plan_r"], .9)
        self.assertLess(t["other_r"], -1)

    def test_look_gets_nothing_after_this_minute(self):
        got = {}
        fake = types.ModuleType("live_chart")

        def draw_all(out, sym, size):
            got["bars"], _ = fake.candles(sym, 0)
            got["now"] = fake.D.datetime.now()
        fake.draw_all = draw_all
        self.bars[61] = [555] * 5
        self.open_day()
        keep = sys.modules.get("live_chart")
        sys.modules["live_chart"] = fake
        try:
            self.run_("look", "x.png")
        finally:
            sys.modules.pop("live_chart") if keep is None else sys.modules.__setitem__("live_chart", keep)
        self.assertEqual(len(got["bars"]), 61)
        self.assertNotIn(555, [x for b in got["bars"] for x in b])
        self.assertEqual(got["now"].astimezone(cp.NY).strftime("%H:%M"), "10:31")

    def test_new_hides_the_date_and_stays_out_of_the_check_years(self):
        asked, old = [], cp.fetch
        cp.fetch = lambda day: asked.append(day) or flat()
        try:
            o = io.StringIO()
            with contextlib.redirect_stdout(o):
                cp.new(random.Random(5))
        finally:
            cp.fetch = old
        text = o.getvalue() + repr(cp.load())
        self.assertNotIn(asked[-1].isoformat(), text)
        self.assertTrue(all(d.year < 2021 for d in asked))
        self.assertTrue(30 <= cp.load()["at"] <= 240)


if __name__ == "__main__":
    unittest.main()
