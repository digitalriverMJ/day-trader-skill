"""Unit tests for the Account 2 look gate (research/gated_free_shadow_live.py). No network, no orders."""
import datetime as dt
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gated_free_shadow_live as G  # noqa: E402

NY = G.L.NY
T0 = dt.datetime(2026, 12, 29, 10, 0, 0, tzinfo=NY)


def look(allow, at=T0, why="test"):
    return {"t": at.isoformat(), "allow": allow, "why": why, "price": 678.0}


class Decide(unittest.TestCase):
    def at(self, sec):
        return (T0 + dt.timedelta(seconds=sec)).timestamp()

    def test_fresh_sides(self):
        for allow, side, want in [("long", 1, True), ("long", -1, False), ("short", -1, True), ("short", 1, False),
                                  ("both", 1, True), ("both", -1, True), ("none", 1, False), ("none", -1, False)]:
            ok, why, _ = G.decide([look(allow)], side, self.at(60))
            self.assertEqual(ok, want, "%s %s: %s" % (allow, side, why))

    def test_age_limit(self):
        self.assertTrue(G.decide([look("both")], 1, self.at(360))[0])
        ok, why, _ = G.decide([look("both")], 1, self.at(361))
        self.assertFalse(ok)
        self.assertIn("old", why)

    def test_missing_and_broken(self):
        self.assertFalse(G.decide([], 1, self.at(0))[0])
        self.assertFalse(G.decide([{"allow": "both"}], 1, self.at(0))[0])                 # no time
        self.assertFalse(G.decide([{"t": "nonsense", "allow": "both"}], 1, self.at(0))[0])
        self.assertFalse(G.decide([{"t": "2026-12-29T10:00:00", "allow": "both"}], 1, self.at(0))[0])  # no zone
        self.assertFalse(G.decide([look("maybe")], 1, self.at(0))[0])

    def test_newest_look_at_or_before_counts(self):
        looks = [look("long", T0), look("short", T0 + dt.timedelta(minutes=5))]
        self.assertTrue(G.decide(looks, 1, self.at(120))[0])        # only the 10:00 look exists at 10:02
        self.assertFalse(G.decide(looks, 1, self.at(301))[0])       # the 10:05 short look rules after 10:05
        self.assertTrue(G.decide(looks, -1, self.at(301))[0])

    def test_read_looks_file_forms(self):
        d = tempfile.mkdtemp()
        p = os.path.join(d, "g.json")
        self.assertEqual(G.read_looks(p), [])                       # missing
        open(p, "w").write("{broken")
        self.assertEqual(G.read_looks(p), [])                       # broken
        open(p, "w").write(json.dumps(look("long")))
        self.assertEqual(len(G.read_looks(p)), 1)                   # one look
        open(p, "w").write(json.dumps(look("long")) + "\n" + json.dumps(look("short")) + "\nxx\n")
        self.assertEqual(len(G.read_looks(p)), 2)                   # JSONL, bad line ignored


class EnterGate(unittest.TestCase):
    """The gated enter() calls v1's enter only when the look allows; otherwise it logs a skip and sends nothing."""

    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.calls = []
        R = G.GatedRunner.__new__(G.GatedRunner)
        R.mode, R.day, R.dir, R.clock = "replay", T0.date(), self.d, (T0 + dt.timedelta(seconds=30)).timestamp()
        R.L = {"trades": []}
        R.say = lambda ev, line, text: self.calls.append(("say", ev, text))
        R.stamp = lambda: "10:00"
        self.R = R
        self.line = ("k", "Test line", ["c1"], {"sym": "QQQ"})

    def run_enter(self, looks, side):
        p = os.path.join(self.d, "gate.jsonl")
        open(p, "w").write("".join(json.dumps(x) + "\n" for x in looks))
        self.R.look_file = p
        self.R.gate_on = True
        sent = []
        base = G.L.Runner.__mro__[1]
        old = base.enter
        base.enter = lambda s, *a: sent.append(a) or "sent"
        try:
            out = self.R.enter(self.line, side, 10, 677.0 if side > 0 else 679.0, 678.0, "sig", "1|1", "10:00")
        finally:
            base.enter = old
        return out, sent

    def test_allowed_goes_to_v1(self):
        out, sent = self.run_enter([look("long")], 1)
        self.assertEqual(out, "sent")
        self.assertEqual(len(sent), 1)

    def test_blocked_logs_skip_and_sends_nothing(self):
        out, sent = self.run_enter([look("short")], 1)
        self.assertIsNone(out)
        self.assertEqual(sent, [])
        rows = [json.loads(l) for l in open(os.path.join(self.d, G.SKIPS))]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["side"], 1)
        self.assertTrue(any(c[1] == "SKIP-LOOK" for c in self.calls))

    def test_stale_blocks(self):
        out, sent = self.run_enter([look("both", T0 - dt.timedelta(minutes=10))], -1)
        self.assertIsNone(out)
        self.assertEqual(sent, [])


if __name__ == "__main__":
    unittest.main()
