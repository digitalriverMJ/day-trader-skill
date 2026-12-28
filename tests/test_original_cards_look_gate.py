"""Original Cards v5 look gate (research/original_cards_v5_prereg.md): unit tests of look_refuses and write_look."""
import json
import os
import sys
import tempfile
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "research"))
os.environ.setdefault("APCA_API_KEY_ID", "placeholder")
os.environ.setdefault("APCA_API_SECRET_KEY", "placeholder")
import original_cards_live as oc  # noqa: E402


class LookGate(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.p = os.path.join(self.d, "look_gate.json")
        self.now = time.time()

    def put(self, **g):
        with open(self.p, "w") as f:
            json.dump(g, f)

    def test_default_is_v4_and_v5_has_gate(self):
        self.assertEqual(oc.CARD, oc.CARD_V4)
        self.assertFalse(oc.LOOK)
        oc.setup(oc.CARD_V5)
        try:
            self.assertTrue(oc.LOOK)
        finally:
            oc.setup(oc.CARD_V4)

    def test_missing(self):
        self.assertIn("no look file", oc.look_refuses(1, self.now, self.p))

    def test_unreadable(self):
        open(self.p, "w").write("{not json")
        self.assertIn("unreadable", oc.look_refuses(1, self.now, self.p))

    def test_stale(self):
        self.put(t=self.now - oc.LOOK_MAX_S - 5, allow="both")
        self.assertIn("old", oc.look_refuses(1, self.now, self.p))

    def test_other_day(self):
        self.put(t=self.now - 86400, allow="both")
        self.assertIn("another day", oc.look_refuses(1, self.now, self.p))

    def test_none_blocks_both_sides(self):
        self.put(t=self.now - 10, allow="none")
        self.assertIsNotNone(oc.look_refuses(1, self.now, self.p))
        self.assertIsNotNone(oc.look_refuses(-1, self.now, self.p))

    def test_other_side_blocks(self):
        self.put(t=self.now - 10, allow="long")
        self.assertIsNone(oc.look_refuses(1, self.now, self.p))
        self.assertIn("allows long", oc.look_refuses(-1, self.now, self.p))
        self.put(t=self.now - 10, allow="short")
        self.assertIsNone(oc.look_refuses(-1, self.now, self.p))
        self.assertIsNotNone(oc.look_refuses(1, self.now, self.p))

    def test_both_allows(self):
        self.put(t=self.now - 300, allow="both")
        self.assertIsNone(oc.look_refuses(1, self.now, self.p))
        self.assertIsNone(oc.look_refuses(-1, self.now, self.p))

    def test_bad_allow_word(self):
        self.put(t=self.now - 10, allow="yes")
        self.assertIsNotNone(oc.look_refuses(1, self.now, self.p))

    def test_write_look_roundtrip(self):
        g = oc.write_look("short", "test", 600.0, path=self.p)
        self.assertEqual(g["allow"], "short")
        self.assertIsNone(oc.look_refuses(-1, path=self.p))
        self.assertIsNotNone(oc.look_refuses(1, path=self.p))
        with self.assertRaises(SystemExit):
            oc.write_look("maybe", "x", path=self.p)


class LookGateRehearsal(unittest.TestCase):
    """The gate widened to replays (tests only): allow none = no entry at all, the skips logged; allow both = v4."""
    DAY = "2026-12-22"

    def run_day(self, allow):
        import datetime as dt
        d = tempfile.mkdtemp()
        old_file, old_modes = oc.LOOK_FILE, oc.GATE_MODES
        oc.LOOK_FILE, oc.GATE_MODES = os.path.join(d, "look_gate.json"), ("live", "dry", "replay")
        oc.setup(oc.CARD_V5)
        try:
            oc.write_look(allow, "rehearsal", path=oc.LOOK_FILE)
            r = oc.run_replay(dt.date.fromisoformat(self.DAY), quiet=True)
        finally:
            oc.LOOK_FILE, oc.GATE_MODES = old_file, old_modes
            oc.setup(oc.CARD_V4)
        if r is None:
            self.skipTest("no cached bars for %s" % self.DAY)
        return r[0].L

    def test_none_blocks_every_entry(self):
        L = self.run_day("none")
        self.assertEqual(L["trades"], [])
        self.assertGreater(len(L.get("look_skips", [])), 0)

    def test_both_equals_v4(self):
        import datetime as dt
        L5 = self.run_day("both")
        r = oc.run_replay(dt.date.fromisoformat(self.DAY), quiet=True)
        key = lambda L: [(t["line"], t["side"], t["qty"], t.get("entry"), t.get("exit"), t.get("usd")) for t in L["trades"]]
        self.assertEqual(key(L5), key(r[0].L))
        self.assertEqual(L5.get("look_skips", []), [])


if __name__ == "__main__":
    unittest.main()
