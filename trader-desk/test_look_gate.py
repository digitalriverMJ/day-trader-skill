"""Unit tests for the window 1 look gate (trader-desk/look_gate.py). Run: python3 trader-desk/test_look_gate.py"""
import datetime as dt
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import look_gate as G  # noqa: E402

NY = G.NY
AT = dt.datetime(2026, 12, 29, 10, 30, 0, tzinfo=NY)
BUY = {"symbol": "QQQ", "qty": "128", "side": "buy", "type": "market", "time_in_force": "day",
       "order_class": "oto", "stop_loss": {"stop_price": "677.15"}}
SELL = dict(BUY, side="sell", stop_loss={"stop_price": "678.53"})


def look(allow, at=AT, secs=60):
    return {"t": (at - dt.timedelta(seconds=secs)).isoformat(), "allow": allow, "why": "test", "price": 678.0}


class Decide(unittest.TestCase):
    def test_sides(self):
        self.assertIsNone(G.decide(look("long"), "buy", AT))
        self.assertIn("not a new short", G.decide(look("long"), "sell", AT))
        self.assertIsNone(G.decide(look("short"), "sell", AT))
        self.assertIn("not a new long", G.decide(look("short"), "buy", AT))
        self.assertIsNone(G.decide(look("both"), "buy", AT))
        self.assertIsNone(G.decide(look("both"), "sell", AT))
        self.assertIsNotNone(G.decide(look("none"), "buy", AT))
        self.assertIsNotNone(G.decide(look("none"), "sell", AT))

    def test_age(self):
        self.assertIsNone(G.decide(look("both", secs=360), "buy", AT))
        self.assertIn("over 360", G.decide(look("both", secs=361), "buy", AT))
        self.assertIn("future", G.decide(look("both", secs=-60), "buy", AT))

    def test_bad(self):
        self.assertIn("missing", G.decide(None, "buy", AT))
        self.assertIn("allow", G.decide({"t": AT.isoformat(), "allow": "up"}, "buy", AT))
        self.assertIn("time", G.decide({"allow": "both"}, "buy", AT))
        self.assertIn("zone", G.decide({"t": "2026-12-29T10:29:00", "allow": "both"}, "buy", AT))
        y = look("both", at=AT - dt.timedelta(days=1), secs=0)
        self.assertIn("not today", G.decide(y, "buy", AT))


class Files(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.gate = os.path.join(self.d, "look_gate.json")
        self.skips = os.path.join(self.d, "skips.jsonl")

    def test_write_and_refuse(self):
        G.write_look("long", "trend up", 678.1, path=self.gate, looks_dir=self.d, at=AT - dt.timedelta(seconds=30))
        self.assertIsNone(G.refuse(BUY, "v-qqq-jb1-bb", AT, self.gate, self.skips, 678.2))
        r = G.refuse(SELL, "card46", AT, self.gate, self.skips, 678.2)
        self.assertTrue(r.startswith("look gate: "))
        rows = [json.loads(x) for x in open(self.skips)]
        self.assertEqual(len(rows), 1)
        self.assertEqual((rows[0]["card"], rows[0]["side"], rows[0]["stop"]), ("card46", "sell", 678.53))
        self.assertTrue(os.path.exists(os.path.join(self.d, "looks_2026-12-29.jsonl")))

    def test_missing_and_broken(self):
        self.assertIsNotNone(G.refuse(BUY, "x", AT, self.gate, self.skips))
        open(self.gate, "w").write("{not json")
        self.assertIsNotNone(G.refuse(BUY, "x", AT, self.gate, self.skips))
        self.assertEqual(len(open(self.skips).readlines()), 2)

    def test_bad_allow_refused_on_write(self):
        with self.assertRaises(ValueError):
            G.write_look("up", "x", 1, path=self.gate, looks_dir=None)


class Active(unittest.TestCase):
    def test_dates_and_accounts(self):
        self.assertFalse(G.active(dt.date(2026, 12, 28), "PA3Z6NPEH"))
        self.assertTrue(G.active(dt.date(2026, 12, 29), "PA3Z6NPEH"))
        self.assertFalse(G.active(dt.date(2026, 12, 29), "PA3WILC1Z"))
        self.assertFalse(G.active(dt.date(2026, 12, 29), "PA3U28DVH"))


def bar(hm, o, h, l, c):
    t = dt.datetime(2026, 12, 29, int(hm[:2]), int(hm[3:]), tzinfo=NY)
    return {"ts": t, "o": o, "h": h, "l": l, "c": c}


class Follow(unittest.TestCase):
    def test_take(self):
        s = {"t": "2026-12-29T10:30:20-05:00", "side": "buy", "qty": "100", "stop": 99.0}
        b = [bar("10:30", 100, 100, 100, 100), bar("10:31", 100, 100.5, 99.9, 100.4), bar("10:32", 100.4, 101.2, 100.3, 101)]
        o = G.follow(s, b)
        self.assertEqual((o["why"], o["usd"], o["at"]), ("take", 100.0, "10:32"))

    def test_stop_first_and_short(self):
        s = {"t": "2026-12-29T10:30:20-05:00", "side": "sell", "qty": "100", "stop": 101.0}
        b = [bar("10:31", 100, 101.5, 98.0, 99)]
        o = G.follow(s, b)
        self.assertEqual((o["why"], o["usd"]), ("stop", -100.0))

    def test_book_ticket_and_flat(self):
        s = {"t": "2026-12-29T15:50:00-05:00", "side": "buy", "qty": "50", "stop": None}
        b = [bar("15:51", 100, 100.5, 99.5, 100.2), bar("15:54", 100.3, 100.4, 100.2, 100.3)]
        o = G.follow(s, b)
        self.assertEqual(o["why"], "15:54 flat")
        self.assertAlmostEqual(o["usd"], 15.0)


if __name__ == "__main__":
    unittest.main(verbosity=1)
