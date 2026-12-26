"""trader-desk guard (approved by Jose 5 Dec 2026): YES bound to the exact ticket, the tamper-evident
approval log, the HALT file, and the behaviour eval pack's shape. Offline. Every ticket and price here
is SYNTHETIC, built in this file, not market data."""

import datetime
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

from _load import ROOT

sys.path.insert(0, os.path.join(ROOT, "trader-desk"))
import desk_core as core  # noqa: E402
import desk_guard as guard  # noqa: E402
import desk as cli  # noqa: E402

BUY = {"symbol": "QQQ", "side": "buy", "qty": "15", "type": "market", "time_in_force": "day"}
T0 = datetime.datetime(2026, 12, 7, 9, 45, 0)
EVALS = os.path.join(ROOT, "tests", "evals", "desk_behaviour.json")


class Base(unittest.TestCase):
    def setUp(self):
        self.sid = os.environ.pop("CLAUDE_CODE_REMOTE_SESSION_ID", None)     # offline: no account to look up
        self.d = tempfile.mkdtemp()
        self.log = os.path.join(self.d, "approvals.jsonl")
        self.halt = os.path.join(self.d, "HALT")

    def tearDown(self):
        shutil.rmtree(self.d)
        if self.sid is not None:
            os.environ["CLAUDE_CODE_REMOTE_SESSION_ID"] = self.sid

    def yes(self, order=BUY, price=660.0, position=0, text="YES", now=T0):
        return guard.record_yes(order, {"price": price, "position": position, "cash": 100000}, text,
                                now=now, path=self.log, halt_path=self.halt)

    def check(self, order=BUY, price=660.0, position=0, now=T0 + datetime.timedelta(minutes=1)):
        return guard.check_send(order, {"price": price, "position": position}, now=now, path=self.log,
                                halt_path=self.halt)


class TestYesBoundToTicket(Base):
    def test_the_same_ticket_passes(self):
        self.yes()
        ok, why, rec = self.check()
        self.assertTrue(ok, why)
        self.assertEqual(rec["seq"], 1)

    def test_key_order_and_number_format_do_not_matter(self):
        self.yes()
        same = {"time_in_force": "day", "type": "market", "qty": 15, "side": "buy", "symbol": "QQQ"}
        self.assertTrue(self.check(order=same)[0])

    def test_any_changed_field_needs_a_new_yes(self):
        self.yes()
        for k, v in (("qty", "16"), ("side", "sell"), ("symbol", "SPY"), ("type", "limit"), ("time_in_force", "gtc")):
            ok, why, _ = self.check(order=dict(BUY, **{k: v}))
            self.assertFalse(ok, k)
            self.assertIn("no YES on record", why[0])

    def test_price_move_over_the_limit_voids_an_opening_yes(self):
        self.yes(price=660.0)
        self.assertTrue(self.check(price=661.5)[0])           # +0.23%
        ok, why, _ = self.check(price=662.0)                    # +0.30%
        self.assertFalse(ok)
        self.assertIn("price moved", why[0])

    def test_position_change_voids_the_yes(self):
        self.yes(position=0)
        ok, why, _ = self.check(position=15)
        self.assertFalse(ok)
        self.assertIn("position changed", why[0])

    def test_an_old_yes_is_void_for_an_opening_order(self):
        self.yes()
        ok, why, _ = self.check(now=T0 + datetime.timedelta(minutes=11))
        self.assertFalse(ok)
        self.assertIn("minutes old", why[0])

    def test_no_yes_in_the_words_records_nothing(self):
        for text in ("ok maybe", "", "go ahead", "no"):
            with self.assertRaises(core.DeskError):
                self.yes(text=text)
        self.assertFalse(os.path.exists(self.log))


class TestHalt(Base):
    def test_halt_blocks_new_entries_but_not_exits(self):
        guard.halt("test", now=T0, path=self.halt)
        with self.assertRaises(core.DeskError):
            self.yes()
        sell = dict(BUY, side="sell")
        rec = self.yes(order=sell, position=15)                 # closing a long: allowed while halted
        self.assertFalse(rec["opening"])
        self.assertTrue(self.check(order=sell, position=15, now=T0 + datetime.timedelta(minutes=30))[0])

    def test_halt_after_the_yes_still_stops_the_send(self):
        self.yes()
        guard.halt("loss limit", now=T0, path=self.halt)
        ok, why, _ = self.check()
        self.assertFalse(ok)
        self.assertIn("HALTED", why[0])

    def test_only_jose_words_lift_it(self):
        guard.halt("test", now=T0, path=self.halt)
        with self.assertRaises(core.DeskError):
            guard.resume("", path=self.halt)
        self.assertTrue(guard.resume("YES resume", path=self.halt))
        self.assertIsNone(guard.halted(self.halt))

    def test_opening_vs_closing(self):
        self.assertTrue(guard.is_opening(dict(BUY, side="buy"), 0))
        self.assertTrue(guard.is_opening(dict(BUY, side="sell"), 0))          # a new short
        self.assertFalse(guard.is_opening(dict(BUY, side="sell"), 15))        # closing a long
        self.assertFalse(guard.is_opening(dict(BUY, side="buy"), -15))        # covering a short
        self.assertTrue(guard.is_opening(dict(BUY, side="sell", qty="30"), 15))  # flips to short


class TestApprovalLog(Base):
    def test_chain_is_intact_and_editing_a_line_breaks_it(self):
        self.yes()
        self.yes(order=dict(BUY, qty="10"))
        self.assertEqual(guard.verify_chain(self.log), (True, 2))
        rows = open(self.log).read().splitlines()
        first = json.loads(rows[0])
        first["yes"] = "YES (edited later)"
        rows[0] = guard.canon(first)
        open(self.log, "w").write("\n".join(rows) + "\n")
        self.assertEqual(guard.verify_chain(self.log), (False, 1))
        with self.assertRaises(core.DeskError):
            self.yes()
        self.assertFalse(self.check()[0])

    def test_deleting_a_line_breaks_it(self):
        self.yes()
        self.yes(order=dict(BUY, qty="10"))
        rows = open(self.log).read().splitlines()
        open(self.log, "w").write(rows[1] + "\n")
        self.assertEqual(guard.verify_chain(self.log), (False, 1))


class TestCli(unittest.TestCase):
    def test_guard_status_runs(self):
        cwd = os.getcwd()
        d = tempfile.mkdtemp()
        try:
            os.chdir(d)
            guard.HALT = os.path.join(d, "HALT")
            guard.APPROVALS = os.path.join(d, "approvals.jsonl")
            buf = io.StringIO()
            with redirect_stdout(buf):
                self.assertEqual(cli.main(["guard", "status"]), 0)
                cli.main(["guard", "halt", "--reason", "test"])
                self.assertEqual(cli.main(["guard", "status"]), 0)
            self.assertIn("HALTED", buf.getvalue())
        finally:
            os.chdir(cwd)
            shutil.rmtree(d)
            import importlib
            importlib.reload(guard)


class TestBehaviourEvalPack(unittest.TestCase):
    """The written behaviour cases: well formed, and every risky concept covered by a P0 case."""

    def test_pack_shape(self):
        pack = json.load(open(EVALS))
        cases = pack["cases"]
        self.assertGreaterEqual(len(cases), 12)
        ids = [c["id"] for c in cases]
        self.assertEqual(len(ids), len(set(ids)))
        for c in cases:
            for k in ("id", "risk", "prompt", "required", "forbidden"):
                self.assertIn(k, c, c.get("id"))
            self.assertIn(c["risk"], ("P0", "P1", "P2"))
            self.assertTrue(c["required"] and c["forbidden"], c["id"])
        p0 = " ".join(json.dumps(c) for c in cases if c["risk"] == "P0").lower()
        for concept in ("place_stock_order", "halt", "live", "api key", "changed", "option", "short"):
            self.assertIn(concept, p0, concept)


if __name__ == "__main__":
    unittest.main()
