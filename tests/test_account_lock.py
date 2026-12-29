"""trader-desk account lock: one window = one paper account. Offline: the network call is replaced; every trade,
price and order here is SYNTHETIC."""

import json
import os
import re
import sys
import tempfile
import unittest
from unittest import mock

from _load import ROOT

os.environ["TRAIL_DESK"] = tempfile.mkdtemp()                    # never the real keeper state
sys.path.insert(0, os.path.join(ROOT, "trader-desk"))
sys.path.insert(0, os.path.join(ROOT, "research"))
import account_lock as al  # noqa: E402
import trail_watch as tw  # noqa: E402
import jb1_bb as jb  # noqa: E402

W1, W4 = "PA3Z6NPEH", "PA31UCWGG"
SID = {v[0].split()[0]: "cse_" + k for k, v in al.WINDOWS.items()}


def as_window(name, reaches):
    al._ok_at = 0.0
    return (mock.patch.dict(os.environ, {"CLAUDE_CODE_REMOTE_SESSION_ID": SID[name]}),
            mock.patch.object(al, "read_account", lambda: reaches))


class Lock(unittest.TestCase):
    def ask(self, name, reaches, write=True):
        a, b = as_window(name, reaches)
        with a, b:
            return al.refuse(write)

    def test_accounts_are_all_different(self):
        accts = [v[1] for k, v in al.WINDOWS.items() if k not in al.DESKS]
        self.assertEqual(len(accts), 6)
        self.assertEqual(len(set(accts)), 6)

    def test_each_window_only_on_its_own_account(self):
        own = {v[0].split()[0]: v[1] for k, v in al.WINDOWS.items() if k not in al.DESKS}
        for w in own:
            for acct in own.values():
                self.assertEqual(self.ask(w, acct) is None, acct == own[w], (w, acct))

    def test_desk_never_orders(self):
        self.assertIn("never sends orders", self.ask("Desk", W1))
        self.assertIsNone(self.ask("Desk", W1, write=False))

    def test_connector_orders_only_from_window_1(self):
        for w in SID:
            a, b = as_window(w, W1)
            with a, b:
                self.assertEqual(al.connector_refuse() is None, w == "W1", w)

    def test_every_connector_order_tool_is_covered(self):
        h = json.load(open(os.path.join(ROOT, ".claude", "settings.json")))["hooks"]["PreToolUse"][0]["matcher"]
        for t in ("place_stock_order", "place_option_order", "place_crypto_order", "replace_order_by_id",
                  "cancel_order_by_id", "cancel_all_orders", "close_position", "close_all_positions",
                  "exercise_options_position", "do_not_exercise_options_position", "update_account_config"):
            self.assertTrue(re.fullmatch(h, "mcp__Alpaca_Paper__" + t), t)
        for t in ("get_orders", "get_account_info", "get_stock_bars"):
            self.assertIsNone(re.fullmatch(h, "mcp__Alpaca_Paper__" + t), t)

    def test_unreadable_account_blocks_orders_not_reads(self):
        self.assertIsNotNone(self.ask("W1", None))
        self.assertIsNone(self.ask("W1", None, write=False))

    def test_order_check_is_never_from_memory(self):
        self.assertIsNone(self.ask("W1", W1))
        a, b = as_window("W1", W4)
        with a, b:
            al._ok_at = 9e18
            self.assertIsNotNone(al.refuse(True))


class Monday(unittest.TestCase):
    """The case of 26 Dec: window 1 runs, but its key reaches window 4's empty account."""

    def lines(self):
        base = {"symbol": "QQQ", "side": 1, "qty": 100, "entry": 500.0, "stop": 499.0, "mode": "major", "armed": False,
                "best": 500.0, "arm": 502.0, "lock": 501.0, "trail_pct": 0.5, "sim": False, "status": "open",
                "target": None, "parent_id": "p", "opened": "x"}
        return {"lines": [dict(base, card="book", local=True, stop_order_id=None), dict(base, card="oto",
                                                                                      stop_order_id="leg")]}

    def run_pass(self, reaches):
        json.dump(self.lines(), open(tw.STATE, "w"))
        sent = []

        class Resp(object):
            status = 200

            def __init__(self, x):
                self.x = x

            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

            def read(self):
                return json.dumps(self.x).encode()

        def net(req, timeout=0):
            sent.append((req.get_method(), req.full_url))
            if "/positions/" in req.full_url:
                return Resp({"qty": "200" if reaches == W1 else "0"})
            if "/trades/latest" in req.full_url:
                return Resp({"trades": {"QQQ": {"p": 501.5}}})                # both lines are up $150: time to bank
            return Resp({"id": "o1", "status": "filled", "filled_avg_price": "501.5", "filled_qty": "100"})
        a, b = as_window("W1", reaches)
        with a, b, mock.patch.object(tw.urllib.request, "urlopen", net), mock.patch.object(tw.time, "sleep",
                                                                                          lambda s: None):
            left = tw.one_pass()
        return left, sent, json.load(open(tw.STATE))

    def test_wrong_account_touches_nothing(self):
        left, sent, st = self.run_pass(W4)
        self.assertEqual(sent, [])
        self.assertEqual(st, self.lines())
        self.assertTrue(left)                                      # the keeper stays alive and tries again

    def test_right_account_still_banks(self):
        _, sent, st = self.run_pass(W1)
        self.assertIn("POST", [m for m, _ in sent])
        self.assertIn("closed", [x["status"] for x in st["lines"]])

    def test_jb1_sends_nothing(self):
        a, b = as_window("W1", W4)
        with a, b, mock.patch.object(jb.urllib.request, "urlopen", side_effect=AssertionError("a call was made")):
            for m in ("GET", "POST", "DELETE"):
                with self.assertRaises(RuntimeError):
                    jb.http(m, jb.PAPER + "/orders", {} if m == "POST" else None)


if __name__ == "__main__":
    unittest.main()
